"""Reuse-index successor and C1/D1 exact data preflight, not admission implementation or oracle."""
import json,hashlib,sys,importlib.util,collections
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def pin(p,ptr=None):
 p=ROOT/p if not Path(p).is_absolute() else Path(p)
 z=dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 if ptr is not None:
  x=load(p)
  for k in ptr.split('/')[1:]:x=x[int(k)] if isinstance(x,list) else x[k]
  z.update(pointer=ptr,value_sha256=dig(x))
 return z
def dp(p,ptr=None):return pin(D/p,ptr)
def main():
 # Pin exact retrieved GitHub raw comment JSON, no invented review status.
 reviewids=[7258333362,7258696716,7260556962,7260575873,7260894703,7260918904,7261283865,7261768395,7262122992,7262477418]
 rdata={}
 for i in reviewids:
  p=Path(sys.argv[1])/(str(i)+'.json');r=load(p);assert r['id']==i and r['body'];rdata[i]=r
 def link(i,needle):
  lines=rdata[i]['body'].splitlines();j=next(j for j,l in enumerate(lines) if needle in l)
  return dict(issue_url=rdata[i]['issue_url'],comment_id=i,line=j+1,line_sha256=hashlib.sha256(lines[j].encode()).hexdigest(),body_sha256=hashlib.sha256(rdata[i]['body'].encode()).hexdigest())
 gf=D/'g03-h07-gf-body/source-receipt.json';g=load(gf)
 index=[]
 for j,x in enumerate(g['source_predicates']):
  q=x['requirement']
  index.append(dict(id=q,level='SOURCE_PREDICATE_ONLY',decision=link(7260556962,q),artifacts=[dp('g03-h07-gf-body/source-receipt.json','/source_predicates/'+str(j)),dp('g03-h07-gf-p3/erratum.json')],correction=link(7260894703,'P3'),residual=x['negative']+' 仍须原完整需求、适用性、权利及独立准入裁决。',requirement_level_change='NONE'))
 for q in ('K08.01.02','K08.01.03'):
  x=load(D/'g03-k08-special/results.json');js=[j for j,c in enumerate(x['cases']) if c['rq']==q+'.RQ01'];assert js
  index.append(dict(id=q+'.RQ01',level='ENRICHED_PARTIAL',decision=link(7260575873,q),artifacts=[dp('g03-k08-special/results.json','/cases/'+str(j)) for j in js],residual='原部分资格保留；不推断真实动机、能力、纵向效果或全部原需求闭合。',requirement_level_change='NONE'))
 for j,x in enumerate(load(D/'g03-h02-r2/results.json')['fixes']):
  index.append(dict(id=x['rq'],level='REPAIRED_VIEW_ROLE',decision=link(7261283865,'P2-63-01' if x['rq']=='H02.04.03.RQ01' else 'P2-64-01'),artifacts=[dp('g03-h02-r2/results.json','/fixes/'+str(j)),dp('g03-h02-r2/package-results.json')],residual='复用新角色及既有六项范围；原专业部分资格不变。',requirement_level_change='NONE'))
 corrections=[dict(id='P3-64-01',decision=link(7261283865,'P3-64-01'),artifact=dp('g03-h02-unihan/README.md')),dict(id='P3-66-01',decision=link(7262122992,'P3-66-01'),artifact=dp('g03-h01-phonetics/h02-erratum.json')),dict(id='H07-P3-02',decision=link(7260894703,'P3'),artifact=dp('g03-h07-gf-p3/erratum.json'))]
 groups=[dict(id='R05_GATE',decision=link(7258333362,'ACCEPT_SCOPED'),artifacts=[pin('tools/knowledge_import/restricted_admission.py'),dp('g03-r05-admission/admission-manifest.json'),dp('g03-r05-admission/impact.json'),dp('g03-r05-admission/results.json')],residual='restricted reference only, not active approval'),dict(id='R05_ROLE',decision=link(7258696716,'ACCEPT_SCOPED'),artifacts=[dp('g03-r05-r2/results.json'),dp('g03-r05-r2/source-role-policy.json'),dp('g03-r05-r2/source-role-results.json')],residual='four exact routes only; integrated interface pending'),dict(id='R07_DURABLE',decision=link(7260556962,'ACCEPT_SCOPED'),artifacts=[dp('g03-r07-durable/prior-index.json'),dp('g03-r07-durable/results.json'),dp('g03-r07-durable/outcome-results.json'),dp('g03-r07-text-session/results.json')],residual='fixed synthetic text session, modality/authority/real delivery not granted')]
 old=load(D/'g03-delivery-replan/gap-ledger.json');assert old['counts']=={'FULL_FINITE':22,'PARTIAL':81,'NO_ACCEPTED_SUPPLEMENT':105}
 save('reuse-index.json',dict(status='SUCCESSOR_OVERLAY_NO_QUALIFICATION_CHANGE',base=dp('g03-delivery-replan/gap-ledger.json'),definition={'NO_ACCEPTED_SUPPLEMENT':'NO_REQUIREMENT_LEVEL_ACCEPTED_SUPPLEMENT; may have accepted source/method/role evidence'},counts=old['counts'],requirements=index,corrections=corrections,process_reuse=groups,priority='C1/D1 reachable obligations first; reuse H07 three source predicates before new source work',approval=False))
 # Actual unchanged importer and restricted gate, verify full prior exact closure; do not call future admission interface.
 s=importlib.util.spec_from_file_location('dur_c1d1',D/'v01-durable-cq/run.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);im=m.imp()
 try:
  shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
  packet=D/'g03-scope-adjudication/adjudication-input.json';guard=D/'g03-r01-r05-source-rebuild/results.json';gate=RestrictedAdmission(im,packet,guard)
  manifest=D/'g03-r05-admission/admission-manifest.json';assert gate.bind_manifest(manifest,sha(manifest))=='BOUND_RESTRICTED_RESEARCH_ONLY'
  assert len(gate.records)==12601 and len(gate.edges)==29971 and len(gate.pairs)==145 and len(gate.excluded)==1031
  policy=load(D/'g03-r05-r2/source-role-policy.json')
  pairrows=[]
  for a,k in sorted(gate.pairs):
   r=gate.records[k];scope=json.loads(gate._scope[k]);z=gate.claimrows[k];sql=load_record(im,ref(k))
   assert dig(sql)==z['sql_payload_sha256']
   x=dict(mode='RESTRICTED_RESEARCH',operation='EXACT_COMPOSITION_REFERENCE',ref=ref(k),manifest_sha256=gate.manifests[k[:2]],record_sha256=dig(r),consumer=ref(a),conditions=scope['conditions'],negative_boundary=scope['negative_boundary'])
   # Reconcile raw and SQL facts only. No implementation of new D1 contract.
   pairrows.append(dict(request=x,consumer_sha256=dig(gate.records[a]),consumer_manifest_sha256=gate.manifests[a[:2]],sql_payload_sha256=dig(sql),claim_requirement=z['requirement_id'],source_status=z['source_status'],prior_scope=z['proposed_review_route'],prior_tainted=k in gate.tainted,rights='NOT_GRANTED_FOR_RELEASE',release='HOLD'))
  assert len({key(r['request']['ref']) for r in pairrows})==40
  for e in policy['edges']:
   a,b=key(e['origin']),key(e['target']);assert dig(gate.records[a])==e['origin_sha256'] and dig(gate.records[b])==e['target_sha256']
   assert dig(load_record(im,ref(a)))==e['origin_sql_sha256'] and dig(load_record(im,ref(b)))==e['target_sql_sha256']
   assert any((a,e['pointer'],b)==t[:3] for t in gate.edges)
  tasks={t['id']:t for t in load(D/'task-dag.json')['tasks']}
  rs={k:load(ROOT/t['current_receipt']) for k,t in tasks.items() if t.get('current_receipt')}
  roots='H01 H03 H06 H07 F01 F02 F03 F04 F06 F07 A01 A02 A05 HR02 P06 P07 P08 P10 DB03 V01'.split()
  edges=collections.defaultdict(set)
  for k,r in rs.items():
   for inp in r['input']:
    if inp.get('task_id') in rs:edges[inp['task_id']].add(k)
  rootrows=[]
  for k in roots:
   t=tasks[k];r=rs[k];found=set();todo=list(edges[k])
   while todo:
    a=todo.pop()
    if a not in found:found.add(a);todo.extend(edges[a])
   rootrows.append(dict(task=k,receipt=pin(t['current_receipt']),content_digest=r['content_digest'],direct_consumers=sorted(edges[k]),transitive_consumers=sorted(found),status='CURRENT_NOT_REBOUND'))
  save('preflight.json',dict(status='EXACT_RESEARCH_INPUTS_ONLY',manifest=dp('g03-r05-admission/admission-manifest.json'),role_policy=dp('g03-r05-r2/source-role-policy.json'),pairs=pairrows,excluded_count=len(gate.excluded),excluded_sha256=dig(sorted(gate.excluded)),metadata_edges=policy['edges'],metadata_routes=policy['routes'],root_receipts=rootrows,closure=dict(records=len(gate.records),edges=len(gate.edges),packages=len(im.packages),pairs=len(pairrows)),release_approval=False))
  print('REUSE',len(index),len(corrections),len(groups),'PAIRS',len(pairrows),'ROOTS',len(rootrows),'RECORDS',len(gate.records),'EDGES',len(gate.edges))
 finally:im.close()
if __name__=='__main__':main()
