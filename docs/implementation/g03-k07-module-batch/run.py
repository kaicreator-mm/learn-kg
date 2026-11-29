"""Finite curriculum design methods; exact synthetic cases, no actual learner results."""
import sys,json,hashlib,importlib.util,math,copy
from pathlib import Path
from fractions import Fraction
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(D/'v01-second-subject'))
from subject_importer import SubjectImporter,MATH_KEY,MATH_PATH,MATH_PIN
from tools.knowledge_import.importer import ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ref(key,owner,kind,id):return dict(package_id=key[0],version=key[1],owner=owner,kind=kind,stable_id=id)
ZHK=('chinese','0.1.0-chinese-cumulative-candidate-2')
M=ref(MATH_KEY,'M01','TaskSpec','M01.TASK.COMPARE')
Z=ref(ZHK,'H06','TaskSpec','H06.CONFIRM.TASK')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Text(HTMLParser):
 def __init__(self):super().__init__();self.v=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,x):
  if not self.skip:self.v.append(x)
def source_checks(src):
 out=[]
 for file,url,h,terms in [
 ('alignment.html','https://www.cmu.edu/teaching/assessment/basics/alignment.html','2d851752dc6983f0c09fa632a26231650c21dde6e6e5d64488144cf6d205a50d',['learning objectives','instructional strategies','factual recall','analytical skills']),
 ('objectives.html','https://www.cmu.edu/teaching/designteach/design/learningobjectives.html','dfbb33d7a75a83ce7b896245c1805bb4f9cda084386a091699ff2e886b566fcd',['component skills','action verbs','measurable'])]:
  p=src/file;assert sha(p)==h;t=Text();t.feed(p.read_text());body=' '.join(' '.join(t.v).split())
  assert all(a in body for a in terms)
  out.append(dict(id=file,url=url,sha256=h,body_sha256=hashlib.sha256(body.encode()).hexdigest(),anchors=[hashlib.sha256(a.encode()).hexdigest() for a in terms],scope='Official pedagogical guidance, not independent validation of project methods or empirical treatment estimates.',rights='HOLD'))
 return out
