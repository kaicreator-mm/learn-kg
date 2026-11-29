"""Actual source-byte evidence plus finite original synthetic comparison checks.
All expectations author-derived, not independent oracles."""
import sys,hashlib,json,xml.etree.ElementTree as ET,html,re
from html.parser import HTMLParser
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent;SRC=Path(sys.argv[1])
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
sources=[dict(id='EFFORT2019',file='effort.xml',url='https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6700364/fullTextXML',sha256='5f520ab787003eafe54a8896e0cca19deedd93ad00bc0abb4ffad18b0c030036',kind='PRIMARY_ARTICLE_FULL_JATS'),dict(id='WWC2007',file='wwc.html',url='https://ies.ed.gov/ncee/wwc/PracticeGuide/1',sha256='475680c2dfd73b825338426aa68b635f212cc1c42cca915574565135f28a1cab',kind='OFFICIAL_RECOMMENDATION_WEB_BODY_NOT_FULL_GUIDE')]
for s in sources:assert sha(SRC/s['file'])==s['sha256']
article=ET.parse(SRC/'effort.xml').getroot()
def text(e):return ' '.join(''.join(e.itertext()).split())
assert article.findtext('.//article-title')=='Feedback at Test Can Reverse the Retrieval-Effort Effect'
sections={}
for s in article.findall('.//body//sec'):
 title=s.findtext('title')
 if title:sections[title]=' '.join(text(p) for p in s.findall('p'))
class HTMLText(HTMLParser):
 def __init__(self):super().__init__();self.v=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style'):self.skip+=1
 def handle_endtag(self,tag):
  if tag in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,data):
  if not self.skip:self.v.append(data)
h=HTMLText();h.feed((SRC/'wwc.html').read_text());wwc=' '.join(' '.join(h.v).split())
cases=[]
def check(i,actual,expected):
 assert actual==expected,(i,actual,expected);cases.append(dict(id=i,actual=actual,author_expected=expected,passed=True))
anchors=[]
def anchor(s,loc,term):
 assert term in s,(loc,term);anchors.append(dict(locator=loc,body_sha256=hashlib.sha256(s.encode()).hexdigest(),matched=True,anchor_sha256=hashlib.sha256(term.encode()).hexdigest()))
for loc,terms in {
'Participants':['Thirty-six students','University of California, Los Angeles'],
'Material':['36 weakly related cue-target pairs','randomized across participants'],
'Design and Procedure':['delay of 7 days','first two letters','first letter','No feedback was provided during the initial retrieval-practice task','for 2 s'],
'Retrieval Success in the Practice Phase (Session 1)':['13.2 items vs. 11.2 items'],
'Recall Performance During the Test Phase (Session 2)':['5.3 items vs. 4.0 items','12.4 items vs. 13.5 items','15.4 items vs. 16.0 items','70.7%','61.1%']
}.items():
 for t in terms:anchor(sections[loc],loc,t)
for t in ['Space learning over time','Interleave worked example solutions with problem-solving exercises','Ask deep explanatory questions','Connect and integrate abstract and concrete representations of concepts','delayed judgments of learning','Use tests and quizzes to identify content that needs to be learned']:
 anchor(wwc,'WWC recommendation web body',t)
# Compare reported means, never infer raw individual observations from means.
means={'practice':('13.2','11.2'),'test1':('4.0','5.3'),'test2':('13.5','12.4'),'test3':('16.0','15.4')}
for name,(e,d) in means.items():
 diff=Fraction(e)-Fraction(d)
 check('reported.'+name+'.easy_minus_difficult',str(diff),{'practice':'2','test1':'-13/10','test2':'11/10','test3':'3/5'}[name])
# Original matched synthetic observation design, not research-effect simulation.
def compare(a,b):
 fields=('goal','construct','score_version','delay_seconds','support','cost_unit','max_score')
 if any(a.get(k)!=b.get(k) or a.get(k) is None for k in fields):return 'HOLD_NOT_COMPARABLE'
 if a['support']!='INDEPENDENT' or a['cost_unit']!='SECOND' or type(a['delay_seconds']) is not int or a['delay_seconds']<=0:return 'HOLD_NOT_COMPARABLE'
 for r in (a,b):
  if r.get('response_status')!='OBSERVED' or type(r.get('score')) is not int or type(r.get('max_score')) is not int or not 0<=r['score']<=r['max_score'] or r['max_score']<=0 or type(r.get('cost')) is not int or r['cost']<=0:return 'HOLD_NOT_COMPARABLE'
 return dict(status='DESCRIPTIVE_FIXTURE_ONLY',score_delta=a['score']-b['score'],cost_delta=a['cost']-b['cost'],effect='UNKNOWN',optimal_policy='UNKNOWN')
