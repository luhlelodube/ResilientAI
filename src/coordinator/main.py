"""Persistent coordinator; one process owns SQLite state and dispatch."""
import base64, hashlib, json, os, threading, time, uuid
from contextlib import asynccontextmanager
from socketserver import ThreadingMixIn
from xmlrpc.server import SimpleXMLRPCServer
from fastapi import FastAPI, HTTPException, Request
from src.common.scheduling import choose, update_service
from src.common.messaging import connect, setup, publish, EXCHANGE, RESULT_QUEUE, MAX_IMAGE_BYTES
from src.common.clock import LamportClock
from src.coordinator.store import Store

lock=threading.RLock(); workers={}; tasks={}; requests={}; rr=0
stop=threading.Event(); ready=threading.Event(); store=None; clock=None
OFFLINE=float(os.getenv('WORKER_OFFLINE_SECONDS','10'))
CAPACITY=int(os.getenv('WORKER_MAX_OUTSTANDING','8'))
POLICY=os.getenv('SCHEDULING_POLICY','round_robin')
INITIAL_SERVICE=float(os.getenv('INITIAL_SERVICE_MS','18.46'))
LEASE=float(os.getenv('TASK_LEASE_SECONDS','30'))
MAX_ATTEMPTS=int(os.getenv('MAX_TASK_ATTEMPTS','3'))
ACTIVE=('dispatched','running')
if POLICY not in ('round_robin','adaptive') or CAPACITY<1 or LEASE<=OFFLINE or MAX_ATTEMPTS<1: raise ValueError('invalid configuration')

class RPCServer(ThreadingMixIn,SimpleXMLRPCServer):
    daemon_threads=True
    allow_reuse_address=True

def event(kind, task=None, remote=0, outbox=None, clear=None, detail=None):
    c=clock.tick(remote)
    store.save(task,c,kind,outbox,clear,detail)
    return c

def online(w): return time.monotonic()-w['seen']<OFFLINE

def register(worker_id,session_id,model_sha256,remote=0):
    with lock:
        old=workers.get(worker_id)
        if old and old['session_id']!=session_id and online(old): return False
        if old and old['session_id']==session_id:
            old['seen']=time.monotonic(); return True
        workers[worker_id]=dict(worker_id=worker_id,session_id=session_id,model_sha256=model_sha256,seen=time.monotonic(),outstanding=0,completed=0,service_ms=INITIAL_SERVICE,service_samples=0)
        event('worker_registered',remote=remote,detail={'worker_id':worker_id,'session_id':session_id})
        return True

def heartbeat(worker_id,session_id):
    with lock:
        w=workers.get(worker_id)
        if not w or w['session_id']!=session_id: return False
        w['seen']=time.monotonic(); return True

def matches(t,worker_id,session_id,attempt_id):
    return t and t['status'] in ACTIVE and (t['worker_id'],t['session_id'],t['attempt_id'])==(worker_id,session_id,attempt_id)

def claim(task_id,worker_id,session_id,attempt_id,remote):
    with lock:
        t=tasks.get(task_id)
        if not matches(t,worker_id,session_id,attempt_id) or t['status']!='dispatched': return {'accepted':False,'clock':clock.tick(remote)}
        t=dict(t,status='running',lease_until=time.time()+LEASE)
        c=event('claimed',t,remote,detail={'worker_id':worker_id,'attempt_id':attempt_id,'remote_clock':remote}); tasks[task_id]=t
        return {'accepted':True,'clock':c}

def renew(task_id,worker_id,session_id,attempt_id):
    with lock:
        t=tasks.get(task_id)
        if not matches(t,worker_id,session_id,attempt_id) or t['status']!='running': return False
        t=dict(t,lease_until=time.time()+LEASE); event('lease_renewed',t); tasks[task_id]=t; return True

def release(t, success=False, sample=None):
    w=workers.get(t.get('worker_id'))
    if w and w['session_id']==t.get('session_id'):
        w['outstanding']=max(0,w['outstanding']-1)
        if success:
            w['completed']+=1
            if isinstance(sample,(int,float)) and 0<sample<float('inf'):
                w['service_ms']=update_service(w['service_ms'],sample); w['service_samples']+=1

