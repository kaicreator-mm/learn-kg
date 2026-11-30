"""Original bounded mathematical/task design checks; no learner outcome or causal estimate."""
import json,hashlib,sys,copy
from pathlib import Path
from fractions import Fraction
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
p=D/'g03-r03-practice-source/results.json';prior=load(p);src=Path(sys.argv[1])/'wwc.html';i,s=next((i,s) for i,s in enumerate(prior['sources']) if s['id']=='WWC2007');assert sha(src)==s['sha256']
class Text(HTMLParser):
 def __init__(self):super().__init__();self.v=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,x):
  if not self.skip:self.v.append(x)
h=Text();h.feed(src.read_text());body=' '.join(' '.join(h.v).split())
terms=['Interleave worked example solutions with problem-solving exercises','Connect and integrate abstract and concrete representations of concepts','Use tests and quizzes to identify content that needs to be learned','Ask deep explanatory questions']
anchors=[]
for t in terms:
 assert t in body
 a=hashlib.sha256(t.encode()).hexdigest();j,z=next((j,z) for j,z in enumerate(prior['anchors']) if z['anchor_sha256']==a);assert z['body_sha256']==hashlib.sha256(body.encode()).hexdigest()
 anchors.append(dict(prior_pointer='/anchors/'+str(j),anchor_sha256=a,body_sha256=z['body_sha256'],prior_anchor_sha256=dig(z)))
source=dict(id=s['id'],url=s['url'],sha256=s['sha256'],bytes=src.stat().st_size,prior_artifact=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),pointer='/sources/'+str(i),value_sha256=dig(s)),anchors=anchors,prior_review=[7255329421,7255612082],scope='Official recommendation web body only. Worked-example/problem alternation is not categorical interleaving evidence. All new procedures and synthetic comparisons are original methods, not research efficacy claims.',rights='HOLD')
design=[dict(rq=i+'.RQ01',statement=s,residual=r,source=k) for i,s,r,k in (l.split('\t') for l in (H/'design.tsv').read_text().splitlines())]
def valid(p):return type(p)is list and len(p)==4 and all(type(v)is int and 0<=v<=100 for v in p) and p[1]>0 and p[3]>0
def key(p):
 a,b,c,d=p;return 'LT' if Fraction(a,b)<Fraction(c,d) else 'GT' if Fraction(a,b)>Fraction(c,d) else 'EQ'
def obs(p,response,hint='NONE',actor='SYNTHETIC',generated=False,identity='T1'):
 if not valid(p) or identity!='T1' or actor!='SYNTHETIC' or generated is not False or hint not in ('NONE','STRATEGY','ANSWER'):return dict(status='HOLD',score=None,mastery='UNKNOWN')
 if response is None:return dict(status='MISSING',score=None,mastery='UNKNOWN')
 if response not in ('LT','GT','EQ'):return dict(status='HOLD',score=None,mastery='UNKNOWN')
 return dict(status={'NONE':'INDEPENDENT_TASK_ONLY','STRATEGY':'ASSISTED_ONLY','ANSWER':'ANSWER_EXPOSED'}[hint],score=None if hint=='ANSWER' else int(response==key(p)),mastery='UNKNOWN')
