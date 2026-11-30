"""Isolated canonical evidence package; no registered owner replacement or active dependencies."""
import sys,json,hashlib,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('b',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='learning-process';E='evidence';V='0.1.0-g03-four-gap-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,k) for k in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);req=R/'docs/drafts/s01/process-view-requirements.json';v=load(req)
for p,h in r['source_pins'].items():assert sha(H/p)==h
scope={
 'F02':('RQ03','固定两个学科任务的学习单元、课程及项目组合验证，推荐顺序不得转化为必要先修。','开放课程/项目、实际先修语义、真实学习者及课程效果仍未证。'),
 'F04':('RQ03','有限数学预测实验、中文确认角色任务与数学创作产物实际程序评分；合成参与者与实际交付分离。','一般探索/角色互动/创作行为、真实授权、独立学习者行为及开放量规未证。'),
 'F05':('RQ03','实际读取原始本地文本资源，字节/摘要绑定，与明示合成语言和支持偏好或缺失分开记录。','真实发展条件、真实可及性、个体支持适宜性及授权未证。'),
 'F06':('RQ02','同项辅助与较简数值任务及独立不同任务的合成对比，实际分数比较规则执行，记录多个竞争模式，原因UNKNOWN。','认知负荷/提取/技能瓶颈的真实区分效度、实证及实际补救复测未证。')}
source=add(E,'EVIDENCE','Source','G03.FOURGAP.INTERNAL.EXECUTION',[pr(rp,'/source_pins','ACTUAL_INTERNAL_ENGINEERING_WITNESS')],['Original project synthetic research fixtures and actual computation only.'],'No real learner, authority, empirical causality or release.',title='Four bounded process predicate actual author execution',identifier='G03.FOURGAP.INTERNAL.EXECUTION',access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(r['source_pins']),recorded_locator=rel(rp),recorded_rights='Internal research only; no release approval.')
coverage=[]
for o,(n,stmt,res) in scope.items():
 q=o+'.'+n
 i,j,z=next((i,j,z) for i,w in enumerate(v['views']) for j,z in enumerate(w['requirements']) if z['id']==q)
 prior=v['views'][i];prov=[pr(req,'/views/'+str(i)+'/requirements/'+str(j),'EXACT_ORIGINAL_REQUIREMENT'),pr(rp,'/counts/'+o,'ACTUAL_AUTHOR_CHECKS')]
 cond=['Exact research fixture only; candidate evidence, not active premise.',res];neg=prior['negative_boundary']
 tid=o+'.GAP.'+n;cid=tid+'.FINITE.C01';cr=ref(K,o,'Claim',cid)
 tr=add(K,o,'Topic',tid,prov,cond,neg,label='Limited process evidence for '+q,depth=3,parent_ref=None)
 add(K,o,'Requirement',q,prov,cond,neg,topic_ref=tr,scope=z['scope'],source_leads=['Original process view requirement and actual candidate execution'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,o,'Locator',cid+'.LOC',prov,cond,neg,source_ref=source,location=rel(rp)+'#/cases (operation '+o+')',attribution='RECORDED_NOT_REVERIFIED',verification='Exact actual author finite run, no independent presealed oracle.')
 cases=[];vals=[]
 for j,c in enumerate(r['cases']):
  if c['operation']!=o:continue
  assert c['passed'] and c['input_sha256']==dig(c['input']) and c['actual_sha256']==dig(c['actual'])
  caseid=cid+'.CASE.'+str(j);val=ref(K,o,'Validation',caseid+'.VAL');p=prov+[pr(rp,'/cases/'+str(j),'ACTUAL_AUTHOR_FINITE_CHECK')]
  view='COUNTEREXAMPLE' if isinstance(c['actual'],str) else 'COMPOSITION' if o=='F02' else 'FORWARD'
  ca=add(K,o,'Case',caseid,p,cond,neg,target_refs=[cr],view=view,input_spec=canon(c['input']),expected_spec=canon(dict(status=c['expected_status'],scope='Author checked named status and runner predicates; not independently sealed full output.')),oracle_ref=val,actual_status='RECORDED_BUILDER_ONLY')
  va=add(K,o,'Validation',caseid+'.VAL',p,cond,neg,target_refs=[cr],case_refs=[ca],method='Actual bounded author runner assertions; exact result digest',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=c['input_sha256'],result_digest=c['actual_sha256'],run_status='BUILDER_RUN')
  cases.append(ca);vals.append(va)
 add(K,o,'Claim',cid,prov,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=stmt,source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cases,validation_refs=vals,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,case_count=len(cases),remaining=res,full='NOT_GRANTED'))
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-four-gap-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else sorted(scope),dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for z in coverage:
  c=load_record(im,z['claim']);assert len(c['case_refs'])==len(c['validation_refs'])==z['case_count']
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,records=sum(len(x) for x in b.rows.values()),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
