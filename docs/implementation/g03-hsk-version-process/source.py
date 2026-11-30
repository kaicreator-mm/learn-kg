"""Official web source bytes: scoped identity, event and resource-link evidence, not syllabus content."""
import json,hashlib,sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(v):return sha(canon(v).encode())
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.text=[];self.hide=0;self.a=None;self.links=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.hide+=1
  if t=='a':self.a=[dict(a).get('href'),[]]
 def handle_endtag(self,t):
  if t in ('script','style'):self.hide-=1
  if t=='a' and self.a:self.links.append((self.a[0],' '.join(''.join(self.a[1]).split())));self.a=None
 def handle_data(self,s):
  if self.a:self.a[1].append(s)
  if not self.hide and s.strip():self.text.append(' '.join(s.split()))
spec={
 'launch':('launch-complete.html','https://admin.chinesetest.cn/gonewcontent.do?id=51336724',50989,'1150ff62767cd2e84a90249369d2bac3d314a8311daa807258bc02d8343854d7'),
 'pilot':('pilot.html','https://admin.chinesetest.cn/newhsk/gonewcontent.do?id=51236758',57284,'937519e5c2824ee30ea7bbed681fff8425c39af842eecb8d199e091785fde54b'),
 'legacy':('legacy.html','https://admin.chinesetest.cn/gonewcontent.do?id=40575936',46079,'1b7c8ffacd86c9cc6435b446c77ab13a38ac3faf7600ed2a97b6d1a6cf963bf6'),
 'resource':('resource.html','https://admin.chinesetest.cn/godownload.do',51712,'9f40d6337164f9a4d8379bc7c9c5386d6872941f2d65d6b78d348e9fd9e6b3a4')}
sources={};parsers={}
for k,(f,u,n,h) in spec.items():
 raw=(S/f).read_bytes();assert len(raw)==n and sha(raw)==h
 p=Parser();p.feed(raw.decode());p.close();parsers[k]=p
 assert p.hide==0 and '汉考国际' in p.text
 sources[k]=dict(filename=f,url=u,bytes=n,sha256=h,normalized_block_count=len(p.text),rights='HOLD',access='ACTUAL_COMPLETE_HTTPS_HTML',scope='Exact captured official page, not current universal exam status or republication grant.')
anchors=[]
def anchor(k,i,contains):
 s=parsers[k].text[i];assert contains in s,(k,i,s)
 a=dict(source=k,kind='NORMALIZED_TEXT_BLOCK',index=i,length=len(s),sha256=sha(s.encode()));anchors.append(a);return len(anchors)-1
def link(i,label,href):
 raw,l=parsers['resource'].links[i];assert l==label and raw==href
 a=dict(source='resource',kind='LINK',index=i,href=urljoin(spec['resource'][1],raw),value_sha256=dig([raw,l]));anchors.append(a);return len(anchors)-1
a=anchor('launch',47,'2026年12月13日');b=anchor('launch',51,'2026年12月13日')
c=anchor('pilot',46,'第二轮全球试行');e=anchor('pilot',55,'2026年9月20日');f=anchor('pilot',65,'HSK3-6级需与对应级别口语同时报名')
g=anchor('pilot',107,'考试服务费收费标准');j=anchor('pilot',108,'HSK3.0');k=anchor('pilot',110,'HSK2.0');l=anchor('pilot',111,'三级');m=anchor('pilot',112,'初级')
n=anchor('legacy',48,'HSK（六级）');o=anchor('legacy',47,'交际的能力');p=anchor('legacy',76,'能力描述')
q=anchor('resource',50,'考试大纲类');r=anchor('resource',102,'2015版')
s=link(35,'新HSK（一级）考试大纲下载','https://www.chinesetest.cn/userfiles/file/dagang/HSK1.pdf')
t=link(43,'新HSK（三级）考试大纲下载','https://www.chinesetest.cn/userfiles/file/dagang/HSK3.pdf')
u=link(57,'新HSK口语考试大纲下载','https://www.chinesetest.cn/userfiles/file/dagang/HSK-koushi.pdf')
v=link(61,'HSK（七—九级）样题下载','/userfiles/file/HSK/level7-9/HSK7-9.pdf')
w=link(84,'汉语水平考试（HSK）词汇表（2015版）','/userfiles/file/HSK/HSK-2015.xlsx')
x=anchor('launch',104,'版权所有');y=anchor('resource',147,'') if False else anchor('legacy',134,'版权所有')
rows=[
 dict(rq='H07.01.02.RQ01',statement='官方资源目录分别列出一级、三级与口语大纲链接；公告及目录不是大纲正文，不能建立题型或版本化成员清单。',anchors=[q,s,t,u],residual='取得大纲完整正文、发布者/版本、页块、题型及资料谱系；当前仅目录定位。'),
 dict(rq='H07.04.04.RQ01',statement='资源目录区分级别大纲、七至九级样题及标注2015版的词汇表，资源链接与学习目标或授权分开记录。',anchors=[s,t,v,w,r],residual='下载并核对目标资源字节、实际版次、使用权、教学适用性及目标映射。'),
 dict(rq='H07.05.01.RQ01',statement='旧介绍呈现一级至六级；3.0第二轮试行日期为2026-09-20，试行三至六级含对应口语报名；正式开考公告日期为2026-12-13。截至2026-11-30是未来公告。试行费用组合对应不等同于能力或成绩换算。',anchors=[a,b,c,e,f,g,j,k,l,m,n,o,p],residual='各版完整题型、级别范围、官方大纲与考试实施版本身份、能力/分数跨版等值证据；未核实正式场次所有具体规则。'),
 dict(rq='H07.05.04.RQ01',statement='四份实际官方网页保存完整字节、URL、SHA-256与归一文本/链接定位；页面版权信息及公开访问均不构成再发布授权。',anchors=[a,c,n,q,x,y],residual='大纲和资源完整原始字节、逐条派生关系及实际许可；原网页不进入发布包。')
]
out=dict(status='AUTHOR_SCOPED_SOURCE_EVIDENCE_PENDING_REVIEW',as_of='2026-11-30',sources=sources,anchors=anchors,design=rows,syllabus_pdf='HOLD_TLS_CERTIFICATE_AND_WEB_SCREENSHOT_TIMEOUT_NO_COMPLETE_BYTES',full_RQ=0)
(H/'source-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SOURCES',len(sources),'ANCHORS',len(anchors),'RQ',len(rows))
