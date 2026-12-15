import argparse, collections, csv, json, math, statistics as st, zipfile
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('--output',type=Path,default=Path('results')); a=p.parse_args(); out=a.output/'analysis'; fig=a.output/'figures'; out.mkdir(parents=True,exist_ok=True); fig.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(a.archive); assert z.testzip() is None; docs={n:json.loads(z.read(n)) for n in z.namelist() if n.endswith('.json')}; groups=collections.defaultdict(list); ids=set(); runrows=[]
 for n,d in docs.items():
  if not isinstance(d,dict) or 'records' not in d or 'label' not in d.get('config',{}): continue
  c=d['config']; s=d['summary']; r=d['records']; assert len(r)==s['completed']==c['requests']; assert all(t['attempt']==1 for t in r); new={t['task_id'] for t in r}; assert len(new)==len(r) and not ids&new; ids.update(new)
  for k in ['http_request_body_bytes','http_response_body_bytes']: assert sum(t[k] for t in r)==s[k]
  assert dict(collections.Counter(t['worker_id'] for t in r))==s['distribution']; assert math.isclose(len(r)/s['elapsed_s'],s['throughput_tasks_s']); assert math.isclose(st.mean(t['client_latency_ms'] for t in r),s['client_latency_ms']['mean'])
  label='initial_smoke' if 'e8e1ff19' in n else c['label']; key=(label,c['policy'],c['workers']); groups[key].append(d); runrows.append(dict(file=n,label=label,policy=c['policy'],workers=c['workers'],repeat=d['repeat_index'],tasks=len(r),throughput=s['throughput_tasks_s'],client_mean_ms=s['client_latency_ms']['mean'],client_p95_ms=s['client_latency_ms']['p95'],client_p99_ms=s['client_latency_ms']['p99'],upload_bytes=s['http_request_body_bytes'],response_bytes=s['http_response_body_bytes'],polls=sum(t['poll_count'] for t in r)))
 rows=[]
 for (label,policy,w),runs in sorted(groups.items()):
  rec=[t for d in runs for t in d['records']]; n=len(rec); tp=[d['summary']['throughput_tasks_s'] for d in runs]; lat=[t['client_latency_ms'] for t in rec]; upload=sum(t['http_request_body_bytes'] for t in rec); response=sum(t['http_response_body_bytes'] for t in rec); b64=sum(4*((t['http_request_body_bytes']+2)//3) for t in rec); row=dict(label=label,policy=policy,workers=w,runs=len(runs),tasks=n,throughput_mean=st.mean(tp),throughput_sd=st.stdev(tp) if len(tp)>1 else None,client_mean_ms=st.mean(lat),client_p50_ms=float(np.percentile(lat,50)),client_p95_ms=float(np.percentile(lat,95)),client_p99_ms=float(np.percentile(lat,99)),mean_run_p95_ms=st.mean(d['summary']['client_latency_ms']['p95'] for d in runs),coordinator_mean_ms=st.mean(t['coordinator_completion_ms'] for t in rec),worker_mean_ms=st.mean(t['timing_ms']['total'] for t in rec),submit_mean_ms=st.mean(t['submit_ms'] for t in rec),polls_mean=st.mean(t['poll_count'] for t in rec),upload_bytes=upload,response_bytes=response,base64_bytes=b64,non_pipeline_mean_ms=st.mean(t['client_latency_ms']-t['timing_ms']['total'] for t in rec)); rows.append(row)
 def write_csv(name,rs):
  with (out/name).open('w',newline='',encoding='utf-8') as f:
   cw=csv.DictWriter(f,fieldnames=list(rs[0])); cw.writeheader(); cw.writerows(rs)
 write_csv('configuration_summary.csv',rows); write_csv('run_summary.csv',runrows)
 final=[r for r in rows if r['label'].startswith('v2_')]; formal=[r for r in rows if r['label']!='initial_smoke']; totals={k:sum(r[k] for r in final) for k in ['runs','tasks','upload_bytes','response_bytes','base64_bytes']}; totals['polls_mean']=sum(r['polls_mean']*r['tasks'] for r in final)/totals['tasks']; totals['all_formal_runs']=sum(r['runs'] for r in formal); totals['all_formal_tasks']=sum(r['tasks'] for r in formal); totals['unique_benchmark_tasks_including_smoke']=len(ids)
 # Validate final-state and event-order evidence.
 events=docs['phase8/final_fault_events.json']; assert all(b['clock']>c['clock'] for c,b in zip(events,events[1:])); receive=[e for e in events if 'remote_clock' in e['detail']]; assert all(e['clock']>e['detail']['remote_clock'] for e in receive)
 states=[d for n,d in docs.items() if 'v2_' in n and n.endswith('_coordinator_state.json')]; assert len(states)==12 and all(d['Running'] and not d['OOMKilled'] and d['Health']['Status']=='healthy' for d in states)
 totals['healthy_v2_snapshots']=len(states); totals['recent_events_checked']=len(events); totals['remote_clock_events_checked']=len(receive)
 for v in ('v1','v2'): totals['recovery_'+v+'_ms']=docs[f'phase8/recovery_{v}.json']['recovery_ms']
 # Resource allocation by exact verified CPU mapping.
 alloc=[]
 for label in ['heterogeneous_cpu','v2_heterogeneous']:
  for policy in ['round_robin','adaptive']:
   runs=groups[label,policy,2]; name=f'phase8/{"heterogeneous_"+policy if label=="heterogeneous_cpu" else label+"_"+policy+"_2w"}_resources.txt'; lines=z.read(name).decode('utf-8-sig').splitlines(); mapping={l.split()[0]:int(l.split('CPU=')[1].split()[0]) for l in lines if l.strip()}; counts=collections.Counter()
   for d in runs:
    for t in d['records']: counts[mapping[t['worker_id']]]+=1
   alloc.append(dict(label=label,policy=policy,restricted=counts[250000000],full=counts[1000000000]))
 write_csv('heterogeneous_allocation.csv',alloc); totals['allocation']=alloc
 (out/'validation_summary.json').write_text(json.dumps(totals,indent=2),encoding='utf-8')
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'figure.dpi':150})
 def save(f,name):
  f.tight_layout(); f.savefig(fig/(name+'.png'),dpi=300,bbox_inches='tight'); f.savefig(fig/(name+'.pdf'),bbox_inches='tight'); plt.close(f)
 for label,name in [('v2_fixed_cpu','fixed_cpu_throughput'),('v2_homogeneous','homogeneous_throughput')]:
  f,ax=plt.subplots(figsize=(6.4,3.6));
  for policy in ['round_robin','adaptive']:
   rr=sorted([r for r in final if r['policy']==policy and (r['label']==label or (label=='v2_homogeneous' and r['label']=='v2_fixed_cpu' and r['workers']==1))],key=lambda r:r['workers']); ax.errorbar([r['workers'] for r in rr],[r['throughput_mean'] for r in rr],yerr=[r['throughput_sd'] for r in rr],marker='o',capsize=4,label=policy.replace('_',' ').title())
  ax.set(xlabel='Worker containers',ylabel='Throughput (tasks/s)',xticks=[1,2,4],ylim=(0,14)); ax.legend(frameon=False); ax.grid(axis='y',alpha=.2); save(f,name)
 f,ax=plt.subplots(figsize=(6.4,3.5)); y=np.arange(4); ax.barh(y,[r['restricted'] for r in alloc],label='0.25 CPU'); ax.barh(y,[r['full'] for r in alloc],left=[r['restricted'] for r in alloc],label='1 CPU'); ax.set(yticks=y,yticklabels=['V1 round-robin','V1 adaptive','V2 round-robin','V2 adaptive'],xlabel='Measured tasks',xlim=(0,270)); ax.invert_yaxis(); ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1),ncol=2); save(f,'heterogeneous_allocation')
 f,ax=plt.subplots(figsize=(6.8,4)); labels=[f"{r['label'].replace('v2_','')} {r['workers']}w\n{r['policy'].replace('round_robin','RR')}" for r in final]; ax.barh(np.arange(len(final)),[r['client_p95_ms'] for r in final],label='P95'); ax.scatter([r['client_p99_ms'] for r in final],np.arange(len(final)),label='P99',marker='D',s=16); ax.set(yticks=np.arange(len(final)),yticklabels=labels,xlabel='Pooled client latency (ms)'); ax.invert_yaxis(); ax.legend(frameon=False); save(f,'v2_tail_latency')
 f,ax=plt.subplots(figsize=(6.5,3.4)); vals=[266.3,293.2,292.9,215.5,199.9]; ax.bar(range(5),vals); ax.axhline(512,linestyle='--',label='512 MiB limit'); ax.set(xticks=range(5),xticklabels=['Migration\nidle','Stress\nsample','Stress\nafter','Fixed CPU\nafter','Final\nafter'],ylabel='Sampled memory (MiB)',ylim=(0,570)); ax.legend(frameon=False); save(f,'memory_samples')
 print(json.dumps(totals,indent=2)); print('\nV2 groups:');
 for r in final: print(r['label'],r['policy'],r['workers'],*[round(r[k],2) for k in ['throughput_mean','throughput_sd','client_mean_ms','client_p95_ms','client_p99_ms','worker_mean_ms','polls_mean']])
if __name__=='__main__': main()
