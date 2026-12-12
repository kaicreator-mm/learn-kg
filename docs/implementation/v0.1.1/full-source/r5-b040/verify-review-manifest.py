"""Data-driven regression for a successor review manifest, without copying runtime."""
import pathlib,json,sys,tempfile,hashlib
P=pathlib.Path;root=P(sys.argv[1]).resolve();before_path=P(sys.argv[2]).resolve();after_path=P(sys.argv[3]).resolve()
sys.path.insert(0,str(root/'r5-b038'));import r5_review_overlay_engine as engine
assert hashlib.sha256((root/'r5-b038/r5_review_overlay_engine.py').read_bytes()).hexdigest()=='1803d506aaf17f42c9d704d8711065362c3420b50cfbd136be11414a0aabbf8c'
prior,old,cat,pin=engine.load(root,after_path)
_,_,before,bpin=engine.load(root,before_path)
m=old.read(after_path);b=old.read(before_path)
assert m['base_catalog_pin']==b['base_catalog_pin'] and m['overlays'][:-1]==b['overlays']
delta=old.read(root/m['overlays'][-1]['path'])['records']
changed={i for i in cat if cat[i]!=before[i]}
assert changed=={r['fixture_id'] for r in delta} and len(cat)==len(before)==589
assert all(cat[i]==before[i] for i in before if i not in changed)
assert all(all(cat[i][k]==before[i][k] for k in ('task_member_id','descriptor_ordinal','descriptor_sha256','source_sha256','modality')) for i in cat)
focused={i:f for i,f in cat.items() if 'review_actions' in f}
oldfocused={i:f for i,f in before.items() if 'review_actions' in f}
assert set(focused)==set(oldfocused)|changed and not set(oldfocused)&changed
assert len(focused)==len(oldfocused)+len(delta)
inherited=old.selftest(cat,pin)
for i,f in focused.items():
 n=len(f['reference']);learner=old.view(f);fac=old.view(f,True)
 assert 'reference' not in learner and 'review_actions' not in learner and fac['reference']==f['reference']
 if f['modality']=='LISTEN':assert not learner['materials']
 a={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(n-1)}
 l,fb=prior.record(old,cat,pin,old.fresh(pin),a)
 assert not old.derive(cat,pin,l) and fb['points'][0]['next_action']==f['review_actions'][0] and len(fb['points'])==n
 # Synthetic observed-branch test only, no persisted learner ledger.
 a=dict(a,attempt_id='TEST.'+i,evidence_kind='OBSERVED_PRACTICE',reviewer_role='SELF_REVIEWER')
 l,_=prior.record(old,cat,pin,old.fresh(pin),a)
 r=prior.recommend(old,cat,pin,l,1,level=f['level'],task=f['task_ordinal'],mode=f['modality'])
 assert r[0]['fixture_id']==i and r[0]['remediation_actions']==[f['review_actions'][0]]
 assert old.summary(cat,pin,l)['observed_reviewed_attempts']==1
for bad in (list(reversed(m['overlays'])),m['overlays']+[m['overlays'][-1]],m['overlays'][1:]):
 with tempfile.TemporaryDirectory() as td:
  p=P(td)/'bad.json';p.write_text(json.dumps(dict(m,overlays=bad)))
  try:engine.load(root,p)
  except AssertionError:pass
  else:raise AssertionError('invalid overlay chain')
try:old.derive(cat,pin,old.fresh(bpin))
except ValueError as e:assert str(e)=='STATE_PIN'
else:raise AssertionError('stale ledger')
for r in delta:
 f=cat[r['fixture_id']]
 if 'material_replacement' in r:assert f['materials'][0]['text']==r['material_replacement']['new_text']
 if 'prompt_replacement' in r:assert f['prompt']==r['prompt_replacement']['new_prompt']
print(json.dumps({'status':'PASS_ORDERED_SUCCESSOR_AND_CUMULATIVE_REVIEW','catalog_pin':pin,'prior_catalog_pin':bpin,'fixtures':len(cat),'tasks':136,'updated_fixtures':len(changed),'unchanged_fixtures':len(cat)-len(changed),'cumulative_focused_fixtures':len(focused),'cumulative_points':sum(len(f['reference']) for f in focused.values()),'new_points':sum(len(r['points']) for r in delta),'focused_feedback_and_remediation_tests':len(focused),'inherited_tests':inherited['tests'],'real_ordered_overlays':len(m['overlays']),'invalid_order_duplicate_missing_parent_rejected':3,'stale_catalog_rejected':True,'actual_learner_attempts':0,'qualification':'NONE'},ensure_ascii=False,indent=2))
