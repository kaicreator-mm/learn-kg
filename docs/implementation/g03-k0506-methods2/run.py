"""Finite original task checks, no empirical learner observations or effects."""
import json,hashlib,sys,copy
from pathlib import Path
from fractions import Fraction
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
p=D/'g03-k05-k06-methods/results.json';prior=load(p);source=prior['source'];src=Path(sys.argv[1])/'wwc.html';assert sha(src)==source['sha256'] and src.stat().st_size==source['bytes']
source=dict(source,prior_method_source=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),pointer='/source',value_sha256=dig(source)),scope='Reuse exact #79 accepted contextual source only; new finite methods not derived evidence of empirical effect.')
design=[dict(rq=i+'.RQ01',statement=s,residual=r,source=k) for i,s,r,k in (l.split('\t') for l in (H/'design.tsv').read_text().splitlines())]
def pos(x):return type(x)is int and x>0
def valid(p):return type(p)is list and len(p)==4 and all(type(v)is int and 0<=v<=100 for v in p) and p[1]>0 and p[3]>0
def key(p):
 a,b,c,d=p;return 'LT' if a*d<c*b else 'GT' if a*d>c*b else 'EQ'
def task(p,r):
 if not valid(p) or r not in ('LT','GT','EQ',None):return 'HOLD'
 return None if r is None else int(r==key(p))
def ev(p,r,help='NONE',actor='LEARNER'):
 if help not in ('NONE','STRATEGY','ANSWER') or actor!='LEARNER':return 'HOLD'
 a=task(p,r)
 if a=='HOLD':return a
 return dict(score=None if help=='ANSWER' else a,status='MISSING' if a is None else {'NONE':'INDEPENDENT_TASK_ONLY','STRATEGY':'ASSISTED_ONLY','ANSWER':'ANSWER_EXPOSED'}[help])
