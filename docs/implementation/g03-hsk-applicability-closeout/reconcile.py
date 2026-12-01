"""G03 scoped evidence reconciliation and actual HSK/common import preview.
No release, admission change, or new concrete-subject package."""
from pathlib import Path
from collections import Counter
import hashlib,json,sys,os
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R));sys.path.insert(0,str(D/'g03-registration-activation'))
from controller import resolve,admit
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,dig
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
a,tasks,pins=resolve();dispatch=admit(a,tasks,pins,'G03')
assert len(dispatch['checked'])==22 and not dispatch['gate_accepted']
S=D/'g03-hsk-registration-delta/g03-scope-screening.json';screen=load(S)
scope={x['id']:x for x in screen['rows']}
P=D/'g03-d2-applicability/claim-crosswalk.json';cw=load(P)
prior={}
sources=[('g03-d2-applicability/k10-semantic.json',7266803140),('g03-d2-priority/semantic-results.json',7267144449),('g03-delta-union/direct-semantic.json',7267685022)]
for f,comment in sources:
 for i,x in enumerate(load(D/f)['rows']):
  assert x['id'] not in prior
  prior[x['id']]=dict(source=pin(D/f),index=i,review_comment=comment,disposition='ACCEPTED_RESTRICTED_PARTIAL')
full={'K10.02.01.RQ01','K10.03.02.RQ01','H07.01.01.RQ01'}
unresolved={'K02.06.03.RQ01','K04.04.01.RQ01','K04.04.02.RQ01'}
for k in full:prior[k]['disposition']='ACCEPTED_FULL_FINITE_ONLY'
for k in unresolved:prior[k]['disposition']='REVIEWED_UNRESOLVED'
assert Counter(v['disposition'] for v in prior.values())=={'ACCEPTED_FULL_FINITE_ONLY':3,'ACCEPTED_RESTRICTED_PARTIAL':83,'REVIEWED_UNRESOLVED':3}
# Actual materialization from the exact reviewed HSK/common catalog (not a published catalog).
selection=D/'g03-hsk-contract-migration/selection.json';s=load(selection)
cat={(z['package'][0],z['package'][1]):ManifestPin(z['manifest']['path'],z['manifest']['sha256']) for z in s['catalog']}
assert all(k[0] in ('learning-core','learning-process','chinese','evidence') for k in cat)
ep=s['extension'];foreign=[]
def audit(e,args):
 if e=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]))
  if any(x.startswith('other-subject') for x in p.parts):foreign.append(str(p));raise RuntimeError('FOREIGN_PACKAGE_OPEN')
