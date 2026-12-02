"""Build a deterministic private source catalogue from rclone Drive metadata.
No source text extraction, semantic qualification, or redistribution permission is inferred."""
import argparse, collections, hashlib, json, pathlib, re
P=pathlib.Path
TOPICS={
 '词汇与语义':('词汇','词义','近义','多义','搭配','虚词','语义','词法','词语','词典','熟语','成语'),
 '语法与构式':('语法','构式','句法','句式','双宾','把字','被字','补语','虚词','语序','句型'),
 '汉字与书写':('汉字','字形','部件','笔顺','书写','形声','识字'),
 '语音与听说':('语音','声调','发音','听力','听辨','口语','语调','音系','韵律'),
 '语篇与交际':('语篇','篇章','语用','交际','阅读','写作','话语','叙事'),
 '习得与偏误':('习得','偏误','中介语','二语','第二语言','学习者','迁移','认知'),
 '语料与知识资源':('语料','知识库','知识图谱','语言资源','数据库','词典'),
 '课程与教学':('教学','教材','课程','教师','教法','课堂','讲义','任务'),
 '考试与评价':('HSK','考试','测评','评价','测试','能力标准','分级'),
 '教育政策与传播':('政策','传播','国际化','孔子学院','发展','师资','国别','教育治理'),
}
CORE=('词汇与语义','语法与构式','汉字与书写','语音与听说','语篇与交际','习得与偏误','语料与知识资源')
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def write_rows(p,rows):
 with p.open('w',encoding='utf-8',newline='\n') as f:
  for r in rows:f.write(canonical(r)+'\n')
def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(b,msg):
 if not b:raise ValueError(msg)
def classify(x):
 path=x['Path'];name=x['Name'];parts=path.split('/'); ext=P(name).suffix.lower();topics=[]
 if parts[0]=='HSK-Test':
  require(len(parts)>=4,'EXAM_PATH')
  m=re.search(r'HSK0*(\d+)',parts[1],re.I)
  level=int(m.group(1)) if m else None;group='/'.join(parts[:-1])
  if ext in ('.mp3','.wma','.wav','.m4a','.ogg','.flac'):role='audio'
  elif ext=='.db':role='auxiliary_database'
  elif '答案' in name and any(s in name for s in ('试题','试卷')):role='question_and_answer'
  elif '答案' in name or '答题卡' in name:role='answer_or_answer_sheet'
  elif any(s in name for s in ('听力材料','听力文本','听力原文','听力录音稿','听力录音文本')):role='listening_transcript'
  elif any(s in name for s in ('书写','写作')):role='writing_material'
  elif any(s in name for s in ('解析','讲解')):role='explanation'
  elif any(s in name for s in ('试题','试卷','真题')):role='question_paper'
  elif re.fullmatch(r'H?'+re.escape(parts[-2]),P(name).stem,re.I) and ext=='.pdf':role='possible_question_paper'
  else:role='unclassified_companion'
  return dict(category='exam',role=role,priority='P0' if level in (1,2,3) and role not in ('unclassified_companion','auxiliary_database') else 'P1',version_hint='HSK legacy level folder; exam edition/date unverified',level_hint=level,exam_group=group,topics=['考试与评价'],uses=['E01','H02','H03'],classification_basis='path_filename_extension_only')
 if parts[0].startswith('世界汉语教学学会'):
  topics=[t for t,kw in TOPICS.items() if any(k.lower() in name.lower() for k in kw)]
  if not topics:topics=['待分类研究']
  uses=['E01']; 
  if any(t in topics for t in ('词汇与语义','习得与偏误','语料与知识资源')):uses.append('H02')
  if any(t in topics for t in ('语法与构式','语篇与交际')):uses.append('H03')
  if any(t in topics for t in ('汉字与书写','语音与听说')):uses.append('H01')
  return dict(category='research',role='paper',priority='P0' if any(t in topics for t in CORE) else 'P1' if '课程与教学' in topics or '考试与评价' in topics else 'P2',version_hint='folder collection '+parts[1]+'; bibliographic year/venue/author unverified',topics=topics,uses=uses,classification_basis='title_keywords_only')
 if len(parts)==1:
  if name=='word.json':role='lexical_source';priority='P0';uses=['H02'];topics=['词汇与语义']
  elif name.startswith('learn-kg-v'):role='existing_delivery';priority='REFERENCE';uses=['C01'];topics=['版本基线']
  elif 'HSK' in name and ('样题' in name or '样卷' in name):role='sample_exam_archive';priority='P0';uses=['E01','H03'];topics=['考试与评价']
  elif 'HSK' in name and ('大纲' in name or '能力描述' in name):role='syllabus_or_ability_standard';priority='P0';uses=['H01','H02','H03'];topics=['考试与评价','课程与教学']
  elif '水平等级标准' in name and '国际中文教育' in name:role='language_proficiency_standard';priority='P0';uses=['H01','H02','H03'];topics=['考试与评价']
  elif '阅读分级' in name:role='reading_standard_candidate';priority='P0';uses=['H03'];topics=['语篇与交际']
  elif '规范汉字' in name:role='character_standard';priority='P0';uses=['H01'];topics=['汉字与书写']
  elif '课程大纲' in name or '教学指南' in name or '教材评价' in name:role='curriculum_or_teaching_reference';priority='P1';uses=['H03','E01'];topics=['课程与教学']
  else:role='specialized_standard_or_teacher_reference';priority='P2';uses=['E01'];topics=['课程与教学']
  return dict(category='project' if role=='existing_delivery' else 'foundation',role=role,priority=priority,version_hint='filename label only; authoritative edition unverified',topics=topics,uses=uses,classification_basis='filename_only')
 return dict(category='other',role='unclassified',priority='P2',topics=['待分类'],uses=['S01'],classification_basis='path_only',version_hint='unknown')
