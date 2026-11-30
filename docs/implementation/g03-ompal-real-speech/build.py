"""Restricted speech source candidates; no corpus/individual capability or delivery approval."""
import sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-ompal-real-speech-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';r=load(rp);assert r['license']['declared']=='CC-BY-4.0' and len(r['rows'])==6
meta=add(E,'EVIDENCE','Source','G03.OMPAL.METADATA',[pr(rp,'/sources','ACTUAL_SOURCE_BYTES_AND_SCORE_FILE_PINS'),pr(rp,'/license','DECLARED_EXACT_LICENSE_WITH_HOLD')],['Exact corpus commit and published aggregate annotations; external source only.'],'No new human phonetic adjudication, actual task authority or grant to deliver.',title='OMPAL source metadata and annotation files',identifier='10.21437/Interspeech.2025-983',access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(dict(commit=r['commit'],sources=r['sources'],attribution=r['attribution'],license=r['license'])),recorded_locator='https://github.com/phantomhsieh/OMPAL-corpus/tree/'+r['commit'],recorded_rights='CC BY 4.0 declared; independent artifact rights and task authority review pending.')
sources={}
for i,z in enumerate(r['rows']):
 sources[z['id']]=add(E,'EVIDENCE','Source','G03.OMPAL.WAV.'+z['id'],[pr(rp,'/rows/'+str(i),'EXACT_AUDIO_AND_SCORE_BINDING'),pr(rp,'/license','DECLARED_LICENSE')],['Exact WAV and score record digests; aggregate published scoring, not new listener judgment.'],'No individual proficiency, clinical, identity, general causal or delivery conclusion.',title='OMPAL exact audio asset '+z['id'],identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(dict(attribution=r['attribution'],source_path=z['source_path'],commit=r['commit'],file_sha256=z['file_sha256'],score_source=z['score_source'],score_pointer=z['score_pointer'],score_sha256=z['annotations']['record_sha256'],license=r['license'])),recorded_locator=z['url'],recorded_rights='CC BY 4.0 declaration; no release grant yet.')
spec=[
 ('H01.04.04.RQ01','固定真实普通话语料两个参考文本三个说话者的整文件时长、参考字数/文件秒、两种低能量阈值及两种基频范围测量；并列来源流利度/韵律评分，不能把低能量段、参考字数速率或F0直接解释为语流弱化、变调或可懂度。','实际语流分段、停顿标注、减弱/变调对齐、可懂度听者独立判别、真实语速定义及代表性仍缺。'),
 ('H06.02.01.RQ01','六个真实录音文件与原语料逐词声母、韵母、声调二值标注和整句发音准确度摘要严格绑定；实际PCM与基频测量仅作独立声学描述，不替代专家标注或直接评估可懂度。','无本项目独立听辨或听者可懂度测量、时间对齐、评分者逐人一致性、真实任务授权和开放口语表现。'),
 ('H06.02.02.RQ01','同参考文本录音的整文件时长、低能量段和基频检出情况分别记录，原语料流利度与韵律评分分列，不用单一速率代理替代流利度；合成正弦仅验证测量单位。','无实际修正/犹豫/停顿语义标注、真实语速与自然互动内容条件、真实评价者一致性和迁移。'),
 ('H06.02.03.RQ01','原语料在固定参考文本中分别提供声母、韵母、声调标注和整句发音准确度；计算有限标注正确数与分母，不把语音准确评分解释为语法词汇正确或完整口语准确性。','缺自由表达语法词汇评价、目标量规验证、独立任务条件和真实语法词汇原始产出。')]
coverage=[]
for q,stmt,res in spec:
 o=q[:3];req=R/'docs/drafts/s01'/(o+'-requirements.json');ix,t=next((i,t) for i,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.OMPAL.C01';cr=ref(K,o,'Claim',cid)
 pp=[pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT'),pr(rp,'/pairs','ACTUAL_MATCHED_REFERENCE_TEXT_DESCRIPTIVE_EVIDENCE')]
 cond=['Six exact public audio/annotation pairs; CC BY 4.0 declaration, rights and actual delivery admission HOLD.',res];neg=t['negative_boundary']
 tr=add(K,o,'Topic',tid,[pp[0]],cond,neg,label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[0]],cond,neg,topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 locs=[]
 l=add(K,o,'Locator',cid+'.META',pp+[pr(rp,'/sources','EXACT_SOURCE_METADATA')],cond,neg,source_ref=meta,location='Exact original README/LICENSE, paper abstract and score files.',attribution='RECORDED_NOT_REVERIFIED',verification='Actual exact downloaded bytes and hashes; no new independent rating or rights approval.')
 locs.append(l)
 for i,z in enumerate(r['rows']):
  p=pp+[pr(rp,'/rows/'+str(i),'ACTUAL_AUDIO_AND_ANNOTATION_WITNESS')]
  l=add(K,o,'Locator',cid+'.LOC.'+z['id'],p,cond,neg,source_ref=sources[z['id']],location=rel(rp)+'#/rows/'+str(i),attribution='RECORDED_NOT_REVERIFIED',verification='Exact WAV/PCM and published annotation record hash; independently reviewed scope pending.')
  locs.append(l)
  add(K,o,'Relation',cid+'.EVIDENCE.'+str(i),p,cond,neg,relation_type='evidence_for',from_ref=l,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 add(K,o,'Claim',cid,pp+[pr(rp,'/rows','ACTUAL_MEASURED_AUDIO_AND_SOURCE_ANNOTATIONS'),pr(rp,'/calibration','SYNTHETIC_PITCH_CALIBRATION_NOT_SPEECH')],cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=stmt,source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=res,actual_audio=6,independent_new_human_assessment=False))
mf={}
for k in (E,K):
 d=R/'knowledge/v0.1.0'/('g03-ompal-real-speech-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H01','H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(R,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V))
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for z in coverage:assert len(load_record(im,z['claim'])['locator_refs'])==7
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,records=sum(map(len,b.rows.values())),active_premise='NOT_GRANTED'))
print('PACKAGE',[(k,len(x)) for k,x in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
