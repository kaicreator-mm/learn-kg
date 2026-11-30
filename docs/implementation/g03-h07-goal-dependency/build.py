"""H07 two restricted evidence candidates, no source normative admission."""
import sys,json,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-h07-goal-dependency-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,k) for k in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);req=R/'docs/drafts/s01/H07-requirements.json';records=load(req)['records'];coverage=[]
for p in r['artifacts']:assert sha(R/p['path'])==p['sha256']
source=add(E,'EVIDENCE','Source','G03.H07.GOAL.ENGINEERING',[pr(rp,'/artifacts','EXACT_ACCEPTED_ENGINEERING_AND_CONTEXT_ARTIFACTS')],['Fixed original research task; exact previous accepted output and actual SQL binding reads.'],'No normative standard use, empirical learner capability or publication grant.',title='Bounded H07 goal and dependency engineering evidence',identifier='G03.H07.GOAL.ENGINEERING',access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(r['artifacts']),recorded_locator=rel(rp),recorded_rights='Research only; underlying source rights HOLD.')
for q,stmt,res,ptrs in [
 ('H07.04.01.RQ01','固定书面购物目标绑定任务、技能、观测、两个原子词汇对象与三槽量规；角色词、商品、确认均正确且独立才满足本次任务标准。辅助满分、缺失、生成答案均不证明达标。','官方能力描述逐项对应、完整知识成员、真实跨情境任务、可靠评分及能力资格缺；不推出HSK等级。',['/bindings','/prior_cases','/criterion_checks']),
 ('H07.04.02.RQ01','固定购物任务中角色表现是合取评分所需条件，不是必先学习的课程；词形到角色是推荐顺序，角色证据已足时直接执行目标任务候选，缺失时推荐角色复核。另一固定课程项目图接受省略或反向推荐而拒绝把推荐改成必要边。','一般课程路径、真实必要先修或替代路径等效、各级标准成员和授权未验证；不推断HSK级别、标准前提或教学效果。',['/bindings','/prior_cases','/alternative_paths'])]:
 ix,t=next((i,z) for i,z in enumerate(records) if z['requirement_id']==q);tid=t['d3_id'];cid=tid+'.GOAL.C01';cr=ref(K,'H07','Claim',cid)
 pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]+[pr(rp,p,'EXACT_BOUNDED_ENGINEERING_EVIDENCE') for p in ptrs]
 cond=['Fixed research fixture only; no source normative field or active premise.',res];neg=t['negative_boundary']
 tr=add(K,'H07','Topic',tid,[pp[0]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,'H07','Requirement',q,[pp[0]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,'H07','Locator',cid+'.LOC',pp,cond,neg,source_ref=source,location=canon(ptrs),attribution='RECORDED_NOT_REVERIFIED',verification='Exact previous scoped outcomes and new limited SQL/criterion checks; no new independent oracle.')
 cases=[];vals=[]
 if q.endswith('04.01.RQ01'):
  for i,z in enumerate(r['criterion_checks']):
   caseid=cid+'.C'+str(i);vr=ref(K,'H07','Validation',caseid+'.V');p=pp+[pr(rp,'/criterion_checks/'+str(i),'ACTUAL_AUTHOR_FINITE_CHECK')]
   inp={k:z[k] for k in ('slots','assisted')}
   ca=add(K,'H07','Case',caseid,p,cond,neg,target_refs=[cr],view='FORWARD' if z['criterion']=='MET_IN_THIS_FIXTURE_ONLY' else 'COUNTEREXAMPLE',input_spec=canon(inp),expected_spec=z['criterion'],oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
   va=add(K,'H07','Validation',caseid+'.V',p,cond,neg,target_refs=[cr],case_refs=[ca],method='Exhaustive fixed 3 binary slots x assistance predicate; no raw new learner response.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(inp),result_digest=dig(z),run_status='BUILDER_RUN')
   cases.append(ca);vals.append(va)
 add(K,'H07','Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=stmt,source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cases,validation_refs=vals,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,new_author_checks=len(cases),remaining=res,full='NOT_GRANTED'))
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-h07-goal-dependency-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H07'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for z in coverage:assert len(load_record(im,z['claim'])['case_refs'])==z['new_author_checks']
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,records=sum(len(x) for x in b.rows.values()),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
