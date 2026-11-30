"""Fixed synthetic P05–P08 candidate operations; not approval or real learner state."""
import copy,importlib.util,json
from pathlib import Path
from fractions import Fraction
from .candidate_admission import strict_json,fields,same,sha
from .restricted_admission import dig
from .v00_prototype import load_record
from .importer import ManifestPin

COMMON='actor binding_sha256 budget_seconds choice construct_ref domain goal_confirmed observation_ref operation permission real_authority resource score_version session task_ref task_sql_sha256 task_version'
EXTRA={
 'P05':'assistance available_at costs event_unit half_life item last_item last_observed model model_unit now phase prediction_target prior_observation requested target_problem target_variant',
 'P06':'diagnostic feedback initial initial_cost retest retest_cost',
 'P06_RAW':'answer_exposed costs diagnostic_observation diagnostic_pin events fact_bindings feedback_event feedback_pin feedback_target fixture_authority hypotheses pins',
 'P07':'challenge gap preference progress rest_requested support_requested',
 'P08':'available_items calibration clarification_choice classification_risk_ok content_complete cost_seconds item_cap items_used missing_condition model precision_met requested_construct'}
EFFECTS=dict(budget_delta_seconds=0,event_writes=0,external_actions=0,foreign_subject_opens=0,private_exports=0,projection_writes=0,speech_device_writes=0)
BIND_PIN='76d11a58ae7c6c389f96a193f06c7ee670823559ae156c377d086399271d6251'
TRUST_PIN='5e0764913ab34d860f9940dda84d0b893f64c20fd1e6b7de8c817e85f689e1d4'
def integer(v):return type(v)is int and v>=0
def cost(x,names):
 return sum(x.values()) if fields(x,names) and all(integer(v) for v in x.values()) else None
def result(op,domain,status='HOLD',reason='REQUEST',binding=None,details=None):
 return copy.deepcopy(dict(operation=op,domain=domain,status=status,reason=reason,binding=binding,details=details,mastery='UNKNOWN',real_authority='UNBOUND',active_premise='NOT_GRANTED',release='NOT_GRANTED',actual_delivery='NOT_PERFORMED',effects=EFFECTS))
def score(domain,problem,response):
 if domain=='ZH':
  if not fields(problem,'actual_hour prior_proposition request_function_verified requested_hour') or not all(integer(problem[k]) and problem[k]<=23 for k in ('actual_hour','requested_hour')) or problem['prior_proposition'] is not True or problem['request_function_verified'] is not True:return None,'PROBLEM'
  key='CONFIRM' if problem['actual_hour']==problem['requested_hour'] else 'DISCONFIRM'
  allowed=('CONFIRM','DISCONFIRM')
 else:
  if type(problem)is not list or len(problem)!=4 or not all(integer(v) and v<=100 for v in problem) or not problem[1] or not problem[3]:return None,'PROBLEM'
  a,b,c,d=problem;delta=a*d-c*b;key='LESS' if delta<0 else 'GREATER' if delta>0 else 'EQUAL';allowed=('LESS','GREATER','EQUAL')
 if response not in allowed:return None,'MISSING_OR_INVALID_RESPONSE'
 return int(response==key),None
