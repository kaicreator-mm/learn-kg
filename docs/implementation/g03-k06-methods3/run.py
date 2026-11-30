"""Original finite design/observation checks; not empirical pedagogy or actual learners."""
import json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
p=D/'g03-k0506-methods2/results.json';source=load(p)['source'];f=Path(sys.argv[1])/'wwc.html';assert sha(f)==source['sha256'] and f.stat().st_size==source['bytes']
source=dict(source,prior_method2_source=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),pointer='/source',value_sha256=dig(source)),scope='Previously accepted contextual WWC recommendations only. No empirical support for new fixed teaching policies, projects, dialogue or collaboration.')
design=[dict(rq=i+'.RQ01',statement=s,residual=r,source=k) for i,s,r,k in (l.split('\t') for l in (H/'design.tsv').read_text().splitlines())]
def pos(x):return type(x)is int and x>0
def valid(p):return type(p)is list and len(p)==4 and all(type(v)is int and 0<=v<=100 for v in p) and p[1]>0 and p[3]>0
def products(p):a,b,c,d=p;return [a*d,c*b]
def key(p):
 a,b=products(p);return 'LT' if a<b else 'GT' if a>b else 'EQ'
def obs(p,r,h='NONE',a='SYNTHETIC'):
 if not valid(p) or r not in ('LT','GT','EQ',None) or h not in ('NONE','STRATEGY','ANSWER') or a!='SYNTHETIC':return 'HOLD'
 if r is None:return dict(score=None,status='MISSING')
 return dict(score=None if h=='ANSWER' else int(r==key(p)),status={'NONE':'INDEPENDENT_TASK_ONLY','STRATEGY':'ASSISTED_ONLY','ANSWER':'ANSWER_EXPOSED'}[h])
