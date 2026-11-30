"""Bounded author regression. Expected predicates independently specified in this runner, not sealed Oracle."""
import json,copy,sys,atexit
from fractions import Fraction
from pathlib import Path
import execute as e
H=Path(__file__).resolve().parent
F=e.F
session=e.Session();atexit.register(session.close)
rows=[]
def base(op,**kw):return dict(operation=op,fixture_sha256=e.FP,mode='SYNTHETIC_RESEARCH_ONLY',exit=False,consent=True,**kw)
def ck(id,x,expected,predicate=None):
 a=e.evaluate(x,session)
 if predicate:
  assert type(a)is dict and a['status']==expected and predicate(a),(id,a)
 else:assert a==expected,(id,a,expected)
 rows.append(dict(id=id,operation=x['operation'],input=x,input_sha256=e.dig(x),expected_status=expected,actual=a,actual_sha256=e.dig(a),passed=True))
def mutate(x,fn):
 y=copy.deepcopy(x);fn(y);return y
def case(id,x,expected,**kw):ck(id,dict(x,**kw),expected)
def ev(i,d,p,s,r,h=False):
 return dict(id='E'+str(i),domain=d,stage=s,actor='SYNTHETIC-'+d,session='FIXTURE-'+d,time=i,problem=p,response=r,hint=h,support=dict(id=F['cue']['id'],sha256=e.dig(F['cue'])) if h else None,generated=False,task_version='T1',scoring_version='S1')
def key(p):
 a,b,c,d=p;l,r=Fraction(a,b),Fraction(c,d)
 return 'LESS' if l<r else 'GREATER' if l>r else 'EQUAL'
g=base('F02',**{k:F[k] for k in ('units','courses','projects','edges')})
ck('graph:positive',g,'FINITE_COURSE_PROJECT_GRAPH',lambda a:a['units']==['U_COMPARE','U_CONFIRM'] and len(a['task_bindings'])==2 and a['necessary_edges']==[] and a['recommended_edges']==F['edges'] and all(len(z['bindings'])==4 for z in a['task_bindings']))
ck('graph:no-order',dict(g,edges=[]),'FINITE_COURSE_PROJECT_GRAPH',lambda a:a['recommended_edges']==a['necessary_edges']==[])
ck('graph:reversed-recommendation',dict(g,edges=[['U_CONFIRM','U_COMPARE','RECOMMENDED_ORDER']]),'FINITE_COURSE_PROJECT_GRAPH',lambda a:a['necessary_edges']==[] and a['recommended_edges']==[['U_CONFIRM','U_COMPARE','RECOMMENDED_ORDER']])
for id,fn in [('duplicate-member',lambda x:x['courses']['C_COMPARE'].append('U_COMPARE')),('missing-member',lambda x:x['courses']['C_COMPARE'].clear()),('foreign-task',lambda x:x['units']['U_COMPARE'].update(task='ZH')),('foreign-unit',lambda x:x['courses']['C_COMPARE'].__setitem__(0,'U_OTHER')),('necessary-by-order',lambda x:x['edges'][0].__setitem__(2,'NECESSARY')),('cycle',lambda x:x['edges'].append(['U_CONFIRM','U_COMPARE','RECOMMENDED_ORDER'])),('duplicate-edge',lambda x:x['edges'].append(x['edges'][0])),('duplicate-course',lambda x:x['projects']['J_PLAN'].append('C_COMPARE'))]:
 ck('graph:'+id,mutate(g,fn),'HOLD')
