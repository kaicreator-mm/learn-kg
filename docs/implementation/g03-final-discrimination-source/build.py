import sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-final-discrimination-source-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,k) for k in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);q='H06.01.01.RQ01';req=R/'docs/drafts/s01/H06-requirements.json';ix,t=next((i,t) for i,t in enumerate(load(req)['records']) if t['requirement_id']==q)
tid=t['d3_id'];cid=tid+'.AX.C01';cr=ref(K,'H06','Claim',cid);neg=t['negative_boundary'];remaining='两项研究集中于元音/同一音位条件变体；未取得原始刺激和逐次作答，未建立声母、声调实际听辨、独立听者、授权、设备及有效中文听辨任务；无真实能力或完整资格。'
cond=['Exact research source consultation and synthetic arithmetic only; no actual listening.',remaining]
pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
tr=add(K,'H06','Topic',tid,pp,cond,neg,label=t['label'],depth=3,parent_ref=None)
add(K,'H06','Requirement',q,pp,cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
sources={}
for key,z in r['sources'].items():
 sources[key]=add(E,'EVIDENCE','Source','G03.FINAL.AX.'+key.upper(),[pr(rp,'/sources/'+key,'EXACT_ACTUAL_SOURCE_BYTES')],cond,neg,title=z['title'],identifier=z['doi'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights='Consultation only; no stimulus or delivery right approved.')
locs=[]
for key,z in r['anchors'].items():
 locs.append(add(K,'H06','Locator',cid+'.LOC.'+key,pp+[pr(rp,'/anchors/'+key,'EXACT_SOURCE_LOCATOR')],cond,neg,source_ref=sources[z['source']],location=rel(rp)+'#/anchors/'+key,attribution='RECORDED_NOT_REVERIFIED',verification='Direct article evidence with exact normalized digest.'))
cs=[];vs=[]
for i,z in enumerate(r['checks']):
 assert z['passed'];p=pp+[pr(rp,'/checks/'+str(i),'ACTUAL_AUTHOR_FINITE_ARITHMETIC')]
 ci=cid+'.C'+str(i);vr=ref(K,'H06','Validation',ci+'.V')
 ca=add(K,'H06','Case',ci,p,cond,neg,target_refs=[cr],view='COUNTEREXAMPLE' if z['actual']=='HOLD' else 'FORWARD',input_spec=canon(z['input']),expected_spec=canon(z['expected_subset']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
 va=add(K,'H06','Validation',ci+'.V',p,cond,neg,target_refs=[cr],case_refs=[ca],method='Actual synthetic table arithmetic only; author subset expectations, no independent presealed Oracle.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(z['input']),result_digest=dig(z['actual']),run_status='BUILDER_RUN')
 cs.append(ca);vs.append(va)
add(K,'H06','Claim',cid,pp+[pr(rp,'/anchors','ACTUAL_SOURCE_PREDICATES'),pr(rp,'/source_count_reconciliation','ACTUAL_SOURCE_COUNT_RECONCILIATION'),pr(rp,'/checks','SYNTHETIC_STATISTICS_ONLY')],cond,neg,topic_id=tid,requirement_id=q,claim_type='SOURCE_REPORTED_TASK_DESIGN_AND_ORIGINAL_FINITE_METHOD',statement='Cao/Xu 2026 的48名初学者AX实验比较普通话/a/的四个条件变体：六条七级合成连续体，每条7个同刺激及10个差两级刺激试次，区分命中和同刺激误报，校正极端比例；实际4896计划、4873描述、4825有效同异反应。Zhu/Lee 2026的29人元音识别采用54项真实录音、一次呈现及六选一字符回应，报告特定样本的方向性混淆，不能用识别准确率代替AX辨别或认定字符反应本身为听觉证据。有限合成计数可算命中率与误报率，缺实际声音或真实听者时听辨资格不成立。',source_status='EXACT_CONSULT_ONLY_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-final-discrimination-source-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 c=load_record(im,cr);assert len(c['locator_refs'])==8 and len(c['case_refs'])==len(c['validation_refs'])==17
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=[dict(rq=q,claim=cr,proposed_full=False,remaining=remaining)],records=sum(map(len,b.rows.values())),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
