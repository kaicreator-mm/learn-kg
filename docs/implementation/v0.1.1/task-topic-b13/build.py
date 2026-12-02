"""Build B13: source-bound HSK1-3 task/topic/competency successor to B12."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4]
D=pathlib.Path(__file__).resolve().parent
B12=ROOT/'knowledge/v0.1.1/chinese-integrated-b12'
OUT=ROOT/'knowledge/v0.1.1/chinese-integrated-b13'
EOUT=ROOT/'knowledge/v0.1.1/hsk-task-topic-b13-evidence'
V='0.1.1-hsk-integrated-b13'
EV='0.1.1-hsk-task-topic-b13'
BASE_SHA='e24333aa811ea10e133a8314ffeeea175f867f8bdce4357489f79879821f0119'
EVIDENCE_SHA='a274ea1e4f74365946360190fb34e2167f56c8339ac7a7fb092309ff28e9c70b'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def evidence_ref(kind,id):return dict(package_id='evidence',version=EV,kind=kind,owner='EVIDENCE',stable_id=id)
def prov(path,pointer,status):
 p=ROOT/path;need(p.is_file(),'missing provenance source '+path)
 return dict(source_path=path,source_sha256=sha(p),json_pointer=pointer,source_status=status)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   need(x['package_id']=='chinese' and x['version']=='0.1.1-hsk-integrated-b12','unexpected base ref '+x['stable_id'])
   return {**x,'version':V}
  return {k:rewrite(v) for k,v in x.items()}
 return x
def typed_refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from typed_refs(v)
 elif isinstance(x,list):
  for v in x:yield from typed_refs(v)
def main():
 b12m=B12/'chinese.manifest.json';need(sha(b12m)==BASE_SHA,'B12 manifest pin')
 evp=D/'task-topic-evidence.json';need(sha(evp)==EVIDENCE_SHA,'B13 source evidence pin')
 ev=json.loads(evp.read_text());need(ev['scope']=='HSK1-3_ONLY' and ev['rights']=='HOLD','B13 source evidence scope')
 base=[]
 for f in json.loads(b12m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  p=B12/f['path'];need(sha(p)==f['sha256'],'B12 shard hash '+f['path'])
  rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B12 shard count '+f['path']);base+=rr
 need(len(base)==6191,'B12 record total')
 baseidx={(r['kind'],r['stable_id']):r for r in base};need(len(baseidx)==len(base),'B12 duplicate IDs')
 out=[rewrite(r) for r in base]
 def add(r):out.append(r)
 def side(path,pointer,status):return prov(path,pointer,status)
 epath='docs/implementation/v0.1.1/task-topic-b13/task-topic-evidence.json'
 std_src=ev['sources']['syllabus'];abl_src=ev['sources']['ability']
 syllabus_id='H04.B13.SOURCE.SYLLABUS';ability_id='H04.B13.SOURCE.ABILITY';standard_id='H04.B13.STANDARD.HSK'
 src_status='OWNER_DRIVE_PDF_BYTE_AND_PAGE_TEXT_HASH_VERIFIED_AUTHORITY_UNVERIFIED'
 source_rows=[]
 for sid,src,ptr in [(syllabus_id,std_src,'/sources/syllabus'),(ability_id,abl_src,'/sources/ability')]:
  source_rows.append(dict(kind='Source',stable_id=sid,owner='EVIDENCE',status='HOLD',conditions=['Owner-provided PDF bytes and selected page text hashes verified locally with pypdf 5.9.0.','Filename and cover statements are retained as source self-description only.'],negative_boundary='Source authority, current effectiveness, external official status and redistribution rights are not independently verified; no raw PDF or full page text is included.',provenance=[side(epath,ptr,src_status)],title=src['title'],identifier='sha256:'+src['sha256'],access='OWNER_DRIVE_ACTUAL_BYTES_HASH_VERIFIED',rights='HOLD',qualification='HOLD',bibliography=(f'封面自述2025-11发布、2026-07实施；发布者/权威未独立核验；Drive file_id={src["drive_file_id"]}；modified_at={src["drive_modified_at"]}。' if sid==syllabus_id else f'单页能力描述文件；作者/发布机构/权威未独立核验；Drive file_id={src["drive_file_id"]}；modified_at={src["drive_modified_at"]}。'),recorded_locator=src['drive_locator'],recorded_rights='USE_SCOPE_REQUIRES_SOURCE_CHECK_NO_PUBLIC_REDISTRIBUTION_ASSUMED'))
 sref=evidence_ref('Source',syllabus_id);aref=evidence_ref('Source',ability_id)
 add(dict(kind='Standard',stable_id=standard_id,owner='H04',status='CANDIDATE',conditions=['仅根据用户提供的考试大纲PDF副本建立候选标准身份。','封面文字标注2025-11发布、2026-07实施；未独立核验发布机构身份、权威性或实际生效状态。'],negative_boundary='不宣称当前官方HSK标准资格、法定/官方效力或版权许可；后续资格仍需独立来源核验。',provenance=[side(epath,'/sources/syllabus',src_status),side(epath,'/sources/ability',src_status)],edition='supplied filename label only; cover self-description 2025-11 publication / 2026-07 implementation; external edition and authority unverified',standard_name='HSK考试大纲（用户提供PDF副本）',source_refs=[sref,aref],effective_date=None))
 standard_ref=ref('Standard','H04',standard_id)
 # New H04 records are appended after B12's preserved H04 shard.
 topic_refs={};topic_rows={};band_refs={};requirement_refs={};competency_refs={};claim_refs={};membership_refs={};topic_map_claim_refs={};topic_membership_claim_refs={}
 for lev in (1,2,3):
  key=str(lev);data=ev['levels'][key];band_id=f'H04.B13.BAND.L{lev}'
  band_ref=ref('StandardBand','H04',band_id);band_refs[lev]=band_ref
  add(dict(kind='StandardBand',stable_id=band_id,owner='H04',status='CANDIDATE',conditions=[f'原始分级标签：{data["raw_band"]}。','该等级边界仅反映所提供文件中的标签。'],negative_boundary='不代表独立官方成员资格、当前适用性或能力达成。',provenance=[side(epath,f'/levels/{key}','SUPPLIED_SYLLABUS_LEVEL_LABEL_CANDIDATE')],standard_ref=standard_ref,raw_band=data['raw_band'],band_scope='supplied syllabus band label only; no external official membership qualification'))
  # First create all Topic refs, then materialize parent links.
  for z in data['topics']:
   tid=f'H04.B13.TOPIC.L{lev}.{z["ordinal"]:03d}'
   topic_refs[(lev,z['path'])]=ref('Topic','H04',tid);topic_rows[(lev,z['path'])]=z
  # Source topic hierarchy records.
  for z in data['topics']:
   tid=topic_refs[(lev,z['path'])]['stable_id']
   parent=topic_refs[(lev,z['parent_path'])] if z['parent_path'] else None
   add(dict(kind='Topic',stable_id=tid,owner='H04',status='CANDIDATE',conditions=[f'来源等级{lev}，层级深度{z["depth"]}。','仅为该等级话题目录中的分类节点。'],negative_boundary='话题目录成员不证明词汇掌握、交际能力达成、考试表现或该话题下内容完整。',provenance=[side(epath,f'/levels/{key}/topics/{z["ordinal"]-1}','SUPPLIED_SYLLABUS_TOPIC_HEADING_CANDIDATE')],label=z['label'],depth=z['depth'],parent_ref=parent))
  first_topic=next(z for z in data['topics'] if z['depth']==1)
  req_id=f'H04.B13.REQ.L{lev}';req_ref=ref('Requirement','H04',req_id);requirement_refs[lev]=req_ref
  add(dict(kind='Requirement',stable_id=req_id,owner='H04',status='CANDIDATE',conditions=[f'覆盖HSK{lev}来源任务类别、话题层级和能力描述的候选整理。','topic_ref只用该等级首个一级话题作结构锚点，不限制其余话题成员。'],negative_boundary='非完整等级资格、学习者掌握证明或实际测评通过条件。',provenance=[side(epath,f'/levels/{key}','SUPPLIED_SYLLABUS_LEVEL_SCOPE_CANDIDATE')],topic_ref=topic_refs[(lev,first_topic['path'])],scope=f'HSK{lev}任务类别、话题三级目录与能力描述的候选来源映射',source_leads=[std_src['sha256'],abl_src['sha256']],coverage_status='PARTIAL_CANDIDATE_SOURCE_TAXONOMY'))
  # Ability claim and competency descriptor. This is not learner performance evidence.
  claim_id=f'H04.B13.CLAIM.ABILITY.L{lev}';claim_ref=ref('Claim','H04',claim_id);claim_refs[lev]=claim_ref
  ability=data['ability'];ability_membership_id=f'H04.B13.MEMBERSHIP.ABILITY.L{lev}';ability_membership_ref=ref('SourceMembership','H04',ability_membership_id)
  first_tid=topic_refs[(lev,first_topic['path'])]['stable_id']
  add(dict(kind='Claim',stable_id=claim_id,owner='H04',status='CANDIDATE',conditions=[f'来源能力描述第{lev}级的项目转述。','该转述只表示来源文件对等级能力的描述，不作为能力测量或学习者达成结论。'],negative_boundary='不证明学习者达到该等级，不定义评分阈值，不替代独立标准权威核验。',provenance=[side(epath,f'/levels/{key}/ability','SUPPLIED_ABILITY_PDF_PARAPHRASE_CANDIDATE')],topic_id=first_tid,requirement_id=req_id,claim_type='HSK_LEVEL_ABILITY_DESCRIPTOR_CANDIDATE',statement=f'HSK{lev}：{ability["summary"]}。',source_status='SUPPLIED_ABILITY_PDF_PARAPHRASE_CANDIDATE',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  dimension_claim_id=f'H04.B13.CLAIM.TASK_DIMENSIONS.L{lev}';dimension_claim_ref=ref('Claim','H04',dimension_claim_id)
  add(dict(kind='Claim',stable_id=dimension_claim_id,owner='H04',status='CANDIDATE',conditions=[f'由HSK{lev}任务类别描述中反复出现的行为要求归纳能力维度。','这是项目整理的分析性分类，不是来源文件发布的正式能力维度表。'],negative_boundary='不证明学习者实际表现，不形成官方能力分项、评分标准或等级达成判定。',provenance=[side(epath,f'/levels/{key}/tasks','PROJECT_DERIVED_DIMENSIONS_FROM_SUPPLIED_TASK_DESCRIPTORS')],topic_id=first_tid,requirement_id=req_id,claim_type='HSK_TASK_DERIVED_COMPETENCY_DIMENSIONS',statement=f'HSK{lev}任务描述可归纳出以下行为维度：{"、".join(ability["dimensions"])}。',source_status='PROJECT_DERIVED_FROM_SUPPLIED_SYLLABUS_TASK_DESCRIPTORS',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  topic_map_claim_id=f'H04.B13.CLAIM.TASK_TOPIC_MAP.L{lev}';topic_map_claim_ref=ref('Claim','H04',topic_map_claim_id);topic_map_claim_refs[lev]=topic_map_claim_ref
  add(dict(kind='Claim',stable_id=topic_map_claim_id,owner='H04',status='CANDIDATE',conditions=[f'项目根据HSK{lev}任务类别标题与同等级话题目录语义建立候选导航关联。','该映射是项目整理，不代表来源大纲逐项声明的规范关系。'],negative_boundary='不代表官方标准规定的唯一任务-话题映射，也不表示某项任务只属于一个话题。',provenance=[side(epath,f'/levels/{key}/tasks','PROJECT_AUTHORED_TASK_TOPIC_MAPPING'),side(epath,f'/levels/{key}/topics','PROJECT_AUTHORED_TASK_TOPIC_MAPPING')],topic_id=first_tid,requirement_id=req_id,claim_type='HSK_TASK_TOPIC_MAPPING_CANDIDATE',statement=f'HSK{lev}任务类别与同等级话题目录之间的候选关联由项目按语义人工整理，供学习内容导航使用。',source_status='PROJECT_DERIVED_FROM_SUPPLIED_TASK_AND_TOPIC_TAXONOMIES',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  topic_membership_claim_id=f'H04.B13.CLAIM.TOPIC_MEMBERSHIP.L{lev}';topic_membership_claim_ref=ref('Claim','H04',topic_membership_claim_id);topic_membership_claim_refs[lev]=topic_membership_claim_ref
  add(dict(kind='Claim',stable_id=topic_membership_claim_id,owner='H04',status='CANDIDATE',conditions=[f'将来源HSK{lev}话题目录中的层级标题登记为候选Topic节点，并保留原始页码及层级路径。','Topic父子结构按来源目录顺序整理，不代表学习者已掌握该话题。'],negative_boundary='只声明候选数据对来源目录的结构化表达，不证明目录权威性、完整性或学习者能力。',provenance=[side(epath,f'/levels/{key}/topics','PROJECT_STRUCTURED_SOURCE_TOPIC_MEMBERSHIP')],topic_id=first_tid,requirement_id=req_id,claim_type='HSK_SOURCE_TOPIC_MEMBERSHIP',statement=f'HSK{lev}话题目录的层级标题被结构化登记为候选Topic，并通过来源成员关系保留来源位置。',source_status='PROJECT_STRUCTURED_FROM_SUPPLIED_HSK_TOPIC_TAXONOMY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  competency_id=f'H04.B13.COMPETENCY.L{lev}';competency_ref=ref('Competency','H04',competency_id);competency_refs[lev]=competency_ref
  add(dict(kind='Competency',stable_id=competency_id,owner='H04',status='CANDIDATE',conditions=[f'HSK{lev}等级能力摘要来自能力描述PDF；细分维度由该等级任务描述中的听懂、互动/表达、阅读/识别及书写行为归纳。','能力摘要与项目归纳维度分别由两条Claim支撑；不证明真实学习者表现。'],negative_boundary='候选等级能力描述与任务行为维度；不是测评协议、达成判定、熟练度评分或官方资格。',provenance=[side(epath,f'/levels/{key}/ability','SUPPLIED_ABILITY_PDF_PARAPHRASE_CANDIDATE'),side(epath,f'/levels/{key}/tasks','PROJECT_DERIVED_DIMENSIONS_FROM_SUPPLIED_TASK_DESCRIPTORS')],claim_refs=[claim_ref,dimension_claim_ref],dimensions=ability['dimensions'],evidence_refs=[claim_ref,dimension_claim_ref]))
  # Ability source membership links the source description to the competency.
  add(dict(kind='SourceMembership',stable_id=ability_membership_id,owner='H04',status='CANDIDATE',conditions=['能力描述PDF单页的等级摘要，经项目转述后登记。','仅建立来源成员关系，不记录学习者表现。'],negative_boundary='不代表官方标准资格或学习者能力达成。',provenance=[side(epath,f'/levels/{key}/ability','SUPPLIED_ABILITY_PDF_PARAPHRASE_CANDIDATE')],standard_ref=standard_ref,band_ref=band_ref,source_ref=aref,section='HSK能力描述',ordinal=lev,printed_page=None,raw_fields=[{'name':'level','value':str(lev)},{'name':'ability_summary','value':ability['summary']}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[competency_ref]))
  membership_refs[(lev,'ability')]=ability_membership_ref
  # Topic source membership records.
  for z in data['topics']:
   mid=f'H04.B13.MEMBERSHIP.TOPIC.L{lev}.{z["ordinal"]:03d}';mref=ref('SourceMembership','H04',mid)
   topic_ref=topic_refs[(lev,z['path'])]
   add(dict(kind='SourceMembership',stable_id=mid,owner='H04',status='CANDIDATE',conditions=[f'来源话题大纲HSK{lev}第{z["ordinal"]}个目录节点。','保留原始层级标签和页码，不复制完整段落。'],negative_boundary='来源目录成员不证明官方资格、知识掌握或能力达成。',provenance=[side(epath,f'/levels/{key}/topics/{z["ordinal"]-1}','SUPPLIED_SYLLABUS_TOPIC_HEADING_CANDIDATE')],standard_ref=standard_ref,band_ref=band_ref,source_ref=sref,section=f'HSK话题大纲/{data["raw_band"]}话题',ordinal=z['ordinal'],printed_page=z['printed_page'],raw_fields=[{'name':'level','value':str(lev)},{'name':'topic_label','value':z['label']},{'name':'topic_path','value':z['path']},{'name':'topic_depth','value':str(z['depth'])},{'name':'parent_path','value':z['parent_path']},{'name':'pdf_page','value':str(z['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[]))
   membership_refs[(lev,'topic',z['path'])]=mref
   rid=f'H04.B13.REL.SCOPE_TOPIC.L{lev}.TOPIC.{z["ordinal"]:03d}'
   add(dict(kind='Relation',stable_id=rid,owner='H04',status='CANDIDATE',conditions=['来源话题目录节点与其候选Topic记录之间的结构化成员关系。','该关系只表达来源成员对应，不启用自动反向或传递推理。'],negative_boundary='不表示Topic的官方资格、学习者掌握或其他等级之间的继承关系。',provenance=[side(epath,f'/levels/{key}/topics/{z["ordinal"]-1}','PROJECT_STRUCTURED_SOURCE_TOPIC_MEMBERSHIP')],relation_type='scope_topic',from_ref=mref,to_ref=topic_ref,claim_refs=[topic_membership_claim_refs[lev]],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False))
  # Task-category source membership records and candidate links to topic nodes.
  for z in data['tasks']:
   mid=f'H04.B13.MEMBERSHIP.TASK.L{lev}.{z["ordinal"]:02d}';mref=ref('SourceMembership','H04',mid)
   target_topics=[topic_refs[(lev,path)] for path in z['topic_paths']]
   add(dict(kind='SourceMembership',stable_id=mid,owner='H04',status='CANDIDATE',conditions=[f'来源任务大纲{data["raw_band"]}第{z["ordinal"]}项：{z["title"]}。','任务类别与话题的关联是项目候选映射，不代表原文逐条声明的规范关系。'],negative_boundary='不是实际考试题目、TaskSpec、评分量表、测评通过结果或学习者达成证据。',provenance=[side(epath,f'/levels/{key}/tasks/{z["ordinal"]-1}','SUPPLIED_SYLLABUS_TASK_CATEGORY_CANDIDATE')],standard_ref=standard_ref,band_ref=band_ref,source_ref=sref,section=f'HSK任务大纲/{data["raw_band"]}任务',ordinal=z['ordinal'],printed_page=z['printed_page'],raw_fields=[{'name':'level','value':str(lev)},{'name':'task_title','value':z['title']},{'name':'source_ordinal','value':z['source_ordinal']},{'name':'pdf_page','value':str(z['pdf_page'])},{'name':'candidate_topic_paths','value':'；'.join(z['topic_paths'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[competency_ref]))
   membership_refs[(lev,'task',z['ordinal'])]=mref
   for topic_ordinal,topic_ref in enumerate(target_topics,1):
    rid=f'H04.B13.REL.SCOPE_TOPIC.L{lev}.{z["ordinal"]:02d}.{topic_ordinal:02d}'
    add(dict(kind='Relation',stable_id=rid,owner='H04',status='CANDIDATE',conditions=['由项目按任务类别标题与话题目录语义建立的候选导航关联。','不将该关联解释为来源文件直接规定的关系。'],negative_boundary='不是官方唯一映射，不证明话题覆盖完整，也不启用自动反向或传递推理。',provenance=[side(epath,f'/levels/{key}/tasks/{z["ordinal"]-1}','PROJECT_AUTHORED_TASK_TOPIC_MAPPING')],relation_type='scope_topic',from_ref=mref,to_ref=topic_ref,claim_refs=[topic_map_claim_refs[lev]],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False))
 # Ensure the whole candidate graph is internally closed across the two packages.
 ids={(r['kind'],r['stable_id']):r for r in out};need(len(ids)==len(out),'duplicate B13 IDs')
 evidence_ids={(r['kind'],r['stable_id']):r for r in source_rows};need(len(evidence_ids)==len(source_rows),'duplicate B13 evidence IDs')
 for r in out:
  for q in typed_refs(r):
   if q['package_id']=='chinese':
    need(q['version']==V and (q['kind'],q['stable_id']) in ids,'dangling B13 ref '+q['stable_id'])
    target=ids[(q['kind'],q['stable_id'])]
   else:
    need(q['package_id']=='evidence' and q['version']==EV and (q['kind'],q['stable_id']) in evidence_ids,'dangling evidence ref '+q['stable_id'])
    target=evidence_ids[(q['kind'],q['stable_id'])]
   need(target['owner']==q['owner'],'B13 ref owner '+q['stable_id'])
 OUT.mkdir(parents=True,exist_ok=True);EOUT.mkdir(parents=True,exist_ok=True);by_owner={'H02':[],'H03':[],'H04':[]}
 for r in out:by_owner[r['owner']].append(r)
 files=[]
 for owner in ('H02','H03','H04'):
  p=OUT/(owner+'.jsonl');p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in by_owner[owner]))
  files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(by_owner[owner]),sha256=sha(p)))
 readme='# Chinese HSK integrated candidate B13\n\nSelf-contained Chinese-package successor to B12. Adds HSK 1–3 task-category memberships, three-level topic taxonomy, candidate competency descriptors and explicit directed scope_topic relations. The separately pinned Evidence Package contains the two Source records.\n\nNo actual exam items, TaskSpec, Goal, learner achievement claims, HSK 4–9 additions, public schema/importer changes or raw source PDFs are included. The supplied PDFs authority and rights remain unverified / HOLD. All new records are candidates.\n'
 rp=OUT/'README.md';rp.write_text(readme);files.append(dict(path='README.md',format='MARKDOWN',record_count=0,sha256=sha(rp)))
 evidence_file=EOUT/'records.jsonl';evidence_file.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in sorted(source_rows,key=lambda r:r['stable_id'])))
 evidence_manifest=dict(package_id='evidence',version=EV,schema_version='learn-kg-canonical-candidate-1',status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'],dependencies=[],qualification_receipt_refs=[],files=[dict(path='records.jsonl',format='JSONL_RECORDS',record_count=len(source_rows),sha256=sha(evidence_file))])
 evidence_mp=EOUT/'evidence.manifest.json';evidence_mp.write_text(json.dumps(evidence_manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n');evidence_manifest_sha=sha(evidence_mp)
 manifest=dict(package_id='chinese',version=V,schema_version='learn-kg-canonical-candidate-1',status='CANDIDATE',rights='HOLD',owners=['H02','H03','H04'],dependencies=[dict(package_id='evidence',version=EV,manifest_sha256=evidence_manifest_sha)],qualification_receipt_refs=[],files=files)
 mp=OUT/'chinese.manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n');manifest_sha=sha(mp)
 counts=collections.Counter(r['kind'] for r in out)
 result={'status':'B13_BUILT_CANDIDATE','base_manifest_sha256':BASE_SHA,'manifest_sha256':manifest_sha,'evidence_manifest_sha256':evidence_manifest_sha,'base_records':len(base),'output_records':len(out),'added_records':len(out)-len(base),'evidence_records':len(source_rows),'total_records_across_packages':len(out)+len(source_rows),'typed_refs':sum(1 for r in out for _ in typed_refs(r)),'counts':dict(counts),'levels':{str(lev):{'tasks':len(ev['levels'][str(lev)]['tasks']),'topics':ev['levels'][str(lev)]['topic_counts']} for lev in (1,2,3)},'source_evidence_sha256':EVIDENCE_SHA,'source_verification_sha256':sha(D/'source-verification-results.json'),'package_files':files,'goal_records_created':0,'task_spec_records_created':0,'reason':'Syllabus task categories are not actual assessment prompts; no learner success evidence exists.'}
 (D/'build-results.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