def md(s):
 return str(s).replace('|','\\|').replace('\n',' ').replace('[','\\[').replace(']','\\]')
def main():
 p=argparse.ArgumentParser();p.add_argument('--inventory',type=P,required=True);p.add_argument('--output',type=P,required=True);p.add_argument('--snapshot',required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 require(not any(a.output.iterdir()),'NONEMPTY_OUTPUT')
 raw=json.loads(a.inventory.read_text(encoding='utf-8'))
 ignored=[x for x in raw if x['Path'].split('/')[0]=='Source-Index']
 raw=[x for x in raw if x['Path'].split('/')[0]!='Source-Index']
 records=[];groups=collections.defaultdict(list);exam=collections.defaultdict(list);ids=set()
 for x in sorted(raw,key=lambda x:(x['Path'],x['ID'])):
  h=x['Hashes']['sha256'];require(bool(re.fullmatch('[0-9a-f]{64}',h)),'SHA256');require(x['ID'] not in ids,'DUPLICATE_DRIVE_ID');ids.add(x['ID'])
  f=classify(x)
  r=dict(file_id=x['ID'],source_id='sha256:'+h,path=x['Path'],name=x['Name'],bytes=x['Size'],mime=x.get('MimeType'),extension=P(x['Name']).suffix.lower(),modified_at=x['ModTime'],sha256=h,hash_evidence='DRIVE_PROVIDER_METADATA',locator='https://drive.google.com/file/d/'+x['ID']+'/view',content_read_status='NOT_READ_BY_INDEXER',authority_status='UNVERIFIED',rights_status='USE_SCOPE_REQUIRES_SOURCE_CHECK_NO_PUBLIC_REDISTRIBUTION_ASSUMED',**f)
  records.append(r);groups[h].append(r)
  if 'exam_group' in r:exam[r['exam_group']].append(r)
 content=[]
 for h,rs in sorted(groups.items()):
  require(len({x['bytes'] for x in rs})==1,'SAME_HASH_DIFFERENT_SIZE')
  preferred=min(rs,key=lambda r:(r['name'].count('�')+r['name'].count('╘'),r['path'],r['file_id']))
  content.append(dict(source_id='sha256:'+h,sha256=h,bytes=rs[0]['bytes'],occurrence_count=len(rs),preferred_file_id=preferred['file_id'],occurrence_ids=[r['file_id'] for r in rs],paths=[r['path'] for r in rs],category_hints=sorted({r['category'] for r in rs}),role_hints=sorted({r['role'] for r in rs}),topic_hints=sorted({t for r in rs for t in r['topics']}),alias_conflict=len({r['role'] for r in rs})>1,qualification='BYTE_IDENTITY_ONLY'))
 count_by_roles=collections.Counter();complete=0;exams=[]
 for group,rs in sorted(exam.items()):
  roles=collections.defaultdict(list)
  for r in rs:roles[r['role']].append(r['file_id'])
  q=bool(roles.get('question_paper') or roles.get('question_and_answer') or roles.get('possible_question_paper'))
  ans=bool(roles.get('answer_or_answer_sheet') or roles.get('question_and_answer'))
  aud=bool(roles.get('audio'));trans=bool(roles.get('listening_transcript'))
  complete+=int(q and ans and aud)
  for role in roles:count_by_roles[role]+=1
  exams.append(dict(group_id='exam:'+hashlib.sha256(group.encode()).hexdigest(),group_path=group,folder_code=group.split('/')[-1],level_hint=rs[0]['level_hint'],files=len(rs),roles=dict(roles),possible_question=q,possible_answer_or_sheet=ans,audio=aud,transcript=trans,complete_candidate=q and ans and aud,qualification='FILENAME_GROUP_ONLY_NOT_CONTENT_VALIDATED'))
 research=[r for r in records if r['category']=='research']
 sources=[r for r in records if r['category']!='project']
 topics=collections.Counter(t for r in research for t in r['topics'])
 stats=dict(snapshot=a.snapshot,status='ACTUAL_METADATA_INDEX_ONLY',file_occurrences=len(records),source_occurrences=len(sources),source_bytes=sum(r['bytes'] for r in sources),bytes_total=sum(r['bytes'] for r in records),unique_byte_groups=len(content),duplicate_groups=sum(r['occurrence_count']>1 for r in content),extra_occurrences=len(records)-len(content),role_alias_conflicts=sum(r['alias_conflict'] for r in content),by_category=dict(collections.Counter(r['category'] for r in records)),by_extension=dict(collections.Counter(r['extension'] for r in records)),by_priority=dict(collections.Counter(r['priority'] for r in records)),exam_groups=len(exams),exam_group_by_level=dict(collections.Counter(str(r['level_hint']) for r in exams)),exam_group_role_presence=dict(count_by_roles),possible_question_answer_audio_groups=complete,research_topic_hits=dict(topics),research_priority=dict(collections.Counter(r['priority'] for r in research)),ignored_index_outputs=len(ignored),hash_source='Drive provider SHA256 metadata; source bodies not rehashed',classification='metadata-only; tags overlap; no semantic or rights promotion')
 write_rows(a.output/'files.jsonl',records);write_rows(a.output/'sources.jsonl',content);write_rows(a.output/'exam-groups.jsonl',exams);write_json(a.output/'summary.json',stats)
 require(len(ids)==len(records)==sum(r['occurrence_count'] for r in content),'COVERAGE')
 require({i for r in content for i in r['occurrence_ids']}==ids,'GROUP_COVERAGE')
 require(sum(r['files'] for r in exams)==sum(r['category']=='exam' for r in records),'EXAM_COVERAGE')
 # Human-readable full catalogue with clickable Drive links and an explicit qualification boundary.
 lines=['# Learn-KG HSK 资料索引', '', '快照：'+a.snapshot,'','仅元数据索引。分类、主题、版本与真题配套均为文件名/目录候选；未读正文，未确认官方资格、内容正确性或再分发权。Drive SHA-256 为提供方元数据，不代表本轮逐文件下载复算。原文件保持不变。','', '## 统计','',f"- 文件 {len(records)} 份，字节唯一组 {len(content)}，重复组 {stats['duplicate_groups']}，重复额外份数 {stats['extra_occurrences']}。",f"- 真题文件 {stats['by_category'].get('exam',0)} 份，目录组 {len(exams)} 个，疑似试卷+答案/答题卡+音频组 {complete} 个（尚未核实正文或答案）。",f"- 研究论文 {len(research)} 份，标题匹配优先级 P0/P1/P2 分别为 "+'/'.join(str(stats['research_priority'].get(k,0)) for k in ('P0','P1','P2'))+'。','- P0 为 v0.1.1 当前直接候选；P1 后续补充；P2 非核心/泛研究。优先级是提取工作顺序，不代表来源学术质量。','', '## 机器可读文件','','- files.jsonl：逐文件原始路径、Drive ID、SHA256、字节数、角色、主题、工作用途及限定状态。','- sources.jsonl：按内容 SHA256 去重后的稳定 source_id，保留所有别名和文件 ID。','- exam-groups.jsonl：按真题目录分组、配套角色和文件 ID。','- summary.json：汇总统计。','- manifest.json：本索引文件字节与 SHA256，供完整性检查。','', '## 基础资料与既有交付','','| 文件 | 角色 | 优先级 | 建设任务 |','|---|---|---|---|']
 def link(r):return '['+md(r['name'])+']('+r['locator']+')'
 for r in sorted([r for r in records if r['category'] in ('foundation','project','other')],key=lambda r:(r['priority'],r['name'])):
  lines.append('| '+link(r)+' | '+r['role']+' | '+r['priority']+' | '+', '.join(r['uses'])+' |')
 lines+=['','## 字节重复与异名冲突','','同一 SHA-256 的别名全部保留；尤其同内容但不同标题，不得按标题推断不同标准。','']
 for r in content:
  if r['occurrence_count']>1:lines.append('- '+r['sha256'][:12]+'：'+'；'.join(md(x) for x in r['paths']))
 lines+=['','## 真题目录与配套文件','']
 by_id={r['file_id']:r for r in records}
 for g in exams:
  lines+=['### '+md(g['group_path']), '', '候选配套：'+', '.join(f'{k} {len(v)}' for k,v in sorted(g['roles'].items())), '']
  for role,fs in sorted(g['roles'].items()):
   for f in fs:lines.append('- '+role+'：'+link(by_id[f]))
  lines.append('')
 lines+=['','## 研究论文索引（按提取优先级）','']
 for priority in ('P0','P1','P2'):
  lines+=['### '+priority,'']
  for r in sorted([r for r in research if r['priority']==priority],key=lambda r:r['path']):
   lines.append('- '+link(r)+' — '+', '.join(r['topics'])+'；'+md(r['path'].split('/')[1]))
  lines.append('')
 lines+=['## 增量更新','','重新递归读取 learn-kg 元数据，排除 Source-Index 自身；以 Drive 文件 ID 跟踪路径变化，以完整 SHA-256 跟踪内容版本与重复。新增内容先进入候选，正文、权利、来源版本及实际知识提取独立推进。']
 (a.output/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 manifest=dict(snapshot=a.snapshot,files={q.name:dict(bytes=q.stat().st_size,sha256=sha(q)) for q in sorted(a.output.iterdir())})
 write_json(a.output/'manifest.json',manifest)
 print(canonical(stats))
 print('MANIFEST_SHA256='+sha(a.output/'manifest.json'))
if __name__=='__main__':main()
