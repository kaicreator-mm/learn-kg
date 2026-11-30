"""Separate candidate package with exact finite cases; missing views remain HOLD."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='learning-core';E='evidence';V='0.1.0-g03-k0506-methods2-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);source=r['source'];prior=ROOT/source['prior_artifact']['path'];assert sha(prior)==source['prior_artifact']['sha256']
sr=add(E,'EVIDENCE','Source','G03.K0506.METHODS2.WWC',[pr(rp,'/source','ACTUAL_PRESERVED_SOURCE_SCOPE'),pr(prior,source['prior_artifact']['pointer'],'PRIOR_ACCEPTED_SOURCE_POINTER')],['Official recommendation webpage, context only; new practice designs original.'],'No group effect, universal learning strategy or publication rights.',title='WWC Organizing Instruction and Study to Improve Student Learning recommendation web body',identifier=source['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(source),recorded_locator='Prior source and 4 exact recommendation anchor pointers',recorded_rights='HOLD')
coverage=[]
for i,z in enumerate(r['design']):
 q=z['rq'];o=q[:3];req=ROOT/'docs/drafts/s01'/f'{o}-requirements.json';ix,t=next((j,t) for j,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.METHODS2.C01';cr=ref(K,o,'Claim',cid);pp=[pr(rp,'/design/'+str(i),'ORIGINAL_FINITE_METHOD_DESIGN'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Fixed original synthetic task, no authenticated learner, educational outcome or source approval.',z['residual']];neg=t['negative_boundary']
 tr=add(K,o,'Topic',tid,[pp[1]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[1]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,o,'Locator',cid+'.LOC',pp,cond,neg,source_ref=sr,location='Contextual prior WWC recommendation anchors; actual method original, not evidence for efficacy.',attribution='RECORDED_NOT_REVERIFIED',verification='Exact preserved source hash and prior anchor pointers; source scope limited.')
 def relation(id,typ,fr):
  add(K,o,'Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 relation(cid+'.EVIDENCE','evidence_for',loc);cs=[];vs=[];views=set()
 for j,c in enumerate(r['cases']):
  if c['rq']!=q:continue
  assert c['passed'] and dig(c['input'])==c['input_sha256'];views.add(c['view'])
  ci=cid+'.'+c['id'].split(':')[-1];pv=pp+[pr(rp,'/cases/'+str(j),'ACTUAL_AUTHOR_FINITE_CHECK')];vr=ref(K,o,'Validation',ci+'.VALIDATION')
  cc=add(K,o,'Case',ci,pv,cond,neg,target_refs=[cr],view=c['view'],input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);relation(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,o,'Validation',ci+'.VALIDATION',pv,cond,neg,target_refs=[cr],case_refs=[cc],method='Original finite task scoring or evidence planning, not real human performance or effect.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
 add(K,o,'Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual'],finite_executed_views=sorted(views),unexecuted_views=sorted({'FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'}-views),full_view_closure=False))
mf={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-k0506-methods2-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['K05','K06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),author_checks=len(r['cases']),new_partial_candidate=10,independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