bank={'A1':[1,4,2,4],'A2':[3,5,1,5],'B1':[1,2,2,3],'B2':[3,4,2,5]}
categories={'A1':'SAME_DENOMINATOR','A2':'SAME_DENOMINATOR','B1':'DIFFERENT_DENOMINATOR','B2':'DIFFERENT_DENOMINATOR'}
post={'P1':[2,5,3,5],'P2':[3,7,1,2]}
def evaluate(x):
 k=x['kind']
 if k=='recall':
  if x['choice_target']!='购买' or x['options']!=['购买','出售','借用'] or x['recall_prompt']!='买的意思是？' or x['recall_options']!=[] or type(x['delay'])is not int or x['delay']<=0 or x['feedback_exposed'] is not False:return 'HOLD'
  return dict(choice_score=int(x['choice']=='购买'),recall_score=None if x['recall'] is None else int(x['recall'] in ('购买','买进')),delay_seconds=x['delay'],mastery='UNKNOWN')
 if k=='arrangement':
  a,b=x['a'],x['b']
  if any(type(v)is not list or sorted(v)!=sorted(bank) for v in (a,b)) or any(type(x.get(k)) is not int or x[k]<=0 for k in ('seconds_a','seconds_b','delay_a','delay_b')) or x['seconds_a']!=x['seconds_b'] or x['post_a']!=list(post) or x['post_b']!=list(post) or x['delay_a']!=x['delay_b'] or x['delay_a']<=0 or x['hint_a']!='NONE' or x['hint_b']!='NONE':return 'HOLD_NOT_COMPARABLE'
  if any(type(v)is not list or len(v)!=len(post) or any(z not in ('LT','GT','EQ') for z in v) for v in (x['responses_a'],x['responses_b'])):return 'HOLD_NOT_COMPARABLE'
  def sw(v):return sum(categories[a]!=categories[b] for a,b in zip(v,v[1:]))
  def score(v):return sum(z==key(p) for z,p in zip(v,post.values()))
  return dict(switches=[sw(a),sw(b)],scores=[score(x['responses_a']),score(x['responses_b'])],same_practice_seconds=x['seconds_a'],effect='UNKNOWN',optimal_policy='UNKNOWN')
 if k=='variant':
  a,b=x['example'],x['target']
  if not valid(a) or not valid(b) or a==b or x['example_id']==x['target_id'] or x['construct']!='FRACTION_COMPARISON' or x['target_construct']!='FRACTION_COMPARISON' or x['target_pin']!=dig(b):return 'HOLD'
  o=obs(b,x['response'],x['hint'])
  return dict(surface_changed=True,structure='SAME_FIXED_COMPARISON_OPERATION',observation=o,far_transfer='UNKNOWN')
 if k=='component':
  p=x['problem']
  if not valid(p) or any(type(x[z])is not int for z in ('left','right')) or x['response'] not in ('LT','EQ','GT'):return 'HOLD'
  a,b,c,d=p
  return dict(left=int(x['left']==a*d),right=int(x['right']==c*b),whole=int(x['response']==key(p)),whole_mastery='UNKNOWN')
 if k=='steps':
  # Explicit design dependencies, not a latent mental sequence.
  required={'MODEL':set(),'GUIDED':{'MODEL'},'INDEPENDENT':{'GUIDED'}}
  if type(x['activities'])is not list or len(x['activities'])!=3:return 'HOLD'
  seen=set();observed=[]
  for row in x['activities']:
   if type(row)is not dict or set(row)!=set('step problem response hint'.split()):return 'HOLD'
   st=row['step']
   if st not in required or st in seen or not required[st]<=seen or not valid(row['problem']):return 'HOLD'
   if st=='MODEL':
    if row['response']!=key(row['problem']) or row['hint']!='ANSWER':return 'HOLD'
    observed.append({'step':st,'category':'DEMONSTRATION_INPUT','score':None})
   else:
    if st=='GUIDED' and row['hint']!='STRATEGY' or st=='INDEPENDENT' and (row['hint']!='NONE' or row['problem'] in [z['problem'] for z in x['activities'][:2]]):return 'HOLD'
    o=obs(row['problem'],row['response'],row['hint']);observed.append(dict(step=st,category=o['status'],score=o['score']))
   seen.add(st)
  return dict(status='DESIGN_SEQUENCE_ONLY',observations=observed,psychological_process='UNKNOWN')
 if k=='model':
  p,t=x['example'],x['target']
  if not valid(p) or not valid(t) or p==t or x['example_id']==x['target_id'] or x['target_pin']!=dig(t):return 'HOLD'
  a,b,c,d=p
  if x['shown_products']!=[a*d,c*b] or x['shown_conclusion']!=key(p):return 'HOLD_BAD_DEMONSTRATION'
  return dict(demonstration={'products':[a*d,c*b],'conclusion':key(p),'learner_score':None},new_task=obs(t,x['response'],x['hint'],x['actor'],x['generated']),transfer='UNKNOWN')
 if k=='hint':
  if x['event_pin']!=dig({a:b for a,b in x.items() if a!='event_pin'}):return 'HOLD'
  return obs(x['problem'],x['response'],x['hint'],x['actor'],x['generated'],x['version'])
 if k=='diagnosis':
  p=x['problem']
  if not valid(p) or x['response'] not in ('LT','GT','EQ') or x['response']==key(p):return 'HOLD'
  if x['products'] is None:return dict(candidates=['PRODUCT_CALCULATION_ERROR','COMPARISON_DIRECTION_ERROR'],next_evidence='Compute both cross products and state their comparison independently.',actual_cause='UNKNOWN')
  if type(x['products'])is not list or len(x['products'])!=2 or not all(type(v)is int for v in x['products']) or x['probe_independent'] is not True:return 'HOLD'
  a,b,c,d=p
  products=x['products']; findings=[]
  if products!=[a*d,c*b]:findings.append('PRODUCT_CALCULATION_ERROR')
  comparison='LT' if products[0]<products[1] else 'GT' if products[0]>products[1] else 'EQ'
  if comparison!=x['response']:findings.append('COMPARISON_DIRECTION_ERROR')
  return dict(candidates=findings,next_evidence='Verify on a distinct unassisted problem.',actual_cause='UNKNOWN')
 if k=='help_plan':
  if x['choice']!='CONTINUE' or type(x['budget'])is not int or x['budget']<0 or x['goal']!='INDEPENDENT_FRACTION_COMPARISON':return 'HOLD'
  if x['conditions'] not in (['RULE_KNOWN'],['RULE_UNKNOWN'],[]):return 'HOLD'
  opts=[('STRATEGY_PROMPT',6,'RULE_KNOWN'),('WORKED_EXAMPLE_THEN_DISTINCT_TASK',20,'RULE_UNKNOWN')]
  out=[dict(strategy=n,cost_seconds=c,requires=r,eligible=r in x['conditions'] and c<=x['budget']) for n,c,r in opts]
  f=[v for v in out if v['eligible']]
  return dict(alternatives=out,suggested=min(f,key=lambda v:v['cost_seconds'])['strategy'] if f else None,effect='UNKNOWN')
 return 'HOLD'
