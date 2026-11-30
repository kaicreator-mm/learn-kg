"""Independent candidate package; no registered owner replacement."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-h06-readwrite-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';dp=H/'design.json';r=load(rp);sources={}
for i,z in enumerate(r['sources']):
 sources[z['id']]=add(E,'EVIDENCE','Source','G03.H06.RW.'+z['id'],[pr(rp,'/sources/'+str(i),'ACTUAL_PINNED_SOURCE_BODY')],['Framework/test description only.'],'No official test reproduction, general proficiency or publication permission.',title=z['id'],identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights=z['rights'])
coverage=[]
for i,z in enumerate(load(dp)):
 q=z['rq'];o='H06';req=ROOT/'docs/drafts/s01/H06-requirements.json';ix,t=next((j,t) for j,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.RW.C01';cr=ref(K,o,'Claim',cid);pp=[pr(dp,'/'+str(i),'ORIGINAL_FINITE_METHOD_DESIGN'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Fixed original synthetic text tasks; source is contextual framework, not validated scoring or learner evidence.',z['residual']];neg=z['negative']
 tr=add(K,o,'Topic',tid,[pp[1]],cond,t['negative_boundary'],label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[1]],cond,t['negative_boundary'],topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,o,'Locator',cid+'.LOC',pp,cond,neg,source_ref=sources[z['source']],location='Normalized source block indices '+str(z['anchors'])+'; exact block hashes in results.json.',attribution='RECORDED_NOT_REVERIFIED',verification='Actual source bytes checked; independent interpretation pending.')
 def reln(id,typ,fr):
  add(K,o,'Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 reln(cid+'.EVIDENCE','evidence_for',loc)
 cs=[];vs=[]
 for j,c in enumerate(r['cases']):
  if c['rq']!=q:continue
  assert c['passed'] and dig(c['input'])==c['input_sha256']
  ci=cid+'.'+c['view'];pv=pp+[pr(rp,'/cases/'+str(j),'ACTUAL_AUTHOR_FINITE_CHECK')];vr=ref(K,o,'Validation',ci+'.VALIDATION')
  cc=add(K,o,'Case',ci,pv,cond,neg,target_refs=[cr],view=c['view'],input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);reln(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,o,'Validation',ci+'.VALIDATION',pv,cond,neg,target_refs=[cr],case_refs=[cc],method='Original bounded author check; no independent Oracle or empirical outcome.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
 assert len(cs)==4
 add(K,o,'Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual']))
manifests={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-h06-readwrite-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 mf=d/(k+'.manifest.json');save(mf,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(manifests[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));manifests[k]=mf
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in manifests.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in manifests.items()},import_result=result,coverage=coverage,H07_source_reuse=r['H07_source_reuse'],counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),author_checks=36,prior_source_only=3,independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
