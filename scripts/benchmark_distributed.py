"""Controlled client-side distributed benchmark; no automatic infrastructure changes."""
import argparse, concurrent.futures, json, time, uuid, statistics
from pathlib import Path
from collections import Counter
import httpx
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8080'

def main():
    p=argparse.ArgumentParser(); p.add_argument('--workers',type=int,required=True); p.add_argument('--policy',choices=['adaptive','round_robin'],required=True); p.add_argument('--requests',type=int,default=30); p.add_argument('--concurrency',type=int,default=8); p.add_argument('--repeat',type=int,default=1); p.add_argument('--label',default='homogeneous'); a=p.parse_args()
    assert min(a.workers,a.requests,a.concurrency,a.repeat)>0
    expected=json.loads((ROOT/'results/phase2/initial_predictions.json').read_text(encoding='utf-8-sig'))['results']; inputs=[(e,(ROOT/'data/raw'/e['image']).read_bytes()) for e in expected]
    def members(): return [w for w in httpx.get(BASE+'/workers',timeout=10).raise_for_status().json() if w['online']]
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        before=members()
        if len(before)==a.workers and all(w['outstanding']==0 for w in before): break
        time.sleep(1)
    else: raise RuntimeError('Expected idle online worker count not reached')
    config=httpx.get(BASE+'/scheduler').raise_for_status().json(); assert config['policy']==a.policy,config
    ids={w['worker_id'] for w in before}
    def task(index):
        e,payload=inputs[index%len(inputs)]; started=time.perf_counter(); request_id=str(uuid.uuid4()); polls=0; response_bytes=0
        with httpx.Client(timeout=30) as c:
            r=c.post(BASE+'/tasks',params={'request_id':request_id,'top_k':5},content=payload); r.raise_for_status(); response_bytes+=len(r.content); tid=r.json()['task_id']; accepted=time.perf_counter(); deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                r=c.get(BASE+'/tasks/'+tid); r.raise_for_status(); polls+=1; response_bytes+=len(r.content); t=r.json()
                if t['status']=='completed': break
                if t['status']=='failed': raise RuntimeError(tid+' failed')
                time.sleep(.02)
            else: raise TimeoutError(tid)
        elapsed=(time.perf_counter()-started)*1000; result=t['result']; assert t['worker_id'] in ids; assert result['input_sha256']==e['input_sha256'] and result['model_sha256']==e['model_sha256']; assert [p['class_id'] for p in result['predictions']]==[p['class_id'] for p in e['predictions']]; np.testing.assert_allclose([p['probability'] for p in result['predictions']],[p['probability'] for p in e['predictions']],rtol=1e-6,atol=1e-7)
        return dict(task_id=tid,worker_id=t['worker_id'],image=e['image'],attempt=t['attempt'],client_latency_ms=elapsed,submit_ms=(accepted-started)*1000,coordinator_completion_ms=(t['finished_at']-t['submitted_at'])*1000,timing_ms=result['timing_ms'],http_request_body_bytes=len(payload),http_response_body_bytes=response_bytes,poll_count=polls)
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.concurrency) as pool:
        list(pool.map(task,range(max(3,a.workers*3))))
        for rep in range(a.repeat):
            start=time.perf_counter(); records=list(pool.map(task,range(a.requests))); elapsed=time.perf_counter()-start
            after=members(); assert {w['worker_id'] for w in after}==ids and all(w['outstanding']==0 for w in after); assert all(r['attempt']==1 for r in records),'Unexpected retries in normal benchmark'
            assert len({r['task_id'] for r in records})==a.requests
            def stats(key):
                x=[r[key] for r in records]; return dict(mean=statistics.mean(x),p50=float(np.percentile(x,50)),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)))
            summary=dict(completed=len(records),elapsed_s=elapsed,throughput_tasks_s=len(records)/elapsed,client_latency_ms=stats('client_latency_ms'),coordinator_completion_ms=stats('coordinator_completion_ms'),mean_worker_pipeline_ms=statistics.mean(r['timing_ms']['total'] for r in records),http_request_body_bytes=sum(r['http_request_body_bytes'] for r in records),http_response_body_bytes=sum(r['http_response_body_bytes'] for r in records),distribution=dict(Counter(r['worker_id'] for r in records)))
            output=dict(config=vars(a),scheduler=config,repeat_index=rep+1,workers_before=before,workers_after=after,summary=summary,records=records,limitations=['HTTP body bytes exclude headers, AMQP, RPC and transport overhead','Client latency includes polling','Worker pipeline is not full distributed service time'])
            path=ROOT/'results/phase8'/f'{a.label}_{a.policy}_{a.workers}w_{a.requests}n_{a.concurrency}c_{uuid.uuid4().hex[:8]}.json'; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n',encoding='utf-8'); print(json.dumps(summary,indent=2)); print('Evidence:',path.relative_to(ROOT),flush=True)
if __name__=='__main__': main()
