"""Single-user, six-level candidate learning loop. Reuse reviewed-feedback semantics.
Only explicit reviewed observations can update a caller's ledger. No auto-grading,
no automatic scheduler, no claim of learner competence. All selftest data synthetic."""
import r5_l123_focused_overlay as correction
import argparse,collections,hashlib,json,os,pathlib,tempfile
import r4_learning_loop as core
import r5_l123_application_query_full as lower
P=pathlib.Path
need=core.need; read=core.read; sha=core.sha
SCHEMA='R5_HSK1_6_REVIEWED_PRACTICE_V1'
DAG_PIN='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda'
MODES=core.MODES
def load(root):
 root=P(root)
 for f,h in {'r4_learning_loop.py':'ecc3c56378e2f6d0cc59e439096527f94293dad9539548d09dd071381a01f656','r5_l123_application_query_full.py':'a8dc9b0efbc1af42af2272c0558b0f0beaa47044165c4d1e5dce7cd37344cc32','task-dag-r5.json':DAG_PIN,'r5-l56-task-descriptor-coverage-receipt.json':'94e48b0d54187ccf76b7a922eea7d36a726d8e96e92bb84be059112cb12cde1a'}.items():
  need(sha(root/f)==h,'SOURCE_PIN:'+f)
 cat=correction.apply(lower.load(root))
 legacy=core.load_catalog(root,root/'r4-c4-task25-26-route-delta.json',root/'r4-c4-learning-fixtures-closure.json')
 for i,f in legacy.items():
  need(i not in cat,'FIXTURE_ID');cat[i]=dict(f,level=4,exercise_modality=f['modality'],required_response_mode=f['modality'],scope_notes=[],qualification='NONE')
 for n,h in read(root/'r5-l56-task-descriptor-coverage-receipt.json')['source_files'].items():
  p=root/n;need(sha(p)==h,'SOURCE_PIN:'+n)
  for j,t in enumerate(read(p)['records']):
   for k,f in enumerate(t['fixtures']):
    i=f['id'];d=f['descriptor'];mode=f['modality'];m=f['material_key'];need(i not in cat and f['status']=='AUTHORED_CANDIDATE_NOT_EXECUTED','FIXTURE_ID_OR_STATUS')
    reference=[f['reference_answer']] if f['reference_answer'] is not None else f['rubric']
    mats=[{'material_id':i+'.M','genre':m,'text':t['materials'][m]['text']}] if m else []
    cat[i]={'fixture_id':i,'level':t['level'],'task_ordinal':t['task_ordinal'],'task_member_id':t['task_member_id'],'descriptor_ordinal':d['ordinal'],'descriptor_sha256':d['text_sha256'],'modality':mode,'exercise_modality':mode,'required_response_mode':mode,'title':t['title'],'prompt':f['prompt'],'reference':reference,'boundary':f['negative_boundary'],'evaluation_type':'REVIEWED_POINTS_ONLY','materials':mats,'source_path':n,'source_sha256':h,'json_pointer':f'/records/{j}/fixtures/{k}','scope_notes':['听力为原创脚本，须实际朗读或播放；非教材题及专业资格。'] if mode=='LISTEN' else [],'qualification':'NONE'}
 targets={t['member_id']:t for n in read(root/'task-dag-r5.json')['nodes'] for t in n.get('targets',[])}
 expected={(t['member_id'],d['ordinal']):(int(t['level']),t['ordinal'],d['text_sha256']) for t in targets.values() for d in t['descriptor_locators']}
 seen={}
 for i,f in cat.items():
  key=(f['task_member_id'],f['descriptor_ordinal']);need(key not in seen,'DUPLICATE_DESCRIPTOR')
  seen[key]=(f['level'],f['task_ordinal'],f['descriptor_sha256'])
  need(i==f['fixture_id'] and f['modality'] in MODES and isinstance(f['reference'],list) and f['reference'] and all(isinstance(x,str) and x for x in f['reference']),'REFERENCE')
 need(seen==expected and len(cat)==589,'CATALOG_CLOSURE')
 return cat,core.content_hash(cat)
def fresh(pin):return {'schema':SCHEMA,'catalog_pin':pin,'attempts':[]}
def validate(f,a):
 core.validate(f,a)
 if f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND':
  need(a.get('response_delivery') in ('LIVE_ORAL','ACTUAL_AUDIO'),'ORAL_RESPONSE_EVIDENCE_REQUIRED')
