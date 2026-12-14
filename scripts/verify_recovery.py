"""Live fault test: run with TEST_TASK_DELAY_SECONDS=4 and exactly two workers."""
import json, subprocess, time, uuid
from pathlib import Path
import httpx
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8080'
COMPOSE=['docker','compose','-f','compose.yaml','-f','compose.distributed.yaml']

def docker(*args):
    return subprocess.check_output(['docker',*args],cwd=ROOT,text=True).strip()

def get(path):
    r=httpx.get(BASE+path,timeout=5); r.raise_for_status(); return r.json()

def wait(fn, timeout=60):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            v=fn()
            if v: return v
        except (httpx.HTTPError,ValueError): pass
        time.sleep(.1)
    raise TimeoutError('condition not met')

def main():
    workers=wait(lambda: (w if len(w:=[x for x in get('/workers') if x['online']])==2 else None))
    assert all(w['outstanding']==0 for w in workers)
    data=(ROOT/'data/raw/dog.jpg').read_bytes(); rid=str(uuid.uuid4())
    params={'request_id':rid,'top_k':5}
    def submit():
        r=httpx.post(BASE+'/tasks',params=params,content=data,timeout=10); r.raise_for_status(); return r.json()['task_id']
    tid=submit(); path='/tasks/'+tid
    def running():
        t=get(path); return t if t['status']=='running' else None
    first=wait(running,15); victim=first['worker_id']
    # Default worker IDs are container hostnames. Verify project/service labels before pausing.
    ids=subprocess.check_output(COMPOSE+['ps','-q','worker'],cwd=ROOT,text=True).split()
    matches=[cid for cid in ids if docker('inspect','--format','{{.Config.Hostname}}',cid)==victim]
    assert len(matches)==1, 'worker container identity mismatch'
    cid=matches[0]; assert get(path)['status']=='running', 'task finished before fault; increase delay'
    start=time.monotonic(); docker('pause',cid)
    try:
        def recovered():
            t=get(path)
            if t['status']=='failed': raise RuntimeError(t)
            return t if t['status']=='completed' else None
        final=wait(recovered,60); recovery_ms=(time.monotonic()-start)*1000
        assert final['attempt']>=2 and final['attempt_id']!=first['attempt_id'] and final['worker_id']!=victim
        print('Interrupted task recovered by another worker: PASS',flush=True)
    finally: docker('unpause',cid)
    def rejected():
        es=get('/events?limit=1000'); return next((e for e in es if e['kind']=='result_rejected' and e['detail'].get('attempt_id')==first['attempt_id']),None)
    stale=wait(rejected,30)
    assert get(path)['attempt_id']==final['attempt_id'] and get(path)['result']==final['result']
    print('Stale result rejected: PASS',flush=True)
    baseline=json.loads((ROOT/'results/phase2/initial_predictions.json').read_text(encoding='utf-8-sig'))['results'][0]
    assert final['result']['input_sha256']==baseline['input_sha256'] and final['result']['model_sha256']==baseline['model_sha256']
    assert [p['class_id'] for p in final['result']['predictions']]==[p['class_id'] for p in baseline['predictions']]
    np.testing.assert_allclose([p['probability'] for p in final['result']['predictions']],[p['probability'] for p in baseline['predictions']],rtol=1e-6,atol=1e-7)
    assert submit()==tid
    events=get('/events?limit=1000'); selected=[e for e in events if e['task_id']==tid or e['detail'].get('task_id')==tid]
    assert all(a['clock']<b['clock'] for a,b in zip(events,events[1:]))
    for e in selected:
        if 'remote_clock' in e['detail']: assert e['clock']>e['detail']['remote_clock']
    print('Lamport coordinator ordering and receive rules: PASS',flush=True)
    subprocess.run(COMPOSE+['restart','coordinator'],cwd=ROOT,check=True)
    wait(lambda: get('/health')['broker_ready']); persisted=wait(lambda:get(path))
    assert persisted==final and submit()==tid
    assert httpx.post(BASE+'/tasks',params=params,content=b'other',timeout=10).status_code==409
    print('Persistent result and request idempotence after restart: PASS',flush=True)
    out=ROOT/'results/phase56/recovery_smoke.json'; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(task_id=tid,first=first,final=final,recovery_ms=recovery_ms,stale=stale,events=selected,persisted=persisted),indent=2)+'\n',encoding='utf-8')
    print('Recovery smoke test: PASS',out.relative_to(ROOT))

if __name__=='__main__': main()
