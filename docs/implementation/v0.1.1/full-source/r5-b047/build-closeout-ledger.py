"""Reconcile exact historical source inventory, witnessed deltas and closeout scope; no inferred reading."""
import pathlib,json,hashlib,collections
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=R/'r5-b045-src/sources.jsonl'
assert sha(source)=='de94eabcb2065f22dde7d8e72e4d202dfb90f8e797addebd7ca4e46c8018259d'
rows=list(map(json.loads,source.open()));assert len(rows)==1444 and len({x['sha256'] for x in rows})==1444
seen={}
for n,batch in [('r5-b045/research-evidence.json','B045'),('r5-b046/research-application.json','B046')]:
 for k,x in read(R/n)['sources'].items():
  seen.setdefault(x['sha256'],[]).append({'batch':batch,'scope':x['scope'],'source_key':k,'evidence_path':n,'evidence_sha256':sha(R/n)})
d=read(R/'r5-b044/unified-navigation.json');assert d['counts']['members']==8833 and d['counts']['links']==19751
for row in rows:
 cat=row['category_hints'][0];name=' '.join(row['paths']);topics=row['topic_hints'];h=row['sha256']
 if cat=='research':
  if any('语音' in t or '汉字' in t for t in topics):ver='0.1.6'
  elif any('偏误' in t for t in topics):ver='0.1.4'
  elif any('考试' in t or '课程' in t for t in topics):ver='0.1.3'
  else:ver='0.1.2'
  reason='历史主题标签仅作待人工/实际内容筛选的优先分派；核心学科证据需要时回到Z02'
 elif cat=='exam':
  ver='0.1.6' if 'audio' in row['role_hints'] or 'listening_transcript' in row['role_hints'] else '0.1.3'
  reason='历史考试结构、评价或音频待处理；保留已有见证，历史试卷不等同新版'
 elif cat=='foundation':
  if '样题' in name or '课程大纲' in name or '教材评价' in name:ver='0.1.3'
  elif '教师' in name or '教学指南' in name or '职业' in name or '导游' in name or '信息与通信' in name:ver='0.1.2'
  else:ver='0.1.1'
  reason='基础来源分派；须核对实际内容与历史见证；职业等只提取通用或HSK相关知识'
 else:ver='REFERENCE';reason='项目资产不是新增知识来源'
 row.update(planned_owner_version=ver,route_reason=reason,processing_evidence_state='BOUNDED_B045_B046_READ' if h in seen else 'HISTORICAL_RECEIPT_RECONCILIATION_REQUIRED',bounded_read_receipts=seen.get(h,[]),qualification='UNCHANGED_HOLD_OR_HISTORICAL_SCOPE')
assert sum(r['processing_evidence_state']=='BOUNDED_B045_B046_READ' for r in rows)==6
with (H/'source-handoff-roster.jsonl').open('w') as f:
 for r in rows:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
added=[{'sha256':h,'bounded_read_receipts':v,'state':'NEW_TO_HISTORICAL_INDEX_ONLY_NOT_CURRENT_INVENTORY_COMPLETE','planned_owner_version':'0.1.1'} for h,v in seen.items() if h not in {r['sha256'] for r in rows}]
assert len(added)==1
dump(H/'source-handoff-summary.json',{'status':'HISTORICAL_METADATA_ROUTING_NOT_READING_COMPLETION','historical_snapshot':'2026-12-02','historical_byte_groups':1444,'by_category':dict(collections.Counter(r['category_hints'][0] for r in rows)),'planned_by_version':dict(collections.Counter(r['planned_owner_version'] for r in rows)),'six_bounded_paper_witnesses':6,'other_historical_groups_requiring_receipt_reconciliation':1438,'additional_exact_source_witnesses':added,'roster_sha256':sha(H/'source-handoff-roster.jsonl'),'limits':['旧目录不等于当前完整目录，新增教材/规范需回连新盘点；未匹配B045/046不能认定未读或已读。','分派不降低历史专业/发布资格、不关闭原始资料义务。']})
# Verified double replay uses existing exact B032 implementation, no modified records.
names=['r5-b032-manifest.json','r5-c4-focused-replacement-delta.jsonl','r5-c4-focused-query-index.json','r5-b032-receipt.json']
for n in names:assert sha(H/'replay1'/n)==sha(H/'replay2'/n)==sha(R/'r5-b032'/n)
rc=read(H/'replay1/r5-b032-receipt.json');assert rc['records']==53808 and rc['source_paths']==158
dump(H/'r5-b047-receipt.json',{'status':'PASS_DOUBLE_CANONICAL_REPLAY_AND_CLOSEOUT_ROUTE_PREPARATION','parent':'f323410c9caaea2da17d85574ae375556c5f070a','canonical_records':53808,'actual_import_replays':2,'source_paths':158,'replayed_outputs':{n:sha(H/'replay1'/n) for n in names},'canonical_research_receipt':rc,'navigation':d['counts'],'source_handoff_summary_sha256':sha(H/'source-handoff-summary.json'),'original_dag_sha256':sha(R/'task-dag-r5.json'),'methodology_delta':'将范围完整、技术可用、专业资格与未完成义务分开；复用真实双导入，不重建已验证资产；后继分派保留原始来源身份，元数据不当实质阅读；收尾工作组复用原节点和门槛。','limits':['本轮仅双导入与路线/历史资料分派；统一归档、现存来源对账、关键补缺及独立最终裁决尚未完成。','不关闭原R5或#134；不授予正式发布、独立专业或学习效果资格。']})
print(read(H/'source-handoff-summary.json'));print('receipt',sha(H/'r5-b047-receipt.json'))
