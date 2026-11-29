"""Exact source body checks and finite synthetic K08 observations, not a psychometric instrument."""
import hashlib, importlib.util, json, sys
from pathlib import Path
import pypdfium2 as pdf
H=Path(__file__).resolve().parent
D=H.parent
ROOT=H.parents[2]
sys.path.insert(0,str(ROOT))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
SOURCES=[
 ('SDT2020','sdt.pdf','https://selfdeterminationtheory.org/wp-content/uploads/2020/06/2020_RyanDeci_IntrinsicandExtrinsic.pdf','67086ff893dc52b58d6cd20eef50252a99c1a27d700b4ea0baa4cad82180c20f',11,[(1,'four major subtypes of extrinsic motivation'),(1,'Introjected regulation concerns'),(2,'In identified regulation'),(2,'most intentional behaviors are multiply motivated'),(2,'along with structure, competence as well')]),
 ('BANDURA2006','efficacy.pdf','https://bpb-us-e1.wpmucdn.com/websites.uta.edu/dist/1/4994/files/2021/07/Guide-for-Constructing-Self-Efficacy-Scales-Bandura2006.pdf','0f2e83380152c30722681e2c091a54c9f5f8e90538fb1ec04b6f47f435f734f8',32,[(1,'powerful mastery experiences'),(1,'can do rather than will do'),(4,'Gradations of Challenge'),(5,'100-point scale'),(5,'operative capabilities as of now')])]
def source_checks(src):
 rows=[]
 for id,name,url,pin,n,anchors in SOURCES:
  p=src/name;assert sha(p)==pin
  doc=pdf.PdfDocument(p);assert len(doc)==n
  checks=[]
  for i,anchor in anchors:
   t=' '.join(doc[i].get_textpage().get_text_bounded().replace('\x02','').split())
   assert anchor.casefold() in t.casefold(),(id,i,anchor)
   checks.append(dict(page_zero_based=i,normalized_body_sha256=hashlib.sha256(t.encode()).hexdigest(),anchor_sha256=hashlib.sha256(anchor.encode()).hexdigest()))
  rows.append(dict(id=id,url=url,sha256=pin,bytes=p.stat().st_size,pages=n,checks=checks,rights='HOLD',qualification='PENDING_INDEPENDENT_REVIEW'))
 return rows
REASONS={'INTEREST':'INTRINSIC','PERSONAL_VALUE':'IDENTIFIED','VALUE_CONGRUENT':'INTEGRATED','INTERNAL_PRESSURE':'INTROJECTED','EXTERNAL_PRESSURE':'EXTERNAL'}
def motivation(x):
 if type(x)is not dict or set(x)!={'reasons','respondent','support','reward','choice'}:return 'HOLD'
 if x['respondent']!='SELF_SYNTHETIC' or type(x['reward'])is not bool or x['support'] not in ('GUIDANCE','NONE','UNKNOWN') or x['choice'] not in ('ACCEPT','DECLINE','UNKNOWN'):return 'HOLD'
 rs=x['reasons']
 if type(rs)is not list or any(type(v)is not str or v not in REASONS and v!='NO_INTENTION' for v in rs) or len(set(rs))!=len(rs) or ('NO_INTENTION' in rs and len(rs)>1):return 'HOLD'
 return dict(reported_categories=sorted(REASONS.get(v,'AMOTIVATION_REPORTED') for v in rs),reason_status='REPORTED' if rs else 'UNKNOWN',support=x['support'],reward=x['reward'],choice=x['choice'],need_satisfaction='UNKNOWN',advice='DEFER' if x['choice']=='DECLINE' else 'OFFER_OPTION' if x['choice']=='ACCEPT' else 'HOLD',causal_effect='NOT_ESTABLISHED')
