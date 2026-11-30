"""Bounded HSK confirmation metadata consumption, with actual F01 composition.
Only a trusted projection port is available to the evaluator."""
import copy,json,hashlib
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def eq(a,b):
 try:return canon(a)==canon(b)
 except (ValueError,TypeError):return False
BINDING='ba30820f947626a42f67421175dd9fb7b6ed028a19f08f07d7e3973f9d6f04a6'
COMMON=set('binding_sha256 consent consumer edge_path exit goal mode operation purpose route_id'.split())
EXTRA={'F01_GOAL':set(),'A01_GOAL_OBJECT':{'object'},'A05_RETENTION':{'clock','events','observation','scoring_version'}}
EVENT=set('actor assisted clock_id construct generated id independent instance novelty_verified observation observed_at phase problem recorded_at response scoring_version session task task_version'.split())
PHASES=('IMMEDIATE','DELAYED','NOVEL')
def shape(x,keys):return type(x)is dict and set(x)==set(keys)
def token(x):return type(x)is str and bool(x) and x.strip()==x
def integer(x,a,b):return type(x)is int and a<=x<=b
def envelope(reason,status='HOLD',result=None,trace=None):
 return copy.deepcopy(dict(status=status,reason=reason,result=result,trace=trace or [],effects=[],authority='UNBOUND',active_premise='NOT_GRANTED',release='NOT_GRANTED',level='UNKNOWN',mastery='UNKNOWN',general_transfer='UNKNOWN',necessary_prerequisites='NOT_ESTABLISHED',source_status='HOLD'))
def preflight(q,b,port):
 if type(q)is not dict or type(q.get('operation'))is not str or q['operation'] not in EXTRA :return 'SHAPE'
 if type(q.get('exit'))is not bool or type(q.get('consent'))is not bool:return 'CONTROL'
 if q['exit']:return 'VOLUNTARY_EXIT'
 if not q['consent']:return 'NO_CONSENT'
 if q.get('mode')!='RESTRICTED_RESEARCH':return 'MODE'
 if q.get('purpose')=='STANDARD_NORMATIVE_REQUIRED':return 'NORMATIVE_SOURCE_HELD'
 if q.get('purpose')!='METADATA_ONLY':return 'PURPOSE'
 op=q['operation']
 if not shape(q,COMMON|EXTRA[op]) or not shape(q['goal'],{'construct','goal','task','task_version','target_explicit'}):return 'SHAPE'
 if op=='A05_RETENTION' and not shape(q['clock'],{'basis','id','now','unit'}):return 'SHAPE'
 if q['route_id']!={'F01_GOAL':'SC89.F01','A01_GOAL_OBJECT':'SC89.A01','A05_RETENTION':'SC89.A05'}[op]:return 'ROUTE'
 try:valid=dig(b)==BINDING
 except (ValueError,TypeError):valid=False
 if not valid or q['binding_sha256']!=BINDING or port.binding_digest()!=BINDING:return 'BINDING'
 route=b['routes'][op];rec=b['records'];ref=lambda id:rec[id]['ref']
 if not eq(q['consumer'],ref(route['consumer'])) or not eq(q['edge_path'],[b['edges'][id] for id in route['path']]):return 'PATH'
 g=q['goal']
 if not eq(g,dict(construct=ref('H06.CONFIRM.SKILL'),goal='CONFIRMATION',task=ref('H06.CONFIRM.TASK'),task_version=b['task_version'],target_explicit=True)):return 'GOAL'
 if op=='A01_GOAL_OBJECT' and not eq(q['object'],ref('H06.CONFIRM.OBJECT')):return 'OBJECT'
 if op!='A05_RETENTION':return None
 if not eq(q['observation'],ref('H06.CONFIRM.OBS')) or q['scoring_version']!=b['scoring_version']:return 'OBSERVATION'
 if not eq(q['clock'],b['clock']) :return 'CLOCK'
 es=q['events']
 if type(es)is not list or len(es)>3:return 'EVENT_SEQUENCE'
 if any(type(e)is not dict or not shape(e,EVENT) for e in es):return 'EVENT_SHAPE'
 if any(e['phase']!=PHASES[i] for i,e in enumerate(es)):return 'EVENT_SEQUENCE'
 ids=set();instances=set();last=-1
 for i,e in enumerate(es):
  if not shape(e,EVENT) or not shape(e['problem'],{'actual_hour','requested_hour','prior_proposition','request_function_verified'}):return 'EVENT_SHAPE'
  if not token(e['id']) or not token(e['instance']) or e['id'] in ids or e['instance'] in instances:return 'EVENT_ID'
  ids.add(e['id']);instances.add(e['instance'])
  if not all(eq(e[k],v) for k,v in dict(task=g['task'],construct=g['construct'],observation=q['observation'],actor='SYNTHETIC-ZH',session='SC89-SESSION',task_version=b['task_version'],scoring_version=b['scoring_version'],clock_id=b['clock']['id']).items()):return 'EVENT_BINDING'
  if e['independent'] is not True or e['assisted'] is not False or e['generated'] is not False:return 'EVENT_INDEPENDENCE'
  now=b['clock']['now']
  if not integer(e['observed_at'],0,now) or not integer(e['recorded_at'],0,now) or not last<e['observed_at']<=e['recorded_at']:return 'EVENT_TIME'
  last=e['recorded_at']
  if e['novelty_verified'] is not (i==2):return 'NOVELTY'
  p=e['problem']
  if p['prior_proposition'] is not True or p['request_function_verified'] is not True or not integer(p['actual_hour'],0,23) or not integer(p['requested_hour'],0,23) or e['response'] not in ('CONFIRM','DISCONFIRM'):return 'PROPOSITION'
 return None
