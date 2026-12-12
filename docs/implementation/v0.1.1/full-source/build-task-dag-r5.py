"""R4 -> R5 schedule migration. Preserve every original target and acceptance contract."""
import json,hashlib,collections,pathlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(name,x):P(name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
r4=P('task-dag-r4-source.json')
assert sha(r4)=='fa3db860e44eae57f531ea77f4e35772dd08e7c3a49da76435ba9bfa72f113dc'
old=json.loads(r4.read_text()); assert len(old['nodes'])==43 and sum(len(n['deps']) for n in old['nodes'])==98
def rid(x):return x.replace('R4-','R5-',1)
# Historical receipts are not new work or verified learner outcomes.
evidence={
 'L1':{'source_comment_ids':[7579820848,7580459548],'textbook_lessons':{'processed':15,'total':15},'grammar_textbook':{'direct':37,'partial':3,'total':40},'syllabus_vocabulary_appendix_form_support':{'count':300,'total':300},'limits':['附录词形支持非全部义项核定','印刷5–6、11–14页缺失','听力仅定位，20道模拟卷听力未听辨','独立专业/迁移及分级交付待核']},
 'L2':{'source_comment_ids':[7592088974,7592839332],'textbook_lessons':{'processed':15,'total':15},'grammar_textbook':{'direct':45,'total':45},'grammar_syllabus':{'direct':76,'partial':1,'hold':1,'total':78},'limits':['389/10 PARTIAL、389/27 HOLD','字帖实际读取及音视频核定未完成','独立专业与分级交付待核']},
 'L3':{'source_comment_ids':[7619395758,7621440422,7624033129],'textbook_lessons':{'processed':18,'total':18},'grammar_textbook':{'direct':63,'total':63},'grammar_syllabus_candidates':{'count':96,'total':96},'characters_copybook':{'pages':104,'rows':931,'distinct_glyphs':471},'listening':{'asr_processed':210,'total':210,'scoped_review_accepted':39,'remaining_P2':161,'remaining_lesson08_receipt':10,'historical_9_hold_resolved':9},'limits':['39项独立限定复核，非全量人工精确听辨','第8课10题原收据待补登记','精确题界及残余语义问题未全部核定','独立综合验收与交付待完成']},
 'L4':{'source_comment_ids':[7650015901,7650993288,7651374822,7651491346],'textbook_lessons':{'processed':20,'total':20,'scope':'context batches; not exhaustive textbook extraction'},'vocabulary_context_candidates':{'count':1000,'total':1000},'aligned_textbook_location_candidates':{'count':716,'total':1000,'baseline':704,'recovered':12,'missing':284},'task_mapping':{'tasks':30,'routes':1012,'held_routes':52},'descriptor_fixture_candidates':{'count':139,'total':139,'actual_learner_executions':0},'semantic_review':{'accepted':48,'total':52,'pending_P1':4,'held_member_routes':50,'candidate_claims':48,'candidate_senses':26,'held_claims':4,'held_senses':5},'audio':{'available':77,'decoded':77,'asr':8,'anchor_aligned':4,'word_track_holds':4,'human_listening':0,'remaining_asr':69,'upper_expected_slots_missing':3,'lower_expected_slots_not_found':80},'limits':['音频预期编号非确认发行分母','语法/汉字独立知识分母和语义资格待核','新增12定位为查询叠加层，未改规范主包','源权利HOLD，未发布']},
 'L5':{'limits':['已有精确考纲任务ID和描述定位，未核定为完整知识或教材覆盖','Drive当前未见对应教材，合法来源后续补查']},
 'L6':{'limits':['已有精确考纲任务ID和描述定位，未核定为完整知识或教材覆盖','Drive当前未见对应教材，合法来源后续补查']}
}
for l,e in evidence.items():
 ts=[t for n in old['nodes'] for t in n.get('targets',[]) if t['level']==l[1:]]
 e['syllabus_task_denominator']=len(ts);e['syllabus_descriptor_denominator']=sum(t['descriptor_count'] for t in ts)
 e['delivery_status']='NOT_CLOSED'
assert sum(e['syllabus_task_denominator'] for e in evidence.values())==136
assert sum(e['syllabus_descriptor_denominator'] for e in evidence.values())==589
pins={'r4-c4-scoped-semantic-import-receipt.json':'22679475d2ebf8f7b9f127e8de8ab10df49612883c934937811aa7d98c14d5ea','r4-c4-learning-fixtures-closure.json':'d009435bb2c9b1e0243a2171e3608c116453d8b87828812f992036daebe52cf7','r4-c4-textbook-witness-consumer-receipt.json':'1bdd4246ddcf900f1d325de0f4d387bb2f38d697ecc01fd0a9f7d16d3f581a21','r4-c4-audio-asr-pilot-receipt.json':'4d6388410dcce3bae23d09a38feb43e5dd198ddbe52c8d7e570862ed91d2fe62'}
for n,h in pins.items():
 p=P(n) if P(n).exists() else P('scoped-semantic-output')/n;assert sha(p)==h
baseline={'current_main':'19f3e77c785fca2b21446e6000ad8581fa80f69e','research_candidate_manifest_sha256':'b6d516944ab2a815be7a030bf26af8547b9351f0cca248aa2a24f5ceb593c2a6','research_imported_records':53750,'parent_records':53667,'delta_ids':83,'formal_release':False,'rights':'HOLD','historical_formal_baseline':old['baseline'],'receipts':pins,'note':'53750为全等级及共用基础的累计规范研究主包，不是1–4级独立交付总量；不同级别统计分母不可相加成总体完成率。'}
nodes=[];crosswalk={}
for n in old['nodes']:
 a=dict(n,id=rid(n['id']),deps=[rid(k) for k in n['deps']],r4_id=n['id'],r4_status=n['status'])
 crosswalk[n['id']]=[a['id']]
 if 'targets' in a:
  level=int(a['targets'][0]['level']);a['deps']=['R5-05']
  a['lane']='FOUNDATION_CLOSE' if level<=3 else 'LEVEL4_CONSOLIDATE' if level==4 else 'LEVEL56_BUILD'
  a['status']='READY_RECONCILE_EXISTING' if level<=3 else 'CANDIDATE_FIXTURES_COMPLETE_REMAINING_QUALIFICATION' if level==4 else 'READY_SYLLABUS_FIRST'
  a['execution']='先核对当前精确目标与已有成果，只补必要的知识/条件/反例/能力练习；不得因历史任务状态未更新而重复已有内容。'
  if level==4:a['execution']+='继承139项练习和30任务候选映射；只处理真实语义、知识关系、技能证据差异。'
  if level>=5:a['execution']+='教材未取得时，按真实考纲逐项建知识及原创语境，明确原创与教材证据差异；不等待其他等级收尾。'
 elif a['id']=='R5-00':
  a.update(status='MIGRATION_BASELINE_READBACK_VERIFIED',deliverable='冻结R4有效成果与精确基线、历史负结果、HOLD及范围，核对R5迁移账本',acceptance='43个R4节点均承接、136个目标及589描述原样保持；本节点完成仅表示计划迁移，不代表知识任务完成。')
 elif a['id']=='R5-05':
  a.update(status='READY_INCREMENTAL',deliverable='复用R4任务处理合同，按分级交付与实际缺口执行，不再等待单一历史试点结束')
 elif a['id']=='R5-03':
  a.update(status='PARTIAL_1_TO_4_ACQUIRED_5_TO_6_SOURCE_GAPS',acceptance='真实版次与已取得章课逐项对账；保留1–4缺页、音视频与字帖缺口；5–6教材合法获取并行；缺源只阻塞对应教材见证，不阻塞考纲知识包和合格子集交付。')
 elif a['id'] in ('R5-C1','R5-C2','R5-C3','R5-C4','R5-C5','R5-C6'):
  a.update(status='PENDING_SCOPED_DELIVERY',lane='FOUNDATION_CLOSE' if int(a['id'][-1])<=3 else 'LEVEL4_CONSOLIDATE' if a['id']=='R5-C4' else 'LEVEL56_BUILD',deliverable=a['deliverable']+'；形成可重建分级知识包、来源与资格账本、技能应用验证和限定交付裁决',acceptance='完成精确考纲分母对账与核心知识真实消费；核心错误必须解决或隔离；缺源、未核定、语义HOLD明确列入排除清单，不冒充完整。独立增量核定与实际规范导入通过后才能标为限定交付；完整等级资格需核心范围全部满足。权利许可独立，不授予公开发布。')
 nodes.append(a)
def add(i,deps,lane,delivery,acceptance,status='READY_INCREMENTAL',priority='P0'):
 nodes.append(dict(id=i,deps=deps,lane=lane,priority=priority,status=status,deliverable=delivery,acceptance=acceptance))
add('R5-L1-GAP',['R5-05'],'FOUNDATION_CLOSE','一级教材缺页3语言点、300词形支持向语义/任务对账，音频缺口核定与核心能力练习。','继承37完整+3部分、300附录词形支持；原页合法缺失则记录，考纲原创补充单列；重点补核心语义与应用，音频未听不得通过。')
add('R5-L2-GAP',['R5-05'],'FOUNDATION_CLOSE','二级剩余389/10与389/27语法语义核定、字帖/音视频实际来源处理及核心能力练习。','继承45/45教材语言点及76/78直接考纲映射；2项明确处置；字帖实际阅读/来源缺口分别登记，按核心高频批次消费。')
add('R5-L3-AUDIO',['R5-05'],'FOUNDATION_CLOSE','三级听力剩161 P2及第8课10题登记/复核，保留39已接受题与历史9 HOLD解除。','复用已有ASR与时间证据，先核第8课收据；按20–40题有限批次，逐题证据、答案、话轮、边界明确；实际听辨与机器辅助语义核定分开，未核定不得计完成。')
add('R5-L4-SEM',['R5-05'],'LEVEL4_CONSOLIDATE','完成4项P1定向复核与1 P2澄清，集成合格义项及任务映射；语法/汉字/核心知识补齐。','继承48/52独立限定通过及实际研究导入；仅复核变化项，通知新增正文见证纳入裁决；保持不应释放Sense的HOLD；完整语法/汉字分母独立对账，不将题目候选覆盖等同知识资格。')
add('R5-L4-SOURCE',['R5-03','R5-05'],'LEVEL4_CONSOLIDATE','四级284项待对齐定位及文化子主题，按高频与实际知识需求补查正文、练习、语法例句；保留原创。','716/1000定位候选基线；每批建议20–40成员，实际对齐才计覆盖；教材没有对应义项不强求100%，未查、不同义、构词、已读无定位区分；有限查证后记录缺口并转向下一核心批次，不循环扫页。')
add('R5-L4-AUDIO',['R5-05'],'LEVEL4_CONSOLIDATE','现有77轨按课文/生词类型实际语义处理；69未ASR，4生词HOLD，3上册预期槽及下册来源缺口。','继承77解码、8转写、4锚点候选；先用已有8轨做分段策略验证；准确性不足更换合适模型或人工/本地agent；原音频不公开，不以ASR代替发音资格。')
add('R5-D1234',['R5-C1','R5-C2','R5-C3','R5-C4'],'DELIVERY','1–4级分级交付汇总、跨级关系消费及可恢复包。','每级已验收范围独立交付，非核心或不可取得源缺口保留账本；不要求等待5–6；不把限定内部交付标成完整等级或公开发布。',status='PENDING')
extra={'R5-C1':['R5-L1-GAP'],'R5-C2':['R5-L2-GAP'],'R5-C3':['R5-L3-AUDIO'],'R5-C4':['R5-L4-SEM','R5-L4-SOURCE','R5-L4-AUDIO'],'R5-10':['R5-D1234']}
by={n['id']:n for n in nodes}
for k,ds in extra.items():by[k]['deps']+=ds
for k,ids in {'R4-C1':['R5-L1-GAP'],'R4-C2':['R5-L2-GAP'],'R4-C3':['R5-L3-AUDIO'],'R4-C4':['R5-L4-SEM','R5-L4-SOURCE','R5-L4-AUDIO'],'R4-10':['R5-D1234']}.items():crosswalk[k]+=ids
assert len(nodes)==len(by)==50 and set(crosswalk)=={n['id'] for n in old['nodes']}
assert all(k in by for ds in crosswalk.values() for k in ds)
assert set(by)=={k for ds in crosswalk.values() for k in ds}
# Every historical target object is exactly unchanged, including modality and locator hashes.
a={t['member_id']:t for n in old['nodes'] for t in n.get('targets',[])}
b={t['member_id']:t for n in nodes for t in n.get('targets',[])}
assert a==b and len(a)==136 and sum(t['descriptor_count'] for t in b.values())==589
assert sum(bool(n.get('targets')) for n in nodes)==24
assert len({(t['member_id'],d['ordinal']) for t in b.values() for d in t['descriptor_locators']})==589
pending=set(by);top=[]
while pending:
 ready=sorted(k for k in pending if all(x in top for x in by[k]['deps']))
 assert ready,'DAG_CYCLE_OR_UNKNOWN_DEP';top+=ready;pending-=set(ready)
assert len(top)==50 and all(len(n['deps'])==len(set(n['deps'])) for n in nodes)
assert all('R5-L1-01' not in n['deps'] for n in nodes if n['id'].startswith(('R5-L5-','R5-L6-')))
r5={'revision':'R5-level-delivery-first-parallel-syllabus','issue':134,'scope':old['scope'],'predecessor':{'revision':old['revision'],'exact_commit':'533d3491981395fad1c4e2deccaaa0fa99d0e701','path':'docs/implementation/v0.1.1/full-source/task-dag-r4.json','sha256':sha(r4),'historical_nodes':43,'historical_edges':98},'baseline':baseline,'level_progress':evidence,'inputs':old['inputs'],'task_contract':old['task_contract'],'r4_crosswalk':crosswalk,'r3_crosswalk':{k:sorted({j for i in v for j in crosswalk[i]}) for k,v in old['r3_crosswalk'].items()},'dependency_semantics':'Edges denote relevant final inputs, not global serial barriers. Incremental verified slices proceed independently. R5-03 missing textbook only blocks corresponding evidence; no unverified prerequisite or source equivalence. The original L1 pilot is inherited as method evidence, not execution gate. All original acceptance requirements retained, except scheduling adjusted; scoped delivery excludes explicitly unresolved sources/knowledge, complete-level closure and final version acceptance remain separate.','scheduling':{'immediate':['R5-L1-GAP and R5-L1-01…03 reconcile/close','R5-L2-GAP and R5-L2-01…03 reconcile/close','R5-L3-AUDIO and R5-L3-01…04 reconcile/close','R5-L5-01 and R5-L6-01 start syllabus-first in parallel','R5-L4-SEM focused pending review and R5-L4-AUDIO bounded improvement','R5-03/06/07/08/09 rolling source work'],'priority':'优先1–3级可交付核心，5–6级从本轮计划起并行获得实质建设批次，4级限批补缺；不再长期停留单一级别或单类低频缺口。7–9辅助，保留全部原资料处理任务。','suggested_batch_policy':'每轮优先完成可独立关闭的一个节点或可验证切片，同时至少安排一个5–6级有效知识批次；依据真实可用资源调整，无固定时间承诺。教材补查20–40成员、听力20–40题为初始启发式，不强制凑数；对同源重复无增量的批次记录原因并切换任务。','concurrency':old['scheduling']['concurrency'],'resource':'CPU为主；GPU仅有明确必要且获得资源准入才用，完成即释放；aliyun-sg仅临时构建，不依赖/tmp长期保存。','review':'批量独立核定新增语义和应用差异，复用历史裁决；严重问题隔离，不重复结构审核。'},
'delivery_states':{'RESEARCH_CANDIDATE':'已建候选，不表示独立资格','SCOPED_DELIVERED_INTERNAL':'已独立核定限定知识、实际导入/查询、可恢复归档，排除清单明确；不承诺完整等级或公开发布','LEVEL_COMPLETE':'核心考纲知识与能力范围经逐项核定及实际消费，核心缺口关闭，源缺口明确且不得虚报完整','PUBLIC_RELEASE':'来源权利与许可另行批准，当前HOLD','VERSION_COMPLETE':'R5-10与R5-11均达到原始项目范围和Owner收束条件'},
'original_source_scope_retained':{'root_pdf_inventory':18,'research_articles':570,'exam_sample_directories':195,'note':'历史原始分母保留，不等同有效文献、试卷或已处理数；全部来源实际内容处理承诺不缩减。'},
'nodes':nodes,'topological_order':top,'validation':{'nodes':len(nodes),'edges':sum(len(n['deps']) for n in nodes),'original_nodes_mapped':43,'target_packages':24,'target_ids':136,'descriptor_locators':589,'cycle_free':True,'exact_target_object_reuse':True,'level_delivery_nodes_closed_at_migration':0},'limitations':['R5是执行计划升级，不是新知识提交或独立验收。','一级至四级尚无完整等级交付；不因缺教材推迟5–6考纲建设。','既有学习闭环为研究原型，不扩张为后续版本运行时；仍只做0.1.1。','R4原计划不在当前main路径，直接以历史固定提交的文件为迁移来源，保留其SHA。']}
dump('task-dag-r5.json',r5)
dump('r5-transition-receipt.json',{'status':'PLAN_MIGRATION_VALIDATED','predecessor':r5['predecessor'],'baseline':baseline,'validation':r5['validation'],'r5_sha256':sha('task-dag-r5.json'),'level_progress':evidence,'methodology':'M09.5: 分级可交付范围先收敛，考纲驱动与教材证据分离，历史成果继承，有限缺口批次，跨级并行；完成率按具体分母，不合成虚假总百分比。','new_knowledge_records':0,'formal_release':False})
print(r5['validation']);print('R5 sha256',sha('task-dag-r5.json'))
