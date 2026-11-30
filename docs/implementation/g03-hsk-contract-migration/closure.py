"""Actual HSK/common-only candidate closure and owner bindings, no scope registration."""
import hashlib,json,sys,os,copy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin,Reject
from tools.knowledge_import.v00_prototype import load_record
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
B=R/'knowledge/v0.1.0';paths=('foundation-r3','measurement-r4','practice-teaching-r10','social-research-r2','technology-inclusion-governance-r1','trace-adaptation-resources-r1','domain-development-r2','chinese-cumulative-r2','learning-process-p01','learning-process-cumulative-r4','chinese-shopping-v01')
opened=set();active=True;foreign=[]
def audit(ev,args):
 if active and ev=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]));opened.add(str(p.relative_to(R)) if p.is_absolute() and p.is_relative_to(R) else str(p))
  if any(x.startswith('other-subject') for x in p.parts):foreign.append(str(p));raise RuntimeError('FOREIGN_OPEN')
sys.addaudithook(audit)
asm=load(D/'v01-current-projection/current-assembly-results.json');assert sha(D/'v01-current-projection/current-assembly-results.json')=='4c1dc0367d27126c538928878d523ff356f527a96f2a80c702ea2b4371e6503c'
ts={t['id']:t for t in load(D/'task-dag.json')['tasks']};catalog={};entries=[]
for name in paths:
 for p in sorted((B/name).glob('*manifest.json')):
  m=load(p);k=(m['package_id'],m['version']);assert k[0] in ('chinese','evidence','learning-core','learning-process') and k not in catalog
  catalog[k]=ManifestPin(p.relative_to(R).as_posix(),sha(p))
  entries.append(dict(package=list(k),manifest=pin(p),rights=m.get('rights'),status=m.get('status')))
assert len(catalog)==20
for o,z in asm['bindings'].items():
 t=ts[o];p=R/t['current_receipt'];r=load(p)
 assert z['receipt_path']==t['current_receipt'] and sha(p)==z['receipt_sha256'] and r['content_digest']==z['content_digest']
 assert catalog[tuple(z['package'])].sha256==z['manifest_sha256']
 if t.get('qualification_receipt'):assert sha(R/t['qualification_receipt'])==z['qualification_sha256']
ep=B/'foundation-r3/relation-types.json';assert sha(ep)=='967a0154abf902678dd789f12fd03a40daf0fbe3fe3deb9b444459b8730b8029'
process=('learning-process','0.1.0-process-candidate-4');shop=('chinese','0.1.0-shopping-candidate-1')
assert catalog[process].sha256=='7e2c3cfdc29f70d715e009fdb06b987c30e2a7432b418b95efa0a04a861f51b3' and catalog[shop].sha256=='a52ef83b2a98065883c0833137e2413719f6a813e044e0326943a361be1b63de'
im=Importer(R,mode='research',catalog=catalog,extension=ManifestPin(ep.relative_to(R).as_posix(),sha(ep)))
try:
 for k in (process,shop):im._load(k,set())
 links={k:im._validate_refs(k) for k in im.packages}
 for k,v in links.items():im._materialize(k,v)
 counts=dict(packages=len(im.connections),records=sum(len(x[3]) for x in im.packages.values()),typed_refs=sum(map(len,links.values())))
 assert counts==dict(packages=19,records=12601,typed_refs=29971)
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(r[2] for r in c.execute('PRAGMA database_list')) for c in im.connections.values())
 binds={}
 for o in ('A01','A02','A05','F08','F05','F06','F02'):
  ref=dict(package_id=process[0],version=process[1],owner=o,kind='CompositionSpec',stable_id=o+'.COMPOSITION');x=load_record(im,ref)
  rr=[r for k in ('input_refs','output_refs','condition_refs','claim_refs','evidence_refs') for r in x[k]]
  binds[o]=dict(record=ref,record_sha256=dig(x),actual_refs=[dict(ref=r,sql_sha256=dig(load_record(im,r))) for r in rr])
 # Bound task identities and independent quantitative CTT design inputs only, no new semantic target.
 tasks=[]
 for k,id in ((shop,'H06.SHOP.TASK'),(('chinese','0.1.0-chinese-cumulative-candidate-2'),'H06.CONFIRM.TASK')):
  ref=dict(package_id=k[0],version=k[1],owner='H06',kind='TaskSpec',stable_id=id);t=load_record(im,ref)
  tasks.append(dict(task=ref,task_sha256=dig(t),construct=t['construct_ref'],construct_sha256=dig(load_record(im,t['construct_ref'])),observations=[dict(ref=r,sha256=dig(load_record(im,r))) for r in t['observation_refs']],rubric=t['scoring_spec']))
 assert tasks[0]['construct']!=tasks[1]['construct']
 negative=[]
 # Missing foreign package / wrong pinned version rejected by actual importer; no concrete math evaluation.
 for k in (('other-subject','0.1.0-math-v01-candidate-1'),('chinese','STALE_VERSION')):
  try:im._load(k,set());raise AssertionError('unexpected admission')
  except Reject as e:negative.append(dict(key=list(k),result=str(e)))
 assert len(im.connections)==19
finally:im.close();active=False
assert not foreign
sel=dict(status='HSK_ONLY_CANDIDATE_SELECTION_NOT_APPROVED',catalog=entries,roots=[list(process),list(shop)],materialized=sorted([list(k) for k in links]),extension=pin(ep),owner_bindings=asm['bindings'],historical_scope=pin(D/'task-dag.json'),scope_contract=pin(H/'task-dag.json'),cq_contract=pin(H/'cq-contract.json'),counts=counts,active_premise='NOT_GRANTED',release='NOT_GRANTED')
save(H/'selection.json',sel)
out=dict(status='ACTUAL_HSK_CLOSURE_CANDIDATE_ONLY',counts=counts,owner_count=len(asm['bindings']),bindings=binds,tasks=tasks,negative=negative,foreign_opens=0,distinct_observed_paths=len(opened),observed_paths_sha256=dig(sorted(opened)),query_only=True,foreign_key_errors=0,persistent_sqlite=False,selection=pin(H/'selection.json'),actual_authority='UNBOUND')
save(H/'closure-results.json',out)
# Separate successor receipt proposals; no fake qualification or official current pointer.
m=load(H/'migration-results.json')
save(H/'receipt-candidates.json',dict(status='UNREGISTERED_SCOPE_REBIND_CANDIDATES',scope_review=7284965662,scope=pin(H/'task-dag.json'),selection=pin(H/'selection.json'),closure=pin(H/'closure-results.json'),rows=[dict(x,proposed_contract=pin(H/'task-dag.json'),proposed_selection=pin(H/'selection.json'),required='Independent scope and exact requalification; retain historical receipt until accepted; new CQ09/11/25 oracle and actual applicable tests not yet complete') for x in m['affected']],transitive_impact=m['union_impact'],impact_plan=m['impact_plan'],dag_only_impact=m['transitive_dag_impact'],receipt_only_impact=m['receipt_graph_impact'],formal_progress='73/78',registration='NOT_GRANTED'))
print('CLOSURE',counts,'OWNERS',len(asm['bindings']),'COMPOSITION_REFS',sum(len(x['actual_refs']) for x in binds.values()),'NEGATIVE',len(negative),'FOREIGN',len(foreign))