def derive(cat,pin,ledger):
 need(ledger.get('schema')==SCHEMA and ledger.get('catalog_pin')==pin,'STATE_PIN')
 for a in ledger['attempts']:validate(cat[a['fixture_id']],a)
 # Convert only after validating the new catalog and response-mode contract.
 return core.derive(cat,{'schema':'R4_C4_LEARNING_LOOP_V1','catalog_pin':core.PIN,'attempts':ledger['attempts']})
def record(cat,pin,ledger,a):
 derive(cat,pin,ledger);f=cat[a['fixture_id']];validate(f,a)
 for old in ledger['attempts']:
  if old['attempt_id']==a['attempt_id']:
   need(old==a,'CONFLICTING_ATTEMPT_ID');return ledger,core.feedback(f,a)
 new=dict(ledger,attempts=ledger['attempts']+[a]);derive(cat,pin,new)
 return new,core.feedback(f,a)
def recommend(cat,pin,ledger,day,level=None,task=None,mode=None,limit=8):
 need(type(day)is int and day>=0 and type(limit)is int and 1<=limit<=589,'RECOMMEND_ARGUMENTS')
 need(level is None or level in range(1,7),'LEVEL')
 need(mode is None or mode in MODES,'MODE')
 need(not ledger['attempts'] or day>=ledger['attempts'][-1]['day'],'DAY_REGRESSION')
 states=derive(cat,pin,ledger);rows=[]
 for i,f in cat.items():
  if level is not None and f['level']!=level or task is not None and f['task_ordinal']!=task or mode and f['modality']!=mode:continue
  s=states.get(i,core.empty_state());due=s['due_day']
  if due is not None and due>day:continue
  pr=0 if s['status']=='NEEDS_REVIEW' else 1 if due is not None else 2
  rows.append((pr,due if due is not None else day,f['level'],f['task_ordinal'],f['descriptor_ordinal'],i,s))
 rows.sort()
 return [{'fixture_id':i,'level':l,'task':t,'modality':cat[i]['modality'],'reason':('REMEDIATE','DUE_REVIEW','DIAGNOSTIC_FIRST_ATTEMPT')[p],'due_day':s['due_day'],'focus_points':[cat[i]['reference'][j] for j in s['last_missing']]} for p,_,l,t,_,i,s in rows[:limit]]
def view(f,facilitator=False):
 o=core.fixture_view(f,facilitator);o.update(level=f['level'],task_member_id=f['task_member_id'],exercise_modality=f['exercise_modality'],required_response_mode=f['required_response_mode'],scope_notes=f['scope_notes'],qualification='NONE')
 if f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND' and not facilitator:o['note']='由施测者朗读或播放，听后实际口头回应。'
 return o
def summary(cat,pin,ledger):
 st=derive(cat,pin,ledger)
 return {'levels':{str(l):{'available':sum(f['level']==l for f in cat.values()),'reviewed_practice':sum(i in st and f['level']==l for i,f in cat.items()),'needs_review':sum(f['level']==l and st.get(i,{}).get('status')=='NEEDS_REVIEW' for i,f in cat.items())} for l in range(1,7)},'observed_reviewed_attempts':sum(x['attempt_count'] for x in st.values()),'simulated_attempts':sum(a['evidence_kind']=='SIMULATED_TEST' for a in ledger['attempts']),'qualification':'NONE'}
