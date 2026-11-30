"""Separate canonical Chinese/evidence candidate; previous source receipts, no source promotion."""
import sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-h01-h06-nonaudio-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';dp=H/'design.json';r=load(rp);assert r['design_sha256']==sha(dp)
sources={}
for i,(p,h) in enumerate(sorted(r['source_pins'].items())):
 f=D/p;assert sha(f)==h
 sources[p]=add(E,'EVIDENCE','Source','G03.NONAUDIO.PRIOR.'+str(i),[pr(rp,'/source_pins/'+p.replace('~','~0').replace('/','~1'),'EXACT_PREVIOUS_ACCEPTED_ARTIFACT_PIN')],['Previously accepted limited source/engineering artifact only; no new source-body acquisition.'],'No empirical skill, normative source use or republication right.',title=p,identifier=rel(f),access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(dict(path=rel(f),sha256=h)),recorded_locator=rel(f),recorded_rights='Previous restricted scope, rights HOLD.')
spec=[
 ('H01.05.02.RQ01','有限11个已核验拼音实例中显式声明编号/标调表示；实际Unicode正反转换及分解形式归一，0为项目中性调约定；混用体系或超出范围拒绝。','未建立注音符号与拼音、IPA、所有音节与声调、语流变调的通用转换规则，也不推出实际发音。',[('g03-h01-phonetics/results.json','/tone_marks'),('g03-h01-phonetics/results.json','/pages/4'),('g03-h01-phonetics/results.json','/pages/5')]),
 ('H06.04.01.RQ01','固定木水永回四个字的来源主笔画类别/数量及顺序比较，保持键入文本和合成笔画类别事件独立；键入正确不证明手写，类别一致不证明字形几何或真实独立笔迹。','真实字形产出、笔迹轨迹、笔画方向、工具/设备可及性、独立手写量规与实际评价未证。',[('g03-h02-norm/results.json','/official_rows/'+c) for c in ('木','水','永','回')]),
 ('H06.05.02.RQ01','原创中文图书馆公告至英文的有限受众/目的中介任务：分开核对关门与还书语义、预先规定的受众称呼/结束语和独立性；内容准确不能替代任务约定语体。','真实语境语用适当性、自由文本语义/跨语言中介有效性、多受众文化差异、真实互动与评价未证；预设语体不是普遍适用规则。',[('g03-h05-h06-views/results.json','/source'),('g03-h06-readwrite/results.json','/sources/0'),('g03-hsk-body-p-reuse/source-results.json','/anchors/2')]),
 ('H06.05.03.RQ01','原创中译英固定笔译任务中精确允许的表达和错误样本、合成用时、字典辅助、机译/生成答案及缺失分别评价；口译无实际声音与量规直接HOLD。','真实口译音频、实际用时、自由文本译文评价、辅助工具真实记录、跨语际能力及独立测量未证；固定时限是项目约定非标准。',[('g03-hsk-body-p-reuse/source-results.json','/anchors/2'),('g03-h06-readwrite/results.json','/sources/0'),('g03-h06-readwrite/results.json','/sources/2')])]
coverage=[]
for q,stmt,res,links in spec:
 o=q[:3];req=R/'docs/drafts/s01'/(o+'-requirements.json');ix,t=next((i,t) for i,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.NONAUDIO.C01';cr=ref(K,o,'Claim',cid)
 pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT'),pr(dp,{'H01.05.02.RQ01':'/notation','H06.04.01.RQ01':'/stroke','H06.05.02.RQ01':'/notice','H06.05.03.RQ01':'/translation'}[q],'ORIGINAL_FINITE_METHOD_DESIGN')]
 cond=['Finite original research fixture only; exact prior source context, no new source qualification.',res];neg=t['negative_boundary']
 tr=add(K,o,'Topic',tid,[pp[0]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[0]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 locs=[]
 for j,(p,ptr) in enumerate(links):
  pv=pp+[pr(D/p,ptr,'PREVIOUS_ACCEPTED_EXACT_CONTEXT_ONLY')]
  locs.append(add(K,o,'Locator',cid+'.LOC.'+str(j),pv,cond,neg,source_ref=sources[p],location=rel(D/p)+'#'+ptr,attribution='RECORDED_NOT_REVERIFIED',verification='Prior exact source receipt/context, not new external source or approved norm.'))
 cs=[];vs=[]
 for i,c in enumerate(r['cases']):
  if c['rq']!=q:continue
  assert c['passed'] and c['input_sha256']==dig(c['input']) and c['actual']==c['author_expected']
  p=pp+[pr(rp,'/cases/'+str(i),'ACTUAL_AUTHOR_FINITE_CHECK')];ci=cid+'.C'+str(i);vr=ref(K,o,'Validation',ci+'.V')
  # Finite results are not inflated into four-view evidence.
  view='REVERSE' if c['id'].startswith(('reverse:','nfd:')) else 'FORWARD' if c['id'].startswith('forward:') else 'COUNTEREXAMPLE' if isinstance(c['actual'],str) and c['actual'].startswith(('HOLD','NOT_')) else 'FORWARD'
  ca=add(K,o,'Case',ci,p,cond,neg,target_refs=[cr],view=view,input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  va=add(K,o,'Validation',ci+'.V',p,cond,neg,target_refs=[cr],case_refs=[ca],method='Finite actual author predicate, not independently sealed or human outcome.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=c['input_sha256'],result_digest=dig(c['actual']),run_status='BUILDER_RUN')
  cs.append(ca);vs.append(va)
 add(K,o,'Claim',cid,pp+[pr(D/p,ptr,'PREVIOUS_ACCEPTED_EXACT_CONTEXT_ONLY') for p,ptr in links],cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=stmt,source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=res,checks=len(cs)))
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-h01-h06-nonaudio-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H01','H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for z in coverage:assert len(load_record(im,z['claim'])['case_refs'])==z['checks']
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,records=sum(map(len,b.rows.values())),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
