"""Finite synthetic text-chain authority state. No authentic learner or production resolver."""
import sys,json,copy,importlib.util,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
t=mod('g03_text_session',D/'g03-structural-and-text-composition/run.py')
FP=D/'g03-structural-and-text-composition/fixtures.json';GP=FP.parent/'grants.json';RP=FP.parent/'execution/results.json'
FIX=next(c for c in load(FP)['cases'] if c['id']=='TEXT.adapt_and_project')['input'];GR=load(GP)
class Session:
 """Trusted in-process test controller. One fixed chain, no arbitrary event admission."""
 def __init__(self,im):
  self.im=im;self._now=1699999999;self._phase='UNSELECTED';self._index=0;self._used=set();self._revoked=set();self._supervisor=False
 def advance(self,now):
  if type(now)is not int or now<self._now:return 'HOLD_CLOCK'
  self._now=now;return 'CLOCK_ADVANCED'
 def select(self,actor,goal,choice):
  if self._phase!='UNSELECTED' or actor!='SYNTHETIC-ZH':return 'HOLD'
  if choice=='DECLINE':self._phase='DECLINED';return 'DEFER'
  if choice!='VOLUNTARY_OPT_IN' or goal!='READING':return 'HOLD'
  self._phase='ACTIVE';return 'SELECTED_READING_LISTENING_DEFERRED'
 def supervise(self,actor,task,purpose):
  if self._phase!='ACTIVE' or actor!='SYNTHETIC-FACILITATOR' or task!=GR['environment']['task_ref'] or purpose!='OFFLINE_SYNTHETIC_TEXT_ONLY':return 'HOLD'
  self._supervisor=True;return 'SYNTHETIC_SUPERVISION_BOUND'
 def revoke(self,actor,grant):
  if actor!='SYNTHETIC-ZH' or type(grant)is not str or grant not in {g['id'] for g in GR['grants']}:return 'HOLD'
  self._revoked.add(grant);return 'REVOKED'
 def control(self,actor,action):
  if actor!='SYNTHETIC-ZH':return 'HOLD'
  if self._phase in ('EXITED','DECLINED','CONSUMED'):return 'HOLD_TERMINAL'
  if action=='EXIT':self._phase='EXITED';return 'STOP'
  if action=='PAUSE' and self._phase=='ACTIVE':self._phase='PAUSED';return 'PAUSE'
  if action=='RESUME' and self._phase=='PAUSED':self._phase='ACTIVE';return 'RESUMED'
  return 'HOLD'
 def admit(self,event,request):
  if self._phase=='EXITED':return 'STOP'
  if self._phase=='DECLINED':return 'DEFER'
  if self._phase!='ACTIVE':return 'HOLD_SESSION'
  if type(event)is not dict or type(request)is not dict:return 'HOLD'
  if type(request.get('grant_id'))is not str:return 'HOLD_EXACT_BINDING'
  if request.get('grant_id') in self._used:return 'HOLD_REPLAY'
  if self._index>=3:return 'HOLD_REPLAY'
  i=self._index;g=GR['grants'][i];e=FIX['events'][i];q=FIX['requests'][i]
  if g['id'] in self._revoked:return 'HOLD_REVOKED'
  if not self._supervisor:return 'HOLD_SUPERVISION'
  if not g['issued_at']<=self._now<g['expires_at'] or not GR['environment']['tested_at']<=self._now<GR['environment']['valid_until']:return 'HOLD_EXPIRED'
  try:
   if self._now!=q['now'] or canonical(event)!=canonical(e) or canonical(request)!=canonical(q):return 'HOLD_EXACT_BINDING'
  except (TypeError,ValueError):return 'HOLD_EXACT_BINDING'
  self._used.add(g['id']);self._index+=1
  return 'SYNTHETIC_STAGE_RESERVED'
 def finish(self):
  if self._phase=='EXITED':return 'STOP'
  if self._phase!='ACTIVE' or self._index!=3:return 'HOLD_SESSION'
  if self._revoked or not self._supervisor:return 'HOLD_REVOKED_OR_UNSUPERVISED'
  if self._now>=GR['environment']['valid_until']:return 'HOLD_EXPIRED'
  self._phase='CONSUMED' # fail closed even when projection raises
  out=t.text_case(self.im,copy.deepcopy(FIX))
  return out
 def status(self):
  return dict(phase=self._phase,stage_count=self._index,now=self._now,used=sorted(self._used),revoked=sorted(self._revoked),supervision=self._supervisor,real_authority='UNBOUND',actual_delivery='NOT_PERFORMED')
