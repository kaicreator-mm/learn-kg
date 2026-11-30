"""Bounded structural companion adapted from the two accepted historical evaluators.
Historical files unchanged; shared presentation, P06/P09 and F08/A05 semantics reused.
Only runtime composition references, never Case/Validation evidence traversal.
"""
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.importer import Reject

class Runtime:
 def __init__(self,source,policy,guard):
  self.source=source;self.policy=policy;self.guard=guard
 def composition(self,im,o):
  c=load_record(im,self.source.dur.ref(o,'CompositionSpec',o+'.COMPOSITION'))
  if c['effect']!='CANDIDATE_DECISION_ONLY':raise ValueError('COMPOSITION_EFFECT')
  for k in ('input_refs','output_refs','claim_refs','condition_refs'):
   for r in c[k]:load_record(im,r)
  return self.source.dig(c)
 def run(self,im,x):
  return shopping(self,im,x) if x['domain']=='SHOP' else evaluate(self,im,x)

def evaluate(ctx,im,x):
 w=ctx.source.w;dur=ctx.source.dur;shop=ctx.source.shop;rp=ctx.source.rp;fa=ctx.source.fa;need=ctx.source.need;dig=ctx.source.dig;canon=ctx.source.canon;presentation=ctx.source.st.presentation;ident=ctx.source.st.ident
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x.get('exit') is False and x.get('permission') is True)
  domain=x['domain'];need(domain in ('SHOP','CONFIRM'))
  ev=x['events'];pins=x['pins']
  need(type(ev)is list and len(ev)==3 and len({e['id'] for e in ev})==3 and set(pins)=={e['id'] for e in ev})
  taskref=shop.ref('H06','TaskSpec','TASK') if domain=='SHOP' else rp.ref(rp.H,'H06','TaskSpec','H06.CONFIRM.TASK')
  task=load_record(im,taskref)
  for rr in task['object_refs']+task['observation_refs']+task['claim_refs']+[task['construct_ref']]:load_record(im,rr)
  goal='SHOPPING_WRITTEN_TRANSACTION' if domain=='SHOP' else 'CONFIRMATION'
  direct,novel=('DIRECT_ROLE','TRANSACTION_RECORDS') if domain=='SHOP' else ('DIRECT_TIME','SCHEDULE_RECORDS')
  obs=[];f08=[];scores=[]
  if domain=='SHOP':
   flow=load_record(im,dur.ref('P06','FlowSpec','P06.FLOW'));need(flow['effect']=='TEMPLATE_ONLY' and flow['unknown_terminal']=='HOLD')
  for stage,e in zip(('IMMEDIATE','DELAYED','TRANSFER'),ev):
   need(e['stage']==stage and e['domain']==domain and e['subject']==e['actor']=='SYNTHETIC-ZH' and e['session']=='G03-STRUCTURE-'+domain)
   need(e['hint'] is False and e['generated'] is False and e['modality']=='TEXT' and e['task_version']=='T1' and e['scoring_version']=='S1')
   need(e['task_ref']==taskref and e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
   need(e['clock']=='G03-FIXTURE-UTC' and type(e['observed_at'])is int and type(e['recorded_at'])is int and 0<e['observed_at']<=e['recorded_at'])
   need(pins[e['id']]==e['sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
   k,key,trace=presentation(im,domain,e['presentation']);need(k==(novel if stage=='TRANSFER' else direct))
   response=e['response']
   if domain=='SHOP':
    need(type(response)is dict and set(response)==set(key) and all(ident(z) for z in response.values()))
    slots={s:int(response[s]==key[s]) for s in key};score=sum(slots.values());correct=score==3
    for stage_id,event_name,values in [('OBSERVE','OBSERVATION_VALID',dict(task_version_match=e['task_version']=='T1',response_valid=set(response)==set(key),support_recorded=type(e['hint']) is bool)),('SCORE','SCORE_RECORDED',dict(scoring_version_match=e['scoring_version']=='S1',denominator_valid=len(slots)==3 and 0<=score<=3))]:
     transition=next(t for t in flow['transitions'] if t['from_step']==stage_id and t['event']==event_name);need(ctx.guard(im,transition['condition_ref'],values))
   else:
    need(response in ('CONFIRM','DISCONFIRM'))
    v=dur.proc(im,'P06',dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=key,response=response,hint_used=False,hypotheses=['RULE','INSTRUCTION']))
    need(isinstance(v,dict));score=v['score'];slots=None;correct=score==1
   obs.append(dict(stage=stage,id=e['id'],learner_identity=dict(kind='LEARNER_SUBJECT',subject_id=e['subject'],identity_version='V1'),time_basis='UTC_EPOCH_SECONDS',time_unit='SECOND',recording_time_basis='UTC_EPOCH_SECONDS',recording_time_unit='SECOND',clock_source_id=e['clock'],recording_clock_source_id=e['clock'],observed_at=e['observed_at'],recorded_at=e['recorded_at'],goal=goal,scoring_version=e['scoring_version'],independent=True,construct_match=True,scoring_version_match=True,family=k,criteria_met=correct,dimension='JOIN_RECORDS_TO_PROPOSITION' if stage=='TRANSFER' else None,new_task_family=stage=='TRANSFER',transfer_dimension_declared=stage=='TRANSFER'))
   f08.append(dict(phase='NOVEL' if stage=='TRANSFER' else stage,task_instance=e['id'],time=e['observed_at'],template=taskref['stable_id'],outcome='CORRECT' if correct else 'INCORRECT',independent=True,construct_match=True,conditions_verified=True,structural_novelty_verified=stage=='TRANSFER'))
   scores.append(dict(stage=stage,event_sha256=e['sha256'],family=k,key=key,response=response,score=score,slots=slots,derived_record_join=trace,criterion_met=correct))
  need(len({canon(e['presentation']) for e in ev})==3)
  p9=dur.proc(im,'P09',dict(goal=goal,scoring_version='S1',trained_family=direct,transfer_dimension='JOIN_RECORDS_TO_PROPOSITION',observations=obs))
  if not isinstance(p9,dict):return p9
  # The synthetic summary is derived from the actual scored observations and exact admitted task goal.
  # Same input is evaluated by the existing P09 policy wrapper; no caller flow-result token.
  evs=[dict(v,type=typ,version='T1',cost=1) for v,typ in zip(obs,('IMMEDIATE_RECORDED','DELAYED_RECORDED','TRANSFER_RECORDED'))]
  evs.append(dict(id='SYNTHETIC-SUMMARY',stage='SUMMARY',type='SUMMARY_RECORDED',version='T1',cost=1,evidence_separated=len({v['stage'] for v in obs})==3,goal_reviewed=all(v['goal']==goal for v in obs)))
  policy_input=dict(events=evs,version='T1',budget=4,authorized=x['permission'] is True,goal_confirmed=all(v['goal']==goal for v in obs),goal=goal,scoring_version='S1',trained_family=direct,transfer_dimension='JOIN_RECORDS_TO_PROPOSITION')
  need(ctx.policy(im,dur.ref('P09','PolicySpec','P09.POLICY'),policy_input)=='REQUEST_OBSERVATION')
  f,a='HOLD_SHOPPING_TEMPLATE_NOT_SUPPORTED','HOLD_SHOPPING_TEMPLATE_NOT_SUPPORTED'
  if domain=='CONFIRM':
   r=dict(exit=False,permission=True,events=f08)
   f=fa.evaluate('F08',r);a=fa.evaluate('A05',dict(exit=False,permission=True,goal=dict(exit=False,permission=True,goal='CONFIRMATION',task=taskref['stable_id'],target_explicit=True,conditions_verified=True),retention=r))
   need(isinstance(f,dict) and isinstance(a,dict))
  return dict(status='THREE_STRUCTURALLY_DISTINCT_SYNTHETIC_TASK_OBSERVATIONS',domain=domain,task=taskref,construct=task['construct_ref'],scores=scores,P09=p9,F08=f,A05=a,actual_transfer='UNKNOWN',mastery='UNKNOWN',scope='FIXED_TEXT_REPRESENTATION_CHANGE_ONLY',current_compositions={o:ctx.composition(im,o) for o in ('F08','A05')})
 except (ValueError,TypeError,KeyError,IndexError,Reject):return 'HOLD'

def shopping(ctx,im,x):
 w=ctx.source.w;dur=ctx.source.dur;shop=ctx.source.shop;rp=ctx.source.rp;fa=ctx.source.fa;need=ctx.source.need;dig=ctx.source.dig;canon=ctx.source.canon;presentation=ctx.source.st.presentation;ident=ctx.source.st.ident
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x.get('exit') is False and x.get('permission') is True and x['domain']=='SHOP' and x['goal']=='SHOPPING_WRITTEN_TRANSACTION')
  r=evaluate(ctx,im,{k:v for k,v in x.items() if k not in ('prerequisite','prerequisite_pin','goal')})
  if not isinstance(r,dict):return r
  e=x['events'][2];p=e['presentation'];q=x['prerequisite'];need(type(q)is dict)
  need(q['sha256']==x['prerequisite_pin']==dig({k:v for k,v in q.items() if k!='sha256'}))
  need(q['id']=='G03.JOIN.CHECK' and q['subject']==q['actor']==e['subject'] and q['session']==e['session'] and q['clock']==e['clock'])
  need(q['hint'] is False and q['generated'] is False and type(q['observed_at'])is int and type(q['recorded_at'])is int and x['events'][1]['observed_at']<q['observed_at']<=q['recorded_at']<e['observed_at'])
  need(q['source_sha256']==dig(p) and q['target']==p['target'])
  pay=next(z for z in p['payment'] if z['id']==q['target']);hand=next(z for z in p['handover'] if z['id']==q['target'])
  need((q['payment_from'],q['payment_to'],q['handover_from'],q['handover_to'],q['item'])==(pay['from_'],pay['to'],hand['from_'],hand['to'],hand['item']))
  # Explicit bounded F08 shopping implementation; actual P09 returned
  # verified criteria, not caller-supplied flags. Current F08/A05 remain inputs.
  p9=r['P09'];need(p9['status']=='THREE_TASK_OBSERVATIONS_ONLY' and p9['computed_delay_seconds']>=86400)
  need([z['family'] for z in r['scores']]==['DIRECT_ROLE','DIRECT_ROLE','TRANSACTION_RECORDS'])
  ob={stage:'CORRECT' if p9['criteria'][k] else 'INCORRECT' for stage,k in [('IMMEDIATE','IMMEDIATE'),('DELAYED','DELAYED'),('NOVEL','TRANSFER')]}
  f=dict(observations=ob,mastery='UNKNOWN',general_transfer='UNKNOWN',implementation='SUPPLEMENTARY_FIXED_SHOPPING_F08')
  a=dict(task=r['task'],construct=r['construct'],goal=x['goal'],**f)
  return dict(status='THREE_OBSERVATIONS_TWO_STRUCTURAL_FAMILIES',F08=f,A05=a,P09=p9,scores=r['scores'],prerequisite=dict(status='SYNTHETIC_RECORD_JOIN_CHECK_MATCHED',event_sha256=q['sha256'],source_sha256=q['source_sha256'],target=q['target']),current_compositions=r['current_compositions'],actual_transfer='UNKNOWN',mastery='UNKNOWN',scope='FIXED_COMPOSITE_WRITTEN_TASK_NOT_PSYCHOMETRIC_EQUIVALENCE')
 except (ValueError,TypeError,KeyError,IndexError,StopIteration,Reject):return 'HOLD'
