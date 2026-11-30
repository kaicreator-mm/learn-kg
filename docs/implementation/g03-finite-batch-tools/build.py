"""Separate candidate with original fixed annotations, contextual source identity only."""
import importlib.util,sys
if not __debug__:raise RuntimeError("Optimized Python is not supported by author checks")
from pathlib import Path
H=Path(sys.argv[1]).resolve();ROOT=Path(__file__).resolve().parents[3];D=H.parent;assert H.parent==ROOT/"docs/implementation";sys.path.insert(0,str(ROOT))
import json
config=json.loads((H/"build-config.json").read_text());slug=config["slug"];assert slug==H.name
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K=config['package_id'];E='evidence';V=config['version'];b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);sources={};source_map=r.get('sources') or {config['single_source_id']:r['source']}
assert len({z['rq'] for z in r['design']})==len(r['design']) and len({z['id'] for z in r['cases']})==len(r['cases'])
assert {z['rq'] for z in r['design']}=={z['rq'] for z in r['cases']}
assert {z['rq'].split('.')[0] for z in r['design']}==set(config['owners'])
for n,z in source_map.items():
 prior=ROOT/z['prior_artifact']['path'];assert sha(prior)==z['prior_artifact']['sha256'];v=load(prior)
 for part in z['prior_artifact']['pointer'].split('/')[1:]:v=v[int(part)] if isinstance(v,list) else v[part.replace('~1','/').replace('~0','~')]
 assert dig(v)==z['prior_artifact']['value_sha256']
 # Bind every original source field except explicitly narrowed contextual scope.
 # New provenance metadata is allowed; an existing identity field cannot change or disappear.
 if type(v) is not dict or type(z) is not dict or any(k not in z or canon(z[k])!=canon(val) for k,val in v.items() if k!='scope'):
  raise ValueError('SOURCE_IDENTITY_MISMATCH')
 if set(z)-set(v)-{'prior_artifact','scope'}:raise ValueError('SOURCE_UNDECLARED_FIELDS')
 if z.get('rights')!='HOLD' or type(z.get('scope')) is not str or not z['scope']:raise ValueError('SOURCE_SCOPE_OR_RIGHTS')
 sources[n]=add(E,'EVIDENCE','Source',config['source_prefix']+'.'+n,[pr(rp,('/sources/'+n if 'sources' in r else '/source'),'ACTUAL_PRESERVED_CONTEXTUAL_SOURCE'),pr(prior,z['prior_artifact']['pointer'],'PRIOR_ACCEPTED_SOURCE_IDENTITY')],[z['scope']],'No empirical validation of authored Chinese examples, publication permission, real learner, or general language parser.',title=n,identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator='Exact prior artifact and preserved source hashes',recorded_rights='HOLD')
coverage=[]
for i,z in enumerate(r['design']):
 q=z['rq'];o=q[:3];req=ROOT/'docs/drafts/s01'/f'{o}-requirements.json';ix,t=next((j,t) for j,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.'+config['claim_suffix']+'.C01';cr=ref(K,o,'Claim',cid);pp=[pr(rp,'/design/'+str(i),'ORIGINAL_FIXED_ANNOTATION_METHOD'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Fixed original annotated Chinese examples and stipulated context; no source-derived grammar claim or general classifier.',z['residual']];neg=t['negative_boundary']
 tr=add(K,o,'Topic',tid,[pp[1]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[1]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,o,'Locator',cid+'.LOC',pp,cond,neg,source_ref=sources[z['source']],location='Prior contextual source identity only; original annotations and actual finite case outputs are separate in results.json.',attribution='RECORDED_NOT_REVERIFIED',verification='Actual preserved source pin, no empirical validation of original example.')
 def relation(id,typ,fr):
  add(K,o,'Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 relation(cid+'.EVIDENCE','evidence_for',loc);cs=[];vs=[];views=set()
 for j,c in enumerate(r['cases']):
  if c['rq']!=q:continue
  assert c['passed'] is True and dig(c['input'])==c['input_sha256'] and canon(c['author_expected'])==canon(c['actual']) and c['view'] in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE');views.add(c['view'])
  ci=cid+'.'+c['id'].split(':')[-1];pv=pp+[pr(rp,'/cases/'+str(j),'ACTUAL_AUTHOR_FINITE_CHECK')];vr=ref(K,o,'Validation',ci+'.VALIDATION')
  cc=add(K,o,'Case',ci,pv,cond,neg,target_refs=[cr],view=c['view'],input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);relation(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,o,'Validation',ci+'.VALIDATION',pv,cond,neg,target_refs=[cr],case_refs=[cc],method='Original finite annotation or context selection checks; no real human observation or general language inference.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
 add(K,o,'Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual'],finite_executed_views=sorted(views),unexecuted_views=sorted({'FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'}-views),full_view_closure=False))
mf={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/(slug+'-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else config['owners'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) and not c.execute('PRAGMA foreign_key_check').fetchall() for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),author_checks=len(r['cases']),new_partial_candidate=len(coverage),independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
