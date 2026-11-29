"""Bounded durable canonical JSON fixture session, actual registered P07/P10/P06/F05 SQL."""
import os,sys,json,hashlib,copy,tempfile,fcntl,subprocess,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];B=ROOT/'knowledge/v0.1.0'
sys.path[:0]=[str(ROOT),str(HERE.parent/'process-cumulative')]
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=module('p_rules',HERE.parent/'process-cumulative/semantic_checks.py')
policy=module('current_policy',HERE.parent/'f-a-batch/policy_entry.py')
f=module('f_rules',HERE.parent/'f-composition-preparation/semantic_checks.py')
def load(path):return json.loads(Path(path).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(v):
 if not v:raise ValueError('HOLD')
CONTRACT_PATH=HERE/'contract.json';CONTRACT=load(CONTRACT_PATH);C_HASH=sha(CONTRACT_PATH)
LIFE=HERE.parent/'v01-current-projection/lifecycle-results.json'
need(sha(LIFE)==CONTRACT['source_lifecycle_sha256'])
EV=next(r['events'] for r in load(LIFE)['routes'] if r['domain']=='ZH')
EVENTS={x['id']:x for x in EV};need(len(EVENTS)==len(EV)==4)
for e in EV:need(e['sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
VERSION='0.1.0-process-candidate-4';KEY=('learning-process',VERSION)
def ref(o,k,id):return dict(package_id=KEY[0],version=KEY[1],owner=o,kind=k,stable_id=id)
def imp():
 # Exact registered owner bindings and current source, not stale projection.
 a=load(HERE.parent/'v01-current-projection/current-assembly-results.json')
 need(a['registration_head']==CONTRACT['source_registered_head'])
 ts={t['id']:t for t in load(ROOT/'docs/implementation/task-dag.json')['tasks']}
 cat={}
 # Administrative catalog assembly; no subject-route isolation claim here.
 for mp in sorted(B.glob('*/*manifest.json')):
  m=load(mp);k=(m.get('package_id'),m.get('version'))
  if None in k:continue
  pin=ManifestPin(mp.relative_to(ROOT).as_posix(),sha(mp))
  if k in cat:need(cat[k].sha256==pin.sha256)
  cat[k]=pin
 for x in a['bindings'].values():need(cat[tuple(x['package'])].sha256==x['manifest_sha256'])
 mp=B/'learning-process-cumulative-r4/learning-process.manifest.json';need(sha(mp)==CONTRACT['source_manifest_sha256'])
 cat[KEY]=ManifestPin(mp.relative_to(ROOT).as_posix(),sha(mp))
 for o in ('P06','P07','P10','F05','H06'):
  x=a['bindings'][o];t=ts[o];pp=ROOT/t['current_receipt'];r=load(pp)
  need(x['receipt_path']==t['current_receipt'] and sha(pp)==x['receipt_sha256'] and r['content_digest']==x['content_digest'])
  for out in r['output']:need(sha(ROOT/out['path'])==out['sha256'])
  for i in r['input']:
   dp=ROOT/ts[i['task_id']]['current_receipt'];dr=load(dp)
   need(i['receipt_id']==dr['receipt_id'] and i['content_digest']==dr['content_digest'] and i['version']==dr.get('version',dr['exact_head']))
   for z in i['specific_refs']:need(sha(ROOT/z['path'])==z['sha256'])
  if t.get('qualification_receipt'):
   qp=ROOT/t['qualification_receipt'];q=load(qp);need(sha(qp)==x['qualification_sha256'] and q['reviewed_content_digest']==r['content_digest'])
  need(cat[tuple(x['package'])].sha256==x['manifest_sha256'])
 ext=B/'foundation-r3/relation-types.json'
 im=Importer(ROOT,mode='research',catalog=cat,extension=ManifestPin(ext.relative_to(ROOT).as_posix(),sha(ext)))
 try:
  im.run(KEY)
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not t[2] for t in c.execute('PRAGMA database_list')) for c in im.connections.values()))
  return im
 except Exception:im.close();raise
def initial():
 return dict(schema='SYNTHETIC_SESSION_V1',contract_sha256=C_HASH,source_manifest_sha256=CONTRACT['source_manifest_sha256'],session=CONTRACT['session'],subject=CONTRACT['subject'],process_version=VERSION,phase='NOT_CHOSEN',selection=None,remaining=CONTRACT['budget'],observations=[],seen={},history=[],progress=[],mastery='UNKNOWN')
