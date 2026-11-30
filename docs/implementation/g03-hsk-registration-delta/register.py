"""Materialize pending HSK successor receipts in reviewed union order.
Historical runtime witness identities and active DAG remain immutable."""
import copy,hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
M=D/'g03-hsk-contract-migration';P=D/'g03-hsk-successor-registration'
BASE='1e8d17de142b22c0c77b84d81ff1cd6a25ae6ffd'
TREE='0c84f6865374469edb081910381f09e12cbbb1d2'
VERSION='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f'
REVIEW=7291362401;OWNER=7291353728
def load(p):return json.loads(p.read_text())
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],text=True).strip()
def check(z):assert sha(R/z['path'])==z['sha256'],z['path']
assert git('rev-parse',BASE+'^{tree}')==TREE and git('rev-parse','origin/version/v0.1.0')==VERSION
reviewfile=Path(sys.argv[1]) if len(sys.argv)>1 else H/'review-104-compatibility.json';assert sha(reviewfile)=='2755e89327fa85b7041c0e6ff30c9a5b8c0c17f68edd2db05c807db10ce15e9a'
dec={z['task']:z for z in load(reviewfile)};assert len(dec)==65
old_dag=load(D/'task-dag.json');old={t['id']:t for t in old_dag['tasks']}
new_dag=load(M/'task-dag.json');new={t['id']:t for t in new_dag['tasks']}
plan=load(M/'impact-plan.json');rows={z['task']:z for z in plan['plan']}
proposals={z['task_id']:z for z in load(P/'qualification-proposals.json')['proposals']}
assert len(proposals)==6
assert set(dec)|set(proposals)=={t for t in plan['union_reachable'] if old[t].get('current_receipt')}
assert len([v for v in dec.values() if v['disposition'].startswith('ACCEPT_OLD_SCOPE')])==55
policy=H/'scope-policy.json'
save(policy,dict(owner_comment=OWNER,independent_comment=REVIEW,scope='COMMON_LEARNING_KNOWLEDGE_PLUS_HSK_ONLY',subject_allowlist=['HSK'],common_owners=['K01-K19','P/F/A/E'],hsk_owners=['H01-H07'],other_subjects='DEFERRED_FUTURE_VERSION_NO_BUILD_IMPORT_ACTIVATION_OR_RELEASE',extensibility='INTERFACE_AND_ISOLATION_ONLY',deferred_positive_obligations=['CQ11_SECOND_CONCRETE_SUBJECT','CQ25_SECOND_CONCRETE_SUBJECT','LC11_SECOND_CONCRETE_SUBJECT'],keep_negative=['UNSUPPORTED_SUBJECT_REJECT_BEFORE_IMPORT','WRONG_TYPED_BINDING','DUPLICATE_EDGE'],historical_denominators=dict(requirements=648,gaps=208,complement=440,cq=26,lc=12),status='OWNER_DECIDED_PENDING_EXACT_REGISTRATION',no_full_CQ_LC=True,no_persistent_sqlite=True))
# Keep old witness bytes, construct independent current registration identities.
mapped={};current={};quals={};trans=[];nrefs=0
old_paths={t['current_receipt'] for t in old.values() if t.get('current_receipt')}
old_qpaths={t['qualification_receipt'] for t in old.values() if t.get('qualification_receipt')}
def ref(z):
 global nrefs
 check(z);p=z['path']
 if p not in mapped:return copy.deepcopy(z)
 nrefs+=1
 return {**z,**mapped[p]}
def tuple_for(task):
 p=current[task];r=load(R/p['path'])
 return dict(task_id=task,receipt_id=r['receipt_id'],content_digest=r['content_digest'],version=r.get('version',r['exact_head']),specific_refs=[p])
def rebind(v):
 if 'task_id' not in v:check(v);return copy.deepcopy(v)
 task=v['task_id'];a=tuple_for(task)
 prior=load(R/old[task]['current_receipt'])
 assert all(v[k]==prior[k] for k in ('receipt_id','content_digest'))
 assert v['version']==prior.get('version',prior['exact_head'])
 refs=[ref(z) for z in v['specific_refs']]
 assert all(z['path'] not in old_paths|old_qpaths or z['path'] not in mapped for z in refs)
 return {**v,**{k:a[k] for k in ('receipt_id','content_digest','version')},'specific_refs':refs}
