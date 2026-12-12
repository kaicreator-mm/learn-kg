"""Unified manual learning review consumer of frozen exact fixture catalog."""
import pathlib,json,argparse,tempfile,os
import r5_learning_loop_v2 as old
import r5_learning_loop_v3 as feedback
P=pathlib.Path;R=P(__file__).resolve().parent
def load():
 m=old.read(R/'catalog.json');c=old.read(R/'fixtures.json');p=m['catalog_pin']
 assert p=='797c9f1974d85f01cf82f072d8d6236ffce84084683c4075bf14a24af2a415c0' and old.core.content_hash(c)==p and len(c)==589
 return c,p
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','fixture','recommend','record']);p.add_argument('--fixture');p.add_argument('--facilitator',action='store_true');p.add_argument('--state',type=P);p.add_argument('--attempt',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--level',type=int,choices=range(1,7));p.add_argument('--task',type=int);p.add_argument('--mode',choices=old.MODES);a=p.parse_args()
 c,pin=load();l=old.read(a.state) if a.state and a.state.exists() else old.fresh(pin)
 if a.command=='selftest':
  result=old.selftest(c,pin)
  n=0
  for i,f in c.items():
   if 'review_actions' not in f:continue
   a1={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(len(f['reference'])-1)}
   state,fb=feedback.record(old,c,pin,old.fresh(pin),a1)
   assert not old.derive(c,pin,state) and fb['points'][0]['next_action']==f['review_actions'][0]
   n+=1
  assert n==206
  out={'status':'PASS_FULL_CATALOG_MANUAL_REVIEW','fixtures':589,'focused_feedback_checks':n,'inherited_tests':result['tests'],'actual_learner_attempts':0}
 elif a.command=='summary':out=old.summary(c,pin,l)
 elif a.command=='fixture':out=old.view(c[a.fixture],a.facilitator)
 elif a.command=='recommend':out=feedback.recommend(old,c,pin,l,a.day,level=a.level,task=a.task,mode=a.mode)
 else:
  old.need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED');new,out=feedback.record(old,c,pin,l,old.read(a.attempt))
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
   json.dump(new,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
  os.replace(name,a.state)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
