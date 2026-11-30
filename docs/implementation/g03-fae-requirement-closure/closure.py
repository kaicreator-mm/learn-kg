"""Actual current research-gate composition routes and exact remaining dependency witness, not admission."""
import json,hashlib,sys,importlib.util,collections
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
def load(p):return json.loads(Path(p).read_text())
def pin(p):return dict(path=str(p.relative_to(R)),sha256=sha(p))
packet=D/'g03-scope-adjudication/adjudication-input.json';guard=D/'g03-r01-r05-source-rebuild/results.json'
manifest=D/'g03-r05-admission/admission-manifest.json';impact=D/'g03-r05-admission/impact.json'
m=load(manifest);assert m['approval']=='NOT_GRANTED'
mapping=load(H/'results.json');old=load(D/'g03-hsk-version-process/process-cq-map.json')
sp=importlib.util.spec_from_file_location('dur',D/'v01-durable-cq/run.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);im=mod.imp()
try:
 shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
 gate=RestrictedAdmission(im,packet,guard)
 assert gate.bind_manifest(manifest,sha(manifest))=='BOUND_RESTRICTED_RESEARCH_ONLY'
 assert len(gate.records)==12601 and len(gate.edges)==29971 and len(gate.excluded)==1031 and len(gate.pairs)==145
 def req(k,a,op,mode='RESTRICTED_RESEARCH'):
  r=gate.records[k]
  return dict(mode=mode,operation=op,ref=ref(k),manifest_sha256=gate.manifests[k[:2]],record_sha256=dig(r),consumer=ref(a),conditions=r['conditions'],negative_boundary=r['negative_boundary'])
 def lookup(k,a,op,mode='RESTRICTED_RESEARCH'):return gate.lookup(req(k,a,op,mode))['status']
 results=[];deps=[];expected={key(z['ref']):z for z in load(impact)['composition_records']}
 for owner in load(packet)['composition_owners']:
  for z in owner['composition_records']:
   k=key(z['ref']);r=gate.records[k];w=expected[k]
   assert dig(r)==z['canonical_sha256'] and (k in gate.tainted)==w['potential_exclusion']
   assert not w['direct_excluded_claims'] and not w['reverse_exclusion_impact']
   actual=lookup(k,k,'VIEW_OR_DERIVED')
   exp='HOLD_POTENTIAL_EXCLUDED_DEPENDENCY' if w['potential_exclusion'] else 'HOLD_NOT_EXPLICITLY_ADMITTED'
   assert actual==exp,(k,actual,exp)
   assert lookup(k,k,'ACTIVE_PREMISE','APPROVED')=='HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'
   # Validate exact edge witness to current HOLD standard-source record, not just labels.
   path=None
   if w['potential_exclusion']:
    path=w['potential_witness'];last=k
    for e in path['path']:
     a,t=key(e['origin']),key(e['target']);assert a==last and (a,e['pointer'],t,e['role']) in gate.edges;last=t
     deps.append(dict(origin=e['origin'],origin_sha256=dig(gate.records[a]),pointer=e['pointer'],target=e['target'],target_sha256=dig(gate.records[t]),target_status=gate.records[t]['status']))
    assert last==key(path['seed']) and gate.records[last]['status']=='HOLD'
    assert lookup(last,k,'EXACT_COMPOSITION_REFERENCE')=='HOLD_EXCLUDED_OR_NONCANDIDATE'
   results.append(dict(ref=z['ref'],canonical_sha256=z['canonical_sha256'],actual_view=actual,actual_approved='HOLD_APPROVAL_AUTHORITY_UNAVAILABLE',potential_path=path,local_qualification=owner['local_qualification'],current_receipt=owner['current_receipt'],active='NOT_GRANTED'))
 assert len(results)==18 and len(deps)==8
 assert {z['ref']['owner'] for z in results if z['potential_path']}=={'F01','A01','A05'}
 # New bounded actual route audit; count only these actual queries, not old 8258 tests.
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
# Remaining CQ positives: keep earlier exact #86 scopes and original denominator, no blanket NA.
cq=[dict(id=z['id'],lc=z['lc'],scope=z['prior_scope'],blocked_positive=z['original_positive_blocked'],supplement_limit=z['supplement_limit'],original_necessity='RETAIN',actual_full='NOT_GRANTED') for z in old['cq']]
out=dict(status='AUTHOR_GATE_DEPENDENCY_AUDIT_PENDING_INDEPENDENT_REVIEW',packet=pin(packet),guard=pin(guard),manifest=pin(manifest),impact=pin(impact),composition_routes=results,actual_edge_occurrences=deps,counts=dict(compositions=18,actual_lookup_queries=39,potential_hold_routes=3,default_denied_routes=15,approved_denied=18,source_hold_probes=3,explicit_research_pairs=145,excluded_claims=1031),cq=cq,full_cq=0,full_lc=0,original_four_P1='OPEN',release='NOT_GRANTED',active_premise='NOT_GRANTED')
(H/'closure-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('COMPOSITION_GATE',out['counts'])