class CandidateComposition:
 def __init__(self,root,trust_bytes):
  self._root=Path(root)
  d=self._root/'docs/implementation';raw=(d/'g03-p05-p08/bindings.json').read_bytes()
  if sha(raw)!=BIND_PIN or sha(trust_bytes)!=TRUST_PIN:raise ValueError('trusted pin')
  self._bindings=strict_json(raw);self._trust=strict_json(trust_bytes)
  self._comps={z['owner']:z for z in self._bindings['compositions']}
  self._subjects=self._bindings['subjects'];self._imports={}
  p=d/'v01-current-projection/replay.py'
  sp=importlib.util.spec_from_file_location('candidate_p058_subject_replay',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);self._rp=m
  self._catalog={(z['package_id'],z['version']):ManifestPin(z['path'],z['sha256']) for z in json.loads((d/'v01-current-projection/catalog.json').read_text())['entries']}
  e=self._root/'knowledge/v0.1.0/foundation-r3/relation-types.json';self._extension=ManifestPin(e.relative_to(self._root).as_posix(),sha(e.read_bytes()))
 def close(self):
  for im in self._imports.values():im.close()
  self._imports.clear()
 def _verify(self,domain):
  b=self._subjects[domain];rp=self._rp
  if domain not in self._imports:
   im=rp.SubjectImporter(self._root,mode='research',catalog=self._catalog,extension=self._extension)
   try:
    k=(b['task_ref']['package_id'],b['task_ref']['version'])
    for kk in (rp.P,k):im._load(kk,set())
    for kk,ls in {kk:im._validate_refs(kk) for kk in im.packages}.items():im._materialize(kk,ls)
    if (rp.MATH_KEY if domain=='ZH' else rp.H) in im.connections:raise ValueError('foreign')
    if not all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(v[2] for v in c.execute('PRAGMA database_list')) for c in im.connections.values()):raise ValueError('memory')
   except Exception:im.close();raise
   self._imports[domain]=im
  im=self._imports[domain]
  for ref,pin in [('task_ref','task_sql_sha256'),('construct_ref','construct_sql_sha256'),('observation_ref','observation_sql_sha256')]:
   if dig(load_record(im,b[ref]))!=b[pin]:raise ValueError('SQL binding')
 def evaluate(self,request):
  if type(request) in (str,bytes):
   try:request=strict_json(request)
   except (ValueError,TypeError,UnicodeError,RecursionError):return result(None,None)
  if type(request)is not dict:return result(None,None)
  x=request;o=x.get('operation');d=x.get('domain')
  op=o if type(o)is str and o in EXTRA else None;domain=d if d in ('ZH','MATH') else None
  if op is None or not fields(x,COMMON+' '+EXTRA[op]):return result(op,domain)
  if domain is None:return result(op,None,reason='DOMAIN')
  b=self._subjects[domain];expected={k:b[k] for k in ('task_ref','task_sql_sha256','construct_ref','observation_ref','task_version','score_version') if k in b}
  # Historical binding calls the version scoring_version.
  expected['score_version']=b['scoring_version'];expected.update(binding_sha256=BIND_PIN,actor='SYNTHETIC-'+domain,session='FIXTURE-'+domain)
  if not all(same(x[k],v) for k,v in expected.items()):return result(op,domain,reason='IDENTITY_OR_VERSION')
  binding={k:v for k,v in expected.items() if k not in ('actor','session')};binding['composition_ref']=self._comps['P06' if op=='P06_RAW' else op]['ref']
  def out(status='HOLD',reason='REQUEST',details=None):return result(op,domain,status,reason,binding,details)
  if not integer(x['budget_seconds']):return result(op,domain,reason='BUDGET_TYPE')
  if x['choice'] in ('EXIT','DECLINE'):return out('STOP',x['choice'])
  if x['choice']=='PAUSE':return out('PAUSED','PAUSE')
  if x['choice']!='CONTINUE':return out(reason='REQUEST')
  if x['permission']!='SYNTHETIC_STIPULATED' or x['real_authority']!='UNBOUND':return out('REFUSE','AUTHORITY')
  if x['goal_confirmed'] is not True:return out(reason='GOAL_UNCONFIRMED')
  if x['resource']!='TEXT_AVAILABLE':return out(reason='RESOURCE_UNAVAILABLE')
  try:
   self._verify(domain)
   return {'P05':self._schedule,'P06':self._labels,'P06_RAW':self._raw,'P07':self._voluntary,'P08':self._decision}[op](x,out)
  except (TypeError,ValueError,KeyError,IndexError,RecursionError,OverflowError):return out(reason='REQUEST')
 def _schedule(self,x,out):
  d=x['domain'];p=self._trust['prior_observation'][d];c=cost(x['costs'],'retrieve discriminator feedback retest')
  if c is None:return out(reason='COST_UNKNOWN')
  if c>x['budget_seconds']:return out('DEFER','BUDGET_EXCEEDED')
  if x['prediction_target']!='ITEM_RECALL_ONLY' or x['requested'] not in ('RETRIEVE','FIRST_STUDY'):return out(reason='UNSUPPORTED_TARGET')
  if x['model']!='K10.HLR.FIXED' or x['model_unit']!='DAY' or x['event_unit']!='DAY' or not integer(x['half_life']) or x['half_life']==0:return out(reason='MODEL_OR_UNIT')
  if x['phase']=='FIRST_STUDY':
   if x['requested']!='FIRST_STUDY' or any(x[k] is not None for k in ('last_item','last_observed','available_at','prior_observation')) or x['item']!='ITEM-A' or x['target_variant']!='V1' or not same(x['target_problem'],p['problem']) or x['assistance'] is not False or not integer(x['now']):return out(reason='FIRST_STUDY_BINDING')
   return out('SUGGEST_FIRST_STUDY','NO_HISTORY',dict(item=x['item'],variant=x['target_variant'],lag_days=None,probability=None,planned_cost_seconds=c,retention='NOT_MEASURED',transfer='NOT_ESTABLISHED'))
  if x['phase']!='DELAYED_SAME_ITEM' or x['requested']!='RETRIEVE':return out(reason='UNSUPPORTED_TARGET')
  if x['item']!='ITEM-A' or x['last_item']!=x['item'] or x['target_variant']!='V1' or not same(x['target_problem'],p['problem']) or x['assistance'] is not False:return out(reason='OBSERVATION_OR_ITEM')
  if not same(x['prior_observation'],p) or not all(integer(x[k]) for k in ('now','last_observed','available_at')) or x['last_observed']!=p['observed_at'] or x['available_at']!=p['available_at'] or not x['last_observed']<=x['available_at']<=x['now']:return out(reason='OBSERVATION_OR_TIME')
  if score(d,p['problem'],p['response'])!=(1,None):return out(reason='OBSERVATION_OR_TIME')
  lag=x['now']-x['last_observed'];n,rem=divmod(lag,x['half_life'])
  if rem or n>32:return out(reason='MODEL_OUTSIDE_FIXED_FIXTURE')
  return out('SUGGEST_RETRIEVAL','FIXED_ITEM_RECALL_MODEL',dict(item=x['item'],variant=x['target_variant'],lag_days=lag,probability=str(Fraction(1,2**n)),planned_cost_seconds=c,retention='NOT_MEASURED',transfer='NOT_ESTABLISHED',observation_id=p['id'],observation_sha256=p['sha256']))
 def _labels(self,x,out):
  a,b=x['initial'],x['retest'];g=x['diagnostic'];f=x['feedback']
  if not fields(a,'id at variant response hint_used generated') or not fields(b,'id at variant response hint_used generated construct_ref') or not fields(g,'hypotheses discriminator supported') or not fields(f,'target answer_exposed cost'):return out(reason='REQUEST')
  if a['response'] not in ('WRONG','CORRECT') or b['response'] not in ('WRONG','CORRECT'):return out(reason='MISSING_OR_INVALID_LABEL')
  if not all(e['hint_used'] is False and e['generated'] is False for e in (a,b)):return out(reason='INDEPENDENCE')
  if a['id']!='E1' or b['id']!='E2' or a['variant']!='V1' or b['variant']!='V2' or not integer(a['at']) or not integer(b['at']) or a['at']>=b['at'] or not same(b['construct_ref'],x['construct_ref']):return out(reason='EVENT_OR_VARIANT')
  if g['hypotheses']!=['RULE','INSTRUCTION'] or (g['discriminator'],g['supported']) not in ((None,None),('FIXTURE_RULE_CHECK','RULE')):return out(reason='DIAGNOSTIC')
  if f['target']!='RULE' or f['answer_exposed'] is not False:return out(reason='FEEDBACK')
  c=cost(dict(initial=x['initial_cost'],feedback=f['cost'],retest=x['retest_cost']),'initial feedback retest')
  if c is None:return out(reason='COST_UNKNOWN')
  if c>x['budget_seconds']:return out('DEFER','BUDGET_EXCEEDED')
  dt=dict(hypotheses=g['hypotheses'],planned_cost_seconds=c,routing_only=True,scores=None,unique_cause='NOT_ESTABLISHED')
  if a['response']=='CORRECT':return out('ROUTING_ONLY_NO_REMEDY','STIPULATED_CORRECT_LABEL',dt)
  if g['supported'] is None:return out('ROUTING_ONLY_REQUEST_DISCRIMINATOR','COMPETING_EXPLANATIONS',dt)
  return out('ROUTING_ONLY_SUGGEST_FEEDBACK_RETEST','STIPULATED_DISCRIMINATOR',dict(dt,candidate_hypothesis='RULE'))
 def _raw(self,x,out):
  d=x['domain'];t=self._trust['diagnostic_and_feedback'][d]
  if x['fixture_authority']!='SYNTHETIC_STIPULATED':return out('REFUSE','AUTHORITY')
  if not same(x['fact_bindings'],t['fact_bindings']):return out(reason='SOURCE_BINDING')
  if x['answer_exposed'] is not False:return out(reason='ANSWER_EXPOSURE')
  c=cost(x['costs'],'initial discriminator feedback retest')
  if c is None:return out(reason='COST_UNKNOWN')
  if c>x['budget_seconds']:return out('DEFER','BUDGET_EXCEEDED')
  events=x['events']
  if type(events)is not list or len(events)!=2 or any(not fields(e,'actor clock construct_ref domain family generated hint_used id observation_ref observed_at phase problem recorded_at response response_status scoring_version session sha256 subject task_ref task_version') for e in events):return out(reason='REQUEST')
  a,b=events
  if a['id']==b['id'] or not same(x['pins'],{e['id']:e['sha256'] for e in events}) or any(e['sha256']!=dig({k:v for k,v in e.items() if k!='sha256'}) for e in events):return out(reason='EVENT_PIN_OR_REPLAY')
  for e,phase,suffix in [(a,'IMMEDIATE','INITIAL'),(b,'DELAYED','RETEST')]:
   match=dict(domain=d,subject=x['actor'],actor=x['actor'],session=x['session'],clock='FIXTURE-UTC',task_version=x['task_version'],scoring_version=x['score_version'],family='TRAINED_FIXTURE',phase=phase,id='NEW.'+d+'.'+suffix,task_ref=x['task_ref'],construct_ref=x['construct_ref'],observation_ref=x['observation_ref'])
   if not all(same(e[k],v) for k,v in match.items()):return out(reason='EVENT_IDENTITY_OR_VERSION')
   if not integer(e['observed_at']) or not integer(e['recorded_at']) or e['recorded_at']<e['observed_at']:return out(reason='EVENT_TIME')
   if e['hint_used'] is not False or e['generated'] is not False:return out(reason='INDEPENDENCE')
   if e['response_status']!='OBSERVED':return out(reason='MISSING_OR_INVALID_RESPONSE')
  if b['observed_at']<=a['recorded_at'] or same(a['problem'],b['problem']):return out(reason='EVENT_ORDER_OR_VARIANT')
  scores=[]
  for e in events:
   v,reason=score(d,e['problem'],e['response'])
   if reason:return out(reason=reason)
   scores.append(dict(id=e['id'],sha256=e['sha256'],score=v,category='INDEPENDENT_TASK_ONLY' if v else 'ERROR'))
  if x['hypotheses']!=['RULE','INSTRUCTION']:return out(reason='DIAGNOSTIC')
  dt=dict(initial=scores[0],retest=None,hypotheses=x['hypotheses'],candidate_hypothesis=None,feedback=None,unique_cause='NOT_ESTABLISHED',learning_effect='NOT_ESTABLISHED',transfer='NOT_ESTABLISHED',planned_cost_seconds=c)
  dg=x['diagnostic_observation'];f=x['feedback_event']
  if dg is None:
   if any(x[k] is not None for k in ('diagnostic_pin','feedback_event','feedback_pin','feedback_target')):return out(reason='DIAGNOSTIC')
   if scores[0]['score']==1:return out('RAW_INITIAL_ONLY','INITIAL_CORRECT',dt)
   return out('RAW_REQUEST_DISCRIMINATOR','COMPETING_EXPLANATIONS',dt)
  if not same(dg,t['diagnostic_observation']) or x['diagnostic_pin']!=t['diagnostic_pin'] or dig(dg)!=x['diagnostic_pin'] or not a['recorded_at']<dg['observed_at']<=dg['recorded_at']:return out(reason='DIAGNOSTIC')
  if not same(f,t['feedback_event']) or x['feedback_pin']!=t['feedback_pin'] or dig(f)!=x['feedback_pin'] or x['feedback_target']!='RULE' or not dg['recorded_at']<f['at']<b['observed_at']:return out(reason='FEEDBACK')
  # Validate even unused optional evidence before returning a positive initial score.
  if scores[0]['score']==1:return out('RAW_INITIAL_ONLY','INITIAL_CORRECT',dt)
  dt.update(retest=scores[1],candidate_hypothesis='RULE',diagnostic=dict(id=dg['id'],sha256=x['diagnostic_pin'],scope='STIPULATED_INSTRUCTION_OPERATION_ONLY'),feedback=dict(id=f['id'],sha256=x['feedback_pin'],kind=f['kind'],target=f['target']))
  return out('RAW_FEEDBACK_RETEST_CANDIDATE','DISTINCT_DELAYED_TASK',dt)
 def _voluntary(self,x,out):
  p=x['progress']
  if not fields(p,'completed planned') or not integer(p['completed']) or not integer(p['planned']) or not 0<=p['completed']<=p['planned'] or p['planned']==0:return out(reason='PROGRESS')
  if not same(x['gap'],dict(status='UNKNOWN',evidence=None)):return out(reason='GAP_UNSUPPORTED')
  if x['preference']!='SHORT_SESSION':return out(reason='PREFERENCE_UNKNOWN')
  if x['challenge']!='ADJUST_REQUESTED':return out(reason='UNSUPPORTED_CHALLENGE')
  if type(x['rest_requested'])is not bool or type(x['support_requested'])is not bool:return out(reason='REQUEST')
  dt=dict(ability='UNKNOWN',cost_seconds=0,difficulty_change='NOT_ESTABLISHED',preference=x['preference'],progress=p,target_gap='UNKNOWN')
  if x['rest_requested']:return out('SUGGEST_REST','REST_REQUESTED',dt)
  if x['support_requested']:return out('SUGGEST_SUPPORT','SUPPORT_REQUESTED',dt)
  if x['budget_seconds']==0:return out('DEFER','BUDGET_EXCEEDED')
  return out('SUGGEST_SHORT_SESSION','EXPLICIT_PREFERENCE',dt)
 def _decision(self,x,out):
  if x['model']!='FIXED_FIXTURE_BINARY' or not same(x['requested_construct'],x['construct_ref']):return out(reason='MODEL_OR_CONSTRUCT')
  if not same(x['calibration'],dict(p=['1/4','3/4'],y=[0,1],same_target=True)):return out(reason='CALIBRATION_INPUT')
  if not all(integer(x[k]) for k in ('available_items','items_used','item_cap','cost_seconds')) or not 0<=x['items_used']<=x['item_cap'] or x['item_cap']==0:return out(reason='REQUEST')
  criteria=dict(content=x['content_complete'],precision=x['precision_met'],risk=x['classification_risk_ok'])
  if not all(v is None or type(v)is bool for v in criteria.values()) or x['missing_condition'] not in (None,'TASK_AVAILABILITY','CRITERION') or x['clarification_choice'] not in ('ANSWER','DECLINE'):return out(reason='REQUEST')
  c=x['calibration'];brier=sum((Fraction(p)-y)**2 for p,y in zip(c['p'],c['y']))/len(c['p'])
  dt=dict(brier=str(brier),calibration='FIXED_BINARY_CONTROL_ONLY',criteria=criteria,learner_calibration='NOT_ESTABLISHED',planned_cost_seconds=x['cost_seconds'])
  if x['items_used']==x['item_cap']:return out('STOP_LIMIT','ITEM_CAP',dt)
  if x['cost_seconds']>x['budget_seconds']:return out('STOP_LIMIT','TIME_BUDGET',dt)
  if x['missing_condition'] is not None or None in criteria.values():return out('HOLD_DECLINED' if x['clarification_choice']=='DECLINE' else 'CLARIFY','MISSING_CONDITION',dict(dt,clarification=x['missing_condition'] or 'CRITERION'))
  if not x['available_items']:return out('STOP_LIMIT','NO_ITEM',dt)
  if all(criteria.values()):return out('STOP_CRITERIA_MET','STIPULATED_ALL_CRITERIA',dt)
  if not criteria['risk']:return out('SUGGEST_MORE_EVIDENCE','CLASSIFICATION_RISK',dt)
  if not criteria['content']:return out('SUGGEST_CONTENT_TASK','CONTENT_INCOMPLETE',dt)
  return out('SUGGEST_MORE_EVIDENCE','PRECISION_NOT_MET',dt)
