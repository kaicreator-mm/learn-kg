"""Build B14: HSK1-3 legacy exam sample evidence, isolated from current HSK standard."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4];D=pathlib.Path(__file__).resolve().parent
B13=ROOT/'knowledge/v0.1.1/chinese-integrated-b13';E13=ROOT/'knowledge/v0.1.1/hsk-task-topic-b13-evidence'
OUT=ROOT/'knowledge/v0.1.1/chinese-integrated-b14';EOUT=ROOT/'knowledge/v0.1.1/hsk-legacy-exam-b14-evidence'
V='0.1.1-hsk-integrated-b14';EV='0.1.1-hsk-legacy-exam-b14';BV='0.1.1-hsk-integrated-b13';BEV='0.1.1-hsk-task-topic-b13'
B13_SHA='fd99b76080746efc7d5434e7a639a6542a32db133ea845c0fc26da77bd5d1232';E13_SHA='a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def eref(kind,id,version=EV):return dict(package_id='evidence',version=version,kind=kind,owner='EVIDENCE',stable_id=id)
def prov(path,pointer,status):
 p=ROOT/path;need(p.is_file(),'missing provenance source '+path)
 return dict(source_path=path,source_sha256=sha(p),json_pointer=pointer,source_status=status)
def refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   if x['package_id']=='chinese':
    need(x['version']==BV,'unexpected B13 Chinese ref '+x['stable_id'])
    return {**x,'version':V}
   return x
  return {k:rewrite(v) for k,v in x.items()}
 return x
def main():
 b13m=B13/'chinese.manifest.json';need(sha(b13m)==B13_SHA,'B13 manifest pin')
 e13m=E13/'evidence.manifest.json';need(sha(e13m)==E13_SHA,'B13 evidence manifest pin')
 b13rows=[]
 for f in json.loads(b13m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  p=B13/f['path'];need(sha(p)==f['sha256'],'B13 shard hash '+f['path'])
  rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B13 shard count');b13rows+=rr
 need(len(b13rows)==6893,'B13 baseline record count')
 bidx={(r['kind'],r['stable_id']):r for r in b13rows};need(len(bidx)==len(b13rows),'B13 duplicate IDs')
 evp=D/'source-evidence.json';svp=D/'source-verification-results.json';need(evp.is_file() and svp.is_file(),'run extract-source.py first')
 evidence=json.loads(evp.read_text());verification=json.loads(svp.read_text())
 need(evidence['schema']=='learn-kg-b14-exam-evidence-v1' and evidence['rights']=='HOLD' and evidence['current_hsk3_mapping']=='NONE','B14 source evidence scope')
 need(verification['status']=='SOURCE_BYTES_AND_PAGE_TEXT_HASHES_VERIFIED_LOCALLY' and verification['verified_documents']==9 and verification['verified_pdf_pages']==55 and verification['verified_page_text_hashes']==55,'B14 source verification')
 source_path='docs/implementation/v0.1.1/legacy-exam-b14/source-evidence.json';verify_path='docs/implementation/v0.1.1/legacy-exam-b14/source-verification-results.json'
 evidence_rows=[];locator_rows=[];source_by_level={}
 src_status='OWNER_DRIVE_BYTE_AND_PAGE_TEXT_HASH_VERIFIED_LEGACY_FORMAT_SAMPLE_EDITION_UNVERIFIED'
 for lev in (1,2,3):
  sample=evidence['samples'][str(lev)];doc_refs={}
  for role in ('question','answer','transcript'):
   d=sample['documents'][role];sid=d['source_id'];lid=d['locator_id'];doc_refs[role]=ref('Locator','H04',lid)
   bibliography=(f"Drive file_id={d['file_id']}; path={d['drive_path']}; group={sample['group_path']}; source_index_role={d['source_index_role']}; modified_at={d['modified_at']}; PDF metadata={json.dumps(d['pdf_metadata'],ensure_ascii=False,sort_keys=True)}; page_count={d['page_count']}.")
   evidence_rows.append(dict(kind='Source',stable_id=sid,owner='EVIDENCE',status='HOLD',conditions=['Owner Drive file downloaded; actual bytes SHA256 matches the Drive provider metadata recorded in S01.','All PDF pages were extracted with pypdf==5.9.0 and per-page text hashes recorded; raw page text is not stored.','Question/answer/transcript role and test code were checked against document body text.','Sample is an older-format HSK-labelled document; exact official edition and publisher authority are unverified.'],negative_boundary='No external publisher/authorship/official edition or copyright verification; not evidence of current HSK 3.0 format, official HSK membership, learner achievement or representative frequency; no raw exam text is included.',provenance=[prov(source_path,f'/samples/{lev}/documents/{role}',src_status),prov(verify_path,f'/documents/{(lev-1)*3+("question answer transcript".split().index(role))+1-1}', 'LOCAL_BYTES_AND_PAGE_TEXT_HASH_VERIFICATION')],title=d['name'],identifier='sha256:'+d['sha256'],access='OWNER_DRIVE_ACTUAL_BYTES_HASH_VERIFIED_LOCAL_PAGE_TEXT_HASHED',rights='HOLD',qualification='HOLD',bibliography=bibliography,recorded_locator=d['drive_url'],recorded_rights='USE_SCOPE_REQUIRES_SOURCE_CHECK_NO_PUBLIC_REDISTRIBUTION_ASSUMED'))
   locator_rows.append(dict(kind='Locator',stable_id=lid,owner='H04',status='HOLD',conditions=['Locator resolves to the exact owner Drive file ID and path in the source catalog.','Page text hashes are locally reproducible with the pinned extractor.'],negative_boundary='Drive locator and byte identity do not establish author attribution, official source authority, effective exam edition or redistribution rights.',provenance=[prov(source_path,f'/samples/{lev}/documents/{role}',src_status)],source_ref=eref('Source',sid),location=f"{d['drive_path']} — PDF全{d['page_count']}页；结构核验使用首页、答案编号及听力分段；原文不复制。",attribution='RECORDED_NOT_REVERIFIED',verification=f"Downloaded bytes SHA256 {d['sha256']} matches S01 Drive provider metadata; {d['page_count']} page-text hashes recorded using pypdf 5.9.0; authority/edition/rights remain HOLD."))
  source_by_level[lev]=doc_refs
 # The category is deliberately historical and separate from the current B13 syllabus Topic tree.
 new=[];topic_id='H04.B14.TOPIC.LEGACY_EXAM_FORMAT';req_id='H04.B14.REQ.LEGACY_EXAM_EVIDENCE'
 new.append(dict(kind='Topic',stable_id=topic_id,owner='H04',status='CANDIDATE',conditions=['仅组织三个用户Drive样本组中实际读取的旧格式试卷结构事实。','样本卷面自述“新汉语水平考试”；文档元数据日期主要为2012/2013；该分类是历史格式候选，不是官方版本判定。'],negative_boundary='不属于B13当前提供大纲的规范话题层级；不声明正式HSK版本、当前题型、官方资格或代表性。',provenance=[prov(source_path,'/samples','PROJECT_STRUCTURED_LEGACY_EXAM_SAMPLE_CATEGORY')],label='历史考试样本结构（版本未核验）',depth=1,parent_ref=None))
 new.append(dict(kind='Requirement',stable_id=req_id,owner='H04',status='CANDIDATE',conditions=['整理HSK1–3各一个旧格式样本组的试卷分项、题数、时间、答案覆盖和听力分段。','来源身份以正文卷号、字节哈希、页文本哈希及元数据并列保留。'],negative_boundary='仅是三个样本组的历史结构证据；不是当前HSK3.0标准、正式考试蓝图、TaskSpec、评分规则或学习者达成要求。',provenance=[prov(source_path,'/samples','OWNER_DRIVE_LEGACY_EXAM_SAMPLE_STRUCTURE')],topic_ref=ref('Topic','H04',topic_id),scope='HSK1–3旧格式样本的考试结构与来源身份核验',source_leads=[evidence['samples'][str(x)]['documents']['question']['sha256'] for x in (1,2,3)],coverage_status='THREE_GROUP_SAMPLE_ONLY_NOT_REPRESENTATIVE_OR_CURRENT_STANDARD'))
 req=ref('Requirement','H04',req_id);top=ref('Topic','H04',topic_id);new.extend(locator_rows)
 for lev in (1,2,3):
  s=evidence['samples'][str(lev)];q=s['question_paper_structure'];a=s['answer_key_crosscheck'];t=s['listening_transcript_structure'];sections=q['sections']
  parts='/'.join(str(x['items']) for x in t['listening_parts'])
  sec='、'.join(f"{k}{v['items']}题/{v['minutes']}分钟" for k,v in sections.items())
  anomalies=[]
  if not a['metadata_title_code_matches_body']:anomalies.append(f"答案PDF元数据Title={a['metadata_title']}，正文卷号={a['body_test_code']}")
  if lev==3:
   anomalies.append(f"听力材料PDF创建日期={t['metadata_creation_date']}，试卷PDF创建日期={q['documents_question_creation_date'] if 'documents_question_creation_date' in q else s['documents']['question']['metadata_creation_date']}；仅为PDF元数据日期，不代表考试日期")
  extra=('；来源内元数据差异：'+'；'.join(anomalies)) if anomalies else ''
  statement=f"样本 H{ s['group_code'] }（卷面正文卷号 {q['body_test_code']}）自述考试分项为：{sec}；全卷约{q['total_minutes']}分钟。答案键覆盖{a['answer_key_item_range'][0]}–{a['answer_key_item_range'][1]}共{a['answer_key_item_count']}题；听力材料分{t['listening_part_count']}段（{parts}题）。{extra}。"
  locs=[source_by_level[lev][role] for role in ('question','answer','transcript')]
  new.append(dict(kind='Claim',stable_id=f'H04.B14.CLAIM.LEGACY_EXAM_FORMAT.L{lev}',owner='H04',status='CANDIDATE',conditions=[f'仅针对Drive样本组 {s["group_path"]} 的正文及答案键交叉核验。','卷面自述、答案键题号和听力文本分段相互核对；来源元数据冲突单独记录。','一个等级仅一个样本组，不推断该等级总体考试结构或题型频率。'],negative_boundary='这是旧格式样本事实，不可直接映射到B13所用新版大纲或当前HSK3.0；不证明官方版本/资格、题型代表性、版权许可、学习者掌握或测评效度。',provenance=[prov(source_path,f'/samples/{lev}','OWNER_DRIVE_LEGACY_EXAM_SAMPLE_STRUCTURE'),prov(verify_path,'/documents','LOCAL_BYTES_AND_PAGE_TEXT_HASH_VERIFICATION')],topic_id=topic_id,requirement_id=req_id,claim_type='HSK_LEGACY_EXAM_SAMPLE_STRUCTURE',statement=statement,source_status=src_status,locator_refs=locs,case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 # Rebind every prior Chinese-package ref to B14; preserve existing B13 Evidence refs unchanged.
 out=[rewrite(r) for r in b13rows]+new
 idx={(r['kind'],r['stable_id']):r for r in out};need(len(idx)==len(out),'B14 duplicate Chinese IDs')
 eidx={(r['kind'],r['stable_id']):r for r in evidence_rows};need(len(eidx)==len(evidence_rows),'B14 duplicate evidence IDs')
 for r in out:
  for q in refs(r):
   if q['package_id']=='chinese':need(q['version']==V and (q['kind'],q['stable_id']) in idx,'dangling B14 Chinese ref '+q['stable_id']);target=idx[(q['kind'],q['stable_id'])]
   else:
    need(q['package_id']=='evidence','unknown package ref '+q['stable_id'])
    if q['version']==BEV:
     em=json.loads(e13m.read_text());oldrows=[]
     for f in em['files']:
      if f['format']=='JSONL_RECORDS':oldrows+=list(map(json.loads,(E13/f['path']).read_text().splitlines()))
     oldidx={(z['kind'],z['stable_id']):z for z in oldrows};need((q['kind'],q['stable_id']) in oldidx,'dangling B13 evidence ref '+q['stable_id']);target=oldidx[(q['kind'],q['stable_id'])]
    else:need(q['version']==EV and (q['kind'],q['stable_id']) in eidx,'dangling B14 evidence ref '+q['stable_id']);target=eidx[(q['kind'],q['stable_id'])]
   need(target['owner']==q['owner'],'B14 ref owner '+q['stable_id'])
 OUT.mkdir(parents=True,exist_ok=True);EOUT.mkdir(parents=True,exist_ok=True)
 by_owner={k:[] for k in ('H02','H03','H04')}
 for r in out:by_owner[r['owner']].append(r)
 files=[]
 for owner in ('H02','H03','H04'):
  p=OUT/(owner+'.jsonl');p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in by_owner[owner]))
  files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(by_owner[owner]),sha256=sha(p)))
 readme='# Chinese HSK integrated candidate B14\n\nSelf-contained successor to B13. Adds only a historical exam-sample structure category, one evidence requirement and three sample-bound Claims. These claims describe three old-format HSK-labelled sample groups and are explicitly not mapped to the supplied newer syllabus or current HSK 3.0.\n\nNo TaskSpec, Goal, answer content, full question text, learner outcome, official qualification, HSK 4–9 data, schema/importer change or raw PDF is included. Rights remain HOLD.\n'
 rp=OUT/'README.md';rp.write_text(readme);files.append(dict(path='README.md',format='MARKDOWN',record_count=0,sha256=sha(rp)))
 evidence_file=EOUT/'records.jsonl';evidence_file.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in sorted(evidence_rows,key=lambda r:(r['kind'],r['stable_id']))))
 em={'package_id':'evidence','version':EV,'schema_version':'learn-kg-canonical-candidate-1','status':'CANDIDATE','rights':'HOLD','owners':['EVIDENCE'],'dependencies':[],'qualification_receipt_refs':[],'files':[dict(path='records.jsonl',format='JSONL_RECORDS',record_count=len(evidence_rows),sha256=sha(evidence_file))]}
 emp=EOUT/'evidence.manifest.json';emp.write_text(json.dumps(em,ensure_ascii=False,sort_keys=True,indent=2)+'\n');emsha=sha(emp)
 b13emsha=sha(e13m)
 manifest={'package_id':'chinese','version':V,'schema_version':'learn-kg-canonical-candidate-1','status':'CANDIDATE','rights':'HOLD','owners':['H02','H03','H04'],'dependencies':[{'package_id':'evidence','version':BEV,'manifest_sha256':b13emsha},{'package_id':'evidence','version':EV,'manifest_sha256':emsha}],'qualification_receipt_refs':[],'files':files}
 mp=OUT/'chinese.manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n');msha=sha(mp)
 counts=collections.Counter(r['kind'] for r in out);evcounts=collections.Counter(r['kind'] for r in evidence_rows)
 result={'status':'B14_BUILT_LEGACY_EXAM_SAMPLE_CANDIDATE','base_version':BV,'base_manifest_sha256':B13_SHA,'base_records':len(b13rows),'version':V,'manifest_sha256':msha,'output_records':len(out),'added_records':len(out)-len(b13rows),'typed_refs':sum(1 for r in out for _ in refs(r)),'counts':dict(counts),'evidence_version':EV,'evidence_manifest_sha256':emsha,'evidence_records':len(evidence_rows),'locator_records':len(locator_rows),'evidence_counts':dict(evcounts),'evidence_typed_refs':sum(1 for r in evidence_rows for _ in refs(r)),'sample_groups':{str(lev):{'group_code':evidence['samples'][str(lev)]['group_code'],'test_code':evidence['samples'][str(lev)]['question_paper_structure']['body_test_code'],'question_items':sum(x['items'] for x in evidence['samples'][str(lev)]['question_paper_structure']['sections'].values()),'answer_items':evidence['samples'][str(lev)]['answer_key_crosscheck']['answer_key_item_count'],'listening_parts':evidence['samples'][str(lev)]['listening_transcript_structure']['listening_parts']} for lev in (1,2,3)},'metadata_conflicts':evidence['metadata_conflicts'],'source_evidence_sha256':sha(evp),'source_verification_sha256':sha(svp),'raw_exam_text_stored':False,'task_specs_created':0,'goals_created':0,'current_hsk3_mapping':'NONE','rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD'}
 (D/'build-results.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
