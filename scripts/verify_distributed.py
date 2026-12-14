"""Live two-worker integration checkpoint; saves measured task evidence."""
import concurrent.futures
import hashlib
import json
import time
import uuid
from pathlib import Path
import httpx
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8080'

def wait_workers():
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        try:
            workers=httpx.get(BASE+'/workers',timeout=3).json()
            online=[w for w in workers if w['online']]
            if len(online)==2: return online
        except (httpx.HTTPError,ValueError,KeyError): pass
        time.sleep(1)
    raise TimeoutError('Expected two registered workers')

def main():
    workers=wait_workers(); print('Two independently registered workers: PASS',flush=True)
    baseline=json.loads((ROOT/'results/phase2/initial_predictions.json').read_text(encoding='utf-8-sig'))
    expected={r['image']:r for r in baseline['results']}
    names=list(expected)*4
    def task(name):
        data=(ROOT/'data/raw'/name).read_bytes(); start=time.perf_counter()
        with httpx.Client(timeout=30) as c:
            request_id=str(uuid.uuid4())
            params={'request_id':request_id,'top_k':5}
            response=c.post(BASE+'/tasks',params=params,content=data); response.raise_for_status(); submitted=response.json()
            duplicate=c.post(BASE+'/tasks',params=params,content=data); duplicate.raise_for_status(); assert duplicate.json()['task_id']==submitted['task_id']
            deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                response=c.get(BASE+'/tasks/'+submitted['task_id']); response.raise_for_status(); t=response.json()
                if t['status']=='failed': raise RuntimeError(t)
                if t['status']=='completed': break
                time.sleep(.05)
            else: raise TimeoutError(submitted['task_id'])
        r=t['result']; e=expected[name]
        assert r['input_sha256']==hashlib.sha256(data).hexdigest()==e['input_sha256']
        assert r['model_sha256']==e['model_sha256']
        assert [p['class_id'] for p in r['predictions']]==[p['class_id'] for p in e['predictions']]
        np.testing.assert_allclose([p['probability'] for p in r['predictions']],[p['probability'] for p in e['predictions']],rtol=1e-6,atol=1e-7)
        return {'image':name,'task_id':t['task_id'],'worker_id':t['worker_id'],'latency_ms':(time.perf_counter()-start)*1000,'result':r}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(task,names))
    counts={w['worker_id']:sum(r['worker_id']==w['worker_id'] for r in records) for w in workers}
    assert len(set(r['task_id'] for r in records))==12
    assert sorted(counts.values())==[6,6],counts
    out={'completed':len(records),'worker_counts':counts,'records':records,'note':'Smoke test; latency includes duplicate submission and polling; not a throughput benchmark.'}
    path=ROOT/'results/phase3/integration_smoke.json'; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('Concurrent real inference: 12/12 PASS'); print('Round robin:',counts); print('Request idempotence: PASS'); print('Prediction regression: PASS'); print('Evidence:',path.relative_to(ROOT)); print('Distributed smoke test: PASS')

if __name__=='__main__': main()
