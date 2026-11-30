"""Research-only finite candidate: actual typed task reads and raw task scoring, no live actions."""
import sys,json,hashlib,importlib.util,copy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import ManifestPin,Reject
from tools.knowledge_import.v00_prototype import load_record
SOURCE_PINS={
 'docs/implementation/v01-current-projection/replay.py':'e7f85de97ea9c7710175badf76fb68c9a8a2b6f13cf73485620d16ae9348e861',
 'docs/implementation/v01-current-projection/catalog.json':'3bb05d5a3de9bd0f7add7ef801571a66c0d0a001a2ef348b6523321c7740f9e8',
 'knowledge/v0.1.0/foundation-r3/relation-types.json':'967a0154abf902678dd789f12fd03a40daf0fbe3fe3deb9b444459b8730b8029',
 'docs/implementation/g03-four-gap-implementation/activities.json':'5436109e4ed4cbf185df8389b81262f6c9d48c01bcf23858d8f67930d0831fcd'}
def verify_source_pins():
 if any(hashlib.sha256((R/p).read_bytes()).hexdigest()!=h for p,h in SOURCE_PINS.items()):raise ValueError('SOURCE_PIN')
verify_source_pins()
s=importlib.util.spec_from_file_location('rp_gap',D/'v01-current-projection/replay.py');rp=importlib.util.module_from_spec(s);s.loader.exec_module(rp)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(v):return rp.dig(v)
F=load(H/'activities.json');FP=sha(H/'activities.json')
def need(x):
 if not x:raise ValueError('BOUNDARY')
CAT=D/'v01-current-projection/catalog.json'
def open_subject(domain):
 c={(z['package_id'],z['version']):ManifestPin(z['path'],z['sha256']) for z in load(CAT)['entries']}
 ep=R/'knowledge/v0.1.0/foundation-r3/relation-types.json'
 im=rp.SubjectImporter(R,mode='research',catalog=c,extension=ManifestPin(str(ep.relative_to(R)),sha(ep)))
 k,o,tid=(rp.H,'H06','H06.CONFIRM.TASK') if domain=='ZH' else (rp.MATH_KEY,'M01','M01.TASK.COMPARE')
 try:
  for a in (rp.P,k):im._load(a,set())
  for a in list(im.packages):im._materialize(a,im._validate_refs(a))
  rr=rp.ref(k,o,'TaskSpec',tid);t=load_record(im,rr)
  need(rr['stable_id']==F['tasks'][domain]['task'])
  # exact SQL identity for actual Task/construct/observation/object refs; no professional active premises.
  refs=[rr,t['construct_ref']]+t['observation_refs']+t['object_refs']
  pins=[dict(ref=z,sql_sha256=dig(load_record(im,z))) for z in refs]
  need((rp.MATH_KEY if domain=='ZH' else rp.H) not in im.connections)
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(row[2] for row in c.execute('PRAGMA database_list')) for c in im.connections.values()))
  return im,rr,pins
 except Exception:im.close();raise
def exact(x,keys):need(type(x)is dict and set(x)==set(keys))
def int_range(x,lo,hi):return type(x)is int and lo<=x<=hi
def event(x,domain,problem,response,hint,stage):
 # Separate, closed synthetic event. No authority or user response inference.
 exact(x,('id','domain','stage','actor','session','time','problem','response','hint','support','generated','task_version','scoring_version'))
 need(type(x['id'])is str and x['id']==x['id'].strip() and x['id'] and x['domain']==domain and x['stage']==stage)
 need(x['actor']=='SYNTHETIC-'+domain and x['session']=='FIXTURE-'+domain and int_range(x['time'],0,86400))
 need(x['support']==dict(id=F['cue']['id'],sha256=dig(F['cue'])) if hint else x['support'] is None)
 need(dig(x['problem'])==dig(problem) and x['response']==response and x['hint'] is hint and x['generated'] is False and x['task_version']=='T1' and x['scoring_version']=='S1')
def score(im,rr,domain,e):
 q=dict(exit=False,permission=True,task_ref=rr,task_version=e['task_version'],observed_task_version='T1',scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status='OBSERVED',response=e['response'],hint_used=e['hint'],problem=e['problem'],hypotheses=['RULE','INSTRUCTION'])
 a=rp.subject_eval(im,domain,q);need(isinstance(a,dict))
 return dict(id=e['id'],event_sha256=dig(e),key=a['derived_key'],observation=a['result'],mastery='UNKNOWN')
