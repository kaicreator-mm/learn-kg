import json,hashlib,copy
from pathlib import Path
H=Path(__file__).resolve().parent
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
base=dict(actor='SYNTHETIC_LEARNER',generated=False,response='GT',instance='M2',example_instance='M1',problem=[3,4,2,3],example_problem=[1,3,2,3],hint=False,answer_exposed=False,score_version='S1',task_id='M01.TASK.COMPARE',session='R03-SYNTHETIC')
base.update(problem_sha256=dig(base['problem']),example_sha256=dig(base['example_problem']))
obs={};cases=[]
def add(id,x,y,bind=False):
 x=copy.deepcopy(x)
 if bind:
  x['source_id']='R03.'+id
  x['problem_sha256']=dig(x['problem']);x['example_sha256']=dig(x['example_problem'])
  obs[x['source_id']]=dict(observation=x,sha256=dig(x))
 cases.append(dict(id=id,input=x,author_expected=y))
def result(score,cat='INDEPENDENT_TASK_ONLY',key='GT'):return dict(score=score,category=cat,key=key,mastery='UNKNOWN')
add('example.new',base,result(1),True);x=cases[-1]['input']
add('example.wrong',dict(base,response='LT'),result(0),True)
add('example.assisted',dict(base,hint=True),result(1,'ASSISTED_ONLY'),True)
add('example.missing',dict(base,response=None),dict(score=None,category='MISSING_UNKNOWN'),True)
add('example.equal',dict(base,problem=[1,2,2,4],response='EQ'),result(1,key='EQ'),True)
add('example.lt',dict(base,problem=[2,7,3,8],response='LT'),result(1,key='LT'),True)
for field,value,expect in [('actor','AI','REFUSE_NONLEARNER'),('generated',True,'REFUSE_NONLEARNER'),('instance','M1','HOLD_REUSED_EXAMPLE'),('problem',[3,0,2,3],'HOLD_INVALID_PROBLEM'),('response','OTHER','HOLD_INVALID_RESPONSE'),('hint',None,'HOLD_UNKNOWN_ASSISTANCE'),('hint',1,'HOLD_UNKNOWN_ASSISTANCE'),('instance',None,'HOLD_INVALID_IDENTITY'),('example_instance',None,'HOLD_INVALID_IDENTITY'),('answer_exposed',None,'HOLD_UNKNOWN_ASSISTANCE'),('answer_exposed',True,'HOLD_ANSWER_EXPOSURE'),('instance','M3','HOLD_UNBOUND_OBSERVATION'),('score_version','S2','HOLD_TASK_SCOPE'),('task_id','OTHER','HOLD_TASK_SCOPE'),('source_id','UNKNOWN','HOLD_UNBOUND_OBSERVATION'),('problem_sha256','0'*64,'HOLD_PROBLEM_PIN'),('example_sha256','0'*64,'HOLD_PROBLEM_PIN'),('response','LT','HOLD_UNBOUND_OBSERVATION')]:
 add('reject.'+field+'.'+repr(value),dict(x,**{field:value}),expect)
y=dict(x,instance='M3',problem=x['example_problem'],problem_sha256=x['example_sha256'])
add('reject.relabelled_example',y,'HOLD_REUSED_EXAMPLE')
for field in ('hint','instance','example_instance','answer_exposed','source_id'):
 y=dict(x);del y[field]
 add('reject.missing.'+field,y,'HOLD_UNKNOWN_ASSISTANCE' if field in ('hint','answer_exposed') else 'HOLD_INVALID_IDENTITY')
(H/'observation-fixtures.json').write_text(json.dumps(dict(status='FIXED_SYNTHETIC_OBSERVATIONS_ONLY',observations=obs,cases=cases),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('observation cases',len(cases))