def retry(t,reason):
    new=dict(t,status='retry_pending' if t['attempt']<MAX_ATTEMPTS else 'failed',error=reason)
    if new['status']=='failed': new['finished_at']=time.time()
    event('attempt_lost',new,clear=t['attempt_id'],detail={'reason':reason,'attempt_id':t['attempt_id']}); tasks[t['task_id']]=new; release(t)

def recover_and_schedule():
    global rr
    for t in list(tasks.values()):
        if t['status'] in ACTIVE:
            w=workers.get(t['worker_id'])
            if not w or not online(w) or w['session_id']!=t['session_id'] or time.time()>t['lease_until']:
                retry(t,'worker unavailable or lease expired')
    for t in list(tasks.values()):
        if t['status'] not in ('queued','retry_pending'): continue
        eligible=sorted((w for w in workers.values() if online(w) and w['outstanding']<CAPACITY and (not t.get('model_sha256') or w['model_sha256']==t['model_sha256'])),key=lambda w:w['worker_id'])
        if not eligible: continue
        w=choose(eligible,POLICY,rr); rr+=1
        new=dict(t,status='dispatched',attempt=t['attempt']+1,attempt_id=str(uuid.uuid4()),worker_id=w['worker_id'],session_id=w['session_id'],model_sha256=w['model_sha256'],lease_until=time.time()+LEASE,error=None)
        # Reserve task and publish intent in one SQLite transaction.
        payload={k:new[k] for k in ('task_id','attempt_id','worker_id','session_id','model_sha256','input_sha256','top_k','image_b64')}
        payload['clock']=clock.value+1
        event('dispatched',new,outbox=payload,detail={'worker_id':w['worker_id'],'attempt_id':new['attempt_id']}); tasks[t['task_id']]=new; w['outstanding']+=1

def accept_result(r):
    with lock:
        t=tasks.get(r['task_id']); remote=int(r.get('clock',0))
        if not matches(t,r['worker_id'],r['session_id'],r['attempt_id']) or t['status']!='running':
            event('result_rejected',remote=remote,detail={'task_id':r['task_id'],'attempt_id':r['attempt_id']}); return
        if r['input_sha256']!=t['input_sha256'] or r['status'] not in ('completed','failed'): raise ValueError('invalid result')
        if r['status']=='completed' and (r['result']['input_sha256']!=t['input_sha256'] or r['result']['model_sha256']!=t['model_sha256']): raise ValueError('result identity mismatch')
        new=dict(t,status=r['status'],result=r.get('result'),error=r.get('error'),finished_at=time.time())
        event('result_committed',new,remote,clear=t['attempt_id'],detail={'attempt_id':t['attempt_id'],'status':r['status'],'remote_clock':remote}); tasks[t['task_id']]=new; release(t,r['status']=='completed',r.get('service_ms'))

def broker_loop():
    while not stop.is_set():
        conn=None
        try:
            conn=connect(); ch=conn.channel(); setup(ch); ch.confirm_delivery(); ready.set()
            while not stop.is_set():
                with lock:
                    recover_and_schedule(); pending=store.pending()
                for aid,payload in pending:
                    try: publish(ch,EXCHANGE,payload['session_id'],payload)
                    except Exception:
                        with lock:
                            t=tasks.get(payload['task_id'])
                            if t and t['attempt_id']==aid and t['status'] in ACTIVE: retry(t,'publish failed or uncertain')
                        raise
                    with lock: event('publish_confirmed',clear=aid,detail={'task_id':payload['task_id'],'attempt_id':aid})
                for _ in range(64):
                    method,props,body=ch.basic_get(RESULT_QUEUE,auto_ack=False)
                    if method is None: break
                    try: accept_result(json.loads(body))
                    except (ValueError,KeyError,TypeError): ch.basic_reject(method.delivery_tag,requeue=False)
                    else: ch.basic_ack(method.delivery_tag)
                conn.sleep(.03)
        except Exception as exc:
            ready.clear(); print('Broker reconnect:',type(exc).__name__,flush=True); stop.wait(1)
        finally:
            if conn and conn.is_open: conn.close()
    ready.clear()