def entry(task,attempt,kind,inputs,outputs,prior,scope,extra):
 for z in outputs:check(z)
 r=dict(task_id=task,attempt_id=attempt,receipt_id='TASK:'+task+':'+attempt,operator='Learn-KG Controller',session='G03-HSK-REGISTRATION-105',role='CONTROLLER_SUCCESSOR_PREPARATION_NOT_FINAL_REVIEWER',branch='prep/g03-hsk-registration-delta',base=BASE,exact_head=BASE,tree=TREE,version=BASE,contract_id='G03-HSK-SUCCESSOR-REGISTRATION',contract_hash=sha(M/'task-dag.json'),input=inputs,output=outputs,content_digest=dig(dict(input=inputs,output=outputs)),state=kind,receipt_type=kind,activation='PENDING_EXACT_REGISTRATION_DELTA_REVIEW',previous_receipt=prior,successor_scope=scope,validation=dict(independent_scope_review=REVIEW,owner_scope_decision=OWNER,new_tuple_review='PENDING',historical_witnesses_not_rerun=True),issues=[],next='INDEPENDENT_EXACT_REGISTRATION_DELTA_REVIEW',**extra)
 p=R/'evidence/tasks'/task/(attempt+'.json');save(p,r);return pin(p),r
for task in plan['topological_order']:
 t=old[task];row=rows[task]
 if not t.get('current_receipt'):continue
 prior=pin(R/t['current_receipt']);assert prior==row['old_receipt']
 r=load(R/prior['path'])
 if task in ('DB01','SRC01'):
  current[task]=prior;continue
 assert r['content_digest']==dig(dict(input=r['input'],output=r['output']))
 inputs=[rebind(v) for v in r['input']]
 # All union predecessor edges already consumed by old receipt or declared DAG.
 assert {v['task_id'] for v in inputs if 'task_id'in v}=={v['task_id'] for v in r['input'] if 'task_id'in v}
 out=[]
 for z in r['output']:
  check(z)
  if z['path'] in old_qpaths and z['path'] in mapped:out.append(ref(z))
  else:out.append(copy.deepcopy(z))
 scope=dict(disposition=proposals[task]['candidate_scope'] if task in proposals else dec[task]['disposition'],previous_scope_digest=dig(r.get('scope',r.get('scope_restriction'))),limitations='No broader local/professional/empirical/rights/normative/learner/full CQ-LC or release qualification.')
 if task in proposals:
  prop=proposals[task]
  for z in prop['evidence']:
   check(z)
   if z['path'] not in {a['path'] for a in out}:out.append({**z,'type':'SCOPED_SUCCESSOR_EVIDENCE'})
  out.append({**pin(policy),'type':'OWNER_SCOPE_POLICY'})
  scope['proposal_digest']=prop['candidate_digest']
 if task=='G01':
  out.extend({**z,'type':'SUCCESSOR_SCOPE_AUTHORITY'} for z in load(M/'s01-successor.json')['authoritative_successor_contracts'].values())
  out.append({**pin(policy),'type':'OWNER_SCOPE_POLICY'})
 if task in ('F01','F02','H07','HR02'):
  for name in ('policy','contract','admission'):
   z=load(P/'registration-candidates.json')['sc89'][name]
   if z['path'] not in {a['path'] for a in out}:out.append({**z,'type':'UNCHANGED_RESTRICTED_METADATA_POLICY'})
 extra={}
 if 'scope' in r:extra['scope']=r['scope']
 if 'scope_restriction'in r:extra['scope_restriction']=r['scope_restriction']
 if 'reviewed_content_digest'in r:
  assert 'consumed_tuple'in r
  rd=r['reviewed_content_digest']
  extra['reviewed_content_digest']={k:tuple_for(k)['content_digest'] for k in rd} if isinstance(rd,dict) else inputs[0]['content_digest']
  extra['consumed_tuple']=inputs
  extra['historical_reviewed_content_digest']=rd
 p,n=entry(task,task+'-HSK-SUCCESSOR-01',r['receipt_type'],inputs,out,prior,scope,extra)
 current[task]=p;mapped[prior['path']]=p
 new[task]['current_receipt']=p['path']
 if t.get('qualification_receipt'):
  qp=pin(R/t['qualification_receipt']);q=load(R/qp['path'])
  assert q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input'],task
  qinputs=[rebind(v) for v in q['input']]
  qout=[ref(z) if z['path']==prior['path'] else copy.deepcopy(z) for z in q['output']]
  qout.append({**qp,'type':'HISTORICAL_QUALIFICATION_RECEIPT'})
  qs=dict(disposition='SAME_RESTRICTED_LOCAL_QUALIFICATION_PENDING_EXACT_TUPLE_REVIEW',previous_scope_digest=dig(q.get('scope',q.get('scope_restriction'))))
  ex=dict(reviewed_content_digest=n['content_digest'],consumed_tuple=inputs)
  if 'scope' in q:ex['scope']=q['scope']
  if 'scope_restriction'in q:ex['scope_restriction']=q['scope_restriction']
  p2,q2=entry(task,task+'-HSK-QUALIFICATION-01',q['receipt_type'],qinputs,qout,qp,qs,ex)
  quals[task]=p2;mapped[qp['path']]=p2;new[task]['qualification_receipt']=p2['path']
 if task in proposals:
  p2,q2=entry(task,task+'-HSK-SCOPED-QUALIFICATION-01','SCOPED_SUCCESSOR_QUALIFICATION',[tuple_for(task)],[{**p,'type':'REVIEWED_SUCCESSOR_CANDIDATE'}],prior,scope,dict(reviewed_content_digest=n['content_digest'],consumed_tuple=inputs))
  quals[task]=p2
  new[task]['scoped_successor_qualification_receipt']=p2['path']
 trans.append(dict(task=task,old=prior,new=p,old_qualification=row['old_qualification'],new_qualification=quals.get(task),disposition=scope['disposition'],old_content_digest=r['content_digest'],new_content_digest=n['content_digest']))
