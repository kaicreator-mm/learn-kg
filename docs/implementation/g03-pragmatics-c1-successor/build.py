import sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-pragmatics-source-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,k) for k in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);q=r['rq'];req=R/'docs/drafts/s01/H05-requirements.json';ix,t=next((i,z) for i,z in enumerate(load(req)['records']) if z['requirement_id']==q);tid=t['d3_id'];cid=tid+'.APOLOGY.C01';cr=ref(K,'H05','Claim',cid)
res='仅2019年发表的北方大陆与台北74名受试者口头语篇补全任务摘要；缺全文、原始数据、具体年龄/语境匹配、当前地域代表性及例外的完整实证。'
cond=['Exact institutional abstract only, source-sample and task-bound, no population prediction.',res];neg=t['negative_boundary']
pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT'),pr(rp,'/facts','ACTUAL_ABSTRACT_PREDICATES')]
sr=add(E,'EVIDENCE','Source','G03.H05.APOLOGY.2019',[pr(rp,'/source','EXACT_ACTUAL_INSTITUTIONAL_ABSTRACT')],cond,neg,title='Su and Chang (2019) Mandarin apology variation',identifier=r['source']['doi'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(r['source']),recorded_locator=r['source']['url'],recorded_rights='Abstract consultation only; no republication or active norm.')
tr=add(K,'H05','Topic',tid,[pp[0]],cond,neg,label=t['label'],depth=3,parent_ref=None)
add(K,'H05','Requirement',q,[pp[0]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
loc=add(K,'H05','Locator',cid+'.LOC',pp+[pr(rp,'/anchors/0','ACTUAL_ABSTRACT_LOCATOR')],cond,neg,source_ref=sr,location=rel(rp)+'#/anchors/0',attribution='RECORDED_NOT_REVERIFIED',verification='Exact captured institutional abstract; bibliography repeat is not independent study.')
add(K,'H05','Relation',cid+'.EVIDENCE',pp,cond,neg,relation_type='evidence_for',from_ref=loc,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
add(K,'H05','Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement='2019年发表的道歉研究摘要报告北方大陆40人、台北34人的口头语篇补全任务。两组策略顺序与依语境的偏好相近，前一组使用策略数量更多；报告地区与权势关系交互、台北样本特定道歉标记的性别差异，而权势与性别交互未检出、冒犯严重度作用不清楚。不可推断某地区每个人的惯例或规定当前行为。',source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-pragmatics-source-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H05'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values());assert len(load_record(im,cr)['locator_refs'])==1
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=[dict(rq=q,claim=cr,proposed_full=False,remaining=res)],records=sum(map(len,b.rows.values())),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
