"""Task-specific reviewed feedback overlay on immutable V2; human judgments only."""
import argparse,collections,json,pathlib,sys,tempfile,os,copy
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='fba6de46e7b1de049fcb944b409cb4271f9ecc99823f69a9405261d31358c7dd'
def load(root):
 root=P(root).resolve();sys.path.insert(0,str(root))
 import r5_learning_loop_v2 as old
 assert old.sha(root/'r5_learning_loop_v2.py')=='a4d9b018636169ff9e3e4ff6edab3b3425ab901d6031a71fcb85d42a5000f95c'
 cat,pin=old.load(root);p=HERE/'focused-rubrics.json';assert old.sha(p)==PIN
 d=old.read(p);assert d['parent_catalog_pin']==pin and len(d['records'])==26
 for x in d['records']:
  i=x['fixture_id'];f=cat[i];assert old.core.content_hash(f)==x['prior_fixture_sha256']
  assert all(f[k]==x[k] for k in ('task_member_id','descriptor_ordinal','descriptor_sha256','source_sha256','modality','level','task_ordinal'))
  f=dict(f,reference=x['points'],review_actions=x['actions'],review_overlay_sha256=PIN)
  if 'material_replacement' in x:
   z=x['material_replacement'];assert f['materials'][0]['text']==z['prior_text']
   f['materials']=[dict(f['materials'][0],text=z['new_text'])]
  if 'prompt_replacement' in x:
   z=x['prompt_replacement'];assert f['prompt']==z['prior_prompt'];f['prompt']=z['new_prompt']
  cat[i]=f
 return old,cat,old.core.content_hash(cat)
def feedback(old,f,a):
 fb=old.core.feedback(f,a)
 if 'review_actions' in f:
  for j,p in enumerate(fb['points']):
   p['point_id']=f['fixture_id']+'.RP'+str(j+1)
   if p['review'] in ('PARTIAL','NOT_MET'):p['next_action']=f['review_actions'][j]
 return fb
def record(old,cat,pin,ledger,a):
 new,_=old.record(cat,pin,ledger,a)
 return new,feedback(old,cat[a['fixture_id']],a)
def recommend(old,cat,pin,ledger,day,level=None,task=None,mode=None,limit=8):
 rows=old.recommend(cat,pin,ledger,day,level,task,mode,limit)
 states=old.derive(cat,pin,ledger)
 for r in rows:
  i=r['fixture_id'];f=cat[i]
  if 'review_actions' in f:r['remediation_actions']=[f['review_actions'][j] for j in states.get(i,{}).get('last_missing',[])]
 return rows
def selftest(root):
 old,cat,pin=load(root);base,bpin=old.load(root)
 changed={i for i in cat if cat[i]!=base[i]}
 assert len(changed)==26 and len(cat)==589 and pin!=bpin
 assert all(cat[i]==base[i] for i in cat if i not in changed)
 assert {(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in cat.values()}=={(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in base.values()}
 assert len(cat['R5.L5.T03.D01']['materials'])==1 and '预计下午到达' in cat['R5.L5.T03.D01']['materials'][0]['text']
 inherited=old.selftest(cat,pin)
 tests=[];points=0
 def ck(name,x):assert x,name;tests.append(name)
 def reject(name,fn):
  try:fn()
  except ValueError as e:ck(name,str(e)==name)
  else:raise AssertionError(name)
 for i in sorted(changed):
  f=cat[i];n=len(f['reference']);points+=n
  learner=old.view(f);fac=old.view(f,True)
  assert 'reference' not in learner and 'review_actions' not in learner and fac['reference']==f['reference']
  if f['modality']=='LISTEN':assert not learner['materials']
  a={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(n-1)}
  l,fb=record(old,cat,pin,old.fresh(pin),a)
  assert not old.derive(cat,pin,l) and fb['points'][0]['next_action']==f['review_actions'][0]
  assert len(fb['points'])==n and len({p['point_id'] for p in fb['points']})==n
  # Observed-branch behavior is tested in memory with fabricated test fixtures only;
  # no actual learner state or evidence is written.
  a=dict(a,attempt_id='TEST.'+i,evidence_kind='OBSERVED_PRACTICE',reviewer_role='SELF_REVIEWER')
  l,fb=record(old,cat,pin,old.fresh(pin),a)
  r=recommend(old,cat,pin,l,1,level=f['level'],task=f['task_ordinal'],mode=f['modality'])
  assert r[0]['fixture_id']==i and r[0]['remediation_actions']==[f['review_actions'][0]]
  assert old.summary(cat,pin,l)['observed_reviewed_attempts']==1
 ck('26_task_feedback_and_remediation',len(changed)==26 and points==81)
 reject('STATE_PIN',lambda:old.derive(cat,pin,old.fresh(bpin)))
 f=cat['R5.L5.T03.D01'];a=dict(a,fixture_id=f['fixture_id'],descriptor_sha256=f['descriptor_sha256'],delivery='LIVE_READ_ALOUD',point_results=['MET'])
 reject('POINT_RESULTS',lambda:record(old,cat,pin,old.fresh(pin),a))
 ck('old_catalog_563_unchanged',len(cat)-len(changed)==563)
 return {'status':'PASS_FOCUSED_REVIEW_LOOP','catalog_pin':pin,'prior_catalog_pin':bpin,'fixtures':589,'tasks':136,'updated_fixtures':26,'unchanged_fixtures':563,'task_specific_points':points,'inherited_tests':inherited['tests'],'focused_tests':tests,'actual_learner_attempts':0,'qualification':'NONE','limits':['26 authored review-point sets only; actual human judgments required.','No automatic old-ledger migration: changed reference point semantics require new version or explicit future migration.']}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','recommend','fixture','record','summary']);p.add_argument('--state',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--level',type=int,choices=range(1,7));p.add_argument('--task',type=int);p.add_argument('--mode',choices=('LISTEN','SPEAK','READ','WRITE'));p.add_argument('--fixture');p.add_argument('--facilitator',action='store_true');p.add_argument('--attempt',type=P);p.add_argument('--limit',type=int,default=8);a=p.parse_args()
 old,cat,pin=load(a.root);l=old.read(a.state) if a.state and a.state.exists() else old.fresh(pin)
 if a.command=='selftest':out=selftest(a.root)
 elif a.command=='recommend':out=recommend(old,cat,pin,l,a.day,a.level,a.task,a.mode,a.limit)
 elif a.command=='fixture':out=old.view(cat[a.fixture],a.facilitator)
 elif a.command=='summary':out=old.summary(cat,pin,l)
 else:
  old.need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED');new,out=record(old,cat,pin,l,old.read(a.attempt))
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
   json.dump(new,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
  os.replace(name,a.state)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
