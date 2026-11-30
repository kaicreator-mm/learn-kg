"""Prepare and verify exact successor qualification candidates, never active pointers."""
import hashlib,json,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[2]
D=H.parent
M=D/'g03-hsk-contract-migration'
sys.path.insert(0,str(M))
from impact import analyze
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],text=True).strip()
BASE='a25cc6a6e9c98459645f3c674edee53f1b710619'
VERSION='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f'
SC=['A01','A02','A05','F01','F02','H05','H06','H07','HR02','P06','V01']
DIRECT={
'S01':('HSK_ONLY_SCOPE_CONTRACT', [7284965662,7285957394,7290764696]),
'A01':('HSK_CONFIRMATION_METADATA_ONLY',[7288127513]),
'A02':('DEPENDENT_POLICY_ONLY_NO_LISTENING_OR_DELIVERY_PROMOTION',[7288127513,7288125767]),
'A05':('HSK_CONFIRMATION_RETENTION_METADATA_AND_BOUNDED_STRUCTURAL_OBSERVATION',[7288127513,7290764696]),
'DB03':('HSK_COMMON_RESEARCH_MEMORY_CLOSURE_ONLY',[7285541766,7289654775,7290764696]),
'V01':('HSK_CQ09_CQ11_CQ25_LC11_AND_SC89_C1_RESTRICTED_EVIDENCE',[7288125767,7288127513,7289654775,7290764696])}
assert git('rev-parse','origin/version/v0.1.0')==VERSION
assert git('rev-parse',BASE+'^{tree}')=='0756b2602bffcb543ccdf6a0f194d49a45d95735'
ts={t['id']:t for t in load(D/'task-dag.json')['tasks']}
assert load(M/'impact-plan.json')==analyze(ts,list(DIRECT))
p=load(M/'impact-plan.json');s=load(M/'s01-successor.json')
for z in s['authoritative_successor_contracts'].values():assert sha(R/z['path'])==z['sha256']
# Every old output, consumed file/record and qualification pin was checked by analyze.
# Separate historical receipt-pointer refs from unchanged semantic artifacts; both are pinned.
# A changed receipt identity must still be explicitly admitted, even when semantic bytes match.
cache={}
def check(z):
 path=z['path']
 if path not in cache:cache[path]=sha(R/path)
 assert cache[path]==z['sha256'],path
def split(v):
 refs=v.get('specific_refs',[])
 for z in refs:check(z)
 return dict(historical_receipt_ref_indices=[i for i,z in enumerate(refs) if z['path'].startswith('evidence/tasks/')],unchanged_nonreceipt_ref_indices=[i for i,z in enumerate(refs) if not z['path'].startswith('evidence/tasks/')])
rows=[]
for x in p['plan']:
 task=x['task'];cls=x['classification'];old=x['old_receipt']
 if old:check(old)
 if x['old_qualification']:check(x['old_qualification'])
 inputs=[]
 for i,entry in enumerate(x['old_inputs']):
  v=entry['old'];dep=v.get('task_id');key=dict(input_index=i,old_tuple_digest=hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),dependency=dep)
  if not dep:check(v);inputs.append(dict(**key,disposition='UNCHANGED_RAW_PIN'));continue
  inputs.append(dict(**key,**split(v),disposition='REQUIRES_EXPLICIT_COMPATIBILITY_OR_SUCCESSOR_TUPLE' if entry['new'] is None else 'UNCHANGED_OLD_SCOPE_ONLY'))
 row=dict(task=task,classification=cls,old_receipt=old,old_qualification=x['old_qualification'],inputs=inputs,predecessors=x['predecessors'],new_receipt=None if task in p['union_reachable'] else old,
          state='PENDING_INDEPENDENT_COMPATIBILITY_OR_REQUALIFICATION' if task in p['union_reachable'] else 'OLD_SCOPE_REUSE_ONLY')
 if task in DIRECT:
  scope,receipts=DIRECT[task];row.update(proposed_scope=scope,review_comments=receipts)
 if task in SC:row['sc89_scope']='EXACT_METADATA_DEPENDENCY_ONLY_NO_NORMATIVE_PROMOTION'
 rows.append(row)
