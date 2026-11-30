"""Actual binding preflight and input-only prospective fixtures; no target or expected outputs."""
import json,sys,importlib.util,copy
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2];sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def pin(p,ptr=None):
 p=ROOT/p;v=dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 if ptr is not None:
  a=load(p)
  for k in ptr.split('/')[1:]:a=a[int(k)] if type(a)is list else a[k]
  v.update(pointer=ptr,value_sha256=dig(a))
 return v
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
x=load(D/'g03-d2-applicability/claim-crosswalk.json');p=load(D/'g03-scope-adjudication/adjudication-input.json');cs={key(c['ref']):c for c in p['claim_rows']}
tasks={t['id']:t for t in load(D/'task-dag.json')['tasks']}
owners=['P05','P06','P07','P08']
s=mod('p058_dur',D/'v01-durable-cq/run.py');im=s.imp()
try:
 shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
 g=RestrictedAdmission(im,D/'g03-scope-adjudication/adjudication-input.json',D/'g03-r01-r05-source-rebuild/results.json')
 mf=D/'g03-r05-admission/admission-manifest.json';assert g.bind_manifest(mf,sha(mf))=='BOUND_RESTRICTED_RESEARCH_ONLY'
 comps=[]
 for o in owners:
  k=('learning-process','0.1.0-process-candidate-4',o,'CompositionSpec',o+'.COMPOSITION');v=g.records[k];assert v['effect']=='CANDIDATE_DECISION_ONLY'
  rr=ROOT/tasks[o]['current_receipt'];rec=load(rr)
  for t in rec['output']:assert sha(ROOT/t['path'])==t['sha256']
  for inp in rec['input']:
   old=load(ROOT/tasks[inp['task_id']]['current_receipt']);assert inp['receipt_id']==old['receipt_id'] and inp['content_digest']==old['content_digest']
  es=[]
  for a,ptr,b,role in g.edges:
   if a!=k:continue
   z=g.records[b];c=cs.get(b)
   es.append(dict(pointer=ptr,target=ref(b),raw_sha256=dig(z),sql_sha256=dig(load_record(im,ref(b))),status=z['status'],role=role,excluded=b in g.excluded,tainted=b in g.tainted,prior_route=c['proposed_review_route'] if c else None,conditions=c['conditions'] if c else z.get('conditions'),negative=c['negative_boundary'] if c else z.get('negative_boundary'),active_premise='NOT_GRANTED'))
  comps.append(dict(owner=o,ref=ref(k),raw_sha256=dig(v),sql_sha256=dig(load_record(im,ref(k))),manifest_sha256=g.manifests[k[:2]],receipt=pin(tasks[o]['current_receipt']),content_digest=rec['content_digest'],edges=es,original_requirements=[v for v in load(D/'g03-delivery-replan/process-worklist.json')['process'] if v['owner']==o]))
 assert sum(len(c['original_requirements']) for c in comps)==16
finally:im.close()
# Independently open each existing subject route in separate in-memory imports; never load unrelated subject.
rp=mod('p058_rp',D/'v01-current-projection/replay.py')
from tools.knowledge_import.importer import ManifestPin
catalog={(z['package_id'],z['version']):ManifestPin(z['path'],z['sha256']) for z in load(D/'v01-current-projection/catalog.json')['entries']}
ep=ROOT/'knowledge/v0.1.0/foundation-r3/relation-types.json';ep=ManifestPin(ep.relative_to(ROOT).as_posix(),sha(ep))
subjects={}
for domain,k,o,tid in [('ZH',rp.H,'H06','H06.CONFIRM.TASK'),('MATH',rp.MATH_KEY,'M01','M01.TASK.COMPARE')]:
 im=rp.SubjectImporter(ROOT,mode='research',catalog=catalog,extension=ep)
 try:
  for kk in (rp.P,k):im._load(kk,set())
  links={kk:im._validate_refs(kk) for kk in im.packages}
  for kk,ls in links.items():im._materialize(kk,ls)
  rr=rp.ref(k,o,'TaskSpec',tid);t=load_record(im,rr)
  assert (rp.MATH_KEY if domain=='ZH' else rp.H) not in im.connections
  assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
  subjects[domain]=dict(task_ref=rr,task_sql_sha256=dig(t),construct_ref=t['construct_ref'],observation_ref=t['observation_refs'][0],construct_sql_sha256=dig(load_record(im,t['construct_ref'])),observation_sql_sha256=dig(load_record(im,t['observation_refs'][0])),scoring_spec=t['scoring_spec'],opened=[list(k) for k in sorted(im.connections)],rights='HOLD',task_version='T1',scoring_version='S1',version_scope='PROVISIONAL_FIXTURE_VERSIONS_NOT_REGISTERED')
 finally:im.close()
