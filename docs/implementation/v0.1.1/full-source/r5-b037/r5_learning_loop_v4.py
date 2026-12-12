"""Cumulative focused review overlay; reuse V3 feedback, V2 ledger, immutable source identities."""
import argparse,json,pathlib,sys,tempfile,os
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='ad9f93638faaf0ffb928787e8d43ab9875f590386974f46f8fcdcff231843e6b'
def load(root):
 root=P(root).resolve();sys.path.insert(0,str(root/'r5-b036'))
 import r5_learning_loop_v3 as prior
 old,cat,pin=prior.load(root)
 assert old.sha(root/'r5-b036/r5_learning_loop_v3.py')=='c2c9b93577ba5d2d5879201a9aebe9fa118f468cf962a36a02eadcf300e3d772'
 p=HERE/'focused-rubrics02.json';assert old.sha(p)==PIN
 d=old.read(p);assert d['parent_catalog_pin']==pin and len(d['records'])==32
 for x in d['records']:
  i=x['fixture_id'];f=cat[i];assert old.core.content_hash(f)==x['prior_fixture_sha256'] and 'review_actions' not in f
  assert all(f[k]==x[k] for k in ('task_member_id','descriptor_ordinal','descriptor_sha256','source_sha256','modality','level','task_ordinal'))
  f=dict(f,reference=x['points'],review_actions=x['actions'],review_overlay_sha256=PIN)
  if 'material_replacement' in x:
   z=x['material_replacement'];assert f['materials'][0]['text']==z['prior_text'];f['materials']=[dict(f['materials'][0],text=z['new_text'])]
  if 'prompt_replacement' in x:
   z=x['prompt_replacement'];assert f['prompt']==z['prior_prompt'];f['prompt']=z['new_prompt']
  cat[i]=f
 return prior,old,cat,old.core.content_hash(cat)
def selftest(root):
 prior,old,cat,pin=load(root);_,base,bpin=prior.load(root)
 changed={i for i in cat if cat[i]!=base[i]}
 assert len(changed)==32 and len(cat)==589 and pin!=bpin
 assert all(cat[i]==base[i] for i in cat if i not in changed)
 assert {(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in cat.values()}=={(f['task_member_id'],f['descriptor_ordinal'],f['descriptor_sha256']) for f in base.values()}
 focused={i:f for i,f in cat.items() if 'review_actions' in f}
 assert len(focused)==58 and sum(len(f['reference']) for f in focused.values())==176
 assert '维护时间尚待确认' in cat['R5.L5.T07.D01']['materials'][0]['text']
 assert '正式公告' in cat['R5.L6.T07.D01']['materials'][0]['text'] and '尚在策划' in cat['R5.L6.T07.D01']['materials'][0]['text']
 inherited=old.selftest(cat,pin)
 for i,f in focused.items():
  n=len(f['reference']);learner=old.view(f);fac=old.view(f,True)
  assert 'reference' not in learner and 'review_actions' not in learner and fac['reference']==f['reference']
  if f['modality']=='LISTEN':assert not learner['materials']
  a={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(n-1)}
  l,fb=prior.record(old,cat,pin,old.fresh(pin),a)
  assert not old.derive(cat,pin,l) and fb['points'][0]['next_action']==f['review_actions'][0]
  assert len(fb['points'])==n and len({p['point_id'] for p in fb['points']})==n
  # Exercise the observed branch in memory only, using explicitly synthetic test evidence.
  a=dict(a,attempt_id='TEST.'+i,evidence_kind='OBSERVED_PRACTICE',reviewer_role='SELF_REVIEWER')
  l,_=prior.record(old,cat,pin,old.fresh(pin),a)
  r=prior.recommend(old,cat,pin,l,1,level=f['level'],task=f['task_ordinal'],mode=f['modality'])
  assert r[0]['fixture_id']==i and r[0]['remediation_actions']==[f['review_actions'][0]]
  assert old.summary(cat,pin,l)['observed_reviewed_attempts']==1
 for oldpin in (bpin,'5e3a74d3d582d2fe67ef99051a46b4440f3a501906dd381e52418d6c4555f385'):
  try:old.derive(cat,pin,old.fresh(oldpin))
  except ValueError as e:assert str(e)=='STATE_PIN'
  else:raise AssertionError('stale catalog admitted')
 f=cat['R5.L5.T07.D01'];a=dict(a,fixture_id=f['fixture_id'],descriptor_sha256=f['descriptor_sha256'],delivery='LIVE_READ_ALOUD',point_results=['MET'])
 try:prior.record(old,cat,pin,old.fresh(pin),a)
 except ValueError as e:assert str(e)=='POINT_RESULTS'
 else:raise AssertionError('invalid points admitted')
 return {'status':'PASS_CUMULATIVE_FOCUSED_REVIEW_LOOP','catalog_pin':pin,'prior_catalog_pin':bpin,'fixtures':589,'tasks':136,'updated_fixtures':32,'unchanged_from_v3':557,'cumulative_focused_fixtures':58,'cumulative_points':176,'new_points':95,'focused_feedback_and_remediation_tests':58,'inherited_tests':inherited['tests'],'stale_catalog_rejections':2,'wrong_point_count_rejected':True,'actual_learner_attempts':0,'qualification':'NONE','limits':['人工或自评输入，非自动评分或真实学习效果。','旧账本保持原目录绑定，不自动迁移。']}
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
