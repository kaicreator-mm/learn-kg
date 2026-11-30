"""Controller regression, existing sealed inputs/outputs only; no independent PASS."""
import json,sys,hashlib,collections,copy,os
from pathlib import Path
from adapter import evaluate,canon
from broker import Broker
H=Path(__file__).resolve().parent;seal=Path(sys.argv[1]);op=sys.argv[2]
def load(n):return json.loads((seal/(n+'.json')).read_text())
def dig(v):return hashlib.sha256(canon(v).encode()).hexdigest()
fs=load('fixtures');expected={z['id']:z for z in load('expected')}
rows=[];deferred=[]
for z in fs:
 q=z['request'];o=q.get('operation') if type(q)is dict else None
 if (o if o in ('CQ09','CQ11','CQ25_LC11') else 'OTHER')!=op:continue
 if z['environment']['fault']!='NONE':deferred.append(z['id']);continue
 # No fault simulated by inspecting case id; actual broker called only after guards.
 p=[]
 def factory():
  b=Broker(seal/'bindings.json');p.append(b);return b
 a=evaluate(q,factory);e=expected[z['id']]
 # Input digests are validated by independent evaluator against exact sealed request/environment.
 keys=sorted(k for k in set(a)|set(e['output']) if a.get(k)!=e['output'].get(k))
 rows.append(dict(id=z['id'],match=not keys,keys=keys,status=a['status'],reason=a['reason'],expected_reason=e['output']['reason'],actual_sha256=dig(a),broker_sessions_closed=sum(b.closed for b in p),actual_imports=sum(sum(v['call']=='IMPORT_EXACT_CLOSURE' for v in b.events) for b in p)))
 if keys:print('MISMATCH',z['id'],keys,a['reason'],e['output']['reason'],flush=True)
 elif a['status']=='CANDIDATE':print('ACTUAL',z['id'],'MATCH',flush=True)
out=dict(status='DEVELOPER_REGRESSION_NOT_INDEPENDENT',operation=op,rows=rows,deferred_fault_cases=deferred,matched=sum(z['match'] for z in rows),total=len(rows))
(H/('regression-'+op+'.json')).write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SUMMARY',op,out['matched'],out['total'],'FAULTS_DEFERRED',len(deferred),flush=True)