# Reuse exact prior accepted finite results, never expected values for new target.
fp='knowledge/v0.1.0/trace-adaptation-resources-r1/finite-fixtures.json';fr='knowledge/v0.1.0/trace-adaptation-resources-r1/finite-results.json'
fs=load(ROOT/fp);rs=load(ROOT/fr)['results'];ids={f'TR-F{i:02}' for i in [1,2,3,4,5,6,7,9,10,11,12,13,14,15,16,17,18,33,34,35,36,37,38,39,43,44,45,46,47,48]}
reuse=[]
for i,f in enumerate(fs):
 if f['id'] in ids:
  j=next(j for j,r in enumerate(rs) if r['id']==f['id']);assert dig(f['expected'])==dig(rs[j]['actual'])
  reuse.append(dict(id=f['id'],fixture=pin(fp,'/'+str(i)),result=pin(fr,'/results/'+str(j))))
assert len(reuse)==len(ids)
prior=[]
for path,names in [('docs/implementation/g03-r07-text-session/results.json',['actual_projection_and_scores','no_listening_substitution','event:generated','decline','no_opt_in']),('docs/implementation/g03-r07-durable/results.json',['fresh_process_duplicate','fresh_process_restore','exit_finish','expired_finish','revoked_finish','concurrent_cas','before_projection:no_retry'])]:
 for i,r in enumerate(load(ROOT/path)['cases']):
  if r['id'] in names:prior.append(dict(id=r['id'],result=pin(path,'/cases/'+str(i))))
assert len(prior)==12
save('bindings.json',dict(status='ACTUAL_INPUT_BINDINGS_NOT_TARGET_IMPLEMENTATION',prior_review=7267685022,compositions=comps,subjects=subjects,prior_finite=reuse,prior_text_durable=prior,gate_manifest=pin('docs/implementation/g03-r05-admission/admission-manifest.json'),approval=False))
# New bounded input-only cases. Fixed fixture choices are not learner histories.
cases=[]
def add(group,id,x):
 cases.append(dict(group=group,id=id,input=x,input_sha256=dig(x)))
def changed(x,**kw):return dict(copy.deepcopy(x),**kw)
def base(domain):
 b=subjects[domain]
 return dict(domain=domain,task_ref=b['task_ref'],task_sql_sha256=b['task_sql_sha256'],construct_ref=b['construct_ref'],observation_ref=b['observation_ref'],task_version='T1',score_version='S1',actor='SYNTHETIC-'+domain,session='FIXTURE-'+domain,goal_confirmed=True,permission='SYNTHETIC_STIPULATED',choice='CONTINUE',resource='TEXT_AVAILABLE',budget_seconds=60,real_authority='UNBOUND')
