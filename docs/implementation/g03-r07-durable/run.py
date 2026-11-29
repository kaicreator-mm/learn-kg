"""Durable *synthetic* reservations using accepted Session and actual P10.
Trusted fixture clock, private local filesystem, not real consent or delivery.
Atomic consume-before-projection deliberately sacrifices availability after crash.
"""
import sys,json,hashlib,copy,os,fcntl,tempfile,subprocess,importlib.util,stat
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
base=mod('text_single',D/'g03-r07-text-session/run.py')
dur=base.t.dur
canon=base.canonical;dig=base.dig;sha=base.sha
VERSION=dur.VERSION
PINS=dict(fixture=sha(base.FP),grants=sha(base.GP),prior_result=sha(base.RP),single_session=sha(D/'g03-r07-text-session/run.py'),p10_contract=dur.C_HASH)
FIX=base.FIX;GR=base.GR
BUDGET=FIX['budget'];assert BUDGET==2
COMMANDS={
 'choose':dict(op='SELECT',actor='SYNTHETIC-ZH',goal='READING',choice='VOLUNTARY_OPT_IN'),
 'decline':dict(op='SELECT',actor='SYNTHETIC-ZH',goal='READING',choice='DECLINE'),
 'supervise':dict(op='SUPERVISE',actor='SYNTHETIC-FACILITATOR',task=GR['environment']['task_ref'],purpose='OFFLINE_SYNTHETIC_TEXT_ONLY'),
 'pause':dict(op='CONTROL',actor='SYNTHETIC-ZH',action='PAUSE'),
 'resume':dict(op='CONTROL',actor='SYNTHETIC-ZH',action='RESUME'),
 'exit':dict(op='CONTROL',actor='SYNTHETIC-ZH',action='EXIT'),
 'finish':dict(op='FINISH',actor='SYNTHETIC-ZH')}
for i,g in enumerate(GR['grants']):
 COMMANDS['clock'+str(i)]=dict(op='CLOCK',now=FIX['requests'][i]['now'])
 COMMANDS['stage'+str(i)]=dict(op='STAGE',event=FIX['events'][i],request=FIX['requests'][i])
 COMMANDS['revoke'+str(i)]=dict(op='REVOKE',actor='SYNTHETIC-ZH',grant=g['id'])
COMMANDS['expiry']=dict(op='CLOCK',now=GR['environment']['valid_until'])
def initial(im):
 return dict(schema='G03_FIXED_DURABLE_TEXT_RESERVATIONS_V1',pins=PINS.copy(),history=[],session=base.Session(im).status(),p10=dict(session='FIXTURE-ZH',version=VERSION,remaining=BUDGET,seen={}),execution='NOT_STARTED',real_authority='UNBOUND')
def reconstruct(im,history):
 if type(history)is not list or len(history)>32 or any(type(i)is not str or i not in COMMANDS for i in history) or len(set(history))!=len(history):raise ValueError('HISTORY')
 s=initial(im);engine=base.Session(im)
 for i in history:
  r=apply(im,s,engine,i)
  if r!='COMMITTED':raise ValueError('INVALID_HISTORY:'+i+':'+str(r))
 return s,engine