case('graph:stop',g,'STOP',exit=True)
case('graph:permission',g,'REFUSE',consent=False)
case('graph:stale',g,'HOLD',fixture_sha256='0'*64)
p=F['experiment']['problems'];es=[ev(i+1,'MATH',pb,'PREDICT_'+str(i+1),key(pb)) for i,pb in enumerate(p)]
ex=base('F04',activity='EXPERIMENT',events=es,artifact=None)
ck('experiment:all',ex,'FINITE_EXPERIMENT',lambda a:[r['key'] for r in a['outcomes']]==['EQUAL','LESS','GREATER'] and a['actual_learning']=='UNKNOWN' and [r['observation']['score'] for r in a['outcomes']]==[1,1,1])
ck('experiment:wrong-prediction',mutate(ex,lambda x:x['events'][1].update(response='GREATER')),'FINITE_EXPERIMENT',lambda a:a['outcomes'][1]['key']=='LESS' and [r['observation']['score'] for r in a['outcomes']]==[1,0,1] and a['outcomes'][1]['observation']['category']=='ERROR')
for id,fn in [('foreign-actor',lambda x:x['events'][0].update(actor='AI')),('generated',lambda x:x['events'][0].update(generated=True)),('stale-task',lambda x:x['events'][0].update(task_version='T2')),('missing-prediction',lambda x:x['events'].pop()),('changed-variable',lambda x:x['events'][0].update(problem=[1,3,1,2])),('duplicate-id',lambda x:x['events'][1].update(id='E1')),('bad-time',lambda x:x['events'][1].update(time=True))]:
 ck('experiment:'+id,mutate(ex,fn),'HOLD')
