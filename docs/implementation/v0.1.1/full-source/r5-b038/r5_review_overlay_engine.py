"""Reusable ordered, exact-pinned review overlay loader; immutable V4 base."""
import argparse,json,pathlib,sys,tempfile,os
P=pathlib.Path;HERE=P(__file__).resolve().parent
BASE_SHA='6f8a35d0d93f4283b2929a8016e885b7a8ee6bf3d28565044e26d1a2394a8678'
def load(root,manifest_path=None):
 root=P(root).resolve();sys.path.insert(0,str(root/'r5-b037'))
 import r5_learning_loop_v4 as base
 prior,old,cat,pin=base.load(root)
 assert old.sha(root/'r5-b037/r5_learning_loop_v4.py')==BASE_SHA
 manifest=old.read(manifest_path or HERE/'review-overlay-manifest.json')
 assert manifest['base_catalog_pin']==pin
 for x in manifest['overlays']:
  p=(root/x['path']).resolve();assert p.is_relative_to(root) and old.sha(p)==x['sha256']
  d=old.read(p);assert d['parent_catalog_pin']==pin
  assert len(d['records'])==x['records']
  for r in d['records']:
   i=r['fixture_id'];f=cat[i]
   assert old.core.content_hash(f)==r['prior_fixture_sha256'] and 'review_actions' not in f
   assert all(f[k]==r[k] for k in ('task_member_id','descriptor_ordinal','descriptor_sha256','source_sha256','modality','level','task_ordinal'))
   assert len(r['points'])==len(r['actions']) and r['points']
   f=dict(f,reference=r['points'],review_actions=r['actions'],review_overlay_sha256=x['sha256'])
   if 'material_replacement' in r:
    z=r['material_replacement'];assert f['materials'][0]['text']==z['prior_text'];f['materials']=[dict(f['materials'][0],text=z['new_text'])]
   if 'prompt_replacement' in r:
    z=r['prompt_replacement'];assert f['prompt']==z['prior_prompt'];f['prompt']=z['new_prompt']
   cat[i]=f
  pin=old.core.content_hash(cat)
  assert pin==x['result_catalog_pin']
 return prior,old,cat,pin
def selftest(root):
 prior,old,cat,pin=load(root)
 import r5_learning_loop_v4 as base
 _,_,before,bpin=base.load(root)
 changed={i for i in cat if cat[i]!=before[i]}
 assert len(changed)==32 and len(cat)==589 and pin!=bpin
 assert all(cat[i]==before[i] for i in cat if i not in changed)
 assert {(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in cat.values()}=={(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in before.values()}
 focused={i:f for i,f in cat.items() if 'review_actions' in f}
 assert len(focused)==90 and sum(len(f['reference']) for f in focused.values())==276
 inherited=old.selftest(cat,pin)
 for i,f in focused.items():
  n=len(f['reference']);learner=old.view(f);fac=old.view(f,True)
  assert 'reference' not in learner and 'review_actions' not in learner and fac['reference']==f['reference']
  if f['modality']=='LISTEN':assert not learner['materials']
  a={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(n-1)}
  l,fb=prior.record(old,cat,pin,old.fresh(pin),a)
  assert not old.derive(cat,pin,l) and fb['points'][0]['next_action']==f['review_actions'][0]
  assert len(fb['points'])==n
  a=dict(a,attempt_id='TEST.'+i,evidence_kind='OBSERVED_PRACTICE',reviewer_role='SELF_REVIEWER')
  l,_=prior.record(old,cat,pin,old.fresh(pin),a)
  r=prior.recommend(old,cat,pin,l,1,level=f['level'],task=f['task_ordinal'],mode=f['modality'])
  assert r[0]['fixture_id']==i and r[0]['remediation_actions']==[f['review_actions'][0]]
  assert old.summary(cat,pin,l)['observed_reviewed_attempts']==1
 try:old.derive(cat,pin,old.fresh(bpin))
 except ValueError as e:assert str(e)=='STATE_PIN'
 else:raise AssertionError('stale ledger')
 # Duplicate manifest entry must fail the parent identity before applying a second time.
 m=old.read(HERE/'review-overlay-manifest.json');m['overlays'].append(m['overlays'][0])
 with tempfile.TemporaryDirectory() as td:
  p=P(td)/'bad.json';p.write_text(json.dumps(m))
  try:load(root,p)
  except AssertionError:pass
  else:raise AssertionError('duplicate overlay admitted')
 return {'status':'PASS_DATA_DRIVEN_CUMULATIVE_REVIEW','catalog_pin':pin,'prior_catalog_pin':bpin,'fixtures':589,'tasks':136,'updated_fixtures':32,'unchanged_from_v4':557,'cumulative_focused_fixtures':90,'cumulative_points':276,'new_points':100,'focused_feedback_and_remediation_tests':90,'inherited_tests':inherited['tests'],'duplicate_overlay_rejected':True,'stale_catalog_rejected':True,'actual_learner_attempts':0,'qualification':'NONE'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','recommend','fixture','record','summary']);p.add_argument('--state',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--level',type=int,choices=range(1,7));p.add_argument('--task',type=int);p.add_argument('--mode',choices=('LISTEN','SPEAK','READ','WRITE'));p.add_argument('--fixture');p.add_argument('--facilitator',action='store_true');p.add_argument('--attempt',type=P);p.add_argument('--limit',type=int,default=8);a=p.parse_args()
 prior,old,cat,pin=load(a.root);l=old.read(a.state) if a.state and a.state.exists() else old.fresh(pin)
 if a.command=='selftest':out=selftest(a.root)
 elif a.command=='recommend':out=prior.recommend(old,cat,pin,l,a.day,a.level,a.task,a.mode,a.limit)
 elif a.command=='fixture':out=old.view(cat[a.fixture],a.facilitator)
 elif a.command=='summary':out=old.summary(cat,pin,l)
 else:
  old.need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED');new,out=prior.record(old,cat,pin,l,old.read(a.attempt))
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
   json.dump(new,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
  os.replace(name,a.state)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