cases=[]
def check(rq,view,id,x,y):
 a=evaluate(x);assert canon(a)==canon(y),(rq,id,a,y)
 cases.append(dict(rq=rq+'.RQ01',view=view,id=id,input=x,input_sha256=dig(x),author_expected=y,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def variants(rq,b,items):
 for v,i,p,e in items:check(rq,v,rq+':'+i,dict(b,**p),e)
def O(st,sc):return dict(status=st,score=sc,mastery='UNKNOWN')
A='FORWARD';D0='COUNTEREXAMPLE'
variants('K05.01.02',dict(kind='recall',choice_target='购买',options=['购买','出售','借用'],choice='购买',recall_prompt='买的意思是？',recall_options=[],recall='出售',delay=86400,feedback_exposed=False),[(A,'recognize-not-recall',{},dict(choice_score=1,recall_score=0,delay_seconds=86400,mastery='UNKNOWN')),(A,'both',dict(recall='买进'),dict(choice_score=1,recall_score=1,delay_seconds=86400,mastery='UNKNOWN')),(A,'distractor',dict(choice='借用'),dict(choice_score=0,recall_score=0,delay_seconds=86400,mastery='UNKNOWN')),(D0,'missing',dict(recall=None),dict(choice_score=1,recall_score=None,delay_seconds=86400,mastery='UNKNOWN')),(D0,'hinted-recall',dict(recall_options=['购买','出售']),'HOLD'),(D0,'exposed',dict(feedback_exposed=True),'HOLD')])
base=dict(kind='arrangement',a=['A1','A2','B1','B2'],b=['A1','B1','A2','B2'],seconds_a=80,seconds_b=80,post_a=list(post),post_b=list(post),delay_a=86400,delay_b=86400,hint_a='NONE',hint_b='NONE',responses_a=['LT','LT'],responses_b=['LT','GT'])
variants('K05.03.02',base,[(A,'matched',{},dict(switches=[1,3],scores=[2,1],same_practice_seconds=80,effect='UNKNOWN',optimal_policy='UNKNOWN')),(A,'equal-scores',dict(responses_b=['LT','LT']),dict(switches=[1,3],scores=[2,2],same_practice_seconds=80,effect='UNKNOWN',optimal_policy='UNKNOWN')),(D0,'repeated',dict(b=['A1','B1','A1','B2']),'HOLD_NOT_COMPARABLE'),(D0,'cost',dict(seconds_b=90),'HOLD_NOT_COMPARABLE'),(D0,'delay',dict(delay_b=1),'HOLD_NOT_COMPARABLE'),(D0,'assisted',dict(hint_b='STRATEGY'),'HOLD_NOT_COMPARABLE'),(D0,'different-post',dict(post_b=['P2','P1']),'HOLD_NOT_COMPARABLE')])
p1=[1,3,2,3];p2=[3,4,2,3]
v=dict(kind='variant',example=p1,target=p2,example_id='E1',target_id='N1',construct='FRACTION_COMPARISON',target_construct='FRACTION_COMPARISON',target_pin=dig(p2),response='GT',hint='NONE')
def V(o):return dict(surface_changed=True,structure='SAME_FIXED_COMPARISON_OPERATION',observation=o,far_transfer='UNKNOWN')
variants('K05.03.03',v,[(A,'new',{},V(O('INDEPENDENT_TASK_ONLY',1))),(A,'new-wrong',dict(response='LT'),V(O('INDEPENDENT_TASK_ONLY',0))),(D0,'same',dict(target=p1,target_pin=dig(p1)),'HOLD'),(D0,'foreign',dict(target_construct='OTHER'),'HOLD'),(D0,'assist',dict(hint='STRATEGY'),V(O('ASSISTED_ONLY',1))),(D0,'pin',dict(target_pin='0'*64),'HOLD')])
variants('K05.03.04',dict(kind='component',problem=p2,left=9,right=8,response='GT'),[(A,'all',{},dict(left=1,right=1,whole=1,whole_mastery='UNKNOWN')),(D0,'parts-not-whole',dict(response='LT'),dict(left=1,right=1,whole=0,whole_mastery='UNKNOWN')),(D0,'whole-not-parts',dict(left=7),dict(left=0,right=1,whole=1,whole_mastery='UNKNOWN')),(D0,'bad-denominator',dict(problem=[3,0,2,3]),'HOLD')])
a=[dict(step='MODEL',problem=p1,response='LT',hint='ANSWER'),dict(step='GUIDED',problem=[2,5,3,5],response='LT',hint='STRATEGY'),dict(step='INDEPENDENT',problem=p2,response='GT',hint='NONE')]
ev=dict(status='DESIGN_SEQUENCE_ONLY',observations=[dict(step='MODEL',category='DEMONSTRATION_INPUT',score=None),dict(step='GUIDED',category='ASSISTED_ONLY',score=1),dict(step='INDEPENDENT',category='INDEPENDENT_TASK_ONLY',score=1)],psychological_process='UNKNOWN')
variants('K06.01.03',dict(kind='steps',activities=a),[(A,'ordered',{},ev),(D0,'wrong-order',dict(activities=[a[1],a[0],a[2]]),'HOLD'),(D0,'reused',dict(activities=[a[0],a[1],dict(a[2],problem=p1)]),'HOLD'),(D0,'assisted-independent',dict(activities=[a[0],a[1],dict(a[2],hint='STRATEGY')]),'HOLD')])
m=dict(kind='model',example=p1,target=p2,example_id='E1',target_id='N1',target_pin=dig(p2),shown_products=[3,6],shown_conclusion='LT',response='GT',hint='NONE',actor='SYNTHETIC',generated=False)
def M(o):return dict(demonstration=dict(products=[3,6],conclusion='LT',learner_score=None),new_task=o,transfer='UNKNOWN')
variants('K06.02.02',m,[(A,'new',{},M(O('INDEPENDENT_TASK_ONLY',1))),(A,'wrong',dict(response='LT'),M(O('INDEPENDENT_TASK_ONLY',0))),(D0,'bad-model',dict(shown_products=[4,6]),'HOLD_BAD_DEMONSTRATION'),(D0,'reused',dict(target=p1,target_pin=dig(p1)),'HOLD'),(D0,'assisted',dict(hint='STRATEGY'),M(O('ASSISTED_ONLY',1))),(D0,'missing',dict(response=None),M(O('MISSING',None)))])
b=dict(kind='hint',problem=p2,response='GT',hint='NONE',actor='SYNTHETIC',generated=False,version='T1')
for id,patch,y in [('no-hint',{},O('INDEPENDENT_TASK_ONLY',1)),('strategy',dict(hint='STRATEGY'),O('ASSISTED_ONLY',1)),('answer',dict(hint='ANSWER'),O('ANSWER_EXPOSED',None)),('missing',dict(response=None),O('MISSING',None)),('AI',dict(actor='AI',generated=True),O('HOLD',None)),('stale',dict(version='T0'),O('HOLD',None))]:
 x=dict(b,**patch);x['event_pin']=dig(x);check('K06.03.01',A if id in ('no-hint','strategy') else D0,'K06.03.01:'+id,x,y)
x=dict(b,event_pin='0'*64);check('K06.03.01',D0,'K06.03.01:pin',x,'HOLD')
z=dict(kind='help_plan',choice='CONTINUE',budget=20,goal='INDEPENDENT_FRACTION_COMPARISON',conditions=['RULE_KNOWN'])
def P(elig,s):return dict(alternatives=[dict(strategy='STRATEGY_PROMPT',cost_seconds=6,requires='RULE_KNOWN',eligible=elig[0]),dict(strategy='WORKED_EXAMPLE_THEN_DISTINCT_TASK',cost_seconds=20,requires='RULE_UNKNOWN',eligible=elig[1])],suggested=s,effect='UNKNOWN')
variants('K06.03.01',z,[('INTERVENTION','known-rule',{},P([True,False],'STRATEGY_PROMPT')),('INTERVENTION','unknown-rule',dict(conditions=['RULE_UNKNOWN']),P([False,True],'WORKED_EXAMPLE_THEN_DISTINCT_TASK')),(D0,'budget',dict(budget=5),P([False,False],None)),(D0,'decline',dict(choice='DECLINE'),'HOLD'),(D0,'conflicting-condition',dict(conditions=['RULE_KNOWN','RULE_UNKNOWN']),'HOLD'),(D0,'unknown-condition',dict(conditions=[]),P([False,False],None))])
b=dict(kind='diagnosis',problem=p2,response='LT',products=None,probe_independent=True)
def B(h):return dict(candidates=[h],next_evidence='Verify on a distinct unassisted problem.',actual_cause='UNKNOWN')
variants('K06.06.03',b,[('REVERSE','ambiguous',{},dict(candidates=['PRODUCT_CALCULATION_ERROR','COMPARISON_DIRECTION_ERROR'],next_evidence='Compute both cross products and state their comparison independently.',actual_cause='UNKNOWN')),('REVERSE','products-correct',dict(products=[9,8]),B('COMPARISON_DIRECTION_ERROR')),('REVERSE','product-error',dict(products=[7,8]),B('PRODUCT_CALCULATION_ERROR')),('REVERSE','both-errors',dict(products=[10,8]),dict(candidates=['PRODUCT_CALCULATION_ERROR','COMPARISON_DIRECTION_ERROR'],next_evidence='Verify on a distinct unassisted problem.',actual_cause='UNKNOWN')),(D0,'assisted',dict(products=[9,8],probe_independent=False),'HOLD'),(D0,'not-error',dict(response='GT'),'HOLD'),(D0,'invalid',dict(products=[True,8]),'HOLD')])
assert len({c['id'] for c in cases})==len(cases) and {c['rq'] for c in cases}=={x['rq'] for x in design}
save('results.json',dict(status='AUTHOR_PARTIAL_METHODS_PENDING_INDEPENDENT_REVIEW',source=source,design=design,bank=bank,categories=categories,post=post,cases=cases,real_learner=False,full_RQ=0))
print('CLAIMS',len(design),'CASES',len(cases),'ANCHORS',len(anchors))