pb=dict(request_function_verified=True,prior_proposition=True,requested_hour=9,actual_hour=10)
role=base('F04',activity='ROLE_PLAY',events=[ev(1,'ZH',pb,'ROLE_REPLY','DISCONFIRM')],artifact=None)
ck('role:correct',role,'FINITE_ROLE_PLAY',lambda a:a['observation']['key']=='DISCONFIRM' and a['actual_interaction']=='SYNTHETIC_ONLY' and a['observation']['observation']['score']==1)
ck('role:wrong',mutate(role,lambda x:x['events'][0].update(response='CONFIRM')),'FINITE_ROLE_PLAY',lambda a:a['observation']['key']=='DISCONFIRM' and a['observation']['observation']['score']==0 and a['observation']['observation']['category']=='ERROR')
ck('role:wrong-proposition',mutate(role,lambda x:x['events'][0]['problem'].update(actual_hour=9)),'HOLD')
case('role:permission',role,'REFUSE',consent=False)
create=base('F04',activity='CREATION',events=[],artifact=dict(actor='SYNTHETIC-MATH',generated=False,problems=[[1,3,1,2],[2,4,1,2]]))
ck('creation:two',create,'FINITE_CREATIVE_PRODUCT_CHECK',lambda a:a['criteria_met']==2 and a['learner_evidence']=='NOT_ESTABLISHED' and [z['actual_key'] for z in a['products']]==['LESS','EQUAL'])
ck('creation:one',mutate(create,lambda x:x['artifact']['problems'].__setitem__(0,[3,4,1,2])),'FINITE_CREATIVE_PRODUCT_CHECK',lambda a:a['criteria_met']==1 and a['products'][0]['actual_key']=='GREATER')
for id,fn in [('duplicate',lambda x:x['artifact']['problems'].__setitem__(1,x['artifact']['problems'][0])),('generated',lambda x:x['artifact'].update(generated=True)),('denominator-zero',lambda x:x['artifact']['problems'][0].__setitem__(1,0)),('foreign-actor',lambda x:x['artifact'].update(actor='AI'))]:ck('creation:'+id,mutate(create,fn),'HOLD')
res=base('F05',resource=dict(id='FIXTURE-TEXT',sha256=e.FP),context=dict(preferred_text_language='ZH',requested_support='LARGER_TEXT'))
ck('resource:observed',res,'RESOURCE_OBSERVED_CONTEXT_SEPARATE',lambda a:a['resource']['bytes']==(H/'activities.json').stat().st_size and a['resource']['sha256']==e.FP and a['context']['requested_support']['status']=='SYNTHETIC_SELF_REPORT' and a['development']=='UNKNOWN' and a['accessibility']=='NOT_CERTIFIED')
ck('resource:unknown-context',dict(res,context=dict(preferred_text_language=None,requested_support=None)),'RESOURCE_OBSERVED_CONTEXT_SEPARATE',lambda a:all(v['status']=='UNKNOWN' and v['value'] is None for v in a['context'].values()))
for id,fn in [('wrong-hash',lambda x:x['resource'].update(sha256='0'*64)),('foreign-id',lambda x:x['resource'].update(id='../../etc/passwd')),('age-label',lambda x:x['context'].update(age=8)),('missing-context',lambda x:x['context'].pop('requested_support')),('invalid-context',lambda x:x['context'].update(requested_support=False))]:ck('resource:'+id,mutate(res,fn),'HOLD')
case('resource:unknown-consent',res,'HOLD',consent=None)
stages=['initial','cue_same_item','reduced_complexity','independent_retest']
contrast=base('F06',events=[ev(i+1,'MATH',F['contrasts'][s],s,'GREATER' if i==0 else key(F['contrasts'][s]),i==1) for i,s in enumerate(stages)],budget=4)
ck('contrast:multiple-patterns',contrast,'CONTRAST_OBSERVATIONS_ONLY',lambda a:a['patterns']==['CUE_RESPONSIVE_PATTERN','SIMPLER_ITEM_CORRECT_PATTERN'] and a['cause']=='UNKNOWN' and a['remaining_budget']==0 and [z['observation']['score'] for z in a['observations']]==[0,1,1,1] and a['observations'][1]['observation']['category']=='ASSISTED' and a['cue']['provides_answer'] is False and a['workload_proxy']['initial_max_cross_product']==9 and a['workload_proxy']['comparison_max_cross_product']==6)
persist=mutate(contrast,lambda x:[z.update(response='GREATER') for z in x['events']])
ck('contrast:persistent',persist,'CONTRAST_OBSERVATIONS_ONLY',lambda a:a['patterns']==['PERSISTENT_ERROR_PATTERN'] and a['cause']=='UNKNOWN' and [z['observation']['score'] for z in a['observations']]==[0,0,0,0])
case('contrast:budget-stop',contrast,'STOP_BUDGET',budget=3)
case('contrast:budget-bool',contrast,'HOLD',budget=True)
for id,fn in [('cue-not-assisted',lambda x:x['events'][1].update(hint=False)),('cue-missing',lambda x:x['events'][1].update(support=None)),('cue-foreign',lambda x:x['events'][1]['support'].update(id='ANSWER')),('cue-pin',lambda x:x['events'][1]['support'].update(sha256='0'*64)),('initial-support',lambda x:x['events'][0].update(support=x['events'][1]['support'])),('retest-assisted',lambda x:x['events'][3].update(hint=True)),('foreign-domain',lambda x:x['events'][2].update(domain='ZH')),('changed-cue-item',lambda x:x['events'][1].update(problem=[1,2,3,4])),('stale-scoring',lambda x:x['events'][0].update(scoring_version='S2')),('duplicate-id',lambda x:x['events'][3].update(id='E1')),('missing-observation',lambda x:x['events'].pop()),('generated',lambda x:x['events'][3].update(generated=True)),('time-order',lambda x:x['events'][3].update(time=2))]:ck('contrast:'+id,mutate(contrast,fn),'HOLD')
case('contrast:stop',contrast,'STOP',exit=True)
# Returned bindings must not alias private cached identities. Actual fresh observation after mutation.
a=e.evaluate(g,session);a['task_bindings'][0]['task']['stable_id']='FORGED';a['task_bindings'][0]['bindings'][0]['ref']['stable_id']='FORGED';a['recommended_edges'][0][2]='NECESSARY'
ck('graph:detached-return',g,'FINITE_COURSE_PROJECT_GRAPH',lambda a:a['task_bindings'][0]['task']['stable_id']=='M01.TASK.COMPARE' and a['task_bindings'][0]['bindings'][0]['ref']['stable_id']=='M01.TASK.COMPARE' and a['recommended_edges']==F['edges'])
out=dict(status='AUTHOR_BOUNDED_RESEARCH_EXECUTION_PENDING_INDEPENDENT_REVIEW',source_pins={p:e.sha(H/p) for p in ('activities.json','execute.py','run.py')},cases=rows,counts={o:sum(z['operation']==o for z in rows) for o in ('F02','F04','F05','F06')},real_learner=False,actual_authority='UNBOUND',full='NOT_GRANTED',release='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
session.close()
print('FOUR_GAPS',len(rows),out['counts'])
