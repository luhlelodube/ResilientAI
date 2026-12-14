"""Live adaptive inference smoke test; membership checks use separate commands."""
import json
import time
from pathlib import Path
from collections import Counter
import concurrent.futures
import uuid
import httpx
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8080'

def main():
    config=httpx.get(BASE+'/scheduler').json()
    assert config['policy']=='adaptive', config
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        before=[w for w in httpx.get(BASE+'/workers').json() if w['online']]
        if len(before)==2: break
        time.sleep(1)
    else: raise TimeoutError('two workers required')
    expected=json.loads((ROOT/'results/phase2/initial_predictions.json').read_text(encoding='utf-8-sig'))['results']
    def run(e):
        with httpx.Client(timeout=30) as c:
            response=c.post(BASE+'/tasks',params={'request_id':str(uuid.uuid4()),'top_k':5},content=(ROOT/'data/raw'/e['image']).read_bytes()); response.raise_for_status()
            tid=response.json()['task_id']; deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                response=c.get(BASE+'/tasks/'+tid); response.raise_for_status(); task=response.json()
                if task['status']=='completed': break
                if task['status']=='failed': raise RuntimeError(task)
                time.sleep(.05)
            else: raise TimeoutError(tid)
        r=task['result']; assert r['input_sha256']==e['input_sha256']; assert r['model_sha256']==e['model_sha256']
        assert [p['class_id'] for p in r['predictions']]==[p['class_id'] for p in e['predictions']]
        np.testing.assert_allclose([p['probability'] for p in r['predictions']],[p['probability'] for p in e['predictions']],rtol=1e-6,atol=1e-7)
        return {'task_id':tid,'worker_id':task['worker_id'],'image':e['image'],'timing_ms':r['timing_ms']}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(run,expected*4))
    after=[w for w in httpx.get(BASE+'/workers').json() if w['online']]
    assert len(after)==2
    assert len({r['task_id'] for r in records})==12
    counts=Counter(r['worker_id'] for r in records)
    old={w['worker_id']:w['service_samples'] for w in before}
    assert all(w['service_samples']-old[w['worker_id']]==counts[w['worker_id']] for w in after)
    assert all(w['outstanding']==0 for w in after)
    path=ROOT/'results/phase4/adaptive_smoke.json';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(dict(config=config,records=records,counts=counts,before=before,after=after),indent=2)+'\n',encoding='utf-8')
    print('Adaptive inference: 12/12 PASS');print('Distribution:',dict(counts));print('Service estimates updated: PASS');print('Evidence:',path.relative_to(ROOT))

if __name__=='__main__': main()