def main():
 assert sha(RP)=='377e3cade57085f821a6b3b67abd3567285f941ae57463303ae65f75396a395e'
 t.check();im=t.dur.imp()
 try:
  old=next(x for x in load(RP)['cases'] if x['id']=='TEXT.adapt_and_project')['actual']
  cases=[]
  def check(id,x,y):
   assert x==y,(id,x,y);cases.append(dict(id=id,actual=x,expected=y))
  def session(supervise=True):
   s=Session(im);assert s.select('SYNTHETIC-ZH','READING','VOLUNTARY_OPT_IN')=='SELECTED_READING_LISTENING_DEFERRED'
   if supervise:assert s.supervise('SYNTHETIC-FACILITATOR',GR['environment']['task_ref'],'OFFLINE_SYNTHETIC_TEXT_ONLY')=='SYNTHETIC_SUPERVISION_BOUND'
   return s
  def stage(s,i):
   assert s.advance(FIX['requests'][i]['now'])=='CLOCK_ADVANCED';return s.admit(copy.deepcopy(FIX['events'][i]),copy.deepcopy(FIX['requests'][i]))
  s=session()
  check('before_chain',s.finish(),'HOLD_SESSION')
  for i in range(3):
   check('stage:'+str(i),stage(s,i),'SYNTHETIC_STAGE_RESERVED')
   check('replay:'+str(i),s.admit(FIX['events'][i],FIX['requests'][i]),'HOLD_REPLAY')
  check('actual_projection_and_scores',s.finish(),old)
  check('finish_replay',s.finish(),'HOLD_SESSION')
  check('post_finish',s.status()['phase'],'CONSUMED')
  s=session(False);check('no_supervision',stage(s,0),'HOLD_SUPERVISION')
  check('foreign_supervisor',s.supervise('OTHER',GR['environment']['task_ref'],'OFFLINE_SYNTHETIC_TEXT_ONLY'),'HOLD')
  check('wrong_purpose',s.supervise('SYNTHETIC-FACILITATOR',GR['environment']['task_ref'],'PUBLIC'),'HOLD')
  s=session();check('wrong_stage',s.admit(FIX['events'][1],FIX['requests'][1]),'HOLD_EXACT_BINDING')
  s=session();s.advance(FIX['requests'][0]['now'])
  for field,value in [('actor','OTHER'),('role','FACILITATOR'),('subject','OTHER'),('task_version','T2'),('purpose','PUBLIC'),('now',True),('grant_id',[]),('grant_id',None)]:
   q=copy.deepcopy(FIX['requests'][0]);q[field]=value
   check('request:'+field,s.admit(FIX['events'][0],q),'HOLD_EXACT_BINDING')
  for field,value in [('actor','OTHER'),('generated',True),('sha256','0'*64)]:
   e=copy.deepcopy(FIX['events'][0]);e[field]=value
   check('event:'+field,s.admit(e,FIX['requests'][0]),'HOLD_EXACT_BINDING')
  check('malformed_event',s.admit([],FIX['requests'][0]),'HOLD')
  check('malformed_request',s.admit(FIX['events'][0],[]),'HOLD')
  check('nonfinite_request',s.admit(FIX['events'][0],dict(FIX['requests'][0],now=float('nan'))),'HOLD_EXACT_BINDING')
  check('malformed_revoke',s.revoke('SYNTHETIC-ZH',[]),'HOLD')
  check('clock_backwards',s.advance(1699999999),'HOLD_CLOCK')
  check('clock_bool',s.advance(True),'HOLD_CLOCK')
  s=session();s.advance(GR['grants'][0]['expires_at']);check('expiry_boundary',s.admit(FIX['events'][0],FIX['requests'][0]),'HOLD_EXPIRED')
  s=session();check('revoke',s.revoke('SYNTHETIC-ZH',GR['grants'][0]['id']),'REVOKED');check('revoked',stage(s,0),'HOLD_REVOKED')
  s=session();check('foreign_revoke',s.revoke('OTHER',GR['grants'][0]['id']),'HOLD');check('still_valid',stage(s,0),'SYNTHETIC_STAGE_RESERVED')
  check('pause',s.control('SYNTHETIC-ZH','PAUSE'),'PAUSE')
  check('paused_stage',stage(s,1),'HOLD_SESSION')
  check('resume',s.control('SYNTHETIC-ZH','RESUME'),'RESUMED')
  check('resumed_stage',stage(s,1),'SYNTHETIC_STAGE_RESERVED')
  check('third',stage(s,2),'SYNTHETIC_STAGE_RESERVED')
  s.revoke('SYNTHETIC-ZH',GR['grants'][1]['id']);check('revoked_before_projection',s.finish(),'HOLD_REVOKED_OR_UNSUPERVISED')
  s=session()
  for i in range(3):assert stage(s,i)=='SYNTHETIC_STAGE_RESERVED'
  s.advance(GR['environment']['valid_until']);check('expired_before_projection',s.finish(),'HOLD_EXPIRED')
  s=session();check('exit',s.control('SYNTHETIC-ZH','EXIT'),'STOP');check('exit_stage',stage(s,0),'STOP');check('exit_finish',s.finish(),'STOP');check('no_resume_after_exit',s.control('SYNTHETIC-ZH','RESUME'),'HOLD_TERMINAL')
  s=Session(im);check('no_opt_in',s.select('SYNTHETIC-ZH','READING','FORCED'),'HOLD');check('no_listening_substitution',s.select('SYNTHETIC-ZH','LISTENING','VOLUNTARY_OPT_IN'),'HOLD');check('decline',s.select('SYNTHETIC-ZH','READING','DECLINE'),'DEFER');check('declined_stage',stage(s,0),'DEFER')
  out=dict(status='ACTUAL_FIXED_SYNTHETIC_STAGE_ADMISSION_PENDING_REVIEW',fixture_sha256=sha(FP),grant_sha256=sha(GP),prior_result_sha256=sha(RP),cases=cases,total=len(cases),scope='Single trusted in-process session, fixed synthetic controller clock, exact three prior stage events; stages reserve permission for offline whole-chain replay, not actual delivery or authentic observations. No durable replay across process restart, production resolver or real authority. Previous P10 durable evidence separate; no claim joint durable permission.')
  (H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('TEXT_SESSION_CHECKS',len(cases))
 finally:im.close()
if __name__=='__main__':main()
