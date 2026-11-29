"""Reconcile actual original scope, source/claim restrictions and dependencies.
This is evidence for adjudication, never an admission or new qualification."""
import collections,hashlib,importlib.util,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def save(p,x):(H/p).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 packet=D/'g03-scope-adjudication/adjudication-input.json';p=load(packet)
 gap={x['id'] for x in load(D/'g03-delivery-replan/gap-ledger.json')['rows']}
 other=[t for t in p['topic_rows'] if t['requirement_id'] not in gap]
 assert len(other)==440 and len(gap)==208
 claims={c['ref']['stable_id']:c for c in p['claim_rows']};assert len(claims)==2208
 work=load(D/'g03-delivery-replan/process-worklist.json')
 process=collections.defaultdict(set)
 for r in work['process']:
  for a in r['topic_refs']:process[a].add(r['id'])
 # Only actual canonical direct references, not a claim about execution reachability.
 direct=collections.defaultdict(set)
 for o in p['composition_owners']:
  for c in o['composition_records']:
   for dep in c['dependencies']:direct[key(dep['ref'])].add(o['owner'])
 s=importlib.util.spec_from_file_location('dur_d2',D/'v01-durable-cq/run.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);im=m.imp()
 try:
  shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
  gate=RestrictedAdmission(im,packet,D/'g03-r01-r05-source-rebuild/results.json')
  mf=D/'g03-r05-admission/admission-manifest.json';assert gate.bind_manifest(mf,sha(mf))=='BOUND_RESTRICTED_RESEARCH_ONLY'
  assert len(gate.records)==12601 and len(gate.edges)==29971 and len(gate.excluded)==1031
  rows=[];receipt_pins={};counts=collections.Counter();deps=0
  for t in other:
   q=t['requirement_id'];f=ROOT/t['requirement_source'];r=next(r for r in load(f)['records'] if r['requirement_id']==q)
   assert r['research_requirement']==t['research_requirement'] and r['negative_boundary']==t['negative_boundary']
   routes=[]
   for a in t['claim_routes']:
    c=claims[a['id']];k=key(c['ref']);v=gate.records[k];qp=ROOT/c['qualification']['path']
    assert sha(qp)==c['qualification']['sha256'] and dig(v)==a['sha256']==c['canonical_sha256'] and v['status']==c['canonical_status'] and c['requirement_id']==q
    assert dig(load_record(im,c['ref']))==c['sql_payload_sha256']
    receipt=load(qp);assert receipt['validation']['independent_result']=='ACCEPT_SCOPED'
    scope=receipt.get('scope_restriction',receipt['scope'])
    rid=c['qualification']['path'];receipt_pins[rid]=dict(sha256=sha(qp),scope=scope,review=receipt['validation'],state=receipt['state'],content_digest=receipt['content_digest'])
    cid=a['id'];excluded=k in gate.excluded;taint=k in gate.tainted
    ids=set(scope.get('candidate_claim_ids',scope.get('claim_ids',[]))) if isinstance(scope,dict) else set()
    src=set(scope.get('source_allowlist',[])) if isinstance(scope,dict) else set()
    route=a['route'];assert route==c['proposed_review_route']
    if excluded:disposition='EXCLUDED_EXACT_DO_NOT_CONSUME'
    elif taint:disposition='HOLD_TRANSITIVE_DO_NOT_CONSUME'
    elif route=='REVIEW_EXACT_PRIOR_RESTRICTED_SCOPE_ONLY':
     assert cid in ids,(cid,rid)
     disposition='REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY'
    elif route=='REVIEW_NARROW_SOURCE_SCOPE_ONLY':
     assert cid in ids or cid in src,(cid,rid)
     disposition='REUSE_SOURCE_PREDICATE_ONLY'
    elif route=='INTERPRET_PROSE_RESTRICTED_QUALIFICATION':disposition='REQUIRES_PROSE_SCOPE_INTERPRETATION'
    elif route in ('REVIEW_ORIGINAL_METHOD_ONLY_NOT_EMPIRICAL','REVIEW_ORIGINAL_POLICY_ONLY_NOT_EMPIRICAL'):disposition='REQUIRES_METHOD_POLICY_APPLICABILITY'
    else:raise ValueError((cid,route))
    counts[disposition]+=1
    ds=[]
    for z in c['typed_dependencies']:
     j=key(z['ref']);u=gate.records[j];assert dig(u)==z['record_sha256'] and u['status']==z['status']
     ds.append(dict(ref=z['ref'],path=z['path'],sha256=z['record_sha256'],status=u['status'],excluded=j in gate.excluded,potential_taint=j in gate.tainted));deps+=1
    routes.append(dict(ref=c['ref'],raw_sha256=dig(v),sql_sha256=c['sql_payload_sha256'],statement=c['statement'],conditions=c['conditions'],negative=c['negative_boundary'],source_status=c['source_status'],qualification=rid,disposition=disposition,prior_route=route,dependencies=ds,direct_consumers=sorted(direct[k]),active_premise='NOT_GRANTED'))
   assert routes
   rows.append(dict(id=q,owner=t['owner'],scope=t['research_requirement'],negative=t['negative_boundary'],requirement_sha256=t['requirement_sha256'],source=t['requirement_source'],source_sha256=sha(f),claims=routes,process_anchor_candidates=sorted(process[t['d3_id']]),full_requirement='PENDING_SEMANTIC_ADJUDICATION',release='HOLD'))
  assert len(rows)==440 and sum(len(r['claims']) for r in rows)==1584
  save('claim-crosswalk.json',dict(status='RECONCILED_EVIDENCE_NOT_APPROVAL',packet_sha256=sha(packet),gate_manifest_sha256=sha(mf),counts=dict(counts),topic_count=len(rows),claim_count=1584,dependency_occurrences=deps,receipts=receipt_pins,rows=rows))
  print('TOPICS',len(rows),'CLAIMS',1584,'DEPS',deps,'RECEIPTS',len(receipt_pins),'COUNTS',dict(counts),flush=True)
 finally:im.close()
if __name__=='__main__':main()