def proc(im,owner,x):
 flow=load_record(im,ref(owner,'FlowSpec',owner+'.FLOW'));return p.evaluate(im,flow,x,owner,load_record)
def p07(im,state,**patch):
 x=dict(exit=False,declined=False,paused=False,resume_requested=False,goal_confirmed=True,authorized=True,selected=state['selection'] or 'ADJUST_CHALLENGE',accessible=True,target_match=True,budget=state['remaining'],cost=0)
 x.update(patch);return policy.policy_eval(im,ref('P07','PolicySpec','P07.POLICY'),x,expected_version=VERSION)
def score(im,e):
 need(e['session']==CONTRACT['session'] and e['actor']==e['subject']==CONTRACT['subject'] and e['generated'] is False and e['hint_used'] is False and e['response_status']=='OBSERVED')
 task=load_record(im,e['task_ref']);need(e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
 load_record(im,e['construct_ref']);load_record(im,e['observation_ref'])
 z=e['problem'];need(z['request_function_verified'] is True and z['prior_proposition'] is True)
 key='CONFIRM' if z['requested_hour']==z['actual_hour'] else 'DISCONFIRM'
 x=dict(task_version=e['task_version'],observed_task_version=e['task_version'],scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status='OBSERVED',key=key,response=e['response'],hint_used=False,hypotheses=['RULE','INSTRUCTION'])
 a=proc(im,'P06',x);need(isinstance(a,dict) and a['score'] in (0,1))
 fc=load_record(im,ref('F05','CompositionSpec','F05.COMPOSITION'))
 for rr in fc['input_refs']+fc['output_refs']+fc['claim_refs']+fc['condition_refs']+fc['evidence_refs']:load_record(im,rr)
 c=f.f05(dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=e['response'],task_version=e['task_version']),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=a['score'],scoring_version='S1',denominator=1),estimate=dict(status='NOT_RUN')))
 need(isinstance(c,dict) and c['combined_mastery']=='NOT_INFERRED')
 return dict(event_id=e['id'],event_sha256=e['sha256'],goal=e['task_ref']['stable_id'],scoring_version=e['scoring_version'],support='NONE',unit='POINT',score=a['score'],channels=c)
def apply(im,s,command_id,command):
 # Command identity is matched to the immutable test registry, never caller self-issued digest.
 if type(command_id)is not str or command_id not in CONTRACT['commands'] or command!=CONTRACT['commands'][command_id]:return 'HOLD_UNBOUND_COMMAND',s
 if command_id in s['history']:return 'DUPLICATE_NO_CHANGE',s
 if s['phase']=='EXITED':return 'STOP',s
 op=command['op'];n=copy.deepcopy(s)
 if op=='CHOOSE':
  if s['phase'] not in ('NOT_CHOSEN','DECLINED'):return 'HOLD_PHASE',s
  v=p07(im,s,selected=command['selection'])
  if v!='SUGGEST_'+command['selection']:return v,s
  n.update(phase='ACTIVE',selection=command['selection'])
 elif op=='DECLINE':
  if p07(im,s,declined=True)!='DEFER':raise AssertionError('DECLINE_POLICY')
  n.update(phase='DECLINED',selection=None)
 elif op=='PAUSE':
  if s['phase']!='ACTIVE':return 'HOLD_PHASE',s
  need(p07(im,s,paused=True)=='PAUSE');n['phase']='PAUSED'
 elif op=='RESUME':
  if s['phase']!='PAUSED' or command['selection']!=s['selection']:return 'HOLD_PHASE',s
  v=p07(im,s,paused=True,resume_requested=True,selected=s['selection'])
  if v!='SUGGEST_'+s['selection']:return v,s
  n['phase']='ACTIVE'
 elif op=='EXIT':
  need(p07(im,s,exit=True)=='STOP');n['phase']='EXITED';v='STOP'
 elif op=='OBSERVE':
  if s['phase']!='ACTIVE':return 'HOLD_PHASE',s
  # Rest is not an assessment authorization.
  if s['selection']!='ADJUST_CHALLENGE':return 'HOLD_SELECTION',s
  e=EVENTS[command['event_id']]
  ev=dict(id=e['id'],version=VERSION,session=s['session'],type='OBSERVATION',cost=1,evidence_id=e['sha256'])
  cp=dict(session=s['session'],version=VERSION,remaining=s['remaining'],seen=s['seen'])
  y=proc(im,'P10',dict(exit=False,checkpoint=cp,checkpoint_sha256=dig(cp),resume_requested=True,authorized=True,session=s['session'],version=VERSION,events=[ev]))
  if not isinstance(y,dict):return y,s
  if y['new_events']==0:return 'DUPLICATE_NO_CHANGE',s
  need(y['new_events']==1 and y['remaining']==s['remaining']-1 and y['total_event_ids']==len(s['seen'])+1)
  if e['id']!=EV[len(s['observations'])]['id']:return 'HOLD_EVENT_ORDER',s
  n['observations'].append(score(im,e));n['seen'][ev['id']]=dig(ev);n['remaining']=y['remaining']
 elif op=='PROGRESS':
  if s['phase']!='ACTIVE' or len(s['observations'])<2:return 'REQUEST_OBSERVATION',s
  a,b=s['observations'][-2:]
  v=p07(im,s,progress_requested=True,previous=a,current=b)
  if v!='DESCRIBE_TASK_CHANGE_ONLY':return v,s
  n['progress'].append(dict(previous_event=a['event_id'],current_event=b['event_id'],previous_score=a['score'],current_score=b['score'],difference=b['score']-a['score'],scope='TWO_MATCHED_SYNTHETIC_TASK_SCORES_ONLY',mastery='UNKNOWN'))
 else:return 'HOLD_UNBOUND_COMMAND',s
 n['history'].append(command_id)
 return 'STOP_COMMITTED' if op=='EXIT' else 'COMMITTED',n
