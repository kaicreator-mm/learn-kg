#!/usr/bin/env python3
"""Extract only HSK1-3 task/topic headings and page hashes; never stores PDF body text."""
import argparse,hashlib,json,re,unicodedata
from pathlib import Path
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[4]
EXPECTED_SYLLABUS='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
EXPECTED_ABILITY='8cb62d88440287d0a94f05d7f011e0af89af907455ab3fb2f4a1d25f2085fa16'
DRIVE_META={
 'syllabus':{'drive_file_id':'15e4vAM8xwYvPAlMJiL9YHU2vHtME96KN','drive_locator':'https://drive.google.com/file/d/15e4vAM8xwYvPAlMJiL9YHU2vHtME96KN/view','drive_path':'新版HSK考试大纲1219.pdf','drive_modified_at':'2026-02-25T16:07:58.644Z','hash_evidence':'DRIVE_PROVIDER_METADATA','classification_basis':'filename_only'},
 'ability':{'drive_file_id':'1_37ohdMBOOo93o9XoGip5GxC4xJfFEp-','drive_locator':'https://drive.google.com/file/d/1_37ohdMBOOo93o9XoGip5GxC4xJfFEp-/view','drive_path':'HSK3.0考试能力描述.pdf','drive_modified_at':'2026-02-25T16:15:37.908Z','hash_evidence':'DRIVE_PROVIDER_METADATA','classification_basis':'filename_only'}
}
TASK_RANGES={1:(5,8),2:(9,13),3:(14,20)}
TREES={
1:[('基本信息',[('个人信息',['姓名、国籍、年龄、性别、喜好、习惯等','身份、家庭成员、朋友、技能等']),('事件信息',['日期、时间、地点、方位、参加者、号码等']),('物品信息',['物品名称','物品特征']),('环境信息',['天气','环境特点'])]),('日常生活',[('交往',['基本礼貌行为','简单互动行为','意愿感受']),('饮食',['食物饮品','就餐']),('交通出行',['问路','出行方式','出行安排']),('购物',['商品名称','商品价格','商品选购']),('医疗健康',['生病、看病、探病等']),('休闲',['休闲活动'])]),('教育情况',[('学习情况',['课程信息','学习内容','教育层次']),('校园生活',['学校情况','课后活动'])]),('职场生活',[('工作情况',['工作信息','工作评价']),('职业',['职业种类'])]),('文化与传统',[('饮食文化',['中餐','传统饮品'])])],
2:[('基本信息',[('个人信息',['外貌、穿着、生日等','身份、习惯、爱好、来处等']),('事件信息',['事件、人物、时间、方式、地址、原因、变化、状态等']),('物品信息',['名称、颜色、差别、数量、所在、特点等']),('环境信息',['天气','环境特征'])]),('日常生活',[('交往',['基本礼貌行为','简单互动行为','意愿感受']),('饮食',['食物饮品','饮食习惯','就餐']),('交通出行',['问路','出行方式','出行安排','出行感受']),('购物',['商品选购','商品描述']),('医疗健康',['生病','就医']),('休闲',['休闲活动','休闲安排']),('家庭生活',['家庭关系','家庭活动'])]),('教育情况',[('学习情况',['基本情况','学习经历']),('校园生活',['学校情况','课后活动'])]),('职场生活',[('工作情况',['工作信息','工作经历、工作感受']),('职业',['职业状况'])]),('文化与传统',[('传统习俗',['节日']),('饮食文化',['中餐印象']),('姓氏文化',['主要姓氏、正式称谓等'])])],
3:[('日常生活',[('个人情况',['个人信息','个人特征']),('日常事务',['事务处理','业务办理']),('交往',['礼貌行为','意愿感受']),('饮食',['食物饮品','饮食习惯','就餐']),('交通出行',['出行方式','出行安排','出行经历','交通规则']),('购物',['商品选购','购物经历']),('医疗健康',['生病','就医','探病','健康观念']),('休闲',['休闲活动','活动体验']),('社区',['居住情况']),('家庭生活',['生活习惯','家庭关系','家庭事务','居家生活'])]),('教育情况',[('学习情况',['课程情况','学习活动','学习环境','学习经历']),('校园生活',['校园活动','学校情况']),('教育问题',['家庭教育'])]),('职场生活',[('日常办公',['办公事务','工作表现','工作环境','同事相处']),('职业与经历',['工作经历','职业评价'])]),('自然与环境',[('自然',['气候','季节','动植物','自然风景']),('环境',['环境状况','环境保护'])]),('当代社会',[('社会情况',['现代生活','城市发展']),('文艺',['文艺活动']),('体育',['运动项目','体育比赛'])]),('文化与传统',[('饮食文化',['特色饮食','餐具']),('风俗传统',['传统节日与习俗','地区差异'])])]
}
TOPIC_RANGES={1:range(59,61),2:range(61,63),3:range(63,66)}
TASK_TOPIC_PATHS={
1:[['基本信息/个人信息'],['基本信息/事件信息'],['基本信息/物品信息'],['基本信息/环境信息/天气'],['基本信息/环境信息/环境特点'],['日常生活/交往'],['日常生活/饮食'],['日常生活/交通出行'],['日常生活/购物'],['日常生活/医疗健康'],['日常生活/休闲'],['教育情况/学习情况'],['教育情况/校园生活'],['职场生活/工作情况'],['文化与传统/饮食文化']],
2:[['基本信息/个人信息'],['基本信息/事件信息'],['基本信息/物品信息'],['基本信息/环境信息/天气'],['基本信息/环境信息/环境特征'],['日常生活/交往'],['日常生活/饮食'],['日常生活/交通出行'],['日常生活/购物'],['日常生活/医疗健康'],['日常生活/休闲'],['日常生活/家庭生活'],['教育情况/学习情况'],['教育情况/校园生活'],['职场生活/工作情况','职场生活/职业'],['文化与传统/传统习俗','文化与传统/饮食文化'],['文化与传统/姓氏文化']],
3:[['日常生活/个人情况'],['日常生活/日常事务'],['日常生活/交往'],['日常生活/饮食'],['日常生活/交通出行'],['日常生活/购物'],['日常生活/医疗健康'],['日常生活/休闲'],['日常生活/社区/居住情况'],['日常生活/家庭生活'],['教育情况/学习情况'],['教育情况/校园生活'],['教育情况/教育问题/家庭教育'],['职场生活/日常办公'],['职场生活/职业与经历'],['自然与环境/自然'],['自然与环境/环境'],['当代社会/社会情况'],['当代社会/文艺'],['当代社会/体育'],['文化与传统/饮食文化'],['文化与传统/风俗传统']]
}
DIMENSIONS={1:['听力理解','口头互动与简要表达','阅读识别与理解'],2:['听力理解','口头互动与介绍','阅读理解','书写基础信息'],3:['听力理解','口头互动与讲述','阅读理解','简短书面表达']}
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return re.sub(r'\s+','',unicodedata.normalize('NFC',s))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--syllabus',required=True);ap.add_argument('--ability',required=True);ap.add_argument('--output',default=str(Path(__file__).with_name('task-topic-evidence.json')));a=ap.parse_args()
 sp=Path(a.syllabus);apdf=Path(a.ability);sb=sp.read_bytes();ab=apdf.read_bytes();sh=sha(sb);ah=sha(ab)
 if sh!=EXPECTED_SYLLABUS or ah!=EXPECTED_ABILITY:raise SystemExit('source byte hash mismatch')
 sr=PdfReader(sp);ar=PdfReader(apdf)
 if len(sr.pages)!=406 or len(ar.pages)!=1:raise SystemExit('unexpected PDF page count')
 pages=sorted(set(range(5,21))|set(range(59,66)))
 page_text={p:(sr.pages[p-1].extract_text() or '') for p in pages}
 page_hash={str(p):sha(page_text[p].encode()) for p in pages}
 ability_text=ar.pages[0].extract_text() or '';ability_hash=sha(ability_text.encode())
 notes=json.loads((ROOT/'docs/implementation/v0.1.1/grammar-b02/reference-notes.json').read_text())
 levels={}
 for lev,(start,end) in TASK_RANGES.items():
  tasks=[]
  for physical in range(start,end+1):
   txt=page_text[physical]
   for m in re.finditer(r'(?m)^\s*([一二三四五六七八九十百]+)、\s*([^\n]+)',txt):
    title=m.group(2).strip();tasks.append({'ordinal':len(tasks)+1,'source_ordinal':m.group(1),'title':title,'pdf_page':physical,'printed_page':physical-3,'page_text_sha256':page_hash[str(physical)],'topic_paths':TASK_TOPIC_PATHS[lev][len(tasks)] if len(tasks)<len(TASK_TOPIC_PATHS[lev]) else []})
  if len(tasks)!=len(TASK_TOPIC_PATHS[lev]):raise SystemExit(f'HSK{lev} task count mismatch: {len(tasks)}')
  topics=[];ordinal=0
  def topic_page(label):
   for pageno in TOPIC_RANGES[lev]:
    if norm(label) in norm(page_text[pageno]):return pageno
   raise SystemExit(f'topic label absent from level pages: HSK{lev}/{label}')
  for first_label,seconds in TREES[lev]:
   page=topic_page(first_label);txt=norm(page_text[page])
   ordinal+=1;path=first_label
   topics.append({'ordinal':ordinal,'label':first_label,'depth':1,'parent_path':None,'path':path,'pdf_page':page,'printed_page':page-3,'page_text_sha256':page_hash[str(page)]})
   for second_label,thirds in seconds:
    ordinal+=1;path2=path+'/'+second_label;page2=topic_page(second_label)
    topics.append({'ordinal':ordinal,'label':second_label,'depth':2,'parent_path':path,'path':path2,'pdf_page':page2,'printed_page':page2-3,'page_text_sha256':page_hash[str(page2)]})
    for third_label in thirds:
     ordinal+=1;path3=path2+'/'+third_label;page3=topic_page(third_label)
     topics.append({'ordinal':ordinal,'label':third_label,'depth':3,'parent_path':path2,'path':path3,'pdf_page':page3,'printed_page':page3-3,'page_text_sha256':page_hash[str(page3)]})
  counts={d:sum(z['depth']==d for z in topics) for d in (1,2,3)}
  expected={1:(5,15,30),2:(5,18,34),3:(6,22,54)}[lev]
  if tuple(counts[d] for d in (1,2,3))!=expected:raise SystemExit(f'HSK{lev} topic count mismatch {counts}')
  paths={z['path'] for z in topics}
  for z in topics:
   if norm(z['label']) not in norm(page_text[z['pdf_page']]):raise SystemExit(f'topic label absent from source page: {lev}/{z["path"]}')
  for z in tasks:
   if norm(z['title']) not in norm(page_text[z['pdf_page']]):raise SystemExit(f'task title absent from source page: {lev}/{z["title"]}')
   if not z['topic_paths'] or not set(z['topic_paths'])<=paths:raise SystemExit(f'task-topic path missing: {lev}/{z["title"]}')
  ability=notes['ability'][lev-1]
  if ability['source_sha256']!=EXPECTED_ABILITY or ability['level']!=lev:raise SystemExit('ability source reference mismatch')
  levels[str(lev)]={'raw_band':f'HSK（{["","一级","二级","三级"][lev]}）','ability':{'summary':ability['summary'],'dimensions':DIMENSIONS[lev],'pdf_page':1,'printed_page':None,'page_text_sha256':ability_hash,'reference_notes_pointer':f'/ability/{lev-1}'},'tasks':tasks,'topics':topics,'topic_counts':{'level1':counts[1],'level2':counts[2],'level3':counts[3]}}
 obj={'schema':'learn-kg-hsk-task-topic-evidence-1','scope':'HSK1-3_ONLY','extractor':'pypdf==5.9.0','source_qualification':'BYTE_IDENTITY_AND_LOCAL_PAGE_TEXT_HASH_ONLY_AUTHORITY_UNVERIFIED','rights':'HOLD','sources':{'syllabus':{'title':'新版HSK考试大纲1219.pdf','sha256':sh,'bytes':len(sb),'pdf_pages':len(sr.pages),'authority_status':'UNVERIFIED','rights_status':'USE_SCOPE_REQUIRES_SOURCE_CHECK_NO_PUBLIC_REDISTRIBUTION_ASSUMED','printed_cover_claim':'封面自述2025-11发布、2026-07实施；未独立核验','page_text_sha256':page_hash},'ability':{'title':'HSK3.0考试能力描述.pdf','sha256':ah,'bytes':len(ab),'pdf_pages':len(ar.pages),'authority_status':'UNVERIFIED','rights_status':'USE_SCOPE_REQUIRES_SOURCE_CHECK_NO_PUBLIC_REDISTRIBUTION_ASSUMED','page_text_sha256':{'1':ability_hash}}},'levels':levels}
 obj['sources']['syllabus'].update(DRIVE_META['syllabus']);obj['sources']['ability'].update(DRIVE_META['ability'])
 out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 verification={'source_drive_metadata':DRIVE_META,'status':'SOURCE_BYTES_AND_PAGE_TEXT_HASH_VERIFIED_LOCALLY','extractor':'pypdf==5.9.0','syllabus_sha256':sh,'syllabus_bytes':len(sb),'syllabus_pdf_pages':len(sr.pages),'ability_sha256':ah,'ability_bytes':len(ab),'ability_pdf_pages':len(ar.pages),'verified_syllabus_pages':pages,'verified_page_text_hashes':len(page_hash)+1,'task_counts':{k:len(v['tasks']) for k,v in levels.items()},'topic_counts':{k:v['topic_counts'] for k,v in levels.items()},'source_authority':'UNVERIFIED','rights':'HOLD','raw_pdf_or_page_text_committed':False}
 vp=out.with_name('source-verification-results.json');vp.write_text(json.dumps(verification,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'output':str(out),'sha256':sha(out.read_bytes()),'verification_sha256':sha(vp.read_bytes()),'tasks':verification['task_counts'],'topics':verification['topic_counts'],'page_hashes':len(page_hash)+1},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