def env(x,fields):
 exact(x,('operation','fixture_sha256','mode','exit','consent',*fields))
 if x['exit'] is True:return 'STOP'
 if x['consent'] is False:return 'REFUSE'
 need(x['exit'] is False and x['consent'] is True and x['fixture_sha256']==FP and x['mode']=='SYNTHETIC_RESEARCH_ONLY')
class Session:
 # Research runner-owned, independent immutable query-only subject stores.
 def __init__(self):self._stores={};self._closed=False
 def get(self,domain):
  need(not self._closed and domain in ('ZH','MATH'));verify_source_pins()
  if domain not in self._stores:self._stores[domain]=open_subject(domain)
  im,rr,pins=self._stores[domain]
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) for c in im.connections.values()))
  need((rp.MATH_KEY if domain=='ZH' else rp.H) not in im.connections)
  return im,copy.deepcopy(rr),copy.deepcopy(pins)
 def close(self):
  for im,_,_ in self._stores.values():im.close()
  self._stores.clear();self._closed=True

def evaluate(x,session):
 try:
  need(type(x)is dict)
  op=x.get('operation');fields={'F02':('units','courses','projects','edges'), 'F04':('activity','events','artifact'), 'F05':('resource','context'), 'F06':('events','budget')}.get(op);need(fields is not None)
  stop=env(x,fields)
  if stop:return stop
  if op=='F02':
   # Fixed graph validates actual membership, duplicate use and no invented required relation.
   need(type(x['units'])is dict and dig(x['units'])==dig(F['units']))
   for n,child in (('courses','units'),('projects','courses')):
    need(type(x[n])is dict and set(x[n])==set(F[n]))
    seen=[]
    for k,v in x[n].items():
     need(type(v)is list and v and all(type(i)is str and i in x[child] for i in v) and len(v)==len(set(v)))
     need(set(v)==set(F[n][k]));seen.extend(v)
    need(len(seen)==len(set(seen)) and set(seen)==set(x[child]))
   need(type(x['edges'])is list and len(x['edges'])<=2)
   pairs=set()
   for edge in x['edges']:
    need(type(edge)is list and len(edge)==3 and edge[0] in x['units'] and edge[1] in x['units'] and edge[0]!=edge[1] and edge[2]=='RECOMMENDED_ORDER')
    k=tuple(edge[:2]);need(k not in pairs and tuple(reversed(k)) not in pairs);pairs.add(k)
   pins=[]
   for u,z in sorted(x['units'].items()):
    im,rr,p=session.get(z['task'])
    pins.append(dict(unit=u,task=rr,bindings=p))
   return dict(status='FINITE_COURSE_PROJECT_GRAPH',units=sorted(x['units']),courses=sorted(x['courses']),projects=sorted(x['projects']),task_bindings=pins,recommended_edges=copy.deepcopy(x['edges']),necessary_edges=[],mastery='UNKNOWN',authority='UNBOUND')
  if op=='F05':
   verify_source_pins()
   # Actual resource observation: read exact permitted local artifact, not arbitrary user path.
   z=x['resource'];exact(z,('id','sha256'))
   need(z['id']=='FIXTURE-TEXT' and z['sha256']==FP)
   raw=(H/'activities.json').read_bytes();need(hashlib.sha256(raw).hexdigest()==FP);v=json.loads(raw);need(v['version']=='RESEARCH-FIXTURE-1')
   ctx=x['context'];exact(ctx,F['development_condition_keys'])
   need(ctx['preferred_text_language'] in ('ZH','EN',None) and ctx['requested_support'] in ('LARGER_TEXT','NONE',None))
   return dict(status='RESOURCE_OBSERVED_CONTEXT_SEPARATE',resource=dict(id=z['id'],readable=True,bytes=len(raw),sha256=FP,scope='LOCAL_ORIGINAL_FIXTURE_ONLY'),context={k:dict(status='SYNTHETIC_SELF_REPORT' if val is not None else 'UNKNOWN',value=val) for k,val in ctx.items()},development='UNKNOWN',accessibility='NOT_CERTIFIED',mastery='UNKNOWN',authority='UNBOUND')
  if op=='F04':
   act=x['activity'];es=x['events'];need(type(es)is list and len(es)<=3)
   need(all(type(e)is dict and int_range(e.get('time'),0,86400) for e in es))
   need(len({e['id'] for e in es})==len(es) and all(es[i]['time']<es[i+1]['time'] for i in range(len(es)-1)))
   domain='ZH' if act=='ROLE_PLAY' else 'MATH'
   im,rr,p=session.get(domain)
   if act=='EXPERIMENT':
    need(x['artifact'] is None and len(es)==3)
    for i,(e,pb) in enumerate(zip(es,F['experiment']['problems'])):
     event(e,domain,pb,e['response'],False,'PREDICT_'+str(i+1))
    a=[score(im,rr,domain,e) for e in es]
    # Execute all comparisons; actual numerical outcomes separate from submitted predictions.
    return dict(status='FINITE_EXPERIMENT',changed_variable='RIGHT_FRACTION_VALUE_FIRST_TWO',outcomes=a,bindings=p,actual_learning='UNKNOWN',authority='UNBOUND')
   if act=='ROLE_PLAY':
    need(x['artifact'] is None and len(es)==1);e=es[0];pb=dict(request_function_verified=True,prior_proposition=True,requested_hour=9,actual_hour=F['role_prompt']['verified_actual_hour'])
    event(e,domain,pb,e['response'],False,'ROLE_REPLY')
    return dict(status='FINITE_ROLE_PLAY',role=F['role_prompt']['role'],observation=score(im,rr,domain,e),bindings=p,actual_interaction='SYNTHETIC_ONLY',authority='UNBOUND')
   if act=='CREATION':
    need(not es);a=x['artifact'];exact(a,('actor','generated','problems'));need(a['actor']=='SYNTHETIC-MATH' and a['generated'] is False and type(a['problems'])is list and len(a['problems'])==2 and dig(a['problems'][0])!=dig(a['problems'][1]))
    # Evaluate submitted product with independent raw exact fraction keys, not free-text generation or learner mastery.
    products=[]
    for i,(pb,expected) in enumerate(zip(a['problems'],('LESS','EQUAL'))):
     key=rp.math_key(pb);need(key is not None)
     products.append(dict(problem=pb,constraint=expected,actual_key=key,met=key==expected,product_sha256=dig(pb)))
    return dict(status='FINITE_CREATIVE_PRODUCT_CHECK',products=products,criteria_met=sum(z['met'] for z in products),bindings=p,learner_evidence='NOT_ESTABLISHED',authority='UNBOUND')
   return 'HOLD'
  if op=='F06':
   es=x['events'];need(type(es)is list and len(es)==4 and int_range(x['budget'],0,86400))
   if x['budget']<4:return 'STOP_BUDGET'
   domain='MATH';stages=['initial','cue_same_item','reduced_complexity','independent_retest']
   need(all(type(e)is dict and int_range(e.get('time'),0,86400) for e in es))
   need(len({e['id'] for e in es})==4 and all(es[i]['time']<es[i+1]['time'] for i in range(3)))
   for stage,e in zip(stages,es):
    event(e,domain,F['contrasts'][stage],e['response'],stage=='cue_same_item',stage)
   im,rr,p=session.get(domain)
   a=[score(im,rr,domain,e) for e in es]
   correct=[r['key']==e['response'] for r,e in zip(a,es)]
   # Three observable contrasts, not proven causes. Only explicit supported candidate for further review.
   candidates=[]
   if not correct[0] and correct[1]:candidates.append('CUE_RESPONSIVE_PATTERN')
   if not correct[0] and correct[2]:candidates.append('SIMPLER_ITEM_CORRECT_PATTERN')
   if not correct[0] and not correct[2] and not correct[3]:candidates.append('PERSISTENT_ERROR_PATTERN')
   # Observable arithmetic proxy only: distinct item with smaller largest cross product, not measured cognitive load.
   def proxy(p):return max(p[0]*p[3],p[2]*p[1])
   workload=dict(initial_max_cross_product=proxy(es[0]['problem']),comparison_max_cross_product=proxy(es[2]['problem']),scope='ARITHMETIC_MAGNITUDE_PROXY_NOT_COGNITIVE_LOAD')
   return dict(status='CONTRAST_OBSERVATIONS_ONLY',cue=copy.deepcopy(F['cue']),workload_proxy=workload,observations=a,patterns=candidates,hypotheses=['SKILL_BOTTLENECK','RETRIEVAL_DIFFICULTY','COGNITIVE_LOAD','OTHER_TASK_OR_CONTEXT'],cause='UNKNOWN',next='REQUEST_DISCRIMINATING_OBSERVATION',remaining_budget=x['budget']-4,budget_unit='FIXTURE_EVENT_UNITS_NOT_SECONDS',bindings=p,mastery='UNKNOWN',authority='UNBOUND')
 except (ValueError,TypeError,KeyError,IndexError,Reject,AttributeError):return 'HOLD'
 return 'HOLD'
