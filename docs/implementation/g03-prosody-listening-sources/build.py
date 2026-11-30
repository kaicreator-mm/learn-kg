"""Direct source bounded claims; no normative activation or actual audio assessment."""
import sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-prosody-listening-sources-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);sources={}
for key,z in r['sources'].items():
 sources[key]=add(E,'EVIDENCE','Source','G03.PROSODY.LISTEN.'+key.upper(),[pr(rp,'/sources/'+key,'EXACT_ACTUAL_SOURCE_BYTES')],['Consultation-only source; bounded original study or documented test design.'],'No new listening or speaking outcome, norm activation or reproduction rights.',title=z['title'],identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights='Consultation only; no source reproduction or official rating.')
spec=[
 ('H01.03.04.RQ01','普通话宽焦点与动词焦点的产出研究摘要报告基频、时长和强度线索及明显说话者差异；另一项昌黎镇官话研究通过语境诱导宽/窄焦点和陈述/疑问交叉条件，报告句末窄焦点基频范围扩展及部分前焦点抬升，存在前焦点未抬升的情形。不能只凭响度判定重音。','普通话焦点研究仅摘要；昌黎镇官话非标准普通话，不能推广其模式；词重音、原始录音/时间对齐、真实听者和个体判定仍缺。',['focus_individual','cao_design','cao_focus']),
 ('H01.03.05.RQ01','昌黎镇官话论文采用4种句型×焦点组合条件，8人录制而7人纳入，宽焦点条件报告陈述低边界目标和疑问高边界目标，词汇调目标受协调；句末焦点另有基频扩展及可能前焦点抬升。由特定地方话实验不能推出标准普通话所有句型由句尾升降唯一确定。','地方话固定载体及诱导语境，排除焦点条件间变调方式改变的句对，非一般标准普通话、情绪或听辨实验；实际声学分段和情绪交互未建立。',['cao_design','cao_boundary','cao_focus']),
 ('H06.01.03.RQ01','ACTFL 2020听力指南第10页明确测试篇章主旨、支持细节与较高水平推断/联系，区分主旨和局部细节；当前LPT官方页面描述多篇目标语音频及题目，包含普通话。','英语等指南示例不转为中文材料；无实际音频交付、主旨题独立作答、可靠中文量规、错误归因或官方等级。',['guide_tasks','guide_criteria','lpt_format']),
 ('H06.01.04.RQ01','2020指南规定听觉材料细节与主旨是不同目标，并描述受监督及无字典语法参考的条件；LPT官方页面给出材料数量和每段题目数量。细节作答必须与任务和条件对应，不能由某次猜中认定独立听懂。','未取得逐题真实音频/答案、实际重听次数、记忆负担或独立评分；猜中边界为项目限制而非ACTFL实测结论。',['guide_conditions','guide_tasks','lpt_format']),
 ('H06.01.05.RQ01','2020指南将高阶听觉篇章推断和联系与直接信息提取区分，并指出对说话者意图的推断属于部分描述；当前LPT说明任务随篇章情境与文本类型变化。推断得分不能替代独立听觉辨别。','没有实际中文多解推断题、音频/上下文、候选理由或真实听者观察；不得据指南推出单一推断规则或官方等级。',['guide_tasks','guide_inference','lpt_criteria']),
 ('H06.02.05.RQ01','ACTFL OPI官方设计为非预演自发口语，使用核查、探查等访谈任务并整体考虑任务、语境、准确可懂性和篇章类型，受训评价者参与。固定脚本、代答或仅文本不能证明本人独立口头产出。','来源不提供本项目实际自发录音、AI辅助记录或独立评估；代答限制是原始项目边界，不宣称ACTFL具体AI检测方法。',['opi_task','opi_criteria']),
 ('H06.06.02.RQ01','真实现行测评服务的公开设计描述身份确认、测试者与应试者访谈角色、任务探查、认证评价者及情境适宜性；听力指南描述受监督计算机或平板测试。实际场景任务需分别记录资源、角色、授权与观察，不得以模拟通过替代真实胜任。','仅实际服务合同的公开说明，不是本项目真实任务运行、身份授权、设备可及、现场独立表现或真实世界迁移证据。',['opi_task','opi_criteria','guide_conditions'])
]
coverage=[]
for q,stmt,res,links in spec:
 o=q[:3];req=R/'docs/drafts/s01'/(o+'-requirements.json');ix,t=next((i,t) for i,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.SRC.C01';cr=ref(K,o,'Claim',cid)
 pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Actual direct source, bounded published design/findings only; no active norm or actual learner outcome.',res];neg=t['negative_boundary']
 tr=add(K,o,'Topic',tid,[pp[0]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[0]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 locs=[]
 for j,a in enumerate(links):
  z=r['anchors'][a];p=pp+[pr(rp,'/anchors/'+a,'ACTUAL_SOURCE_LOCATOR')]
  locs.append(add(K,o,'Locator',cid+'.LOC.'+str(j),p,cond,neg,source_ref=sources[z['source']],location=rel(rp)+'#/anchors/'+a,attribution='RECORDED_NOT_REVERIFIED',verification='Actual exact source predicate with normalized locator hash; no raw text reproduced.'))
 add(K,o,'Claim',cid,pp+[pr(rp,'/anchors/'+a,'ACTUAL_SOURCE_LOCATOR') for a in links],cond,neg,topic_id=tid,requirement_id=q,claim_type='SOURCE_REPORTED_FINDING_OR_DOCUMENTED_TASK_DESIGN',statement=stmt,source_status='EXACT_CONSULT_ONLY_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=res,anchor_ids=links))
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-prosody-listening-sources-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H01','H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for z in coverage:assert len(load_record(im,z['claim'])['locator_refs'])==len(z['anchor_ids'])
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,records=sum(map(len,b.rows.values())),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