assert len(trans)==71 and len(quals)==42 and len(current)==73
# Explicit receipt-only dependency becomes part of successor DAG (no history edit).
assert 'IF01' not in new['DB02']['depends_on'];new['DB02']['depends_on'].append('IF01')
order=plan['topological_order'];pos={k:i for i,k in enumerate(order)}
assert all(pos[d]<pos[t['id']] for t in new.values() for d in t['depends_on'])
new_dag['topological_waves']=[]
remaining=set(new);completed=set()
while remaining:
 wave=sorted(t for t in remaining if set(new[t]['depends_on'])<=completed);assert wave
 new_dag['topological_waves'].append(wave);completed.update(wave);remaining.difference_update(wave)
new_dag['status']='SUCCESSOR_POINTER_TRANSITION_PENDING_INDEPENDENT_REVIEW'
new_dag['owner_scope_policy']=pin(policy)
new_dag['activation']='NOT_ACTIVE'
new_dag['current_task_state_note']='Proposed exact successor receipt pointers only, 73/78 original states retained; no dispatch or G03/release until reviewed activation.'
save(H/'successor-task-dag.json',new_dag)
# Validate actual new receipts and current qualification references in complete graph.
for t,p in current.items():
 r=load(R/p['path']);check(p)
 if t not in ('DB01','SRC01'):
  assert r['content_digest']==dig(dict(input=r['input'],output=r['output']))
  for v in r['input']:
   if 'task_id' not in v:check(v);continue
   q=tuple_for(v['task_id']);assert all(v[k]==q[k] for k in ('receipt_id','content_digest','version'))
   for z in v['specific_refs']:check(z)
  for z in r['output']:check(z)
 if t in quals:
  q=load(R/quals[t]['path']);assert q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input']
  assert q['content_digest']==dig(dict(input=q['input'],output=q['output']))
  for z in q['output']:check(z)
# New current tuple map for SC89, not rewriting historical hardcoded broker digest.
old_sc=load(P/'registration-candidates.json')['sc89'];st=[]
for t in old_sc['receipt_tasks']:
 a=next(z for z in trans if z['task']==t);st.append(dict(task=t,old=a['old'],new=a['new'],current_tuple=tuple_for(t),qualification=quals.get(t)))
save(H/'sc89-consumption-map.json',dict(status='PENDING_REGISTRATION_ONLY_HISTORICAL_EXECUTOR_NOT_REBOUND',historical_binding_sha256=old_sc['binding_sha256'],historical_review=7288127513,graph_role='POTENTIAL_CONSUMPTION',policy=old_sc['policy'],contract=old_sc['contract'],admission=old_sc['admission'],receipts=st,semantic_projection_change='NONE_PROPOSED',runtime_selection_change='NONE',normative_use='DENIED',rights='HOLD'))
save(H/'transition.json',dict(status='PENDING_FINAL_INDEPENDENT_REVIEW_NOT_ACTIVE',expected_version_head=VERSION,expected_active_dag=pin(D/'task-dag.json'),proposed_dag=pin(H/'successor-task-dag.json'),owner_scope=pin(policy),sc89_map=pin(H/'sc89-consumption-map.json'),scope_review=REVIEW,review_artifact_sha256=sha(reviewfile),changed_tasks=trans,unchanged_tasks=[dict(task=t,receipt=current[t]) for t in ('DB01','SRC01')],future_gates=['G03','G04','V02','G05','REL01'],formal='73/78',rewritten_exact_refs=nrefs,activation_rule='Require exact independent review of this manifest and all new receipt bytes; compare current active DAG and branch CAS; activate successor as new authoritative dispatch manifest, preserve historical DAG and evaluator inputs. No activation by this script.'))
print('71 task successors, 42 qualification successors,',nrefs,'rewritten exact receipt refs; 11 SC89 successor tuples; 5 future gates; pending activation')