def main():
 sources=source_checks(Path(sys.argv[1]))
 w=mod('w23_special',D/'v01-full-w23/run.py');dur=w.dur
 fp=D/'v01-full-w23/fixtures.json';rp=D/'v01-full-w23/execution/results.json'
 assert sha(fp)=='b32ad19b8c2d478c97814d13e58604c5106954856ecf08d587e81a70d841fa2f'
 assert sha(rp)=='1f932c5d621aca60650545b556e6db4b05d564e2f875dfd4fb3f3a9b497c2e79'
 f={c['id']:c['input'] for c in load(fp)['cases']};old={c['id']:c['actual'] for c in load(rp)['cases']}
 im=dur.imp();obs={}
 try:
  for tag,id in [('CORRECT','W2.CQ06.correct'),('INCORRECT','W2.CQ06.incorrect'),('ASSISTED','W2.CQ05.assisted'),('MISSING','W2.CQ05.missing')]:
   x=f[id];e=x['event'];_,p=w.observe_event(im,e,x['event_pin']);assert p==old[id]['P06']
   obs[tag]=dict(event=e,pin=x['event_pin'],score=p['score'],category=p['category'])
 finally:im.close()
 def efficacy(x):
  if type(x)is not dict or set(x)!={'tag','event_pin','rating'} or type(x['tag'])is not str or x['tag'] not in obs:return 'HOLD'
  o=obs[x['tag']];e=o['event'];r=x['rating']
  if x['event_pin']!=o['pin'] or type(r)is not dict or set(r)!={'event_id','actor','task_ref','task_version','session','rated_at','kind','scale','rating','challenge'}:return 'HOLD'
  if any(canon(r[k])!=canon(e[v]) for k,v in [('event_id','id'),('actor','subject'),('task_ref','task_ref'),('task_version','task_version'),('session','session')]):return 'HOLD'
  if type(r['rated_at'])is not int or r['rated_at']>=e['observed_at'] or r['rated_at']<e['observed_at']-60 or r['kind']!='CURRENT_CAN_DO' or r['scale']!='0_TO_100_STEP_10' or type(r['rating'])is not int or r['rating'] not in range(0,101,10) or r['challenge']!='UNASSISTED_CONFIRM_PRIOR_PROPOSITION':return 'HOLD'
  return dict(rating=r['rating'],independent_score=o['score'] if o['category'] in ('INDEPENDENT_TASK_ONLY','ERROR') else None,observation_category=o['category'],trait='UNKNOWN',causal_change='NOT_ESTABLISHED',instrument_validation='NOT_ESTABLISHED')
 def rating(tag,n):
  o=obs[tag];e=o['event'];return dict(tag=tag,event_pin=o['pin'],rating=dict(event_id=e['id'],actor=e['subject'],task_ref=e['task_ref'],task_version=e['task_version'],session=e['session'],rated_at=e['observed_at']-10,kind='CURRENT_CAN_DO',scale='0_TO_100_STEP_10',rating=n,challenge='UNASSISTED_CONFIRM_PRIOR_PROPOSITION'))
 cases=[]
 def check(rq,v,fn,x,y):
  a=fn(x);assert canon(a)==canon(y),(rq,v,a,y)
  cases.append(dict(id=rq+'.'+v,rq=rq,view=v,input=x,input_sha256=dig(x),actual=a,author_expected=y,passed=True))
 q='K08.01.02.RQ01';b=dict(reasons=['PERSONAL_VALUE','INTEREST'],respondent='SELF_SYNTHETIC',support='GUIDANCE',reward=True,choice='ACCEPT')
 def mexp(cats,support='GUIDANCE',reward=True,choice='ACCEPT',status='REPORTED'):
  return dict(reported_categories=cats,reason_status=status,support=support,reward=reward,choice=choice,need_satisfaction='UNKNOWN',advice='DEFER' if choice=='DECLINE' else 'OFFER_OPTION' if choice=='ACCEPT' else 'HOLD',causal_effect='NOT_ESTABLISHED')
 check(q,'FORWARD',motivation,b,mexp(['IDENTIFIED','INTRINSIC']))
 def reverse(x):
  return [i for i,z in enumerate(x) if isinstance(a:=motivation(z),dict) and 'IDENTIFIED' in a['reported_categories']]
 check(q,'REVERSE',reverse,[b,dict(b,reasons=['EXTERNAL_PRESSURE']),dict(b,reasons=[])],[0])
 check(q,'INTERVENTION',motivation,dict(b,choice='DECLINE'),mexp(['IDENTIFIED','INTRINSIC'],choice='DECLINE'))
 check(q,'COUNTEREXAMPLE',motivation,dict(b,reasons=[]),mexp([],status='UNKNOWN'))
 for reason,cat in [('INTEREST','INTRINSIC'),('PERSONAL_VALUE','IDENTIFIED'),('VALUE_CONGRUENT','INTEGRATED'),('INTERNAL_PRESSURE','INTROJECTED'),('EXTERNAL_PRESSURE','EXTERNAL'),('NO_INTENTION','AMOTIVATION_REPORTED')]:
  check(q,reason,motivation,dict(b,reasons=[reason]),mexp([cat]))
 for i,x in enumerate([dict(b,respondent='TEACHER'),dict(b,reasons=['NO_INTENTION','INTEREST']),dict(b,reasons=['INTEREST','INTEREST']),dict(b,reward=1),dict(b,reasons=['HIGH_SCORE'])]):
  check(q,'DENY'+str(i),motivation,x,'HOLD')
 check(q,'REWARD_ABSENT',motivation,dict(b,reward=False),mexp(['IDENTIFIED','INTRINSIC'],reward=False))
 q='K08.01.03.RQ01'
 def eexp(n,s,c):return dict(rating=n,independent_score=s,observation_category=c,trait='UNKNOWN',causal_change='NOT_ESTABLISHED',instrument_validation='NOT_ESTABLISHED')
 c=rating('CORRECT',20);i=rating('INCORRECT',80)
 check(q,'FORWARD',efficacy,c,eexp(20,1,'INDEPENDENT_TASK_ONLY'))
 def ereverse(x):
  return [j for j,z in enumerate(x) if isinstance(a:=efficacy(z),dict) and a['independent_score']==0 and a['rating']>=80]
 check(q,'REVERSE',ereverse,[c,i],[1])
 check(q,'INTERVENTION',efficacy,rating('CORRECT',90),eexp(90,1,'INDEPENDENT_TASK_ONLY'))
 check(q,'COUNTEREXAMPLE',efficacy,i,eexp(80,0,'ERROR'))
 for tag,n in [('ASSISTED',80),('MISSING',30)]:
  check(q,tag,efficacy,rating(tag,n),eexp(n,None,obs[tag]['category']))
 for k,v in [('rating',True),('rating',85),('rating',110),('rating',-10),('kind','WILL_DO'),('kind','SATISFACTION'),('actor','TEACHER'),('event_id','OTHER'),('task_version','T2'),('scale','PROBABILITY'),('challenge','ASSISTED'),('rated_at',obs['CORRECT']['event']['observed_at']),('rated_at',obs['CORRECT']['event']['observed_at']-61)]:
  check(q,'DENY_'+k+'_'+str(v),efficacy,dict(c,rating=dict(c['rating'],**{k:v})),'HOLD')
 check(q,'DENY_PIN',efficacy,dict(c,event_pin=i['event_pin']),'HOLD')
 assert len({x['id'] for x in cases})==len(cases)
 save(H/'results.json',dict(sources=sources,prior_fixture_sha256=sha(fp),prior_results_sha256=sha(rp),observations=obs,cases=cases,scope='AUTHOR_FINITE_SYNTHETIC_NOT_INDEPENDENT_OR_REAL_LEARNER',full_rq_added=0))
 print('SOURCE_ANCHORS',sum(len(x['checks']) for x in sources),'CASES',len(cases),'P06_REPLAYS',len(obs))
if __name__=='__main__':main()