sys.addaudithook(audit)
im=Importer(R,mode='research',catalog=cat,extension=ManifestPin(ep['path'],ep['sha256']))
try:
 for k in s['roots']:im._load(tuple(k),set())
 links={k:im._validate_refs(k) for k in im.packages}
 for k,v in links.items():im._materialize(k,v)
 assert (len(im.connections),sum(len(x[3]) for x in im.packages.values()),sum(map(len,links.values())))==(19,12601,29971)
 gate=RestrictedAdmission(im,D/'g03-scope-adjudication/adjudication-input.json',D/'g03-r01-r05-source-rebuild/results.json')
 mf=D/'g03-r05-admission/admission-manifest.json'
 assert gate.bind_manifest(mf,sha(mf))=='BOUND_RESTRICTED_RESEARCH_ONLY'
 rows=[];qcache={};counts=Counter();claim_counts=Counter()
 for x in cw['rows']:
  id=x['id'];owner=x['owner'];assert id in scope and scope[id]['owner']==owner
  if id in prior:
   rows.append(dict(id=id,owner=owner,existing=prior[id],new_review_required=False))
   continue
  p=R/tasks[owner]['qualification_receipt'];q=qcache.get(owner)
  if q is None:q=load(p);qcache[owner]=q
  oldq=R/tasks[owner]['current_receipt'];r=load(oldq)
  assert q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input']
  exact=[];source=[];prose=[];method=[];excluded=[]
  for i,z in enumerate(x['claims']):
   k=key(z['ref']);rr=gate.records[k]
   assert dig(rr)==z['raw_sha256'] and dig(load_record(im,z['ref']))==z['sql_sha256']
   assert rr['statement']==z['statement'] and rr['conditions']==z['conditions'] and rr['negative_boundary']==z['negative']
   disp=z['disposition'];claim_counts[disp]+=1
   if disp=='EXCLUDED_EXACT_DO_NOT_CONSUME':
    assert k in gate.excluded;excluded.append(i);continue
   assert k not in gate.excluded and k not in gate.tainted
   if disp=='REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY':exact.append(i)
   elif disp=='REUSE_SOURCE_PREDICATE_ONLY':source.append(i)
   elif disp=='REQUIRES_PROSE_SCOPE_INTERPRETATION':prose.append(i)
   elif disp=='REQUIRES_METHOD_POLICY_APPLICABILITY':method.append(i)
   else:raise ValueError(disp)
  cls='PROPOSED_EXACT_RESTRICTED_REFERENCE_OR_SOURCE_SCOPE_REUSE' if exact or source else 'PROSE_SCOPE_ONLY_REFERENCE_REVIEW_REQUIRED'
  counts[cls]+=1
  # A restricted fact/source witness is not full professional requirement adequacy;
  # all original predicates stay traceable and no unreviewed prose is enabled.
  route=scope[id]['scope'];mixed=route=='COMMON_METHOD_RETAIN_NON_HSK_CONCRETE_WITNESS_DEFER'
  rows.append(dict(id=id,owner=owner,proposed_disposition=cls,scope_route=route,requirement=x['scope'],negative=x['negative'],qualification=pin(p),candidate_receipt=pin(oldq),scope_digest=dig(q.get('scope',q.get('scope_restriction'))),exact_claim_indices=exact,source_only_indices=source,prose_pending_indices=prose,method_policy_pending_indices=method,excluded_indices=excluded,concrete_non_hsk_positive='DEFERRED' if mixed else None,residual='Independent requirement-specific scope/negative adequacy; no empirical/authority/rights expansion; unresolved applicable predicate must be filled or explicitly adjudicated, not PASS',full_requirement='NOT_GRANTED',active_premise='NOT_GRANTED',new_review_required=True))
 assert len(rows)==440 and sum(counts.values())==351
 assert counts=={'PROPOSED_EXACT_RESTRICTED_REFERENCE_OR_SOURCE_SCOPE_REUSE':257,'PROSE_SCOPE_ONLY_REFERENCE_REVIEW_REQUIRED':94}
 # High-value representative refusal from actual unchanged gate, not new test matrix.
 k=next(k for k in gate.excluded if k in gate.claimrows)
 consumer=next(iter(gate.pairs))[0];rr=gate.records[k]
 from tools.knowledge_import.restricted_admission import ref
 req=dict(mode='RESTRICTED_RESEARCH',operation='EXACT_COMPOSITION_REFERENCE',ref=ref(k),consumer=ref(consumer),manifest_sha256=gate.manifests[k[:2]],record_sha256=dig(rr),conditions=rr['conditions'],negative_boundary=rr['negative_boundary'])
 denied=gate.lookup(req);assert denied['status']=='HOLD_EXCLUDED_OR_NONCANDIDATE'
 assert not foreign and all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
 save(H/'complement-reconciliation.json',dict(status='ACTUAL_EVIDENCE_RECONCILIATION_CANDIDATE_SEMANTIC_REVIEW_PENDING',authority=pin(R/'docs/implementation/active-registration.json'),dispatch=dispatch,scope_screen=pin(S),crosswalk=pin(P),selection=pin(selection),prior_count=89,prior_counts=dict(Counter(v['disposition'] for v in prior.values())),candidate_counts=dict(counts),claim_counts=dict(claim_counts),actual_closure=dict(packages=19,records=12601,typed_refs=29971,foreign_opens=len(foreign),persistent_sqlite=False,excluded_refusal=denied['status']),rows=rows))
 print('COMPLEMENT',len(rows),'previous89',dict(counts),'claims',dict(claim_counts),'actual HSK/common closure19/12601/29971; excluded refusal')
finally:im.close()