assert len(rows)==78
# Actual SC89 trusted binding preflight: use exact independently admitted bytes,
# not fixture answers. The actual broker checks typed SQL edges and six projections.
binding=Path(sys.argv[1])
assert sha(binding)=='7f78e867f84d254240aaee4adf5098cdf535bd3fad8235811a18da97cba1447a'
b=load(binding);assert sorted(b['receipts'])==SC
for z in (b['policy'],b['contract'],b['admission']):check(z)
sys.path.insert(0,str(D/'g03-sc89-metadata-adapter'))
from broker import Broker
broker=Broker(binding)
try:
 assert broker.verified_file_count==93
 assert len(b['edges'])==4 and len(b['projections'])==6
 for k,z in b['projections'].items():assert broker.project(k)==z['value']
 assert len(broker.sql)==6
 sc=dict(binding_sha256=sha(binding),checked_files=broker.verified_file_count,typed_edges=len(b['edges']),actual_projection_rechecks=len(broker.sql),receipt_tasks=SC,policy= b['policy'],contract=b['contract'],admission=b['admission'],review_comment=7288127513,graph_role=b['graph_role'],status='OLD_EXACT_BINDING_VERIFIED_NEW_REGISTRATION_NOT_GRANTED')
finally:broker.close()
# Adopt independently verified CQ evidence, preserving source and test artifact hashes.
receipt=Path(sys.argv[2]);assert sha(receipt)=='3cbc39dcdd7d6b0f3ede33975c6ce9aeec875676d56a23071bf51be1fc2ae2bf'
rr=load(receipt);assert rr['head']==BASE and rr['tree']==git('rev-parse',BASE+'^{tree}') and rr['delta_steps']==22 and rr['delta_flags']==0
for n,z in rr['delta_results'].items():assert sha(receipt.parent/n)==z['sha256']
assert sha(receipt.parent/'qualification-refusal.json')==rr['qualification_refusal_sha256']
cq=D/'g03-hsk-cq-adapter'
pins=[pin(cq/n) for n in ('adapter.py','broker.py','structural_runtime.py','r2-delta-results.json','regression-CQ09.json','regression-CQ11.json','regression-CQ25_LC11.json','regression-OTHER.json')]
# Concrete per-task qualification proposals bind exact evidence, not merely review IDs.
scdir=D/'g03-sc89-metadata-adapter';c1=D/'g03-c1-reference-adapter'
scpins=[pin(scdir/n) for n in ('adapter.py','broker.py','regression-results.json')]
c1pins=[pin(c1/n) for n in ('adapter.py','broker.py','r2-regression-results.json')]
bytask={
 'S01':[pin(M/n) for n in ('s01-successor.json','task-dag.json','cq-contract.json','coverage-ledger.json','scope-inventory.json','source-calibration.md')],
 'A01':scpins,
 'A02':scpins+c1pins,
 'A05':scpins+pins[:4],
 'DB03':[pin(M/n) for n in ('selection.json','closure-results.json','closure.py')]+pins,
 'V01':scpins+c1pins+pins+[pin(M/'cq-contract.json')]}
proposals=[]
for row in rows:
 if row['task'] not in DIRECT:continue
 t=row['task'];e=dict(task_id=t,predecessor=row['old_receipt'],candidate_scope=row['proposed_scope'],review_comments=row['review_comments'],evidence=bytask[t],contract=pin(M/'task-dag.json'),pending_inputs=[x['dependency'] for x in row['inputs'] if x['disposition']=='REQUIRES_EXPLICIT_COMPATIBILITY_OR_SUCCESSOR_TUPLE'],qualification='PENDING_INDEPENDENT_EXACT_DELTA_DECISION',registered_receipt=None,full_scope='NOT_GRANTED')
 e['candidate_digest']=hashlib.sha256(json.dumps(e,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest();proposals.append(e)
 row['qualification_candidate_digest']=e['candidate_digest']
save(H/'qualification-proposals.json',dict(status='UNREGISTERED_QUALIFICATION_PROPOSALS',proposals=proposals))

save(H/'registration-candidates.json',dict(status='CANDIDATE_ONLY_INDEPENDENT_REVIEW_REQUIRED',base=BASE,version_branch=VERSION,scope='HSK_ONLY_CONCRETE_SUBJECT_COMMON_LEARNING_METHODS_RETAINED',impact=pin(M/'impact-plan.json'),authority_pins=s['authoritative_successor_contracts'],counts=p['classification_counts'],historical_validation_counts=p['counts'],verified_distinct_file_pins=len(cache),rows=rows,sc89=sc,cq=dict(review_comment=7290764696,independent_receipt_sha256=sha(receipt),accepted_cases=193,accepted_sequence_steps=17,delta_steps=22,implementation_pins=pins),full_cq_lc='NOT_GRANTED',original_p1=4,registered='NOT_GRANTED',formal='73/78'))
print('78 nodes, 6 direct, 65 conditional, 5 future, 2 old scope; 93 SC89 pins, 4 edges, 11 receipts, 6 actual SQL projections; exact CQ receipt and logs verified; no pointer updates')
