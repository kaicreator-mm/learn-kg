"""Developer regression against existing independent seal; no new case expansion."""
import copy,sys,json,collections,hashlib
from pathlib import Path
from adapter import evaluate,dig,BINDING
from broker import Broker
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
p=Broker(S/'trusted-bindings.json');b=p.binding
f=json.loads((S/'fixtures.json').read_text());rows=f if type(f)is list else f['cases']
seq=json.loads((S/'sequences.json').read_text())['sequences'];results=[]
def patch(x,path,value):
 parts=path.strip('/').split('/');a=x
 for k in parts[:-1]:a=a[int(k)] if type(a)is list else a[k]
 if type(a)is list:a[int(parts[-1])]=value
 else:a[parts[-1]]=value
def run(r,id):
 q=copy.deepcopy(r['request']);cfg=copy.deepcopy(b);env=r['environment'];v=env['variant'];p.observed=BINDING
 if v=='MISSING_CONFIG':cfg=None
 if v=='TAMPER_CONFIG':patch(cfg,env['pointer'],env['value'])
 if v=='OBSERVED_PIN_MISMATCH':p.observed='0'*64
 p.log.clear();p.sql.clear();a=evaluate(q,cfg,p);e=r['expected']
 assert dig(q)==r['request_sha256'] and dig(e)==r['expected_sha256']
 bad=[k for k in set(a)|set(e) if dig(a.get(k))!=dig(e.get(k))]
 ob=dig(p.log)==dig(r['expected_observer'])
 z=dict(id=id,wire=not bad,observer=ob,keys=sorted(bad),actual_status=a['status'],expected_status=e['status'],actual_reason=a['reason'],expected_reason=e['reason'],sql=len(p.sql),expected_reads=sum(x['event']=='READ' for x in r['expected_observer']),unchanged=dig(q)==r['request_sha256'])
 results.append(z)
 return a,e
try:
 for r in rows:run(r,r['id'])
 by={r['id']:r for r in rows}
 for s in seq:
  for i,t in enumerate(s['steps']):
   a,e=run(by[t['case']],s['id']+'/'+str(i))
   assert dig(e)==t['expected_sha256'] and dig(by[t['case']]['expected_observer'])==dig(t['expected_observer'])
   for change in t.get('after',[]):patch(a,change['pointer'],change['value'])
finally:p.close()
print('REGRESSION',len(rows),len(results)-len(rows),'WIRE',sum(z['wire'] for z in results),'OBSERVER',sum(z['observer'] for z in results))
print('DELTA_KEYS',collections.Counter(k for z in results for k in z['keys']))
print('REASONS',collections.Counter((z['actual_reason'],z['expected_reason']) for z in results if z['actual_reason']!=z['expected_reason']))
print('STATUS',collections.Counter((z['actual_status'],z['expected_status']) for z in results if z['actual_status']!=z['expected_status']))
# Shared output/trace differences only, avoid case-specific tailoring.
for id in ('F01.positive','A01.positive','A05.full'):
 r=by.get(id)
 if r:
  print(id,'EXPECTED_TRACE_SHAPE',[(z.get('event'),list(z)) for z in r['expected_observer']])
  print('EXPECTED_CONSTANTS',{k:v for k,v in r['expected'].items() if k not in ('trace','result')})
assert all(z['wire'] and z['observer'] and z['unchanged'] and z['sql']==z['expected_reads'] for z in results)
out=dict(status='DEVELOPER_REGRESSION_NOT_INDEPENDENT',case_count=len(rows),sequence_steps=len(results)-len(rows),wire=sum(z['wire'] for z in results),observer=sum(z['observer'] for z in results),rows=results)
(H/'regression-results.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
