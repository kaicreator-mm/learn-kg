"""Authoritative HSK registration controller; candidate dispatch only."""
import argparse,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[3]
ACTIVE=R/'docs/implementation/active-registration.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def dig(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
class Refuse(Exception):pass
def need(cond,reason):
 if not cond:raise Refuse(reason)
def read_pin(pin):
 p=R/pin['path']
 need(p.is_file() and sha(p)==pin['sha256'],'MISSING_OR_STALE:'+pin['path'])
 return load(p)
def resolve():
 a=load(ACTIVE)
 need(a['status']=='ACTIVE_REGISTRATION_CANDIDATE_DISPATCH_ONLY' and a['independent_review']==7291969292,'NO_ACTIVE_AUTHORITY')
 need(a['controller']['path']==Path(__file__).resolve().relative_to(R).as_posix() and sha(Path(__file__))==a['controller']['sha256'],'CONTROLLER_PIN_MISMATCH')
 tr=read_pin(a['transition']);d=read_pin(a['authoritative_dag'])
 need(tr['proposed_dag']==a['authoritative_dag'],'DAG_MISMATCH')
 for k in ('owner_scope','sc89_map'):need(tr[k]==a[k],'AUTHORITY_MISMATCH:'+k);read_pin(a[k])
 read_pin(a['screening'])
 idx=read_pin(a['independent_index'])
 need(len(idx['added_file_hashes'])==122,'INDEX_COUNT')
 for p,h in idx['added_file_hashes'].items():need((R/p).is_file() and sha(R/p)==h,'REVIEWED_FILE_CHANGED:'+p)
 need(a['historical_dag']==tr['expected_active_dag'],'HISTORICAL_DAG_MISMATCH')
 read_pin(a['historical_dag'])
 tasks={t['id']:t for t in d['tasks']}
 pins={v['task']:v['new'] for v in tr['changed_tasks']}
 pins.update({v['task']:v['receipt'] for v in tr['unchanged_tasks']})
 need(len(tasks)==78 and len(pins)==73,'CURRENT_TASK_COUNT')
 for t,p in pins.items():need(tasks[t]['current_receipt']==p['path'],'POINTER_MISMATCH:'+t)
 need(tasks['KR02']['current_receipt']=='evidence/tasks/KR02/KR02-HSK-SUCCESSOR-01.json','KR02_STALE_POINTER')
 need(a['s01_authority']==read_pin(a['s01_manifest'])['authoritative_successor_contracts'],'S01_AUTHORITY_MISMATCH')
 for p in a['s01_authority'].values():
  need((R/p['path']).is_file() and sha(R/p['path'])==p['sha256'],'S01_PIN_MISMATCH')
 return a,tasks,pins
def current(tasks,pins,k,reader=read_pin):
 need(k in pins,'MISSING_CURRENT_RECEIPT:'+k)
 p=pins[k];r=reader(p)
 need(r['task_id']==k and r['state']==tasks[k]['status'],'STATE_MISMATCH:'+k)
 if r.get('activation')=='PENDING_EXACT_REGISTRATION_DELTA_REVIEW':
  need(r['content_digest']==dig(dict(input=r['input'],output=r['output'])),'CONTENT_MISMATCH:'+k)
 return r
def admit(a,tasks,pins,k,reader=read_pin):
 need(k in tasks,'UNKNOWN_TASK')
 t=tasks[k];req={x['task_id']:x['receipt'] for x in t['requirements']}
 if k=='DB02':
  s=a['mandatory_requirements']['DB02'];need(s['task_id']=='IF01' and s['receipt']=='CANDIDATE_READY','IF01_REQUIREMENT_MISSING')
  req['IF01']=s['receipt']
 # All declared and receipt-only edges must be enforced; use typed output state
 # for extra historical edges, not an implicit success.
 inputs={}
 if k in pins:
  r=current(tasks,pins,k,reader)
  inputs={v['task_id']:v for v in r['input'] if 'task_id' in v}
 for dep in set(t['depends_on'])|set(inputs):
  if dep not in req:req[dep]=tasks[dep]['output_receipt']
 checked=[]
 for dep,typ in sorted(req.items()):
  r=current(tasks,pins,dep,reader)
  need(r['receipt_type']==typ and r['state']==typ,'REQUIRED_TYPE_NOT_MET:'+dep+':'+typ)
  if dep in inputs:
   v=inputs[dep]
   need(v['receipt_id']==r['receipt_id'] and v['content_digest']==r['content_digest'] and v['version']==r.get('version',r['exact_head']),'STALE_CONSUMED_TUPLE:'+dep)
  if k=='DB02' and dep=='IF01':
   s=a['mandatory_requirements']['DB02']
   need(pins[dep]==s['pin'] and r['receipt_id']==s['receipt_id'] and r['content_digest']==s['content_digest'] and r['version']==s['version'],'IF01_EXACT_TUPLE_MISMATCH')
  checked.append(dict(task_id=dep,receipt=typ,pin=pins[dep],content_digest=r['content_digest']))
 return dict(task=k,status='ADMITTED_CANDIDATE_WORK_ONLY',checked=checked,gate_accepted=False,product_runtime_activated=False)
def selfcheck(a,tasks,pins):
 valid=admit(a,tasks,pins,'DB02')
 def missing(p):
  if p==pins['IF01']:raise Refuse('MISSING_CURRENT_RECEIPT:IF01')
  return read_pin(p)
 def stale(p):
  r=read_pin(p)
  if p==pins['IF01']:r['version']='STALE'
  return r
 cases=[]
 for name,reader in [('missing',missing),('stale',stale)]:
  try:admit(a,tasks,pins,'DB02',reader)
  except Refuse as e:cases.append(dict(case=name,result='REFUSED',reason=str(e)))
  else:raise AssertionError('unsafe admission:'+name)
 checks={k:admit(a,tasks,pins,k) for k in ('DB03','V00','G03')}
 for k in ('G04','HS00','HSK01'):
  try:admit(a,tasks,pins,k)
  except Refuse as e:cases.append(dict(case=k,result='REFUSED',reason=str(e)))
  else:raise AssertionError('unexpected admission:'+k)
 return dict(valid=valid,negative=cases,downstream=checks)
def main():
 p=argparse.ArgumentParser();p.add_argument('--task');p.add_argument('--selfcheck',action='store_true');args=p.parse_args()
 try:
  a,tasks,pins=resolve()
  result=selfcheck(a,tasks,pins) if args.selfcheck else admit(a,tasks,pins,args.task)
  print(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2))
 except (Refuse,FileNotFoundError,KeyError,ValueError) as e:
  print(json.dumps(dict(status='REFUSED',reason=str(e)),ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
