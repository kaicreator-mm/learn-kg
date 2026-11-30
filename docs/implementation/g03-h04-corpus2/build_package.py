"""Source-only candidate records; no reverse/intervention semantic credit."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-h04-corpus2-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);source=r['source'];prior=ROOT/source['prior_artifact']['path'];assert sha(prior)==source['prior_artifact']['sha256']
sr=add(E,'EVIDENCE','Source','G03.H04.CORPUS2.UD',[pr(rp,'/source','ACTUAL_PINNED_SOURCE_BODY'),pr(prior,source['prior_artifact']['pointer'],'PRIOR_ACCEPTED_CORPUS_IDENTITY')],['UD Chinese GSDSimp r2.16 basic dependencies, wiki genre.'],'Annotation license is not underlying content publication permission; no universal grammar or human ability.',title='UD Chinese GSDSimp r2.16 fixed annotation corpus',identifier=source['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(source),recorded_locator='Exact preserved source files and commit; row/block hashes in results.json',recorded_rights=source['rights'])
req=ROOT/'docs/drafts/s01/H04-requirements.json';requirements=load(req)['records'];coverage=[]
for i,z in enumerate(r['design']):
 q=z['rq'];ix,t=next((j,t) for j,t in enumerate(requirements) if t['requirement_id']==q);tid=t['d3_id'];cid=tid+'.CORPUS2.C01';cr=ref(K,'H04','Claim',cid)
 pp=[pr(rp,'/design/'+str(i),'ORIGINAL_BOUNDED_CORPUS_PREDICATE'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Fixed source version and explicitly enumerated token/dependency tuples; not sentence or learner frequency.',z['residual']];neg=t['negative_boundary']+'；零命中不证明不合语法。'
 tr=add(K,'H04','Topic',tid,[pp[1]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,'H04','Requirement',q,[pp[1]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 cs=[];vs=[];locs=[]
 def relation(id,typ,fr):
  add(K,'H04','Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 for j,c in enumerate(r['cases']):
  if c['query'] not in z['queries']:continue
  assert c['passed'] and c['actual']==c['author_expected'];ci=cid+'.'+c['query'];pv=pp+[pr(rp,'/cases/'+str(j),'ACTUAL_SOURCE_COUNT_AND_LOCATOR')];vr=ref(K,'H04','Validation',ci+'.VALIDATION')
  loc=add(K,'H04','Locator',ci+'.LOC',pv,cond,neg,source_ref=sr,location=canon(dict(query=c['query'],count=c['actual'],examples=c['examples'])),attribution='RECORDED_NOT_REVERIFIED',verification='Author exact corpus query; source row/block hashes; independent delta pending.')
  locs.append(loc);relation(ci+'.EVIDENCE','evidence_for',loc)
  x=dict(source_sha256=source['prior_artifact']['sha256'],query=c['query'],unit=c['unit']);y=dict(count=c['actual'],example_locators=c['examples'])
  cc=add(K,'H04','Case',ci,pv,cond,neg,target_refs=[cr],view='FORWARD',input_spec=canon(x),expected_spec=canon(y),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);relation(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,'H04','Validation',ci+'.VALIDATION',pv,cond,neg,target_refs=[cr],case_refs=[cc],method='Actual exact source retrieval and count only, not grammatical prediction; zero observed tuples is corpus absence.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(x),result_digest=dig(y),run_status='BUILDER_RUN'))
 add(K,'H04','Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual'],actual_evidence_role='SOURCE_COUNT_AND_LOCATOR_ONLY',forward_prediction_credit=False,reverse_credit=False,intervention_credit=False,counterexample_semantic_credit=False,full_view_closure=False))
mf={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-h04-corpus2-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H04'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),author_source_queries=len(r['cases']),source_locators=sum(len(c['examples']) for c in r['cases']),new_partial_candidate=11,independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