class CandidateSession:
 """Private synthetic-only in-memory state. No real learner store."""
 def __init__(self,engine,initial):
  if not fields(initial,'actor clock domain next paused raw_evidence remaining_seconds schedule seen session terminal') or initial['domain'] not in ('ZH','MATH') or initial['actor']!='SYNTHETIC-'+initial['domain'] or initial['session']!='FIXTURE-'+initial['domain'] or not integer(initial['remaining_seconds']) or not same({k:initial[k] for k in ('clock','next','paused','raw_evidence','schedule','seen','terminal')},dict(clock=None,next='P05',paused=False,raw_evidence=None,schedule=None,seen={},terminal=False)):raise ValueError('invalid synthetic initialization')
  self._engine=engine;self._state=copy.deepcopy(initial)
 def step(self,c):
  s=self._state;before=copy.deepcopy(s)
  try:c=copy.deepcopy(c);dig(c)
  except (ValueError,TypeError,RecursionError):c=None
  def done(status,r=None,commit=False):
   if commit:s['seen'][c['id']]=dig(c);s['clock']=c['at']
   e=dict(external_actions=0,foreign_subject_opens=0,private_exports=0,projection_writes=0,simulated_budget_delta_seconds=s['remaining_seconds']-before['remaining_seconds'],simulated_ledger_additions=len(s['seen'])-len(before['seen']),speech_device_writes=0)
   return copy.deepcopy(dict(status=status,result=r,state=s,effects=e))
  if not fields(c,'domain actor session id at action request') or not integer(c['at']) or type(c['id'])is not str or not c['id'].startswith('SEQ.') or c['action'] not in ('EVALUATE','RESUME','EXIT') or (type(c['request'])is not dict if c['action']=='EVALUATE' else c['request'] is not None):return done('HOLD_REQUEST')
  if any(c[k]!=s[k] for k in ('domain','actor','session')):return done('HOLD_FOREIGN')
  if c['id'] in s['seen']:return done('DUPLICATE_NO_CHANGE' if dig(c)==s['seen'][c['id']] else 'HOLD_EVENT_CONFLICT')
  if s['terminal']:return done('HOLD_TERMINAL')
  if s['clock'] is not None and c['at']<s['clock']:return done('HOLD_CLOCK')
  if c['action']=='EXIT':s['terminal']=True;return done('STOP_EXIT',commit=True)
  if c['action']=='RESUME':
   if not s['paused']:return done('HOLD_STAGE')
   s['paused']=False;return done('RESUMED',commit=True)
  if s['paused']:return done('HOLD_PAUSED')
  x=c['request'];op=x.get('operation')
  if any(x.get(k)!=s[k] for k in ('domain','actor','session')):return done('HOLD_FOREIGN')
  if op!=s['next']:return done('HOLD_STAGE')
  if not same(x.get('budget_seconds'),s['remaining_seconds']):return done('HOLD_BUDGET_BINDING')
  if op=='P06_RAW':
   es=x.get('events')
   if type(es)is not list or len(es)!=2 or any(type(e)is not dict or not integer(e.get('observed_at')) or not integer(e.get('recorded_at')) for e in es):return done('HOLD_REQUEST')
   if es[0]['observed_at']<=s['clock'] or es[1]['recorded_at']>c['at']:return done('HOLD_EVENT_CLOCK')
   if not same(es[0].get('problem'),s['schedule']['problem']):return done('HOLD_SCHEDULE_BINDING')
  if op=='P07':
   if type(x.get('progress')) is not dict or not same(x['progress'].get('completed'),len(s['raw_evidence']['observations'])):return done('HOLD_PROGRESS_BINDING')
  r=self._engine.evaluate(x);status=r['status'];d=r['details']
  if status=='STOP':s['terminal']=True;return done('STOP_EXIT' if r['reason']=='EXIT' else 'STOP_DECLINE',r,True)
  if status=='PAUSED':s['paused']=True;return done('PAUSED',r,True)
  if op=='P05' and status=='SUGGEST_RETRIEVAL':
   s['schedule']=dict(anchor_utc=c['at'],item=d['item'],model_day=x['now'],planned_cost_seconds=d['planned_cost_seconds'],problem=x['target_problem'],task_ref=x['task_ref'],variant=d['variant']);s['next']='P06_RAW'
   return done('SCHEDULE_CANDIDATE',r,True)
  if op=='P06_RAW' and status=='RAW_FEEDBACK_RETEST_CANDIDATE':
   if d['planned_cost_seconds']!=s['schedule']['planned_cost_seconds']:return done('HOLD_PLAN_COST',r)
   s['remaining_seconds']-=d['planned_cost_seconds'];s['raw_evidence']=dict(task_ref=x['task_ref'],diagnostic=d['diagnostic'],feedback=d['feedback'],observations=[d['initial'],d['retest']]);s['next']='P07'
   return done('RAW_CHAIN_RECORDED_SYNTHETIC',r,True)
  if op=='P07' and status in ('SUGGEST_SHORT_SESSION','SUGGEST_REST','SUGGEST_SUPPORT'):s['next']='P08';return done('VOLUNTARY_CANDIDATE',r,True)
  if op=='P08' and status in ('STOP_CRITERIA_MET','STOP_LIMIT','SUGGEST_MORE_EVIDENCE','SUGGEST_CONTENT_TASK'):s['terminal']=True;return done('FINITE_DECISION_END',r,True)
  return done('NO_ADVANCE',r)
