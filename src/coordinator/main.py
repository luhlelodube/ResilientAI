"""In-memory distributed baseline; durability and recovery are later phases."""
import base64
import hashlib
import json
import os
import threading
import time
import uuid
from contextlib import asynccontextmanager
from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
from fastapi import FastAPI, HTTPException, Request
from src.common.scheduling import choose, update_service
from src.common.messaging import connect, setup, publish, EXCHANGE, RESULT_QUEUE, MAX_IMAGE_BYTES

lock = threading.RLock()
workers = {}
tasks = {}
requests = {}
rr = 0
stop = threading.Event()
ready = threading.Event()
OFFLINE = float(os.getenv('WORKER_OFFLINE_SECONDS', '10'))
CAPACITY = int(os.getenv('WORKER_MAX_OUTSTANDING', '8'))
POLICY = os.getenv('SCHEDULING_POLICY', 'round_robin')
INITIAL_SERVICE = float(os.getenv('INITIAL_SERVICE_MS', '18.46'))
if POLICY not in ('round_robin', 'adaptive') or CAPACITY < 1 or not 0 < INITIAL_SERVICE < float('inf'):
    raise ValueError('invalid scheduler configuration')

class RPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True
    allow_reuse_address = True

def register(worker_id, session_id, model_sha256):
    with lock:
        old = workers.get(worker_id)
        if old and old['session_id'] != session_id and time.monotonic()-old['seen'] < OFFLINE:
            return False
        if old and old['session_id'] == session_id:
            old['seen'] = time.monotonic()
            return True
        workers[worker_id] = dict(worker_id=worker_id, session_id=session_id, model_sha256=model_sha256, seen=time.monotonic(), outstanding=0, completed=0, service_ms=INITIAL_SERVICE, service_samples=0)
    return True

def heartbeat(worker_id, session_id):
    with lock:
        w = workers.get(worker_id)
        if not w or w['session_id'] != session_id:
            return False
        w['seen'] = time.monotonic()
        return True

def consume_results():
    while not stop.is_set():
        conn = None
        try:
            conn = connect(); ch = conn.channel(); setup(ch)
            ready.set()
            while not stop.is_set():
                method, props, body = ch.basic_get(RESULT_QUEUE, auto_ack=False)
                if method is None:
                    conn.sleep(.05); continue
                try:
                    r = json.loads(body)
                    with lock:
                        t = tasks.get(r['task_id'])
                        if t and t['status'] == 'dispatched' and all(t[k] == r[k] for k in ('attempt_id','worker_id','session_id','input_sha256')):
                            if r['status'] not in ('completed','failed'):
                                raise ValueError('invalid result status')
                            if r['status'] == 'completed':
                                prediction = r['result']
                                if prediction['input_sha256'] != t['input_sha256'] or prediction['model_sha256'] != t['model_sha256']:
                                    raise ValueError('result identity mismatch')
                            t.update(status=r['status'], result=r.get('result'), error=r.get('error'), finished_at=time.time())
                            w = workers.get(t['worker_id'])
                            if w and w['session_id'] == t['session_id']:
                                w['outstanding'] = max(0,w['outstanding']-1)
                                w['completed'] += int(r['status']=='completed')
                                if r['status'] == 'completed':
                                    sample = r.get('service_ms')
                                    if isinstance(sample, (float, int)) and 0 < sample < float('inf'):
                                        w['service_ms'] = update_service(w['service_ms'], sample)
                                        w['service_samples'] += 1
                    ch.basic_ack(method.delivery_tag)
                except (ValueError, KeyError, TypeError):
                    ch.basic_reject(method.delivery_tag, requeue=False)
        except Exception as exc:
            ready.clear(); print('Result consumer reconnect:', type(exc).__name__, flush=True); stop.wait(1)
        finally:
            if conn and conn.is_open:
                conn.close()
    ready.clear()

@asynccontextmanager
async def lifespan(app):
    stop.clear()
    rpc = RPCServer(('0.0.0.0',9000), allow_none=True, logRequests=False)
    rpc.register_function(register); rpc.register_function(heartbeat)
    threading.Thread(target=rpc.serve_forever, daemon=True).start()
    thread = threading.Thread(target=consume_results, daemon=True); thread.start()
    try:
        yield
    finally:
        stop.set(); rpc.shutdown(); rpc.server_close(); thread.join(timeout=5)

app = FastAPI(title='ResilientAI Phase 4', lifespan=lifespan)

@app.get('/health')
def health():
    return {'status':'ok' if ready.is_set() else 'starting','broker_ready':ready.is_set()}

@app.get('/scheduler')
def scheduler():
    return {'policy': POLICY, 'capacity': CAPACITY, 'initial_service_ms': INITIAL_SERVICE, 'ewma_alpha': 0.25}

@app.get('/workers')
def list_workers():
    with lock:
        return [dict({k:v for k,v in w.items() if k!='seen'}, online=time.monotonic()-w['seen']<OFFLINE) for w in workers.values()]

@app.post('/tasks', status_code=202)
async def submit(request: Request, top_k: int=5, request_id: str | None=None):
    global rr
    if not 1 <= top_k <= 1000: raise HTTPException(422,'invalid top_k')
    if request_id and len(request_id)>128: raise HTTPException(422,'request_id too long')
    data = bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>MAX_IMAGE_BYTES: raise HTTPException(413,'image too large')
        data.extend(chunk)
    if not data: raise HTTPException(422,'empty image')
    # Blocking broker operations run off the asynchronous HTTP event loop.
    from starlette.concurrency import run_in_threadpool
    def dispatch():
        global rr
        digest = hashlib.sha256(data).hexdigest()
        with lock:
            if request_id and request_id in requests:
                old = tasks[requests[request_id]]
                if (old['input_sha256'],old['top_k']) != (digest,top_k): raise HTTPException(409,'request_id reused with different input')
                return {'task_id':old['task_id'],'worker_id':old['worker_id'],'status':old['status']}
            eligible = sorted((w for w in workers.values() if time.monotonic()-w['seen']<OFFLINE and w['outstanding']<CAPACITY), key=lambda w:w['worker_id'])
            if not ready.is_set() or not eligible: raise HTTPException(503,'no available worker')
            w=choose(eligible, POLICY, rr); rr+=1
            t=dict(task_id=str(uuid.uuid4()), attempt_id=str(uuid.uuid4()), worker_id=w['worker_id'], session_id=w['session_id'], model_sha256=w['model_sha256'], input_sha256=digest, top_k=top_k, status='dispatched', submitted_at=time.time())
            tasks[t['task_id']]=t; w['outstanding']+=1
            if request_id: requests[request_id]=t['task_id']
            # Holding the lock prevents a fast result from racing the dispatch bookkeeping.
            conn=None
            try:
                conn=connect(); ch=conn.channel(); setup(ch); ch.confirm_delivery()
                publish(ch,EXCHANGE,w['session_id'],dict(t,image_b64=base64.b64encode(data).decode('ascii')))
            except Exception:
                t.update(status='failed',error='dispatch failed or confirmation uncertain'); w['outstanding']-=1
                raise HTTPException(503,'dispatch failed; outcome may be uncertain')
            finally:
                if conn and conn.is_open: conn.close()
            return {'task_id':t['task_id'],'worker_id':t['worker_id'],'status':t['status']}
    return await run_in_threadpool(dispatch)

@app.get('/tasks/{task_id}')
def get_task(task_id: str):
    with lock:
        if task_id not in tasks: raise HTTPException(404,'unknown task')
        return dict(tasks[task_id])