def selftest(cat,pin):
 tests=[]
 def ck(n,x):need(x,n);tests.append(n)
 def attempt(f,i,d,results,sim=True):
  a={'attempt_id':i,'fixture_id':f['fixture_id'],'descriptor_sha256':f['descriptor_sha256'],'day':d,'evidence_kind':'SIMULATED_TEST' if sim else 'OBSERVED_PRACTICE','reviewer_role':'SIMULATED_TEST' if sim else 'SELF_REVIEWER','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':results}
  if f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND':a['response_delivery']='LIVE_ORAL'
  return a
 l=fresh(pin);attempts=[]
 for i,f in enumerate(cat.values()):
  a=attempt(f,'SIM.'+str(i),0,['MET']*len(f['reference']));validate(f,a)
  fb=core.feedback(f,a);need(len(fb['points'])==len(f['reference']),'FEEDBACK_POINTS')
  attempts.append(a)
  need('reference' not in view(f) and (f['modality']!='LISTEN' or not view(f)['materials']) and view(f,True)['reference']==f['reference'],'VIEW_SEPARATION')
 l['attempts']=attempts
 ck('589_simulated_feedback',len(attempts)==589)
 ck('589_learner_facilitator_views',True)
 ck('simulation_isolation',not derive(cat,pin,l) and summary(cat,pin,l)['observed_reviewed_attempts']==0)
 tasks={(f['level'],f['task_ordinal']) for f in cat.values()}
 ck('136_task_routes',len(tasks)==136 and all(recommend(cat,pin,fresh(pin),0,level=k,task=t) for k,t in tasks))
 ck('6_level_filters',all(all(x['level']==k for x in recommend(cat,pin,fresh(pin),0,level=k,limit=589)) for k in range(1,7)))
 ck('4_modality_filters',all(all(x['modality']==m for x in recommend(cat,pin,fresh(pin),0,mode=m,limit=589)) for m in MODES))
 f=next(f for f in cat.values() if f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND')
 a=attempt(f,'TEST.1',0,['NOT_MET']+['MET']*(len(f['reference'])-1),False)
 def reject(n,a,ledger=None):
  try:record(cat,pin,ledger or fresh(pin),a)
  except ValueError as e:ck(n,str(e)==n)
  else:raise AssertionError(n)
 reject('ORAL_RESPONSE_EVIDENCE_REQUIRED',{k:v for k,v in a.items() if k!='response_delivery'})
 reject('MODALITY_EVIDENCE_MISMATCH',dict(a,delivery='READ_TEXT'))
 reject('ATTEMPT_BINDING',dict(a,descriptor_sha256='bad'))
 reject('SIMULATION_ISOLATION',dict(a,reviewer_role='SIMULATED_TEST'))
 l,fb=record(cat,pin,fresh(pin),a);fid=f['fixture_id']
 ck('review_feedback',fb['points'][0]['review']=='NOT_MET' and derive(cat,pin,l)[fid]['due_day']==1)
 ck('due_remediation',recommend(cat,pin,l,1)[0]['fixture_id']==fid)
 b=attempt(f,'TEST.2',1,['MET']*len(f['reference']),False);l,_=record(cat,pin,l,b)
 ck('review_interval',derive(cat,pin,l)[fid]['due_day']==4)
 l2,_=record(cat,pin,l,b);ck('idempotence',l2==l)
 reject('CONFLICTING_ATTEMPT_ID',dict(b,point_results=['PARTIAL']*len(f['reference'])),l)
 early=attempt(f,'TEST.EARLY',2,['MET']*len(f['reference']),False);l,_=record(cat,pin,l,early)
 ck('early_review_no_inflation',derive(cat,pin,l)[fid]['streak']==1 and derive(cat,pin,l)[fid]['due_day']==4)
 un=attempt(f,'TEST.UN',3,['UNASSESSED']*len(f['reference']),False);l2,_=record(cat,pin,l,un)
 ck('unassessed_no_progress',derive(cat,pin,l2)==derive(cat,pin,l))
 try:derive(cat,pin,dict(l,catalog_pin='bad'))
 except ValueError as e:ck('catalog_state_binding',str(e)=='STATE_PIN')
 else:raise AssertionError('STATE_PIN')
 ck('no_qualification',summary(cat,pin,l2)['qualification']=='NONE')
 return {'status':'PASS_SIX_LEVEL_SIMULATED_REVIEW_LOOP','catalog_pin':pin,'fixtures':589,'tasks':136,'level_counts':{str(k):sum(f['level']==k for f in cat.values()) for k in range(1,7)},'tests':tests,'simulated_feedback_count':589,'real_learner_attempts':0,'observed_branch_test_only':True,'new_canonical_records':0,'qualification':'NONE','methodology':'M09.5: 复用统一反馈语义，跨级任务按成员身份绑定；听说混合响应独立证据、模拟隔离、分级复习和准确目录版本绑定。','limitations':['候选练习与人工或自评输入，非自动评分或实际能力资格。','实际音频、图片及独立专业资格缺口仍保留；角色视图不是访问控制。','单用户CLI，非多写者存储；未安排后台任务。']}
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','recommend','fixture','record','summary']);p.add_argument('--state',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--level',type=int,choices=range(1,7));p.add_argument('--task',type=int);p.add_argument('--mode',choices=MODES);p.add_argument('--fixture');p.add_argument('--facilitator',action='store_true');p.add_argument('--attempt',type=P);p.add_argument('--limit',type=int,default=8);a=p.parse_args()
 cat,pin=load(a.root);ledger=read(a.state) if a.state and a.state.exists() else fresh(pin)
 if a.command=='selftest':out=selftest(cat,pin)
 elif a.command=='recommend':out=recommend(cat,pin,ledger,a.day,a.level,a.task,a.mode,a.limit)
 elif a.command=='fixture':out=view(cat[a.fixture],a.facilitator)
 elif a.command=='summary':out=summary(cat,pin,ledger)
 else:
  need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED');updated,out=record(cat,pin,ledger,read(a.attempt))
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
   json.dump(updated,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
  os.replace(name,a.state)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