def evaluate(x):
 k=x['kind']
 if k=='instruction':
  if x['goal']!='FRACTION_COMPARISON' or x['prior'] not in ('STIPULATED_AVAILABLE','UNKNOWN') or not all(valid(x[z]) for z in ('example','guided','target')) or len({tuple(x[z]) for z in ('example','guided','target')})!=3:return 'HOLD'
  if x['shown_products']!=products(x['example']) or x['shown_response']!=key(x['example']):return 'HOLD'
  g=obs(x['guided'],x['guided_response'],'STRATEGY');o=obs(x['target'],x['response'],x['help'])
  if 'HOLD' in (g,o):return 'HOLD'
  return dict(demo_score=None,guided=g,independent=o,applicability='FIXTURE_CONDITIONS_ONLY' if x['prior']=='STIPULATED_AVAILABLE' else 'UNKNOWN',mastery='UNKNOWN')
 if k=='apprentice':
  if x['activities']!=['DEMONSTRATE','GUIDE','REFLECT','DISTINCT_TASK'] or x['reflection'] not in ('COMPARE_CROSS_PRODUCTS','MISSING') or x['level'] not in ('FULL','STRATEGY','NONE') or x['example']==x['target'] or not valid(x['example']):return 'HOLD'
  o=obs(x['target'],x['response'],x['help'])
  if o=='HOLD':return o
  s='KEEP'
  if o['status']=='INDEPENDENT_TASK_ONLY' and o['score']==1 and x['reflection']=='COMPARE_CROSS_PRODUCTS' and x['level']!='NONE':s='PROPOSE_REDUCE'
  if o['status']=='INDEPENDENT_TASK_ONLY' and o['score']==0 and x['level']!='FULL':s='PROPOSE_RESTORE'
  return dict(reflection=x['reflection'],task=o,alternatives=['KEEP','PROPOSE_REDUCE','PROPOSE_RESTORE'],suggested=s,actual_change=False,effect='UNKNOWN')
 if k=='purchase':
  if x['scenario']!='SIMULATED_CLASS_PURCHASE' or x['goal']!='MAXIMIZE_FIXED_QUANTITY_WITHIN_BUDGET' or type(x['budget']) is not int or x['budget']<0 or x['catalog']!=[['A',3,2],['B',5,3]] or x['support'] not in ('NONE','STRATEGY'):return 'HOLD'
  options=[dict(id=i,quantity=q,cost=c) for i,q,c in x['catalog'] if c<=x['budget']]
  if x['choice'] not in ('A','B',None):return 'HOLD'
  best=max((v['quantity'] for v in options),default=None)
  return dict(feasible=options,task_score=None if x['choice'] is None else int(any(v['id']==x['choice'] and v['quantity']==best for v in options)),support=x['support'],real_competence='UNKNOWN')
 if k=='project':
  if x['stages'] not in (['PLAN','BUILD','CHECK'],['PLAN','BUILD'],['PLAN']) or type(x['group_complete'])is not bool or x['group_complete']!=(x['stages']==['PLAN','BUILD','CHECK']) or x['contributions'] not in (['A_PLAN','B_BUILD'],['A_PLAN'],[]):return 'HOLD'
  if x['actor']!='A':return 'HOLD'
  o=obs(x['problem'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(stages=x['stages'],group_complete=x['group_complete'],contributions=x['contributions'],individual=o,mastery='UNKNOWN')
 if k=='guidance':
  if x['goal']!='FRACTION_COMPARISON' or x['prior'] not in ('RULE_KNOWN','RULE_UNKNOWN','UNOBSERVED') or x['complexity'] not in ('SAME_DENOMINATOR','DIFFERENT_DENOMINATOR') or type(x['budget']) is not int or x['budget']<0 or type(x['age']) is not int or x['age']<0:return 'HOLD'
  if type(x['available']) is not list or any(v not in ('PROMPT','MODEL_THEN_PRACTICE','COLLECT_EVIDENCE') for v in x['available']) or len(set(x['available']))!=len(x['available']):return 'HOLD'
  opts=[('PROMPT',6,x['prior']=='RULE_KNOWN'),('MODEL_THEN_PRACTICE',20,x['prior']=='RULE_UNKNOWN'),('COLLECT_EVIDENCE',5,x['prior']=='UNOBSERVED')]
  alternatives=[dict(strategy=n,cost_seconds=c,eligible=ok and c<=x['budget'] and n in x['available']) for n,c,ok in opts]
  return dict(alternatives=alternatives,suggested=next((v['strategy'] for v in alternatives if v['eligible']),None),age_used=False,complexity=x['complexity'],effect='UNKNOWN')
 if k=='peer':
  if x['roles']!={'A':'EXPLAIN','B':'CHECK'} or x['problem']!=[3,4,2,3] or x['target']!=[2,5,3,5] or type(x['explanation'])is not list or len(x['explanation'])!=2 or not all(type(v)is int for v in x['explanation']) or x['peer_response'] not in ('AGREE','DISAGREE'):return 'HOLD'
  expected=products(x['problem']);ok=x['explanation']==expected
  o=obs(x['target'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(explanation_score=int(ok),check_score=int(x['peer_response']==('AGREE' if ok else 'DISAGREE')),individual=o,mastery='UNKNOWN')
 if k=='discussion':
  if type(x['turns'])is not list or any(type(t)is not dict or set(t)!=set('speaker question'.split()) or t['speaker'] not in ('A','B') or t['question'] not in ('WHY_COMPARE_PRODUCTS','WHICH_DENOMINATOR','WHAT_COLOR') for t in x['turns']):return 'HOLD'
  o=obs(x['problem'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(participation={a:sum(t['speaker']==a for t in x['turns']) for a in ('A','B')},goal_relevant=sum(t['question']!='WHAT_COLOR' for t in x['turns']),individual=o,understanding='UNKNOWN')
 if k=='dialogue':
  if x['question']!='为何比较交叉乘积' or x['followup']!='分母必须满足什么条件' or x['clarification'] not in ('POSITIVE_DENOMINATORS',None):return 'HOLD'
  o=obs(x['target'],x['response'],x['help'])
  if o=='HOLD':return o
  return dict(clarification='MISSING' if x['clarification'] is None else 'FIXED_CONDITION_IDENTIFIED',individual=o,dialogue_effect='UNKNOWN')
 if k=='schedule':
  if type(x['budget'])is not int or x['budget']<0 or type(x['quiet'])is not bool or type(x['resources'])is not list or any(r not in ('TEXT','AUDIO','WRITING') for r in x['resources']) or type(x['activities'])is not list or not x['activities']:return 'HOLD'
  if any(type(a)is not dict or set(a)!=set('name seconds resource'.split()) or not pos(a['seconds']) or a['resource'] not in ('TEXT','AUDIO','WRITING') or type(a['name'])is not str for a in x['activities']):return 'HOLD'
  if len({a['name'] for a in x['activities']})!=len(x['activities']):return 'HOLD'
  total=sum(a['seconds'] for a in x['activities']);missing=[a['name'] for a in x['activities'] if a['resource'] not in x['resources']]
  return dict(total_seconds=total,missing_resources=missing,status='DEFER_RESOURCE' if missing else 'DEFER_BUDGET' if total>x['budget'] else 'FINITE_PLAN_FEASIBLE',quiet=x['quiet'],learning_effect='UNKNOWN')
 return 'HOLD'
cases=[]
def check(r,v,i,x,y):
 a=evaluate(x);assert canon(a)==canon(y),(r,i,a,y)
 cases.append(dict(rq=r+'.RQ01',view=v,id=r+':'+i,input=x,input_sha256=dig(x),author_expected=y,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def vs(r,b,items):
 for v,i,p,y in items:check(r,v,i,dict(b,**p),y)
A='FORWARD';N='COUNTEREXAMPLE';C='INTERVENTION'
p=[1,3,2,3];g=[2,5,3,5];q=[3,4,2,3];I='INDEPENDENT_TASK_ONLY'
def O(s,z):return dict(status=s,score=z)
def T(o,ap='FIXTURE_CONDITIONS_ONLY'):return dict(demo_score=None,guided=O('ASSISTED_ONLY',1),independent=o,applicability=ap,mastery='UNKNOWN')
vs('K06.02.01',dict(kind='instruction',goal='FRACTION_COMPARISON',prior='STIPULATED_AVAILABLE',example=p,guided=g,target=q,shown_products=[3,6],shown_response='LT',guided_response='LT',response='GT',help='NONE'),[(A,'sequence',{},T(O(I,1))),(N,'wrong',dict(response='LT'),T(O(I,0))),(N,'prior',dict(prior='UNKNOWN'),T(O(I,1),'UNKNOWN')),(N,'assisted',dict(help='STRATEGY'),T(O('ASSISTED_ONLY',1))),(N,'bad-demo',dict(shown_products=[4,6]),'HOLD'),(N,'reused',dict(target=p),'HOLD')])
def F(r,o,s):return dict(reflection=r,task=o,alternatives=['KEEP','PROPOSE_REDUCE','PROPOSE_RESTORE'],suggested=s,actual_change=False,effect='UNKNOWN')
vs('K06.02.04',dict(kind='apprentice',activities=['DEMONSTRATE','GUIDE','REFLECT','DISTINCT_TASK'],reflection='COMPARE_CROSS_PRODUCTS',level='STRATEGY',example=p,target=q,response='GT',help='NONE'),[(C,'reduce',{},F('COMPARE_CROSS_PRODUCTS',O(I,1),'PROPOSE_REDUCE')),(C,'restore',dict(response='LT'),F('COMPARE_CROSS_PRODUCTS',O(I,0),'PROPOSE_RESTORE')),(C,'assisted',dict(help='STRATEGY'),F('COMPARE_CROSS_PRODUCTS',O('ASSISTED_ONLY',1),'KEEP')),(C,'missing-reflection',dict(reflection='MISSING'),F('MISSING',O(I,1),'KEEP')),(N,'sequence',dict(activities=['DEMONSTRATE','DISTINCT_TASK']),'HOLD'),(N,'reused',dict(target=p),'HOLD')])
opts=[dict(id='A',quantity=3,cost=2),dict(id='B',quantity=5,cost=3)]
def P(v,s,h='NONE'):return dict(feasible=v,task_score=s,support=h,real_competence='UNKNOWN')
vs('K06.04.01',dict(kind='purchase',scenario='SIMULATED_CLASS_PURCHASE',goal='MAXIMIZE_FIXED_QUANTITY_WITHIN_BUDGET',budget=3,catalog=[['A',3,2],['B',5,3]],support='NONE',choice='B'),[(A,'best',{},P(opts,1)),(A,'budget',dict(budget=2,choice='A'),P(opts[:1],1)),(N,'infeasible',dict(budget=2),P(opts[:1],0)),(N,'missing',dict(choice=None),P(opts,None)),(N,'assisted',dict(support='STRATEGY'),P(opts,1,'STRATEGY')),(N,'real',dict(scenario='REAL_PURCHASE'),'HOLD'),(N,'none-feasible',dict(budget=1),P([],0))])
def J(s,g,c,o):return dict(stages=s,group_complete=g,contributions=c,individual=o,mastery='UNKNOWN')
st=['PLAN','BUILD','CHECK'];co=['A_PLAN','B_BUILD']
vs('K06.04.02',dict(kind='project',stages=st,group_complete=True,contributions=co,actor='A',problem=q,response='LT',help='NONE'),[(A,'complete-wrong',{},J(st,True,co,O(I,0))),(A,'individual-correct',dict(response='GT'),J(st,True,co,O(I,1))),(N,'missing',dict(response=None),J(st,True,co,O('MISSING',None))),(N,'partial',dict(stages=st[:2],group_complete=False),J(st[:2],False,co,O(I,0))),(N,'foreign',dict(actor='B'),'HOLD'),(N,'inconsistent',dict(group_complete=False),'HOLD')])
def G(e,s,c='DIFFERENT_DENOMINATOR'):return dict(alternatives=[dict(strategy=n,cost_seconds=z,eligible=v) for n,z,v in zip(['PROMPT','MODEL_THEN_PRACTICE','COLLECT_EVIDENCE'],[6,20,5],e)],suggested=s,age_used=False,complexity=c,effect='UNKNOWN')
vs('K06.04.04',dict(kind='guidance',goal='FRACTION_COMPARISON',prior='RULE_KNOWN',complexity='DIFFERENT_DENOMINATOR',budget=20,age=12,available=['PROMPT','MODEL_THEN_PRACTICE','COLLECT_EVIDENCE']),[(C,'known',{},G([True,False,False],'PROMPT')),(C,'age',dict(age=40),G([True,False,False],'PROMPT')),(C,'unknown',dict(prior='RULE_UNKNOWN'),G([False,True,False],'MODEL_THEN_PRACTICE')),(C,'unobserved',dict(prior='UNOBSERVED'),G([False,False,True],'COLLECT_EVIDENCE')),(N,'budget',dict(prior='RULE_UNKNOWN',budget=19),G([False,False,False],None)),(N,'resource',dict(available=[]),G([False,False,False],None)),(N,'type',dict(budget=True),'HOLD'),(C,'complexity-record-only',dict(complexity='SAME_DENOMINATOR'),G([True,False,False],'PROMPT','SAME_DENOMINATOR')),(N,'string-resource',dict(available='PROMPT'),'HOLD')])
def PE(a,b,o):return dict(explanation_score=a,check_score=b,individual=o,mastery='UNKNOWN')
vs('K06.05.01',dict(kind='peer',roles={'A':'EXPLAIN','B':'CHECK'},problem=q,target=g,explanation=[9,8],peer_response='AGREE',response='GT',help='NONE'),[(A,'peer-not-self',{},PE(1,1,O(I,0))),(A,'correct',dict(response='LT'),PE(1,1,O(I,1))),(A,'detect-error',dict(explanation=[7,8],peer_response='DISAGREE'),PE(0,1,O(I,0))),(N,'agree-error',dict(explanation=[7,8]),PE(0,0,O(I,0))),(N,'assisted',dict(help='STRATEGY'),PE(1,1,O('ASSISTED_ONLY',0))),(N,'role',dict(roles={'A':'CHECK','B':'EXPLAIN'}),'HOLD')])
t=[dict(speaker='A',question='WHY_COMPARE_PRODUCTS'),dict(speaker='B',question='WHAT_COLOR')]
def Q(a,b,r,o):return dict(participation={'A':a,'B':b},goal_relevant=r,individual=o,understanding='UNKNOWN')
vs('K06.05.03',dict(kind='discussion',turns=t,problem=q,response='LT',help='NONE'),[(A,'wrong',{},Q(1,1,1,O(I,0))),(A,'correct',dict(response='GT'),Q(1,1,1,O(I,1))),(N,'more-irrelevant',dict(turns=t+[t[1]]*4),Q(1,5,1,O(I,0))),(N,'missing',dict(response=None),Q(1,1,1,O('MISSING',None))),(N,'foreign',dict(turns=t+[dict(speaker='C',question='WHY_COMPARE_PRODUCTS')]),'HOLD')])
def DQ(c,o):return dict(clarification=c,individual=o,dialogue_effect='UNKNOWN')
vs('K06.05.04',dict(kind='dialogue',question='为何比较交叉乘积',followup='分母必须满足什么条件',clarification='POSITIVE_DENOMINATORS',target=q,response='GT',help='NONE'),[(A,'complete',{},DQ('FIXED_CONDITION_IDENTIFIED',O(I,1))),(N,'wrong',dict(response='LT'),DQ('FIXED_CONDITION_IDENTIFIED',O(I,0))),(N,'missing-condition',dict(clarification=None),DQ('MISSING',O(I,1))),(N,'missing-answer',dict(response=None),DQ('FIXED_CONDITION_IDENTIFIED',O('MISSING',None))),(N,'unsupported',dict(clarification='ZERO_ALLOWED'),'HOLD')])
acts=[dict(name='READ',seconds=20,resource='TEXT'),dict(name='LISTEN',seconds=30,resource='AUDIO')]
def S(n,m,s,q=True):return dict(total_seconds=n,missing_resources=m,status=s,quiet=q,learning_effect='UNKNOWN')
vs('K06.07.01',dict(kind='schedule',budget=50,quiet=True,resources=['TEXT','AUDIO'],activities=acts),[(A,'exact',{},S(50,[],'FINITE_PLAN_FEASIBLE')),(N,'budget',dict(budget=49),S(50,[],'DEFER_BUDGET')),(N,'resource',dict(resources=['TEXT']),S(50,['LISTEN'],'DEFER_RESOURCE')),(A,'noise',dict(quiet=False),S(50,[],'FINITE_PLAN_FEASIBLE',False)),(N,'bool',dict(activities=[dict(acts[0],seconds=True),acts[1]]),'HOLD'),(N,'empty',dict(activities=[]),'HOLD'),(N,'duplicate',dict(activities=[acts[0],acts[0]]),'HOLD')])
assert len(cases)==57 and len({c['id'] for c in cases})==len(cases)
save('results.json',dict(status='AUTHOR_PARTIAL_METHODS_PENDING_INDEPENDENT_REVIEW',source=source,design=design,cases=cases,real_learner=False,full_RQ=0))
print('CLAIMS',len(design),'CASES',len(cases))