@asynccontextmanager
async def lifespan(app):
    global store,clock,tasks,requests
    stop.clear(); store=Store(os.getenv('STATE_DB','state/resilientai.sqlite')); tasks=store.load(); clock=LamportClock(store.clock()); workers.clear()
    requests={t['request_id']:k for k,t in tasks.items() if t.get('request_id')}
    with lock:
        for t in list(tasks.values()):
            if t['status'] in ACTIVE: retry(t,'coordinator restarted')
    rpc=RPCServer(('0.0.0.0',9000),allow_none=True,logRequests=False)
    for f in (register,heartbeat,claim,renew): rpc.register_function(f)
    threading.Thread(target=rpc.serve_forever,daemon=True).start(); thread=threading.Thread(target=broker_loop,daemon=True); thread.start()
    try: yield
    finally: stop.set(); rpc.shutdown(); rpc.server_close(); thread.join(timeout=15)

app=FastAPI(title='ResilientAI Phase 5-6',lifespan=lifespan)
@app.get('/health')
def health(): return {'status':'ok' if ready.is_set() else 'starting','broker_ready':ready.is_set()}
@app.get('/scheduler')
def scheduler(): return {'policy':POLICY,'capacity':CAPACITY,'initial_service_ms':INITIAL_SERVICE,'ewma_alpha':.25}
@app.get('/workers')
def list_workers():
    with lock: return [dict({k:v for k,v in w.items() if k!='seen'},online=online(w)) for w in workers.values()]
@app.get('/events')
def events(limit:int=100):
    with lock: return store.events(max(1,min(limit,1000)))
@app.post('/tasks',status_code=202)
async def submit(request:Request,top_k:int=5,request_id:str|None=None):
    if not 1<=top_k<=1000 or (request_id and len(request_id)>128): raise HTTPException(422,'invalid request')
    data=bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>min(MAX_IMAGE_BYTES,10*1024*1024): raise HTTPException(413,'image too large')
        data.extend(chunk)
    if not data: raise HTTPException(422,'empty image')
    from starlette.concurrency import run_in_threadpool
    def persist():
        digest=hashlib.sha256(data).hexdigest()
        with lock:
            if request_id and request_id in requests:
                t=tasks[requests[request_id]]
                if (t['input_sha256'],t['top_k'])!=(digest,top_k): raise HTTPException(409,'request_id reused with different input')
            else:
                t=dict(task_id=str(uuid.uuid4()),request_id=request_id,attempt=0,attempt_id=None,worker_id=None,session_id=None,model_sha256=None,input_sha256=digest,top_k=top_k,status='queued',submitted_at=time.time(),image_b64=base64.b64encode(data).decode('ascii'))
                event('submitted',t); tasks[t['task_id']]=t
                if request_id: requests[request_id]=t['task_id']
            return {k:t[k] for k in ('task_id','worker_id','status')}
    return await run_in_threadpool(persist)
@app.get('/tasks/{task_id}')
def get_task(task_id:str):
    with lock:
        if task_id not in tasks: raise HTTPException(404,'unknown task')
        return {k:v for k,v in tasks[task_id].items() if k!='image_b64'}

@app.get('/dashboard', include_in_schema=False)
def dashboard():
    from fastapi.responses import FileResponse
    from pathlib import Path
    return FileResponse(Path(__file__).resolve().parents[1] / 'dashboard' / 'index.html')

@app.get('/metrics')
def metrics():
    from collections import Counter
    import statistics
    with lock:
        counts = Counter(t['status'] for t in tasks.values())
        finished = [t for t in tasks.values() if t['status']=='completed' and 'finished_at' in t]
        durations = [(t['finished_at']-t['submitted_at'])*1000 for t in finished]
        recent = sum(t['finished_at'] >= time.time()-60 for t in finished)
        kinds = dict(store.db.execute('SELECT kind,COUNT(*) FROM events GROUP BY kind'))
        return dict(tasks=dict(counts), total=len(tasks), completed_last_60s=recent,
                    mean_completion_ms=statistics.mean(durations) if durations else None,
                    event_counts=kinds, online_workers=sum(online(w) for w in workers.values()),
                    clock=clock.value)