def apply(im,s,engine,i):
 if s['execution']!='NOT_STARTED':return 'HOLD_TERMINAL'
 c=COMMANDS[i];op=c['op'];a=c.get('actor')
 if op=='SELECT':r=engine.select(a,c['goal'],c['choice']);ok=r in ('SELECTED_READING_LISTENING_DEFERRED','DEFER')
 elif op=='SUPERVISE':r=engine.supervise(a,c['task'],c['purpose']);ok=r=='SYNTHETIC_SUPERVISION_BOUND'
 elif op=='CONTROL':r=engine.control(a,c['action']);ok=r in ('PAUSE','RESUMED','STOP')
 elif op=='CLOCK':
  if engine.status()['phase'] in ('EXITED','DECLINED','CONSUMED'):return 'HOLD_TERMINAL'
  r=engine.advance(c['now']);ok=r=='CLOCK_ADVANCED'
 elif op=='REVOKE':r=engine.revoke(a,c['grant']);ok=r=='REVOKED'
 elif op=='STAGE':
  r=engine.admit(c['event'],c['request']);ok=r=='SYNTHETIC_STAGE_RESERVED'
  if ok:
   # Reserve budget for the two synthetic observations; feedback costs zero.
   cp=s['p10'];e=dict(id=c['request']['grant_id'],version=VERSION,session=cp['session'],type='OBSERVATION',cost=0 if i=='stage1' else 1,evidence_id=c['event']['sha256'])
   y=dur.proc(im,'P10',dict(exit=False,checkpoint=cp,checkpoint_sha256=dig(cp),resume_requested=True,authorized=True,session=cp['session'],version=VERSION,events=[e]))
   if not isinstance(y,dict) or y['new_events']!=1 or y['remaining']!=cp['remaining']-e['cost'] or y['total_event_ids']!=len(cp['seen'])+1:raise ValueError('P10_BINDING')
   cp['remaining']=y['remaining'];cp['seen'][e['id']]=dig(e)
 elif op=='FINISH':
  st=engine.status()
  if st['phase']=='EXITED':return 'STOP'
  if st['phase']!='ACTIVE' or st['stage_count']!=3:return 'HOLD_SESSION'
  if st['revoked'] or not st['supervision']:return 'HOLD_REVOKED_OR_UNSUPERVISED'
  if st['now']>=GR['environment']['valid_until']:return 'HOLD_EXPIRED'
  if s['p10']['remaining']!=0 or set(s['p10']['seen'])!={g['id'] for g in GR['grants']}:return 'HOLD_P10'
  # Persist terminal reservation before executing projection. Replay never
  # calls finish() or external projection. Outcome separately persisted.
  s['execution']='CONSUMED_PENDING_PROJECTION';ok=True;r='COMMITTED'
 else:raise ValueError('OP')
 if not ok:return r
 s['history'].append(i);s['session']=engine.status()
 return 'COMMITTED'
def safe_read(d,name):
 p=d/name
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd)
  if not stat.S_ISREG(st.st_mode) or st.st_size>262144:raise ValueError('FILE')
  with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(262145)
  if len(b)>262144:raise ValueError('SIZE')
  v=json.loads(b)
  if b!=canon(v).encode():raise ValueError('CANONICAL')
  return v
 finally:os.close(fd)
def read(im,d):
 # An explicit initialized state is required; missing state does NOT reset.
 if safe_read(d,'initialized.json')!=dict(schema='FIXED_SYNTHETIC_SESSION_MARKER',pins=PINS):raise ValueError('MARKER')
 x=safe_read(d,'state.json');s,engine=reconstruct(im,x['history'])
 if canon(x)!=canon(s):raise ValueError('STATE_REPLAY')
 return s,engine
def write(d,name,x,crash=None):
 fd,p=tempfile.mkstemp(prefix='.pending-',dir=d)
 try:
  with os.fdopen(fd,'wb') as f:f.write(canon(x).encode());f.flush();os.fsync(f.fileno())
  if crash=='BEFORE_RENAME':os._exit(71)
  os.replace(p,d/name)
  if crash=='AFTER_RENAME':os._exit(72)
  fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 finally:
  if os.path.exists(p):os.unlink(p)