def valid_problem(x):return type(x)is list and len(x)==4 and all(type(a)is int and 0<=a<=100 for a in x) and x[1]>0 and x[3]>0
def direction(x,y):return 'LT' if x<y else 'GT' if x>y else 'EQ'
def compare(p,method):
 if not valid_problem(p):return 'HOLD'
 a,b,c,d=p
 if method=='CROSS_PRODUCT':return direction(a*d,c*b)
 if method=='COMMON_DENOMINATOR':
  n=math.lcm(b,d);return direction(a*(n//b),c*(n//d))
 return 'HOLD'
def strings(xs):return type(xs)is list and all(type(x)is str and x for x in xs) and len(xs)==len(set(xs))
def actual_goal(x,task):
 if type(x)is not dict or set(x)!={'task','construct','problem','response','support','answer_exposed','status','task_version','score_version'}:return 'HOLD'
 if x['task']!=M or x['construct']!=task['construct_ref'] or x['task_version']!='T1' or x['score_version']!='S1':return 'HOLD'
 if x['support'] not in ('NONE','HINT') or type(x['answer_exposed'])is not bool:return 'HOLD'
 if x['status']=='MISSING' and x['response'] is None:return 'UNKNOWN'
 if x['status']!='OBSERVED' or x['response'] not in ('LT','EQ','GT') or not valid_problem(x['problem']):return 'HOLD'
 if x['answer_exposed']:return 'HOLD'
 score=int(x['response']==compare(x['problem'],'CROSS_PRODUCT'))
 return dict(criterion_met=bool(score) if x['support']=='NONE' else None,score=score,channel='INDEPENDENT' if x['support']=='NONE' else 'ASSISTED',condition='SAME_DENOMINATOR' if x['problem'][1]==x['problem'][3] else 'DIFFERENT_DENOMINATOR',mastery='UNKNOWN')
def scope(x):
 if set(x)!={'required','optional','excluded','covered'} or not all(strings(v) for v in x.values()):return 'HOLD'
 r,o,e,c=map(set,(x['required'],x['optional'],x['excluded'],x['covered']))
 if not r or r&o or r&e or o&e or not c<=r|o:return 'HOLD'
 return dict(design_complete=r<=c,missing_required=sorted(r-c),missing_optional=sorted(o-c),mastery='UNKNOWN')
def method_order(x):
 if set(x)!={'problem','methods','recommendation'} or not valid_problem(x['problem']) or not strings(x['methods']) or not set(x['methods'])<={'CROSS_PRODUCT','COMMON_DENOMINATOR'} or not x['methods'] or x['recommendation'] not in x['methods']:return 'HOLD'
 results={m:compare(x['problem'],m) for m in x['methods']}
 return dict(results=results,recommended=x['recommendation'],positive_denominators_required_for_this_contract=True,cross_product_algorithm_required_for_goal=False if 'COMMON_DENOMINATOR' in results else None,learning_order='UNKNOWN')
def alternative(x):
 if set(x)!={'problem','A','B'} or not valid_problem(x['problem']):return 'HOLD'
 a,b=x['A'],x['B']
 if not all(type(q)is dict and set(q)=={'goal','construct','version','method','cost','unit','resource'} and type(q['cost'])is int and q['cost']>=0 and q['resource']=='AVAILABLE' for q in (a,b)):return 'HOLD'
 if any(a[k]!=b[k] for k in ('goal','construct','version','unit')) or (a['goal'],a['construct'],a['version'],a['unit'])!=('COMPARE','FRACTION_MAGNITUDE','S1','SECOND'):return 'HOLD'
 r=[compare(x['problem'],q['method']) for q in (a,b)]
 if 'HOLD' in r:return 'HOLD'
 return dict(math_equivalent=r[0]==r[1],outputs=r,cost_delta=a['cost']-b['cost'],efficacy='UNKNOWN')
def mapping(x,task):
 if set(x)!={'goal','construct','knowledge','task','object','observation','resource','evidence','score_version'}:return 'HOLD'
 if (x['goal'],x['construct'],x['task'],x['knowledge'],x['object'],x['observation'],x['score_version'])!=('COMPARE',task['construct_ref'],M,task['claim_refs'][0],task['object_refs'][0],task['observation_refs'][0],'S1'):return 'HOLD'
 if x['resource']!=dict(id='ORIGINAL_FRACTION_PROMPT',task=M,version='T1',status='FIXED_SYNTHETIC'):return 'HOLD'
 e=x['evidence']
 if e is None:return dict(aligned=True,evidence='UNKNOWN',mastery='UNKNOWN')
 a=actual_goal(e,task)
 if not isinstance(a,dict):return 'HOLD'
 return dict(aligned=True,evidence=a,mastery='UNKNOWN')
def cross(x,tasks):
 if set(x)!={'source','target','source_construct','target_construct','mode'}:return 'HOLD'
 a,b=x['source'],x['target']
 if a not in (M,Z) or b not in (M,Z) or x['source_construct']!=tasks[canon(a)]['construct_ref'] or x['target_construct']!=tasks[canon(b)]['construct_ref']:return 'HOLD'
 if x['mode']=='SEMANTIC_SUBSTITUTION':return 'HOLD_DISTINCT_CONSTRUCT' if a!=b else 'SAME_EXACT_CONSTRUCT_ONLY'
 if x['mode']=='SHARED_RESPONSE_PATTERN' and a!=b:return dict(shared='ABSTRACT_PATTERN_ONLY',semantic_dependency='NOT_ESTABLISHED',source=a,target=b)
 return 'HOLD'
def hierarchy(x,task):
 if set(x)!={'subgoals','combination'} or type(x['subgoals'])is not dict or set(x['subgoals'])!={'REPRESENTATION','MULTIPLICATION'}:return 'HOLD'
 rep,mul=x['subgoals']['REPRESENTATION'],x['subgoals']['MULTIPLICATION']
 if type(rep)is not dict or type(mul)is not dict or set(rep)!={'instance','fraction','denominator','support'} or set(mul)!={'instance','operands','product','support'}:return 'HOLD'
 if rep['instance']!='REP1' or mul['instance']!='MUL1' or rep['support']!='NONE' or mul['support']!='NONE':return 'HOLD'
 if rep['fraction']!=[2,5] or mul['operands']!=[4,3] or type(rep['denominator'])is not int or type(mul['product'])is not int:return 'HOLD'
 met=rep['denominator']==rep['fraction'][1] and mul['product']==math.prod(mul['operands'])
 r=x['combination']
 if r is None:return dict(subgoals_met=met,combined='UNKNOWN',mastery='UNKNOWN')
 v=actual_goal(r,task)
 if not isinstance(v,dict) or v['channel']!='INDEPENDENT':return 'HOLD'
 return dict(subgoals_met=met,combined=v['criterion_met'],mastery='UNKNOWN')
def plan(x,task):
 if set(x)!={'old','planned','actual','unit','evidence','revision'} or x['old']!='P1' or x['unit']!='SECOND' or any(type(x[k])is not int or x[k]<0 for k in ('planned','actual')):return 'HOLD'
 e=x['evidence']
 v='UNKNOWN' if e is None else actual_goal(e,task)
 if e is not None and not isinstance(v,dict):return 'HOLD'
 r=x['revision']
 if r is not None and (type(r)is not dict or set(r)!={'base','candidate','reason','goal','planned','approved'} or r['base']!='P1' or r['candidate']!='P2' or r['reason']!='TIME_DEVIATION' or r['goal']!='COMPARE' or type(r['planned'])is not int or r['planned']<0 or r['approved'] is not False):return 'HOLD'
 return dict(deviation=x['actual']-x['planned'],criterion_observation=v,effect='UNKNOWN',active='P1',candidate=r['candidate'] if r else None)
def main():
 sources=source_checks(Path(sys.argv[1]))
 st=mod('g03struct',D/'g03-structural-transfer/run.py');im=st.dur.imp()
 mi=SubjectImporter(ROOT,mode='research',catalog={MATH_KEY:ManifestPin(MATH_PATH,MATH_PIN)})
 try:
  mi.run(MATH_KEY);mt=load_record(mi,M);zt=load_record(im,Z)
  for obj,t in [(mi,mt),(im,zt)]:
   for r in t['claim_refs']+t['object_refs']+t['observation_refs']+[t['construct_ref']]:load_record(obj,r)
  assert mt['construct_ref']!=zt['construct_ref']
  tasks={canon(M):mt,canon(Z):zt};checks=[]
  g=dict(task=M,construct=mt['construct_ref'],problem=[3,4,2,3],response='GT',support='NONE',answer_exposed=False,status='OBSERVED',task_version='T1',score_version='S1')
  def result(score,channel='INDEPENDENT',cond='DIFFERENT_DENOMINATOR'):return dict(criterion_met=bool(score) if channel=='INDEPENDENT' else None,score=score,channel=channel,condition=cond,mastery='UNKNOWN')
  def run(rq,view,fn,x,y):
   z=fn(x);assert canon(z)==canon(y),(rq,view,z,y);checks.append(dict(rq='K07.'+rq+'.RQ01',view=view,input=x,input_sha256=dig(x),actual=z,author_expected=y,passed=True))
  def four(rq,fn,inputs,expected):
   for v,x,y in zip(('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'),inputs,expected):run(rq,v,fn,x,y)
  # Reverse here means retrieving eligible evidence from finite observed candidates.
  gs=lambda x:actual_goal(x,mt)
  def goal_view(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(gs(e),dict) and gs(e)['criterion_met'] is True]
   return gs(x)
  four('01.01',goal_view,[g,dict(candidates=[g,dict(g,support='HINT'),dict(g,response='LT')]),dict(g,support='HINT'),dict(g,answer_exposed=True)],[result(1),[0],result(1,'ASSISTED'),'HOLD'])
  same=dict(g,problem=[1,5,3,5],response='LT')
  def level_view(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(gs(e),dict) and gs(e)['condition']==x['condition']]
   return gs(x)
  four('01.04',level_view,[same,dict(candidates=[same,g],condition='DIFFERENT_DENOMINATOR'),g,dict(g,score_version='S2')],[result(1,cond='SAME_DENOMINATOR'),[1],result(1),'HOLD'])
  sc=dict(required=['SAME','DIFFERENT'],optional=['NUMBER_LINE'],excluded=['NEGATIVE'],covered=['SAME','DIFFERENT'])
  def scope_view(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(scope(e),dict) and scope(e)['design_complete']]
   return scope(x)
  four('02.01',scope_view,[sc,dict(candidates=[sc,dict(sc,covered=['SAME']),dict(sc,covered=['NEGATIVE'])]),dict(sc,covered=['SAME','DIFFERENT','NUMBER_LINE']),dict(sc,covered=['SAME','NEGATIVE'])],[dict(design_complete=True,missing_required=[],missing_optional=['NUMBER_LINE'],mastery='UNKNOWN'),[0],dict(design_complete=True,missing_required=[],missing_optional=[],mastery='UNKNOWN'),'HOLD'])
  oo=dict(problem=g['problem'],methods=['CROSS_PRODUCT','COMMON_DENOMINATOR'],recommendation='CROSS_PRODUCT')
  def oo_result(p,ms,rec):return dict(results={m:p for m in ms},recommended=rec,positive_denominators_required_for_this_contract=True,cross_product_algorithm_required_for_goal=False if 'COMMON_DENOMINATOR' in ms else None,learning_order='UNKNOWN')
  def order_view(x):
   if 'candidates' in x:return [m for m in x['candidates'] if compare(x['problem'],m)==x['target'] and m!='CROSS_PRODUCT']
   return method_order(x)
  four('02.02',order_view,[oo,dict(problem=oo['problem'],candidates=['CROSS_PRODUCT','COMMON_DENOMINATOR','UNKNOWN'],target='GT'),dict(oo,recommendation='COMMON_DENOMINATOR'),dict(oo,problem=[3,0,2,3])],[oo_result('GT',oo['methods'],'CROSS_PRODUCT'),['COMMON_DENOMINATOR'],oo_result('GT',oo['methods'],'COMMON_DENOMINATOR'),'HOLD'])
  mp=dict(goal='COMPARE',construct=mt['construct_ref'],knowledge=mt['claim_refs'][0],task=M,object=mt['object_refs'][0],observation=mt['observation_refs'][0],resource=dict(id='ORIGINAL_FRACTION_PROMPT',task=M,version='T1',status='FIXED_SYNTHETIC'),evidence=g,score_version='S1')
  def map_view(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(mapping(e,mt),dict) and e['task']==x['task']]
   return mapping(x,mt)
  four('02.05',map_view,[mp,dict(task=M,candidates=[mp,dict(mp,task=Z)]),dict(mp,evidence=None),dict(mp,knowledge=zt['claim_refs'][0])],[dict(aligned=True,evidence=result(1),mastery='UNKNOWN'),[0],dict(aligned=True,evidence='UNKNOWN',mastery='UNKNOWN'),'HOLD'])
  p2=dict(oo,problem=[1,2,3,4])
  four('03.01',order_view,[p2,dict(problem=p2['problem'],candidates=['CROSS_PRODUCT','COMMON_DENOMINATOR','UNKNOWN'],target='LT'),dict(p2,methods=['CROSS_PRODUCT']),dict(p2,methods=['UNKNOWN'])],[oo_result('LT',oo['methods'],'CROSS_PRODUCT'),['COMMON_DENOMINATOR'],oo_result('LT',['CROSS_PRODUCT'],'CROSS_PRODUCT'),'HOLD'])
  a=dict(goal='COMPARE',construct='FRACTION_MAGNITUDE',version='S1',method='CROSS_PRODUCT',cost=30,unit='SECOND',resource='AVAILABLE')
  b=dict(a,method='COMMON_DENOMINATOR',cost=45);alt=dict(problem=g['problem'],A=a,B=b)
  def alt_view(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(alternative(e),dict) and alternative(e)['math_equivalent']]
   return alternative(x)
  ar=dict(math_equivalent=True,outputs=['GT','GT'],cost_delta=-15,efficacy='UNKNOWN')
  four('03.03',alt_view,[alt,dict(candidates=[alt,dict(alt,B=dict(b,goal='OTHER'))]),dict(alt,B=dict(b,cost=20)),dict(alt,B=dict(b,unit='POINT'))],[ar,[0],dict(ar,cost_delta=10),'HOLD'])
  cr=dict(source=M,target=Z,source_construct=mt['construct_ref'],target_construct=zt['construct_ref'],mode='SHARED_RESPONSE_PATTERN')
  def cv(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(cross(e,tasks),dict)]
   return cross(x,tasks)
  four('03.04',cv,[cr,dict(candidates=[cr,dict(cr,target_construct=mt['construct_ref'])]),dict(cr,mode='SEMANTIC_SUBSTITUTION'),dict(cr,target=dict(Z,version='UNKNOWN'))],[dict(shared='ABSTRACT_PATTERN_ONLY',semantic_dependency='NOT_ESTABLISHED',source=M,target=Z),[0],'HOLD_DISTINCT_CONSTRUCT','HOLD'])
  hi=dict(subgoals=dict(REPRESENTATION=dict(instance='REP1',fraction=[2,5],denominator=5,support='NONE'),MULTIPLICATION=dict(instance='MUL1',operands=[4,3],product=12,support='NONE')),combination=None)
  def hv(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(hierarchy(e,mt),dict) and hierarchy(e,mt)['combined'] is True]
   return hierarchy(x,mt)
  four('05.01',hv,[hi,dict(candidates=[hi,dict(hi,combination=g)]),dict(hi,combination=g),dict(hi,combination=dict(g,support='HINT'))],[dict(subgoals_met=True,combined='UNKNOWN',mastery='UNKNOWN'),[1],dict(subgoals_met=True,combined=True,mastery='UNKNOWN'),'HOLD'])
  pl=dict(old='P1',planned=120,actual=150,unit='SECOND',evidence=None,revision=None)
  rv=dict(base='P1',candidate='P2',reason='TIME_DEVIATION',goal='COMPARE',planned=150,approved=False)
  def pv(x):
   if 'candidates' in x:return [i for i,e in enumerate(x['candidates']) if isinstance(plan(e,mt),dict) and plan(e,mt)['deviation']>0]
   return plan(x,mt)
  pr=dict(deviation=30,criterion_observation='UNKNOWN',effect='UNKNOWN',active='P1',candidate=None)
  four('05.04',pv,[pl,dict(candidates=[pl,dict(pl,actual=100)]),dict(pl,evidence=g,revision=rv),dict(pl,revision=dict(rv,approved=True))],[pr,[0],dict(pr,criterion_observation=result(1),candidate='P2'),'HOLD'])
  # Additional actual adversarial checks. No arbitrary input engine claim.
  for k,v,y in [('support',None,'HOLD'),('answer_exposed',None,'HOLD'),('construct',zt['construct_ref'],'HOLD'),('status','MISSING','HOLD'),('problem',[3,False,2,3],'HOLD'),('response','OTHER','HOLD')]:run('01.01','NEG_'+k,gs,dict(g,**{k:v}),y)
  run('01.01','MISSING',gs,dict(g,response=None,status='MISSING'),'UNKNOWN')
  run('02.01','NEG_DUPLICATE',scope,dict(sc,required=['SAME','SAME']),'HOLD')
  run('03.03','NEG_RESOURCE',alternative,dict(alt,B=dict(b,resource='UNKNOWN')),'HOLD')
  run('05.01','WRONG',hv,dict(hi,combination=dict(g,response='LT')),dict(subgoals_met=True,combined=False,mastery='UNKNOWN'))
  run('05.01','SUBGOAL_WRONG',hv,dict(hi,subgoals=dict(hi['subgoals'],MULTIPLICATION=dict(hi['subgoals']['MULTIPLICATION'],product=11))),dict(subgoals_met=False,combined='UNKNOWN',mastery='UNKNOWN'))
  run('05.01','SUBGOAL_ASSISTED',hv,dict(hi,subgoals=dict(hi['subgoals'],MULTIPLICATION=dict(hi['subgoals']['MULTIPLICATION'],support='HINT'))),'HOLD')
  run('05.04','NEG_UNIT',pv,dict(pl,unit='POINT'),'HOLD')
  n=0
  for a0 in range(5):
   for b0 in range(1,6):
    for c0 in range(5):
     for d0 in range(1,6):
      x=[a0,b0,c0,d0];assert compare(x,'CROSS_PRODUCT')==compare(x,'COMMON_DENOMINATOR')==direction(Fraction(a0,b0),Fraction(c0,d0));n+=1
  assert n==625
  for o in (mi,im):assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and all(not r[2] for r in c.execute('PRAGMA database_list')) for c in o.connections.values())
  design=load(H/'design.json');assert len(design)==16 and {x['rq'] for x in design if x['complete']}=={c['rq'] for c in checks}
  save(H/'results.json',dict(status='AUTHOR_FINITE_METHODS_PENDING_INDEPENDENT_SCOPE_REVIEW',sources=sources,task_bindings=[dict(ref=M,record_sha256=dig(mt),manifest_sha256=MATH_PIN),dict(ref=Z,record_sha256=dig(zt),manifest_sha256=im.packages[ZHK][1])],cases=checks,arithmetic_exhaustive=n,design_count=16,proposed_complete=10,independent_complete=0,scope='Fixed original curriculum design and synthetic task witnesses; no actual learner identity, efficacy, approved curriculum, source-derived universal pedagogy or arbitrary input admission.'))
  print('K07',len(design),'METHOD_CHECKS',len(checks),'MATH_GRID',n,'MEMORY_PACKAGES',len(im.connections)+len(mi.connections))
 finally:mi.close();im.close()
if __name__=='__main__':main()