a=dict(goal='FRACTION_COMPARISON',construct='FRACTION_MAGNITUDE',score_version='S1',delay_seconds=86400,support='INDEPENDENT',cost_unit='SECOND',max_score=3,response_status='OBSERVED',score=2,cost=120)
b=dict(a,score=1,cost=90)
check('compare.matched',compare(a,b),dict(status='DESCRIPTIVE_FIXTURE_ONLY',score_delta=1,cost_delta=30,effect='UNKNOWN',optimal_policy='UNKNOWN'))
for field,value in [('goal','OTHER'),('construct','OTHER'),('score_version','S2'),('delay_seconds',0),('support','ASSISTED'),('cost_unit','BUDGET_UNIT'),('max_score',5),('response_status','MISSING'),('score',None),('cost',0),('score',True),('cost',True)]:
 check('compare.reject.'+field+'.'+repr(value),compare(a,dict(b,**{field:value})),'HOLD_NOT_COMPARABLE')
# Finite actual fraction arithmetic; no caller-supplied answer key.
# Immutable finite fixture source, not a real authenticated observation.
source=load(HERE/'observation-fixtures.json')
assert source['status']=='FIXED_SYNTHETIC_OBSERVATIONS_ONLY'
def validid(v):return type(v)is str and 1<=len(v)<=64 and all(c.isascii() and (c.isalnum() or c in '._-') for c in v)
def problem_ok(v):return type(v)is list and len(v)==4 and all(type(n)is int and 0<=n<=100 for n in v) and v[1]>0 and v[3]>0
def score_key(v):
 a,b,c,d=v;left,right=Fraction(a,b),Fraction(c,d)
 return 'LT' if left<right else 'GT' if left>right else 'EQ'
def observe(x):
 if type(x)is not dict:return 'HOLD_INVALID_OBSERVATION'
 if x.get('actor')!='SYNTHETIC_LEARNER' or x.get('generated') is not False:return 'REFUSE_NONLEARNER'
 if type(x.get('hint'))is not bool or type(x.get('answer_exposed'))is not bool:return 'HOLD_UNKNOWN_ASSISTANCE'
 if not all(validid(x.get(k)) for k in ('instance','example_instance','source_id','score_version','task_id','session')):return 'HOLD_INVALID_IDENTITY'
 if not problem_ok(x.get('problem')) or not problem_ok(x.get('example_problem')):return 'HOLD_INVALID_PROBLEM'
 if x['instance']==x['example_instance'] or x['problem']==x['example_problem']:return 'HOLD_REUSED_EXAMPLE'
 if x.get('response') is not None and x['response'] not in ('LT','EQ','GT'):return 'HOLD_INVALID_RESPONSE'
 if x['answer_exposed']:return 'HOLD_ANSWER_EXPOSURE'
 if x['task_id']!='M01.TASK.COMPARE' or x['score_version']!='S1' or x['session']!='R03-SYNTHETIC':return 'HOLD_TASK_SCOPE'
 if x.get('problem_sha256')!=dig(x['problem']) or x.get('example_sha256')!=dig(x['example_problem']):return 'HOLD_PROBLEM_PIN'
 g=source['observations'].get(x['source_id'])
 if not g or g['sha256']!=dig(g['observation']) or canon(g['observation'])!=canon(x):return 'HOLD_UNBOUND_OBSERVATION'
 if x['response'] is None:return dict(score=None,category='MISSING_UNKNOWN')
 key=score_key(x['problem'])
 return dict(score=int(x['response']==key),category='ASSISTED_ONLY' if x['hint'] else 'INDEPENDENT_TASK_ONLY',key=key,mastery='UNKNOWN')
for c in source['cases']:
 check(c['id'],observe(c['input']),c['author_expected'])
packet=D/'g03-scope-adjudication/adjudication-input.json';assert sha(packet)=='5e4652650fa98ee7d56f5376c04e5c3e9238bb3df77c6beb2b00865f541c10ba'
orig={t['requirement_id']:t for t in load(packet)['topic_rows']}
claims=load(HERE/'claims.json');assert len(claims)==9 and len({c['rq'] for c in claims})==9
for c in claims:
 t=orig[c['rq']];assert t['owner']==c['id'].split('.')[0] and c['remaining'] and len(c['views'])==4
 c['requirement_pin']=t['requirement_sha256']
out=dict(status='AUTHOR_CHECKED_SOURCE_DELTA_PENDING_INDEPENDENT_REVIEW',sources=sources,anchors=anchors,reported_group_means=means,claims=claims,cases=cases,full_RQ_pass=0,qualification='NOT_GRANTED',rights='NO_PUBLICATION_GRANT_INFERRED',access_failures=['PMC4094137 fullTextXML unavailable in author environment','EEF worked-example HTML unavailable in author environment'],observation_fixture_sha256=sha(HERE/'observation-fixtures.json'),scope='Primary reported experiment and official recommendation page only; exact fixed synthetic observation registry, no real efficacy or generic policy.')
(HERE/'results.json').write_text(json.dumps(out,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
print('CLAIMS',len(claims),'SOURCE_ANCHORS',len(anchors),'AUTHOR_CHECKS',len(cases))
