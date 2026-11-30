"""Prepare actual task problem/response inputs for new P06 composition oracle, not expected outputs."""
import json,hashlib,copy
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
def load(p):return json.loads(p.read_text())
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=ROOT/'docs/implementation/v01-full-w145/fixtures.json'
old=load(p)['cases'];i=next(i for i,c in enumerate(old) if c['id']=='W4.routes.both');routes=old[i]['input']['routes']
results=ROOT/'docs/implementation/v01-full-w145/execution/results.json'
res=load(results)['cases'];j=next(j for j,c in enumerate(res) if c['id']=='W4.routes.both')
inputs=[]
for r in routes:
 domain=r['domain'];a,b=copy.deepcopy(r['events'])
 # Independent wrong first answer; leave prior accepted raw records unchanged.
 a.update(id='NEW.'+domain+'.INITIAL',hint_used=False,response='DISCONFIRM' if domain=='ZH' else 'LESS')
 b.update(id='NEW.'+domain+'.RETEST')
 def repin(e):
  e['sha256']=digest({k:v for k,v in e.items() if k!='sha256'})
 for e in [a,b]:repin(e)
 initial=dict(domain=domain,events=[a,b],pins={e['id']:e['sha256'] for e in [a,b]},fact_bindings=r['fact_bindings'],fixture_authority='SYNTHETIC_STIPULATED',real_authority='UNBOUND',goal_confirmed=True,choice='CONTINUE',budget_seconds=60,costs={'initial':15,'discriminator':10,'feedback':10,'retest':20},hypotheses=['RULE','INSTRUCTION'],diagnostic_observation=None,feedback_target=None,answer_exposed=False)
 def add(id,x):inputs.append(dict(id=domain+':'+id,group='P06_RAW',input=x,input_sha256=digest(x)))
 add('ambiguous',initial)
 # New discriminating problem: explicit check of instruction understanding distinct from answer correctness.
 good=copy.deepcopy(initial);good['diagnostic_observation']={'id':'NEW.'+domain+'.DIAG','observed_at':a['observed_at']+1,'actor':a['actor'],'session':a['session'],'kind':'STIPULATED_INSTRUCTION_CHECK','prompt':'Identify the required response operation, not its answer.','response':'COMPARE_EXPLICIT_PROPOSITION' if domain=='ZH' else 'COMPARE_TWO_FRACTIONS','generated':False,'hint_used':False};good['feedback_target']='RULE'
 add('instruction-check',good)
 for name,patch in [('wrong-ret-answer',{'response':'CONFIRM' if domain=='ZH' else 'GREATER'}),('assisted-ret',{'hint_used':True}),('same-problem',{'problem':a['problem']}),('generated-ret',{'generated':True}),('missing-ret',{'response_status':'MISSING','response':None}),('stale-score',{'scoring_version':'S0'})]:
  z=copy.deepcopy(good);z['events'][1].update(patch);repin(z['events'][1]);z['pins'][z['events'][1]['id']]=z['events'][1]['sha256'];add(name,z)
 z=copy.deepcopy(good);z['events'][1]['sha256']='0'*64;add('tampered-event',z)
 z=copy.deepcopy(good);z['answer_exposed']=True;add('answer-exposure',z)
 z=copy.deepcopy(good);z['budget_seconds']=54;add('budget',z)
 z=copy.deepcopy(good);z['diagnostic_observation']['generated']=True;add('generated-discriminator',z)
assert len(inputs)==24 and len({r['id'] for r in inputs})==24
(H/'raw-inputs.json').write_text(json.dumps(dict(status='INPUT_ONLY_NO_EXPECTED_OUTPUTS',source_fixture=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),pointer='/cases/'+str(i),value_sha256=digest(old[i])),prior_result=dict(path=str(results.relative_to(ROOT)),sha256=sha(results),pointer='/cases/'+str(j),value_sha256=digest(res[j])),cases=inputs),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('RAW_P06',len(inputs))