def replay(im,history):
 need(type(history)is list and len(history)<=len(CONTRACT['commands']) and all(type(i)is str and i in CONTRACT['commands'] for i in history))
 s=initial()
 for id in history:
  result,n=apply(im,s,id,CONTRACT['commands'][id]);need(result in ('COMMITTED','STOP_COMMITTED'));s=n
 return s
def read_state(im,d):
 path=d/'session.json';need(not path.is_symlink())
 if not path.exists():return initial()
 need(path.is_file() and path.stat().st_size<=262144)
 raw=path.read_text();s=json.loads(raw);need(raw==canon(s))
 need(canon(s)==canon(replay(im,s['history'])))
 return s
def write_state(d,n,crash=None):
 fd,name=tempfile.mkstemp(prefix='.session-',dir=d)
 try:
  with os.fdopen(fd,'w',encoding='utf-8') as w:w.write(canon(n));w.flush();os.fsync(w.fileno())
  if crash=='before':os._exit(71)
  os.replace(name,d/'session.json')
  if crash=='after':os._exit(72)
  fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 finally:
  if os.path.exists(name):os.unlink(name)
def transition(im,d,id,command,expected,crash=None):
 need(d.is_dir() and not d.is_symlink())
 with os.fdopen(os.open(d/'session.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),'r+b') as w:
  fcntl.flock(w,fcntl.LOCK_EX)
  try:s=read_state(im,d)
  except (ValueError,TypeError,KeyError,IndexError):return 'HOLD_STATE'
  if dig(s)!=expected:return 'HOLD_CAS'
  v,n=apply(im,s,id,command)
  if v in ('COMMITTED','STOP_COMMITTED'):
   if crash:
    # Child writes only the already validated next canonical state; no inherited SQL execution.
    pid=os.fork()
    if pid==0:write_state(d,n,crash);os._exit(0)
    _,st=os.waitpid(pid,0);need(os.WIFEXITED(st) and os.WEXITSTATUS(st)==(71 if crash=='before' else 72))
    return 'INTERRUPTED_'+crash.upper()
   write_state(d,n)
  return v
def main():
 if len(sys.argv)==3 and sys.argv[1]=='--read-restarted':
  im=imp()
  try:print(canon(read_state(im,Path(sys.argv[2]))))
  finally:im.close()
  return
 im=imp();results=[]
 try:
  with tempfile.TemporaryDirectory(prefix='learn-v01-session-') as t:
   d=Path(t);s=initial()
   def do(id,expect,cmd=None,expected=None,crash=None):
    nonlocal s
    old=copy.deepcopy(s);cmd=CONTRACT['commands'][id] if cmd is None else cmd
    v=transition(im,d,id,cmd,dig(s) if expected is None else expected,crash);need(v==expect)
    s=read_state(im,d)
    if expect not in ('COMMITTED','STOP_COMMITTED','INTERRUPTED_AFTER'):need(s==old)
    results.append(dict(id=id,command=cmd,expected=expect,actual=v,before_sha256=dig(old),after_sha256=dig(s),phase=s['phase'],remaining=s['remaining'],observations=len(s['observations'])))
   do('C2','HOLD_PHASE');do('C1','HOLD_UNBOUND_COMMAND',{'op':'CHOOSE','selection':'FORCED_STREAK'})
   do('C10','COMMITTED');do('C2','HOLD_PHASE');do('C1','COMMITTED')
   do('C2','COMMITTED');need(s['observations'][0]['score']==0)
   do('C2','DUPLICATE_NO_CHANGE');do('C2','HOLD_UNBOUND_COMMAND',{'op':'OBSERVE','event_id':'ZH-E1'})
   do('C3','COMMITTED');paused=copy.deepcopy(s)
   do('C5','HOLD_PHASE');do('C4','HOLD_CAS',expected='0'*64)
   do('C4','INTERRUPTED_BEFORE',crash='before');need(s==paused)
   do('C4','COMMITTED')
   do('C5','INTERRUPTED_AFTER',crash='after');need(s['remaining']==0 and s['observations'][1]['score']==1)
   # New Python process imports actual registered SQL again and reconstructs state from pinned history.
   got=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--read-restarted',str(d)],text=True))
   need(got==s);results.append(dict(id='ACTUAL_PROCESS_RESTART',expected=dig(s),actual=dig(got)))
   do('C5','DUPLICATE_NO_CHANGE');do('C7','HOLD_BUDGET')
   do('C6','COMMITTED');need(s['progress']==[dict(previous_event='ZH-E0',current_event='ZH-E1',previous_score=0,current_score=1,difference=1,scope='TWO_MATCHED_SYNTHETIC_TASK_SCORES_ONLY',mastery='UNKNOWN')])
   do('C6','DUPLICATE_NO_CHANGE')
   # Tampered state with recomputed JSON bytes cannot pass full pinned-history replay.
   raw=(d/'session.json').read_bytes();bad=copy.deepcopy(s);bad['remaining']=9; (d/'session.json').write_text(canon(bad))
   v=transition(im,d,'C8',CONTRACT['commands']['C8'],dig(bad));need(v=='HOLD_STATE' and (d/'session.json').read_text()==canon(bad))
   results.append(dict(id='TAMPERED_STATE',expected='HOLD_STATE',actual=v))
   # Python False == 0; compare canonical bytes, not permissive Python equality.
   bad=copy.deepcopy(s);bad['remaining']=False;(d/'session.json').write_text(canon(bad))
   v=transition(im,d,'C8',CONTRACT['commands']['C8'],dig(bad));need(v=='HOLD_STATE')
   results.append(dict(id='TAMPERED_BOOLEAN_STATE',expected='HOLD_STATE',actual=v))
   (d/'session.json').write_bytes(raw)
   do('C8','HOLD_CAS',expected=dig(paused))
   do('C8','STOP_COMMITTED');do('C9','STOP');do('C7','STOP');do('C11','STOP')
   final=copy.deepcopy(s)
  with tempfile.TemporaryDirectory(prefix='learn-v01-rest-') as t:
   d=Path(t);s=initial();do('C11','COMMITTED');do('C2','HOLD_SELECTION');do('C8','STOP_COMMITTED')
  with tempfile.TemporaryDirectory(prefix='learn-v01-symlink-') as t:
   d=Path(t);(d/'session.json').symlink_to('absent')
   v=transition(im,d,'C1',CONTRACT['commands']['C1'],dig(initial()));need(v=='HOLD_STATE' and (d/'session.json').is_symlink() and not (d/'absent').exists())
   results.append(dict(id='DANGLING_STATE_SYMLINK',expected='HOLD_STATE',actual=v))
  report=dict(status='AUTHOR_DURABLE_SYNTHETIC_WITNESS_ONLY',contract_sha256=C_HASH,source_manifest_sha256=CONTRACT['source_manifest_sha256'],source_lifecycle_sha256=CONTRACT['source_lifecycle_sha256'],source_registered_head=CONTRACT['source_registered_head'],cases=results,case_count=len(results),final=final,packages=len(im.connections),persistent_sqlite=False,scope=CONTRACT['limits'])
 finally:im.close()
 (HERE/'session-results.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('DURABLE_CASES',len(results),'FINAL',final['phase'],final['remaining'],len(final['observations']))
if __name__=='__main__':main()