# Exact original fact sets and materials.
passage=['周四活动十点开始。','若下雨，活动改在室内。','海报为蓝色。']
summary_atoms={'START':'周四十点开始','RAIN':'下雨改在室内','COLOR':'海报蓝色'}
paraphrases={'START':['周四十点开始','活动周四10点开始'],'RAIN':['下雨改在室内','若下雨则在室内举行'],'COLOR':['海报蓝色']}
edges=[['FRACTION','HAS_COMPONENT','NUMERATOR'],['FRACTION','HAS_COMPONENT','DENOMINATOR'],['CROSS_PRODUCTS','SUPPORTS','MAGNITUDE_COMPARISON']]
nodes=['FRACTION','NUMERATOR','DENOMINATOR','CROSS_PRODUCTS','MAGNITUDE_COMPARISON']
def evaluate(x):
 k=x['kind']
 if k=='generate':
  p=x['problem'];r=x['response']
  if not valid(p) or x['mode'] not in ('READ','GENERATE') or x['source_pin']!=dig(p):return 'HOLD'
  if x['mode']=='READ':
   if x['provided']!=key(p) or r is not None:return 'HOLD'
   return dict(exposure='READ_CORRECT_EXAMPLE',independent_score=None,mastery='UNKNOWN')
  if x['provided'] is not None:return 'HOLD'
  v=task(p,r)
  return 'HOLD' if v=='HOLD' else dict(exposure='NO_ANSWER_PROVIDED',independent_score=v,mastery='UNKNOWN')
 if k=='analogy':
  p,q=x['source'],x['target']
  if not valid(p) or not valid(q) or x['source_pin']!=dig(p) or x['target_pin']!=dig(q) or x['mapping']!=['PART_TO_PART','WHOLE_TO_WHOLE'] or x['units']!=['mL','mL'] or x['target_kind']!='FRACTION_OF_CAPACITY' or x['source_kind']!='FRACTION_MAGNITUDE':return 'HOLD'
  if p==q or q[0]>q[1] or q[2]>q[3]:return 'HOLD'
  v=task(q,x['response'])
  return 'HOLD' if v=='HOLD' else dict(source_sign=key(p),target_sign=key(q),target_score=v,mapping='FINITE_RATIO_COMPARISON_ONLY',transfer='UNKNOWN')
 if k=='map':
  if type(x['nodes'])is not list or not all(type(v)is str for v in x['nodes']) or len(set(x['nodes']))!=len(x['nodes']) or not set(nodes)<=set(x['nodes']):return 'HOLD'
  es=x['edges']
  if type(es)is not list or any(type(e)is not list or len(e)!=3 or not all(type(v)is str for v in e) or e[0] not in x['nodes'] or e[2] not in x['nodes'] for e in es) or len({tuple(e) for e in es})!=len(es):return 'HOLD'
  score=sum(e in es for e in edges);bad=sum(e not in edges for e in es)
  o=ev(x['new_problem'],x['new_response'],x['help'])
  if o=='HOLD':return o
  return dict(required_edges=score,unsupported_edges=bad,new_task=o,understanding='UNKNOWN')
 if k=='summary':
  if x['source_pin']!=dig(passage) or x['audience']!='FIXED_BEGINNER' or type(x['segments'])is not dict or any(k not in summary_atoms or type(v)is not str for k,v in x['segments'].items()):return 'HOLD'
  return dict(required_supported=sum(x['segments'].get(k) in paraphrases[k] for k in ('START','RAIN')),unsupported=sum(v not in paraphrases[k] for k,v in x['segments'].items()),irrelevant=int('COLOR' in x['segments']),length_is_criterion=False,understanding='UNKNOWN')
 if k=='needs':
  if x['goal']!='FRACTION_COMPARISON' or type(x['resource'])is not bool or type(x['prior_evidence'])is not bool:return 'HOLD'
  o=ev(x['problem'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(goal=x['goal'],access='AVAILABLE' if x['resource'] else 'UNAVAILABLE',prior='STIPULATED_AVAILABLE' if x['prior_evidence'] else 'UNKNOWN',observed=o,ability='UNKNOWN',next='CHECK_RESOURCE' if not x['resource'] else 'COLLECT_INDEPENDENT_EVIDENCE' if o['status']!='INDEPENDENT_TASK_ONLY' or not x['prior_evidence'] else 'REVIEW_FIXED_TASK')
 if k=='version':
  a,b=x['a'],x['b']
  if not all(type(v)is dict and set(v)==set('version goal rubric problem response help seconds delay'.split()) for v in (a,b)):return 'HOLD'
  if a['version']!='V1' or b['version']!='V2' or any(a[k]!=b[k] for k in ('goal','rubric','problem','seconds','delay')) or a['goal']!='FRACTION_COMPARISON' or a['rubric']!='S1' or any(not pos(v[k]) or v['help']!='NONE' for v in (a,b) for k in ('seconds','delay')):return 'HOLD'
  scores=[task(v['problem'],v['response']) for v in (a,b)]
  if any(type(z)is not int for z in scores):return 'HOLD'
  return dict(scores=scores,delta=scores[1]-scores[0],effect='UNKNOWN',optimal='UNKNOWN')
 if k=='combine':
  rows=x['tasks']
  if type(rows)is not list or len(rows)!=3 or any(type(r)is not dict or set(r)!=set('id problem products response'.split()) for r in rows) or [r['id'] for r in rows]!=['A','B','C']:return 'HOLD'
  scores=[]
  for r in rows:
   p=r['problem'];ps=r['products']
   if not valid(p) or type(ps)is not list or len(ps)!=2 or not all(type(v)is int for v in ps):return 'HOLD'
   z=task(p,r['response'])
   if type(z)is not int:return 'HOLD'
   a,b,c,d=p;scores.append(dict(id=r['id'],steps=[int(ps[0]==a*d),int(ps[1]==c*b)],whole=z))
  # all three correct is a finite composite criterion, not a psychological ability.
  return dict(tasks=scores,composite_met=all(r['whole']==1 for r in scores),mastery='UNKNOWN')
 if k=='fade':
  if x['goal']!='INDEPENDENT_COMPARISON' or x['level'] not in ('FULL','STRATEGY','NONE') or type(x['attempts'])is not int or x['attempts']<0 or x['choice']!='CONTINUE':return 'HOLD'
  o=ev(x['problem'],x['response'],x['help'])
  if o=='HOLD':return o
  alternatives=['KEEP','REDUCE_ONE','RESTORE_ONE']
  # No transition on assisted success or missing response. Only finite declared policy.
  suggestion='KEEP'
  if o['status']=='INDEPENDENT_TASK_ONLY':
   if o['score']==1 and x['level']!='NONE':suggestion='REDUCE_ONE'
   if o['score']==0 and x['level']!='FULL':suggestion='RESTORE_ONE'
  return dict(observation=o,alternatives=alternatives,suggested=suggestion,actual_change=False,effect='UNKNOWN')
 if k=='group':
  if x['group_problem']!=[1,3,2,3] or x['roles']!={'A':'EXPLAIN','B':'CHECK'} or x['group_response'] not in ('LT','GT','EQ') or type(x['individual'])is not dict or set(x['individual'])!={'A','B'}:return 'HOLD'
  scores={}
  for name,p in [('A',[3,4,2,3]),('B',[2,7,1,2])]:
   r=x['individual'][name]
   if r is None:scores[name]=None;continue
   if type(r)is not dict or set(r)!=set('problem response help actor'.split()) or r['problem']!=p or r['actor']!=name:return 'HOLD'
   v=ev(p,r['response'],r['help'])
   if v=='HOLD':return v
   scores[name]=v['score'] if v['status']=='INDEPENDENT_TASK_ONLY' else None
  return dict(group_score=int(x['group_response']==key(x['group_problem'])),individual_scores=scores,individual_mastery='UNKNOWN')
 if k=='practice':
  if type(x['attendance'])is not bool or x['observed_practice'] not in ('NO_OBSERVATION','SAME','CHANGED'):return 'HOLD'
  if x['observed_practice']!='NO_OBSERVATION' and x['practice_pin']!=dig({'observed_practice':x['observed_practice'],'session':'FIXED_TEACHER'}):return 'HOLD'
  if x['observed_practice']=='NO_OBSERVATION' and x['practice_pin'] is not None:return 'HOLD'
  o=ev(x['problem'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(attendance=x['attendance'],practice=x['observed_practice'],student_observation=o,student_effect='UNKNOWN',causality='UNKNOWN')
 return 'HOLD'
cases=[]
def c(r,v,id,x,y):
 a=evaluate(x);assert canon(a)==canon(y),(r,id,a,y)
 cases.append(dict(rq=r+'.RQ01',view=v,id=r+':'+id,input=x,input_sha256=dig(x),author_expected=y,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def vs(r,b,items):
 for v,i,p,y in items:c(r,v,i,dict(b,**p),y)
A='FORWARD';N='COUNTEREXAMPLE';C='INTERVENTION'
p=[1,3,2,3];q=[3,4,2,3]
def O(s,z):return dict(score=z,status=s)
I='INDEPENDENT_TASK_ONLY'
def G(e,z):return dict(exposure=e,independent_score=z,mastery='UNKNOWN')
vs('K05.04.03',dict(kind='generate',problem=p,source_pin=dig(p),mode='GENERATE',provided=None,response='LT'),[(A,'generate',{},G('NO_ANSWER_PROVIDED',1)),(A,'wrong',dict(response='GT'),G('NO_ANSWER_PROVIDED',0)),(N,'missing',dict(response=None),G('NO_ANSWER_PROVIDED',None)),(A,'read',dict(mode='READ',provided='LT',response=None),G('READ_CORRECT_EXAMPLE',None)),(N,'leaked',dict(provided='LT'),'HOLD'),(N,'wrong-example',dict(mode='READ',provided='GT',response=None),'HOLD')])
v=dict(kind='analogy',source=p,target=q,source_pin=dig(p),target_pin=dig(q),mapping=['PART_TO_PART','WHOLE_TO_WHOLE'],units=['mL','mL'],target_kind='FRACTION_OF_CAPACITY',source_kind='FRACTION_MAGNITUDE',response='GT')
def L(z):return dict(source_sign='LT',target_sign='GT',target_score=z,mapping='FINITE_RATIO_COMPARISON_ONLY',transfer='UNKNOWN')
vs('K05.04.04',v,[(A,'mapping',{},L(1)),(A,'wrong',dict(response='LT'),L(0)),(N,'role',dict(mapping=['PART_TO_WHOLE','WHOLE_TO_PART']),'HOLD'),(N,'units',dict(units=['mL','L']),'HOLD'),(N,'absolute',dict(target_kind='ABSOLUTE_VOLUME'),'HOLD'),(N,'pin',dict(target_pin='0'*64),'HOLD'),(N,'overflow-capacity',dict(target=[5,4,2,3],target_pin=dig([5,4,2,3])),'HOLD')])
def M(a,b,z):return dict(required_edges=a,unsupported_edges=b,new_task=O(I,z),understanding='UNKNOWN')
vs('K05.05.01',dict(kind='map',nodes=nodes,edges=edges,new_problem=q,new_response='GT',help='NONE'),[(A,'full',{},M(3,0,1)),(N,'wrong-new',dict(new_response='LT'),M(3,0,0)),(N,'more-nodes',dict(nodes=nodes+['EXTRA'],edges=edges[:1]),M(1,0,1)),(N,'direction',dict(edges=edges[:2]+[['MAGNITUDE_COMPARISON','SUPPORTS','CROSS_PRODUCTS']]),M(2,1,1)),(N,'duplicate',dict(edges=edges+[edges[0]]),'HOLD'),(N,'foreign-end',dict(edges=edges+[['EXTRA','SUPPORTS','FRACTION']]),'HOLD')])
def S(a,b,c):return dict(required_supported=a,unsupported=b,irrelevant=c,length_is_criterion=False,understanding='UNKNOWN')
vs('K05.05.03',dict(kind='summary',source_pin=dig(passage),audience='FIXED_BEGINNER',segments={'START':'周四十点开始','RAIN':'下雨改在室内'}),[(A,'complete',{},S(2,0,0)),(A,'paraphrase',dict(segments={'START':'活动周四10点开始','RAIN':'若下雨则在室内举行'}),S(2,0,0)),(N,'short',dict(segments={'START':'周四十点开始'}),S(1,0,0)),(N,'irrelevant',dict(segments={'COLOR':'海报蓝色'}),S(0,0,1)),(N,'invent',dict(segments={'START':'周五九点开始','RAIN':'下雨改在室内'}),S(1,1,0)),(N,'audience',dict(audience='UNKNOWN'),'HOLD')])
def NE(a,b,o,n):return dict(goal='FRACTION_COMPARISON',access=a,prior=b,observed=o,ability='UNKNOWN',next=n)
vs('K06.01.01',dict(kind='needs',goal='FRACTION_COMPARISON',resource=True,prior_evidence=True,problem=q,response='LT',help='NONE'),[(A,'wrong',{},NE('AVAILABLE','STIPULATED_AVAILABLE',O(I,0),'REVIEW_FIXED_TASK')),(N,'missing',dict(response=None),NE('AVAILABLE','STIPULATED_AVAILABLE',O('MISSING',None),'COLLECT_INDEPENDENT_EVIDENCE')),(N,'device',dict(resource=False),NE('UNAVAILABLE','STIPULATED_AVAILABLE',O(I,0),'CHECK_RESOURCE')),(N,'prior',dict(prior_evidence=False),NE('AVAILABLE','UNKNOWN',O(I,0),'COLLECT_INDEPENDENT_EVIDENCE')),(N,'assisted',dict(help='STRATEGY'),NE('AVAILABLE','STIPULATED_AVAILABLE',O('ASSISTED_ONLY',0),'COLLECT_INDEPENDENT_EVIDENCE')),(N,'foreign-goal',dict(goal='OTHER'),'HOLD')])
a=dict(version='V1',goal='FRACTION_COMPARISON',rubric='S1',problem=q,response='LT',help='NONE',seconds=60,delay=86400);b=dict(a,version='V2',response='GT')
def VV(a,b):return dict(scores=[a,b],delta=b-a,effect='UNKNOWN',optimal='UNKNOWN')
vs('K06.01.04',dict(kind='version',a=a,b=b),[(A,'change',{},VV(0,1)),(A,'equal',dict(b=dict(b,response='LT')),VV(0,0)),(N,'time',dict(b=dict(b,seconds=61)),'HOLD'),(N,'bool',dict(a=dict(a,delay=True),b=dict(b,delay=True)),'HOLD'),(N,'rubric',dict(b=dict(b,rubric='S2')),'HOLD'),(N,'help',dict(b=dict(b,help='STRATEGY')),'HOLD')])
r=[dict(id='A',problem=p,products=[3,6],response='LT'),dict(id='B',problem=q,products=[9,8],response='GT'),dict(id='C',problem=[2,5,3,5],products=[10,15],response='LT')]
def CO(z=1,w=1):return dict(tasks=[dict(id='A',steps=[1,1],whole=1),dict(id='B',steps=[z,1],whole=w),dict(id='C',steps=[1,1],whole=1)],composite_met=w==1,mastery='UNKNOWN')
vs('K06.03.02',dict(kind='combine',tasks=r),[(A,'all',{},CO()),(N,'steps-not-composite',dict(tasks=[r[0],dict(r[1],response='LT'),r[2]]),CO(1,0)),(N,'whole-not-steps',dict(tasks=[r[0],dict(r[1],products=[7,8]),r[2]]),CO(0,1)),(N,'order',dict(tasks=[r[1],r[0],r[2]]),'HOLD'),(N,'missing',dict(tasks=r[:2]),'HOLD')])
def F(o,s):return dict(observation=o,alternatives=['KEEP','REDUCE_ONE','RESTORE_ONE'],suggested=s,actual_change=False,effect='UNKNOWN')
vs('K06.03.03',dict(kind='fade',goal='INDEPENDENT_COMPARISON',level='STRATEGY',attempts=1,choice='CONTINUE',problem=q,response='GT',help='NONE'),[(C,'correct',{},F(O(I,1),'REDUCE_ONE')),(C,'error',dict(response='LT'),F(O(I,0),'RESTORE_ONE')),(C,'assisted',dict(help='STRATEGY',attempts=100),F(O('ASSISTED_ONLY',1),'KEEP')),(C,'missing',dict(response=None),F(O('MISSING',None),'KEEP')),(C,'none',dict(level='NONE'),F(O(I,1),'KEEP')),(N,'decline',dict(choice='DECLINE'),'HOLD')])
a=dict(problem=q,response='GT',help='NONE',actor='A');b=dict(problem=[2,7,1,2],response='GT',help='NONE',actor='B')
def GG(a,b,g=1):return dict(group_score=g,individual_scores={'A':a,'B':b},individual_mastery='UNKNOWN')
vs('K06.05.02',dict(kind='group',group_problem=p,roles={'A':'EXPLAIN','B':'CHECK'},group_response='LT',individual={'A':a,'B':b}),[(A,'different',{},GG(1,0)),(N,'missing',dict(individual={'A':a,'B':None}),GG(1,None)),(N,'assisted',dict(individual={'A':a,'B':dict(b,help='STRATEGY')}),GG(1,None)),(N,'foreign',dict(individual={'A':a,'B':dict(b,actor='A')}),'HOLD'),(N,'group-wrong',dict(group_response='GT'),GG(1,0,0)),(N,'missing-role',dict(roles={'A':'EXPLAIN'}),'HOLD')])
pin=dig(dict(observed_practice='CHANGED',session='FIXED_TEACHER'))
def PP(a,p,o):return dict(attendance=a,practice=p,student_observation=o,student_effect='UNKNOWN',causality='UNKNOWN')
vs('K06.07.03',dict(kind='practice',attendance=True,observed_practice='CHANGED',practice_pin=pin,problem=q,response='GT',help='NONE'),[(A,'changed',{},PP(True,'CHANGED',O(I,1))),(N,'attendance-only',dict(observed_practice='NO_OBSERVATION',practice_pin=None),PP(True,'NO_OBSERVATION',O(I,1))),(N,'student-missing',dict(response=None),PP(True,'CHANGED',O('MISSING',None))),(N,'student-wrong',dict(response='LT'),PP(True,'CHANGED',O(I,0))),(N,'bad-pin',dict(practice_pin='0'*64),'HOLD'),(A,'no-attendance',dict(attendance=False),PP(False,'CHANGED',O(I,1)))])
assert len(cases)==60 and len({c['id'] for c in cases})==len(cases)
save('results.json',dict(status='AUTHOR_PARTIAL_METHODS_PENDING_INDEPENDENT_REVIEW',source=source,design=design,passage=passage,summary_atoms=summary_atoms,paraphrases=paraphrases,concept_nodes=nodes,concept_edges=edges,cases=cases,real_learner=False,full_RQ=0))
print('CLAIMS',len(design),'CASES',len(cases))