for domain in subjects:
 b=base(domain)
 p5=changed(b,operation='P05',model='K10.HLR.FIXED',half_life=2,model_unit='DAY',event_unit='DAY',last_observed=100,available_at=100,now=104,item='ITEM-A',last_item='ITEM-A',assistance=False,costs={'retrieve':15,'feedback':10,'retest':20},requested='RETRIEVE',prediction_target='ITEM_RECALL_ONLY')
 add('P05',domain+':schedule',p5)
 for k,v in [('half_life',0),('now',99),('event_unit','HOUR'),('available_at',105),('last_item','ITEM-B'),('model','LEARNED_PERSONAL'),('assistance',True),('budget_seconds',44),('costs',{'retrieve':15,'feedback':None,'retest':20}),('choice','EXIT'),('resource','UNAVAILABLE'),('goal_confirmed',None),('prediction_target','GENERAL_MASTERY'),('requested','TRANSFER')]:add('P05',domain+':'+k,changed(p5,**{k:v}))
 p6=changed(b,operation='P06',initial={'id':'E1','at':101,'variant':'V1','response':'WRONG','hint_used':False,'generated':False},diagnostic={'hypotheses':['RULE','INSTRUCTION'],'discriminator':None,'supported':None},feedback={'target':'RULE','answer_exposed':False,'cost':10},retest={'id':'E2','at':103,'variant':'V2','response':'CORRECT','hint_used':False,'generated':False,'construct_ref':b['construct_ref']},initial_cost=15,retest_cost=20)
 add('P06',domain+':ambiguous',p6)
 pp=changed(p6,diagnostic={'hypotheses':['RULE','INSTRUCTION'],'discriminator':'FIXTURE_RULE_CHECK','supported':'RULE'})
 add('P06',domain+':discriminated',pp)
 for field,change in [('initial',{'response':None}),('initial',{'hint_used':True}),('initial',{'generated':True}),('diagnostic',{'supported':'OTHER'}),('feedback',{'answer_exposed':True}),('feedback',{'target':'OTHER'}),('retest',{'id':'E1'}),('retest',{'variant':'V1'}),('retest',{'at':100}),('retest',{'hint_used':True}),('retest',{'generated':True}),('retest',{'construct_ref':subjects['MATH' if domain=='ZH' else 'ZH']['construct_ref']})]:
  add('P06',domain+':'+field+':'+next(iter(change)),changed(pp,**{field:changed(pp[field],**change)}))
 add('P06',domain+':budget',changed(pp,budget_seconds=44))
 p7=changed(b,operation='P07',progress={'completed':2,'planned':4},gap={'status':'UNKNOWN','evidence':None},preference='SHORT_SESSION',challenge='ADJUST_REQUESTED',rest_requested=False,support_requested=False)
 add('P07',domain+':adjust',p7)
 for k,v in [('choice','EXIT'),('choice','DECLINE'),('choice','PAUSE'),('rest_requested',True),('support_requested',True),('resource','UNAVAILABLE'),('goal_confirmed',False),('gap',{'status':'MASTERED','evidence':None}),('progress',{'completed':5,'planned':4}),('preference',None),('budget_seconds',0),('challenge','UNIVERSAL_RATE')]:add('P07',domain+':'+k+(':'+v if k=='choice' else ''),changed(p7,**{k:v}))
 p8=changed(b,operation='P08',model='FIXED_FIXTURE_BINARY',calibration={'p':['1/4','3/4'],'y':[0,1],'same_target':True},precision_met=True,classification_risk_ok=True,content_complete=True,available_items=1,items_used=2,item_cap=3,cost_seconds=15,missing_condition=None,clarification_choice='ANSWER',requested_construct=b['construct_ref'])
 add('P08',domain+':all-criteria',p8)
 for k,v in [('precision_met',False),('classification_risk_ok',False),('content_complete',False),('items_used',3),('available_items',0),('budget_seconds',14),('missing_condition','TASK_AVAILABILITY'),('clarification_choice','DECLINE'),('requested_construct',subjects['MATH' if domain=='ZH' else 'ZH']['construct_ref']),('calibration',{'p':['1/4','3/4'],'y':[0,None],'same_target':True}),('model','UNBOUND'),('choice','EXIT')]:add('P08',domain+':'+k,changed(p8,**{k:v}))
# Shared malformed/foreign identity controls each route.
for group in owners:
 original=next(r['input'] for r in cases if r['group']==group)
 for k,v in [('permission','CALLER_ASSERTED_REAL'),('real_authority','GRANTED'),('actor','AI'),('task_sql_sha256','0'*64),('score_version','STALE'),('budget_seconds',True),('domain','UNKNOWN')]:add(group,'shared:'+k,changed(original,**{k:v}))
from collections import Counter
assert len({(r['group'],r['id']) for r in cases})==len(cases),[k for k,v in Counter((r['group'],r['id']) for r in cases).items() if v>1]
save('fixtures.json',dict(status='INPUTS_ONLY_AWAIT_INDEPENDENT_ORACLE',bindings_sha256=sha(H/'bindings.json'),cases=cases,expected='NOT_AUTHORED',implementation='NOT_STARTED',scope='SYNTHETIC_CANDIDATE_ONLY_NO_ACTIVE_PREMISE_OR_AUTHORITY'))
print('BINDINGS',len(comps),'EDGES',sum(len(c['edges']) for c in comps),'CLAIM_EDGES',sum(e['target']['kind']=='Claim' for c in comps for e in c['edges']),'SUBJECTS',len(subjects),'PRIOR_FINITE',len(reuse),'PRIOR_CASES',len(prior),'NEW_INPUTS',len(cases),{o:sum(c['group']==o for c in cases) for o in owners},flush=True)
