"""Restricted source-only H07 candidate; no language performance prediction or rights promotion."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-hsk-body-p-reuse-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'source-results.json';r=load(rp);sources={}
for k,z in r['sources'].items():
 sources[k]=add(E,'EVIDENCE','Source','G03.HSK.BODY.'+k,[pr(rp,'/sources/'+k,'ACTUAL_COMPLETE_HTTPS_MIRROR_PDF')],[z['scope']],'No publisher-byte equivalence, exam equivalence, learner qualification or permission to republish.',title='HSK syllabus third-party mirror',identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator='Exact preserved mirror PDF, normalized page anchors',recorded_rights='HOLD')
req=ROOT/'docs/drafts/s01/H07-requirements.json';requirements=load(req)['records'];coverage=[]
for i,z in enumerate(r['design']):
 q=z['rq'];ix,t=next((j,t) for j,t in enumerate(requirements) if t['requirement_id']==q);tid=t['d3_id'];cid=tid+'.BODY.C01';cr=ref(K,'H07','Claim',cid)
 pp=[pr(rp,'/design/'+str(i),'BOUNDED_SOURCE_PREDICATE'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 if q=='H07.03.04.RQ01':pp.append(pr(rp,'/membership','ACTUAL_NUMBERED_MEMBERSHIP_DIGESTS'))
 cond=['Exact captured mirror pages only; publisher-byte equality and publication permission not established.',z['residual']];neg=t['negative_boundary']+'；仅限镜像所选页面，不推断完整成员或资源许可。'
 tr=add(K,'H07','Topic',tid,[pp[1]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,'H07','Requirement',q,[pp[1]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 locs=[]
 for j in z['anchors']:
  a=r['anchors'][j];pv=pp+[pr(rp,'/anchors/'+str(j),'ACTUAL_SOURCE_LOCATOR')];lid=cid+'.LOC.'+str(j)
  loc=add(K,'H07','Locator',lid,pv,cond,neg,source_ref=sources[a['source']],location=canon(a),attribution='RECORDED_NOT_REVERIFIED',verification='Author exact PDF page digest and bounded predicate; no publisher-byte equality or rights grant.')
  locs.append(loc)
  add(K,'H07','Relation',lid+'.EVIDENCE',pv,cond,neg,relation_type='evidence_for',from_ref=loc,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 add(K,'H07','Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual'],actual_evidence_role='SOURCE_PAGE_ONLY',full_view_closure=False))
mf={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-hsk-body-p-reuse-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H07'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) and not c.execute('PRAGMA foreign_key_check').fetchall() for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),source_anchors=len(r['anchors']),new_partial_candidate=4,independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
