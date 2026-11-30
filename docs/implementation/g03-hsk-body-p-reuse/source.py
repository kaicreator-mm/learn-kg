"""Limited mirror body, exact PDF byte identity and bounded page predicates."""
import json,hashlib,sys,re
from pathlib import Path
import pypdfium2 as pdf
H=Path(__file__).resolve().parent
f=Path(sys.argv[1]);raw=f.read_bytes();h=lambda x:hashlib.sha256(x).hexdigest()
assert len(raw)==4661899 and h(raw)=='d00a03ca3a60bf74dcc02a603708f86dc1f2a79e15e2f210d099d20ae4f703ee'
doc=pdf.PdfDocument(f);assert len(doc)==406
anchors=[]
def page(i,terms,role):
 p=doc[i];t=' '.join(p.get_textpage().get_text_bounded().split());p.close()
 compact=re.sub(r'\s+','',t)
 assert all(re.sub(r'\s+','',v) in compact for v in terms),(i,terms)
 anchors.append(dict(source='mirror',kind='PDF_PAGE',page_index=i,printed_page=i-2 if i>=3 else None,text_sha256=h(t.encode()),normalized_chars=len(t),role=role))
 return len(anchors)-1
cover=page(0,['HSK 考试大纲','2025-11 发布','2026-07 实施','中外语言交流合作中心'],'COVER_ISSUER_AND_EDITION')
task=page(6,['九、问答商品信息','商品价格','是否有货','标签信息'],'LEVEL1_TASK_GOAL')
high=page(47,['HSK（七—九级）任务','理解、表达、翻译','不对交互类任务做独立描述'],'COMBINED_HIGH_LEVEL_TASK_STRUCTURE')
topic=page(58,['HSK（一级）话题','一级话题 二级话题 三级话题','购物 商品名称 商品价格 商品选购'],'LEVEL1_TOPIC_HIERARCHY')
topic2=page(59,['职场生活','职业种类','5个 15个 30个'],'LEVEL1_TOPIC_TOTALS')
read=page(355,['HSK（一级）认读字','1. 爱','2. 八'],'LEVEL1_RECOGNITION')
read2=page(356,['169.四','246.做'],'LEVEL1_RECOGNITION_CONTINUATION')
write=page(376,['HSK（一级）~（二级）书写字','1. 爱','2. 八'],'COMBINED_LEVEL1_2_WRITING')
gram=page(387,['完成态','变化态','进行态','动态助词'],'LEVEL1_GRAMMAR_TABLE')
def numbered(indices,expected):
 entries=[]
 for i in indices:
  p=doc[i];t=p.get_textpage().get_text_bounded();p.close()
  entries.extend((int(n),c) for n,c in re.findall(r'(?<![0-9])([0-9]+)\.\s*([\u3400-\u9fff])',t))
 assert [n for n,c in entries]==list(range(1,expected+1)) and len({c for n,c in entries})==expected
 return dict(count=expected,first=1,last=expected,ordered_member_sha256=h(json.dumps(entries,ensure_ascii=False,separators=(',',':')).encode()))
membership={'recognition_level1':numbered([355,356],246),'writing_combined_levels1_2':numbered([376],100)}
# Original paraphrases, not member-list republication. PDF visual layout inspected separately.
rows=[
 dict(rq='H07.03.01.RQ01',statement='固定大纲镜像一级商品任务分听辨商品信息、询答、表达购买意愿及阅读标签等不同表现；七至九级合并任务按理解、表达和翻译划分，交互不另列。原任务页与项目原子任务须分开。',anchors=[cover,task,high],residual='发布方原件字节、全部任务页块与实际原子任务映射、独立任务执行及许可仍待证。'),
 dict(rq='H07.03.02.RQ01',statement='固定镜像一级话题表采用三级层级，购物下列名称、价格与选购；表末汇总5/15/30。话题分类不自动构成能力或必要依赖。',anchors=[cover,topic,topic2],residual='全部话题成员、跨级及真实场景证据、完整层级映射和许可。'),
 dict(rq='H07.03.04.RQ01',statement='固定镜像一级认读字清单连续跨两页至原序号246，一二级合并书写字表原序号1至100；两表保留不同身份，禁止从合并表拆分单级书写资格。',anchors=[cover,read,read2,write],residual='其他级别全部成员、逐字规范身份、跨版身份与许可，仅校验指定三页成员序列，不公开成员清单。'),
 dict(rq='H07.03.05.RQ01',statement='固定镜像一级语法表将完成、变化与进行分别列项；按原表类别和页定位记录，不将大纲列项等同语义规则或普遍适用条件。',anchors=[cover,gram],residual='完整语法条目和原构式对应、独立语义适用条件、来源版次及许可。')]
source=dict(filename=f.name,url='https://studycli.org/wp-content/uploads/2026/04/xinban-hsk-v3-kaoshi-dagang-1219.pdf',bytes=len(raw),sha256=h(raw),pages=len(doc),rights='HOLD',access='ACTUAL_COMPLETE_HTTPS_MIRROR_PDF',scope='Third-party mirror with visible issuer/edition, publisher-byte equality NOT_ESTABLISHED; no redistribution permission. PDF extraction pypdfium2 4.30.0; page index zero-based. Cover label is not actual global launch.')
out=dict(status='AUTHOR_SCOPED_MIRROR_BODY_PENDING_REVIEW',sources={'mirror':source},anchors=anchors,design=rows,membership=membership,full_RQ=0)
(H/'source-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('PDF',len(doc),'ANCHORS',len(anchors),'RQ',len(rows))
