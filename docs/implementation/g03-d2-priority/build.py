"""Actual direct-anchor successor + bounded semantic reuse, not approval."""
import json,sys,collections,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def artifact(p,ptr=None):
 p=ROOT/p;z=dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 if ptr is not None:
  v=load(p)
  for s in ptr.split('/')[1:]:v=v[int(s)] if type(v)is list else v[s]
  z.update(pointer=ptr,value_sha256=dig(v))
 return z
cross=D/'g03-d2-applicability/claim-crosswalk.json';x=load(cross);rows={r['id']:r for r in x['rows']};claims={key(c['ref']):(r,c) for r in rows.values() for c in r['claims']}
packet=D/'g03-scope-adjudication/adjudication-input.json';p=load(packet)
fae={o['owner'] for o in p['composition_owners']}
spec=importlib.util.spec_from_file_location('dur_priority',D/'v01-durable-cq/run.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);im=m.imp()
try:
 shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
 gate=RestrictedAdmission(im,packet,D/'g03-r01-r05-source-rebuild/results.json')
 mf=D/'g03-r05-admission/admission-manifest.json';assert gate.bind_manifest(mf,sha(mf))=='BOUND_RESTRICTED_RESEARCH_ONLY'
 edges=[];sets=collections.defaultdict(set)
 for a,ptr,k,role in gate.edges:
  if k not in claims or a[3]!='CompositionSpec':continue
  o=a[2];group='FAE' if o in fae else 'P' if o in {'P%02d'%i for i in range(1,11)} else 'K_LOCAL' if o.startswith('K') else 'OTHER'
  r,c=claims[k];assert dig(gate.records[k])==c['raw_sha256']
  assert dig(load_record(im,ref(a))) # actual projection pin below
  sets[group].add(k)
  edges.append(dict(group=group,origin=ref(a),pointer=ptr,target=ref(k),origin_status=gate.records[a]['status'],target_status=gate.records[k]['status'],origin_sha256=dig(gate.records[a]),target_sha256=dig(gate.records[k]),origin_sql_sha256=dig(load_record(im,ref(a))),target_sql_sha256=c['sql_sha256'],origin_manifest_sha256=gate.manifests[a[:2]],target_manifest_sha256=gate.manifests[k[:2]],role=role,potential_origin_taint=a in gate.tainted,potential_target_taint=k in gate.tainted,excluded_target=k in gate.excluded,requirement=r['id'],release_necessity='NOT_ESTABLISHED',active_premise='NOT_GRANTED'))
 assert {k:len(v) for k,v in sets.items()}=={'FAE':40,'P':31,'K_LOCAL':25}
 union=set().union(*sets.values());assert len(union)==76
 for k,(r,c) in claims.items():assert set(c['direct_consumers'])=={e['origin']['owner'] for e in edges if key(e['target'])==k and e['group']=='FAE'}
 index=[]
 for k in sorted(union):
  r,c=claims[k];es=[e for e in edges if key(e['target'])==k]
  index.append(dict(ref=ref(k),requirement=r['id'],direct_FAE_consumers=sorted({e['origin']['owner'] for e in es if e['group']=='FAE'}),direct_P_consumers=sorted({e['origin']['owner'] for e in es if e['group']=='P'}),direct_K_local_consumers=sorted({e['origin']['owner'] for e in es if e['group']=='K_LOCAL'}),edge_indices=[i for i,e in enumerate(edges) if key(e['target'])==k],priority='REVIEW_ACTUAL_CONSUMPTION_PREDICATE',release_necessity='NOT_ESTABLISHED'))
 save('anchor-overlay.json',dict(status='APPEND_ONLY_PRIORITY_INDEX_NOT_ADMISSION',base_crosswalk=artifact('docs/implementation/g03-d2-applicability/claim-crosswalk.json'),old_direct_consumers_semantics='FAE_ONLY',counts={k:len(v) for k,v in sets.items()},union=76,edges=edges,index=index,process_topic_candidates_not_direct=84))
 print('ANCHORS',len(union),'EDGES',len(edges),dict((k,len(v)) for k,v in sets.items()),flush=True)
finally:im.close()
# Reuse prior durable cases, exact inputs/results only within their previously accepted scope.
f='docs/implementation/g03-r07-durable/results.json';t='docs/implementation/g03-r07-text-session/results.json';o='docs/implementation/g03-r07-durable/outcome-results.json'
def cases(path,ids):
 v=load(ROOT/path);out=[]
 for i,c in enumerate(v['cases']):
  if c['id'] in ids:
   assert dig(c['actual'])==dig(c['expected']);out.append(dict(case_id=c['id'],actual=c['actual'],artifact=artifact(path,'/cases/'+str(i))))
 assert {c['case_id'] for c in out}==set(ids)
 return out
groups={'reading':cases(t,['actual_projection_and_scores','no_listening_substitution','event:generated','no_opt_in']),'authority':cases(t,['no_supervision','foreign_supervisor','request:actor','request:role','wrong_purpose','expiry_boundary','revoked','no_opt_in']),'exit':cases(f,['exit_fresh','exit_finish','fresh_process_restore'])+cases(t,['no_resume_after_exit','exit_stage']),'durable':cases(f,['fresh_process_duplicate','concurrent_cas','concurrent_budget','tampered_state','missing_state','no_reset_after_loss'])+cases(o,['failure_no_retry','failure_no_outcome'])}
sem=[]
for line in (H/'semantic.tsv').read_text().splitlines():
 i,covered,residual,g=line.split('\t');r=rows[i+'.RQ01'];cs=[c for c in r['claims'] if c['disposition'] in ('REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY','REUSE_SOURCE_PREDICATE_ONLY')];assert cs
 sem.append(dict(id=r['id'],original=r['scope'],negative=r['negative'],prior_restricted_scope=covered,residual=residual,claim_evidence=[dict(ref=c['ref'],sha256=c['raw_sha256'],sql_sha256=c['sql_sha256'],statement=c['statement'],conditions=c['conditions'],negative=c['negative'],source_status=c['source_status'],disposition=c['disposition'],qualification=c['qualification']) for c in cs],direct_anchors=[a for a in index if a['requirement']==r['id']],prior_case_group=g if g!='-' else None,prior_case_scope='FIXED_SYNTHETIC_TEXT_ONLY; DOES_NOT_CLOSE_ORIGINAL_FULL_REQUIREMENT' if g!='-' else None,disposition='REUSE_RESTRICTED_SCOPE_RESIDUAL_REQUIRED',full_requirement='NOT_GRANTED'))
assert len(sem)==26 and len({r['id'] for r in sem})==26
save('semantic-results.json',dict(status='AUTHOR_SEMANTIC_DISPOSITIONS_PENDING_REVIEW',prior_review=7266803140,groups=groups,rows=sem,counts=dict(new_semantic_rows=26,prior_claims=sum(len(r['claim_evidence']) for r in sem),prior_case_group_count=len(groups))))
# Adopt only exact #71 accepted finite math scope in separate complement ledger, not original208.
save('k10-finite-adoption.json',dict(status='CONTROLLER_ADOPTS_INDEPENDENT_FINITE_MATH_SCOPE_ONLY_NOT_REGISTERED',review_comment=7266803140,prior_base='c902e723fb9825c7cf14a892ae02153dfd394b15',records=[dict(id='K10.02.01.RQ01',scope='Fixed two-state, matching unassisted binary observation, valid probabilities, nonzero likelihood, Bayes before no-forgetting learning transition',prior_cases=['TR-F01','TR-F02','TR-F03','TR-F04','TR-F05','TR-F06','TR-F07'],boundary=rows['K10.02.01.RQ01']['negative']),dict(id='K10.03.02.RQ01',scope='Fixed exponential model, same declared units, positive h and lag, 0<p<1 for inverse, independent calculation only',prior_cases=['TR-F09','TR-F10','TR-F11','TR-F12','TR-F13'],boundary=rows['K10.03.02.RQ01']['negative'])],fixtures=artifact('knowledge/v0.1.0/trace-adaptation-resources-r1/finite-fixtures.json'),results=artifact('knowledge/v0.1.0/trace-adaptation-resources-r1/finite-results.json'),original208_unchanged=True,release_approval=False))
print('SEMANTIC',len(sem),'CLAIMS',sum(len(r['claim_evidence']) for r in sem),'CASE_GROUPS',len(groups),flush=True)
