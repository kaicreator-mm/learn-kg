"""HSK-only bounded CQ dispatcher; cooperative broker boundary."""
import copy,json,math
from fractions import Fraction as Q
KEYS={'operation','subject','mode','exit','consent','purpose','task','body'}
OPS={'CQ09','CQ11','CQ25_LC11'}
ASSUMPTIONS=set('same_population same_scale same_construct error_uncorrelated zero_mean_error independent_observation same_measurement_version'.split())
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def eq(a,b):
 try:return canon(a)==canon(b)
 except (TypeError,ValueError):return False
def keys(x,k):return type(x)is dict and set(x)==set(k)
def pair(q):return [q.numerator,q.denominator]
def rational(x):
 if type(x)is not list or len(x)!=2 or any(type(a)is not int for a in x) or not 0<=x[0]<=1000000 or not 1<=x[1]<=1000000 or math.gcd(*x)!=1:raise ValueError('MEASUREMENT_INPUT')
 return Q(*x)
def envelope(reason,status='HOLD',result=None,trace=None):
 return copy.deepcopy(dict(status=status,reason=reason,result=result,trace=trace or [],effects=[],qualified=False,authority='UNBOUND',active_premise='NOT_GRANTED',release='NOT_GRANTED',mastery='UNKNOWN',level='UNKNOWN',ability='UNKNOWN',bias='UNKNOWN',transfer='UNKNOWN'))
def bounded(x,depth=0):
 if depth>32:return False
 if type(x)is list:return len(x)<=128 and all(bounded(v,depth+1) for v in x)
 if type(x)is dict:return all(type(k)is str and bounded(v,depth+1) for k,v in x.items())
 return x is None or type(x) in (bool,int,str) or type(x)is float and math.isfinite(x)
def evaluate_json(raw,port_factory):
 try:
  if len(raw)>65536:raise ValueError()
  def obj(pairs):
   d={}
   for k,v in pairs:
    if k in d:raise ValueError()
    d[k]=v
   return d
  q=json.loads(raw,object_pairs_hook=obj,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
 except (ValueError,TypeError,UnicodeError,RecursionError):return envelope('SHAPE')
 return evaluate(q,port_factory)
def measurement(body,task):
 if type(body)is not dict or body.get('kind') not in ('CTT','GROUP_ONLY'):raise ValueError('MEASUREMENT_INPUT')
 ctt=body['kind']=='CTT';base={'kind','group_scores'}
 if ctt:
  # Assumptions checked separately, including missing complete assumption set.
  if not keys(body,base|{'true_var','error_var','sd','assumptions'}):
   if set(body)==base|{'true_var','error_var','sd'}:raise ValueError('MEASUREMENT_ASSUMPTION')
   raise ValueError('MEASUREMENT_INPUT')
 elif not keys(body,base):raise ValueError('MEASUREMENT_INPUT')
 g=body['group_scores']
 if type(g)is not list or len(g)!=2 or any(type(z)is not list or not 1<=len(z)<=64 or any(type(v)is not int or not 0<=v<=task['scale'] for v in z) for z in g):raise ValueError('MEASUREMENT_INPUT')
 delta=Q(sum(g[0]),len(g[0]))-Q(sum(g[1]),len(g[1]))
 if not ctt:return delta,None
 a=body['assumptions']
 if not keys(a,ASSUMPTIONS) or any(v is not True for v in a.values()):raise ValueError('MEASUREMENT_ASSUMPTION')
 t,e,s=(rational(body[k]) for k in ('true_var','error_var','sd'))
 if t+e<=0 or t+e>Q(task['scale']**2,4) or s*s!=t+e:raise ValueError('MEASUREMENT_INPUT')
 return delta,(t,e,s)
def evaluate(q,port_factory):
 try:valid=bounded(q) and len(canon(q).encode())<=65536
 except (ValueError,TypeError,RecursionError):valid=False
 if not valid or not keys(q,KEYS) or type(q['operation'])is not str or q['operation'] not in OPS or type(q['exit'])is not bool or type(q['consent'])is not bool:return envelope('SHAPE')
 if q['exit']:return envelope('EXIT','STOP')
 if not q['consent']:return envelope('CONSENT','REFUSE')
 if q['subject']!='HSK':return envelope('UNSUPPORTED_SUBJECT')
 if q['mode']!='SYNTHETIC_RESEARCH_ONLY' or q['purpose']!='OFFLINE_RESEARCH':return envelope('MODE')
 try:p=port_factory();domain=p.identify(q['task'])
 except (OSError,ValueError,KeyError,TypeError):return envelope('TRUSTED_PREFLIGHT')
 if domain is None:return envelope('IDENTITY')
 op=q['operation'];task=q['task'];body=q['body'];tr=[]
 if op=='CQ09':
  try:delta,params=measurement(body,task)
  except ValueError as e:return envelope(str(e))
 elif op=='CQ11':
  if not keys(body,{'kind','goal','witness'}) or body['kind']!='STRUCTURAL' or body['goal']!=task['goal'] or not p.allowed_witness(domain,body['witness']):return envelope('STRUCTURAL_INPUT')
 else:
  if not keys(body,{'kind','roots','facts'}) or body['kind']!='LAZY_ROUTE' or not eq(body['roots'],p.roots(domain)) or not eq(body['facts'],[dict(source=task['task'],target=task['observation'],relation='observation_refs')]):return envelope('ROUTING_INPUT')
 try:
  with p.session(domain) as s:
   s.task(task)
   if op=='CQ09':
    s.measurement_claims(dict(permission=q['consent'],exit=q['exit']))
    r=dict(task=task,group_difference=pair(delta),group_comparability='UNKNOWN',empirical_validity='NOT_ESTABLISHED',reliability='UNKNOWN',sem_squared='UNKNOWN',sem_rounded12='UNKNOWN',interpretation='DESCRIPTIVE_ONLY')
    reason='DESCRIPTIVE_ONLY'
    if params is not None:
     t,e,sd=params
     a=s.model('K09.02.02.MODEL.01',dict(true_var=t,error_var=e));rel=Q(a['reliability'])
     b=s.model('K09.03.04.MODEL.01',dict(sd=sd,r=rel));sem=b['sem'];assert abs(sem*sem-float(e))<=1e-9
     v=format(sem,'.12f');r.update(reliability=pair(rel),sem_squared=pair(sd*sd*(1-rel)),sem_rounded12=v,interpretation='STIPULATED_CTT_CONDITIONAL_ONLY')
     tr=[dict(call='K09.02.02.MODEL.01',inputs=dict(true_var=pair(t),error_var=pair(e)),output=dict(reliability=pair(rel))),dict(call='K09.03.04.MODEL.01',inputs=dict(sd=pair(sd),r=pair(rel)),output=dict(sem_rounded12=v))]
     reason='CONDITIONAL_ONLY'
   elif op=='CQ11':
    r,tr=s.structural(domain,task,body['witness']);reason='LOCAL_TYPE_ONLY'
   else:
    r,tr=s.routing(domain,task);reason='LAZY_HSK_ONLY'
   s.before_return()
  return envelope(reason,'CANDIDATE',r,tr)
 except Exception:
  # Broker closes any partially initialized in-memory store. Never return a partial qualification.
  return envelope('TRUSTED_IO_OR_VALIDATION_FAILURE')
