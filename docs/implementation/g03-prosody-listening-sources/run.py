"""Exact direct source predicates only, no reproduced source bodies or actual learner task."""
import sys,json,hashlib
from pathlib import Path
from html.parser import HTMLParser
import pypdfium2 as pdf
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
class P(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.blocks=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,s):
  if not self.skip and s.strip():self.blocks.append(' '.join(s.split()))
sources={
 'individual':('individual.html','https://publications.linguistic-society.com/index.php/2/article/view/574','06d59368b3a6f2955c09dd894c051f67d4ed3ac95280f5a13c77ac16408c96e3',140,'Yang and Chen 2020; publisher abstract, DOI 10.36505/ExLing-2020/11/0057/000472'),
 'cao':('cao.pdf','https://www.isca-archive.org/speechprosody_2024/cao24_speechprosody.pdf','d99b7bc6c11dd1468e7e61d9affab641005df5ba79f6066a13959c59b8b3b3ce',5,'Cao et al. 2024; full paper DOI 10.21437/SpeechProsody.2024-129, Changli-Town Mandarin not standard Mandarin'),
 'guide':('guide.pdf','https://www.actfl.org/uploads/files/general/Documents/2020-LPT-Familiarization-Guide-1.pdf','0ba706c21e783db95021d3d1c03ef3c1cff3e858eb8fbb392228e22046ac32bf',24,'ACTFL LPT Familiarization Guide 2020; refers to 2012 guidelines, not asserted current exam policy'),
 'lpt':('lpt.html','https://www.actfl.org/assessments/postsecondary-assessments/listening-proficiency-test-lpt','ed3ef634875c3b211461b5db57eda845ea676a38000bda41a7e97c279d2e4152',337,'ACTFL LPT official description, captured 2026-11-30'),
 'opi':('opi.html','https://www.actfl.org/assessments/postsecondary-assessments/opi','85f09eeaa014617f5ea2a10f7b2fe680f999926f437b620ca6102ca4e63a3526',258,'ACTFL OPI official description, captured 2026-11-30')}
texts={};meta={}
for key,(fn,url,h,n,title) in sources.items():
 b=(S/fn).read_bytes();assert sha(b)==h
 if fn.endswith('.pdf'):
  d=pdf.PdfDocument(S/fn);tx=[' '.join(p.get_textpage().get_text_bounded().replace('\x02','').split()) for p in d];d.close();kind='PAGE_ZERO_BASED'
 else:
  p=P();p.feed(b.decode());tx=p.blocks;kind='HTML_DATA_BLOCK_ZERO_BASED'
 assert len(tx)==n
 texts[key]=tx;meta[key]=dict(url=url,filename=fn,sha256=h,bytes=len(b),locator_kind=kind,count=n,title=title,rights='HOLD_CONSULT_ONLY')
anchors={}
def anchor(id,key,indices,phrases):
 t=' '.join(texts[key][i] for i in indices)
 assert all(p in t for p in phrases),(id,[p for p in phrases if p not in t])
 anchors[id]=dict(source=key,indices=indices,sha256=sha(t.encode()),characters=len(t),verified_predicates=len(phrases))
anchor('focus_individual','individual',[36,37,38,39],['broad focus vs verb focus','duration and intensity','great variations among speakers'])
anchor('cao_design','cao',[1],['Eight native speakers','data from seven speakers','broad/narrow','16 city names','10 equidistant samples','per-speaker basis'])
anchor('cao_boundary','cao',[1],['broad focus only','low boundary target','high boundary target','80% of the declarative and 67% of the interrogative'])
anchor('cao_focus','cao',[2],['sentence pairs with tone sandhi pattern alternation','F0 expansion at on-focus syllables','pre-focus elevation absents'])
anchor('guide_conditions','guide',[5],['without candidates having time and/or access to dictionaries','proctored online assessment'])
anchor('guide_criteria','guide',[7],['inferences and connections','functions and purposes','text type'])
anchor('guide_tasks','guide',[9],['main idea, supporting detail','inferences and connections','vary in genre, content, length, and complexity'])
anchor('guide_inference','guide',[19],['main ideas and most supporting details','recognize speaker-intended inferences'])
anchor('lpt_format','lpt',[186,190],['Chinese (Mandarin)','10 to 25 listening passages','three multiple-choice questions'])
anchor('lpt_criteria','lpt',[262,264,265,266,267,268],['inferences and connections','functions and purposes','text type'])
anchor('opi_task','opi',[165,181,184,187,189,191,194],['spontaneous unrehearsed','confirming the test taker’s identity','level checks and probes','linguistic breakdown'])
anchor('opi_criteria','opi',[202,204,206,210,212,214],['certified','vocabulary, grammar, pronunciation, fluency','appropriate for the context','holistically assessed'])
out=dict(status='AUTHOR_DIRECT_SOURCE_PREDICATES_PENDING_REVIEW',sources=meta,anchors=anchors,source_only=True,actual_listener=False,actual_new_speaker=False,actual_task_delivery=False,full_RQ=0,active_premise='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SOURCES',len(meta),'ANCHORS',len(anchors),'PREDICATES',sum(z['verified_predicates'] for z in anchors.values()))