def lock(d):
 if not d.is_dir() or d.is_symlink():raise ValueError('DIRECTORY')
 fd=os.open(d/'session.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
 if not stat.S_ISREG(os.fstat(fd).st_mode):os.close(fd);raise ValueError('LOCK')
 f=os.fdopen(fd,'r+b');fcntl.flock(f,fcntl.LOCK_EX);return f
def initialize(im,d):
 # Only explicit fixture initialization in a new empty test directory.
 with lock(d):
  if any(p.name!='session.lock' for p in d.iterdir()):return 'HOLD_EXISTING'
  write(d,'initialized.json',dict(schema='FIXED_SYNTHETIC_SESSION_MARKER',pins=PINS));write(d,'state.json',initial(im));return 'INITIALIZED'
def transition(im,d,i,c,expected,crash=None):
 with lock(d):
  try:s,engine=read(im,d)
  except (OSError,ValueError,TypeError,KeyError,IndexError):return 'HOLD_STATE'
  if dig(s)!=expected:return 'HOLD_CAS'
  try:
   if type(i)is not str or i not in COMMANDS or canon(c)!=canon(COMMANDS[i]):return 'HOLD_COMMAND'
  except (ValueError,TypeError):return 'HOLD_COMMAND'
  if i in s['history']:return 'DUPLICATE_NO_CHANGE'
  r=apply(im,s,engine,i)
  if r!='COMMITTED':return r
  write(d,'state.json',s,crash if crash in ('BEFORE_RENAME','AFTER_RENAME') else None)
  if i!='finish':return r
  if crash=='BEFORE_PROJECTION':os._exit(73)
  # Same accepted actual projection once, under lock. Terminal state already
  # persisted. No retry even if outcome missing; no actual delivery.
  out=engine.finish()
  old=next(z['actual'] for z in json.loads(base.RP.read_text())['cases'] if z['id']=='TEXT.adapt_and_project')
  if canon(out)!=canon(old):raise ValueError('PROJECTION_RESULT_PIN')
  receipt=dict(state_sha256=dig(s),projection=out,projection_sha256=dig(out),status='FIXED_OFFLINE_PROJECTION_COMPLETED')
  if crash=='AFTER_PROJECTION':os._exit(74)
  write(d,'outcome.json',receipt)
  return 'PROJECTION_COMMITTED'
def outcome(im,d):
 with lock(d):
  try:s,_=read(im,d)
  except (OSError,ValueError,TypeError,KeyError,IndexError):return 'HOLD_STATE'
  if s['execution']=='NOT_STARTED':return 'NOT_STARTED'
  try:r=safe_read(d,'outcome.json')
  except (OSError,ValueError,TypeError,KeyError,IndexError):return 'HOLD_CONSUMED_OUTCOME_UNAVAILABLE'
  # Exact prior accepted semantic output, not merely caller-provided digest.
  old=next(z['actual'] for z in json.loads(base.RP.read_text())['cases'] if z['id']=='TEXT.adapt_and_project')
  if canon(r)!=canon(dict(state_sha256=dig(s),projection=old,projection_sha256=dig(old),status='FIXED_OFFLINE_PROJECTION_COMPLETED')):return 'HOLD_OUTCOME_PIN'
  return r
def cli():
 im=dur.imp()
 try:
  op=sys.argv[1];d=Path(sys.argv[2])
  if op=='read':
   with lock(d):s,_=read(im,d);print(canon(s))
  elif op=='apply':
   i=sys.argv[3];print(transition(im,d,i,COMMANDS[i],sys.argv[4],sys.argv[5] if len(sys.argv)>5 else None))
  else:raise ValueError('CLI')
 finally:im.close()
def main():
 base.t.check();im=dur.imp()
 try:
  cases=[]
  def check(i,x,y):
   assert canon(x)==canon(y),(i,x,y);cases.append(dict(id=i,actual=x,expected=y))
  def state(d):
   with lock(d):return read(im,d)[0]
  def do(d,i,e,c=None,pin=None):
   b=state(d);v=transition(im,d,i,COMMANDS[i] if c is None else c,dig(b) if pin is None else pin);check('command:'+i+':'+str(len(cases)),v,e)
   if e not in ('COMMITTED','PROJECTION_COMMITTED'):assert state(d)==b
  def child(d,i,crash=None,expected=0,pin=None):
   a=[sys.executable,str(Path(__file__).resolve()),'apply',str(d),i,pin or dig(state(d))]
   if crash:a.append(crash)
   r=subprocess.run(a,capture_output=True,text=True);assert r.returncode==expected,(r.returncode,r.stdout,r.stderr)
   return r.stdout.strip()
  def setup(d):
   check('init:'+str(len(cases)),initialize(im,d),'INITIALIZED')
   do(d,'choose','COMMITTED');do(d,'supervise','COMMITTED')
  def reserve(d):
   for i in range(3):
    do(d,'clock'+str(i),'COMMITTED');do(d,'stage'+str(i),'COMMITTED')
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);setup(d);do(d,'stage0','HOLD_EXACT_BINDING')
   do(d,'clock0','COMMITTED')
   old=state(d);child(d,'stage0','BEFORE_RENAME',71);check('before_rename',state(d),old)
   child(d,'stage0','AFTER_RENAME',72);s=state(d);check('after_rename_budget',s['p10']['remaining'],1)
   check('fresh_process_restore',json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'read',str(d)],text=True)),s)
   check('fresh_process_duplicate',child(d,'stage0'),'DUPLICATE_NO_CHANGE')
   do(d,'pause','COMMITTED');do(d,'clock1','COMMITTED');do(d,'stage1','HOLD_SESSION')
   do(d,'resume','COMMITTED');do(d,'stage1','COMMITTED');check('feedback_budget',state(d)['p10']['remaining'],1)
   do(d,'clock2','COMMITTED');do(d,'stage2','COMMITTED');check('all_reserved_budget',state(d)['p10']['remaining'],0)
   do(d,'finish','HOLD_CAS',pin=dig(old))
   check('fresh_finish',child(d,'finish'),'PROJECTION_COMMITTED')
   o=outcome(im,d);check('actual_projection_score',o['projection_sha256'],dig(next(z['actual'] for z in json.loads(base.RP.read_text())['cases'] if z['id']=='TEXT.adapt_and_project')))
   check('fresh_finish_replay',child(d,'finish'),'DUPLICATE_NO_CHANGE')
   check('no_reinitialize',initialize(im,d),'HOLD_EXISTING')
   original=(d/'outcome.json').read_bytes();bad=copy.deepcopy(o);bad['projection']['real_authority']='GRANTED';bad['projection_sha256']=dig(bad['projection']);write(d,'outcome.json',bad)
   check('resealed_outcome',outcome(im,d),'HOLD_OUTCOME_PIN');(d/'outcome.json').write_bytes(original)
  for scenario in ('revoked','expired','exit','before_projection','after_projection','after_terminal_rename'):
   with tempfile.TemporaryDirectory() as td:
    d=Path(td);setup(d);reserve(d)
    if scenario=='revoked':
     check('revoke_fresh',child(d,'revoke0'),'COMMITTED');check('revoke_restore',state(d)['session']['revoked'],[GR['grants'][0]['id']]);check('revoked_finish',child(d,'finish'),'HOLD_REVOKED_OR_UNSUPERVISED')
    elif scenario=='expired':
     check('expiry_fresh',child(d,'expiry'),'COMMITTED');check('expired_finish',child(d,'finish'),'HOLD_EXPIRED')
    elif scenario=='exit':
     check('exit_fresh',child(d,'exit'),'COMMITTED');check('exit_finish',child(d,'finish'),'STOP')
    else:
     crash,code={'before_projection':('BEFORE_PROJECTION',73),'after_projection':('AFTER_PROJECTION',74),'after_terminal_rename':('AFTER_RENAME',72)}[scenario]
     child(d,'finish',crash,code);check(scenario+':terminal',state(d)['execution'],'CONSUMED_PENDING_PROJECTION')
     check(scenario+':no_retry',child(d,'finish'),'DUPLICATE_NO_CHANGE')
     check(scenario+':no_outcome',outcome(im,d),'HOLD_CONSUMED_OUTCOME_UNAVAILABLE')
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);setup(d);do(d,'clock0','COMMITTED');s=state(d)
   # Two actual competing processes with same expected state; exactly one commits.
   args=[sys.executable,str(Path(__file__).resolve()),'apply',str(d),'stage0',dig(s)]
   p=[subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
   v=[q.communicate() for q in p];assert all(q.returncode==0 for q in p),v
   check('concurrent_cas',sorted(x[0].strip() for x in v),['COMMITTED','HOLD_CAS'])
   check('concurrent_budget',state(d)['p10']['remaining'],1)
   raw=(d/'state.json').read_bytes();bad=state(d);bad['p10']['remaining']=2;write(d,'state.json',bad)
   check('tampered_state',transition(im,d,'clock1',COMMANDS['clock1'],dig(bad)),'HOLD_STATE')
   (d/'state.json').write_bytes(raw);(d/'state.json').unlink()
   check('missing_state',transition(im,d,'clock1',COMMANDS['clock1'],'0'*64),'HOLD_STATE')
   check('no_reset_after_loss',initialize(im,d),'HOLD_EXISTING')
  assert len(cases)==len({c['id'] for c in cases})
  (H/'results.json').write_text(json.dumps(dict(status='AUTHOR_DURABLE_FIXED_SYNTHETIC_RESERVATIONS',pins=PINS,cases=cases,total=len(cases),scope='Trusted private local storage; actual P10 accounting and exact prior text projection. No authentic authority, actual delivery, persistent SQLite, rollback resistance against deletion of entire directory, physical power-loss, global multi-session admission or retry of consumed projection.'),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('DURABLE_CHECKS',len(cases))
 finally:im.close()
if __name__=='__main__':
 if len(sys.argv)>1:cli()
 else:main()