def f01_goal(g,b,port,trace):
 def read(id):
  z,t=port.read(id);trace.append(t);return z
 trace.append(port.call('F01_GOAL'))
 t=read('H06.CONFIRM.TASK');skill=read('H06.CONFIRM.SKILL');standard=read('H07.GF0025.2021');source=read('SRC.H07-R2-MOE')
 assert eq(t['construct_ref'],g['construct']) and skill['label'] and skill['performance_boundary']
 assert standard['status']=='CANDIDATE' and source['status']==source['rights']=='HOLD'
 return dict(goal={k:v for k,v in g.items() if k!='target_explicit'},standard_metadata=dict(standard=b['records']['H07.GF0025.2021']['ref'],source=b['records']['SRC.H07-R2-MOE']['ref'],standard_status=standard['status'],source_status=source['status'],source_rights=source['rights']))
def evaluate(q,b,port):
 why=preflight(q,b,port)
 if why:return envelope(why,'STOP' if why=='VOLUNTARY_EXIT' else 'REFUSE' if why=='NO_CONSENT' else 'HOLD')
 op=q['operation'];tr=[]
 if op!='F01_GOAL':tr.append(port.call(op))
 result=f01_goal(q['goal'],b,port,tr)
 if op=='A01_GOAL_OBJECT':
  z,t=port.read('H06.CONFIRM.OBJECT');tr.append(t);assert q['goal']['construct'] in z['target_refs'];result['object']=q['object']
 elif op=='A05_RETENTION':
  z,t=port.read('H06.CONFIRM.OBS');tr.append(t);assert eq(z['construct_ref'],q['goal']['construct']) and z['missing']=='UNKNOWN_NOT_ZERO'
  result['observations']={k:dict(event_id=None,score=None,status='UNKNOWN') for k in PHASES}
  for e in q['events']:
   p=e['problem'];score=int(e['response']==('CONFIRM' if p['actual_hour']==p['requested_hour'] else 'DISCONFIRM'))
   result['observations'][e['phase']]=dict(event_id=e['id'],score=score,status='CORRECT' if score else 'INCORRECT')
 return envelope('BOUND_TASK_FACTS_ONLY','RESTRICTED_METADATA_CANDIDATE',result,tr)
