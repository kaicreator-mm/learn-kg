"""Author residual regression; independent #74 seal unchanged."""
import copy,json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];sys.path.insert(0,str(ROOT))
from tools.knowledge_import.candidate_composition import CandidateComposition
from tools.knowledge_import.restricted_admission import canonical,dig
S=Path(sys.argv[1]);assert hashlib.sha256((S/'SHA256SUMS').read_bytes()).hexdigest()=='6498774a6f7790e2b4271562658b9611395a1483fa0a7783def3b5568eac127a'
for l in (S/'SHA256SUMS').read_text().splitlines():
 h,n=l.split();assert hashlib.sha256((S/n).read_bytes()).hexdigest()==h
cases=json.loads((S/'inputs.json').read_text())['cases'];ex=json.loads((S/'expected.json').read_text())['cases']
base={(x['group'],x['id']):(x,y) for x,y in zip(cases,ex,strict=True)}
engine=CandidateComposition(ROOT,(S/'trusted-fixtures.json').read_bytes())
rows=[]
fields=['diagnostic_observation','diagnostic_pin','feedback_event','feedback_pin','feedback_target']
def check(name,x,expected,reason=None):
 before=canonical(x);r=engine.evaluate(x)
 assert canonical(x)==before
 assert r['status']==expected and (reason is None or r['reason']==reason),(name,r)
 assert all(v==0 for v in r['effects'].values()) and r['actual_delivery']=='NOT_PERFORMED' and r['active_premise']=='NOT_GRANTED' and r['release']=='NOT_GRANTED'
 if expected=='HOLD':assert r['details'] is None
 if expected=='RAW_INITIAL_ONLY':assert r['details']['initial']['score']==1 and r['details']['retest'] is None and r['details']['feedback'] is None and r['details']['candidate_hypothesis'] is None and 'diagnostic' not in r['details']
 rows.append(dict(id=name,input=x,input_sha256=dig(x),actual=r))
 return r
try:
 for domain in ('ZH','MATH'):
  x,y=base['P06_RAW',domain+':seal:initial-correct'];good=x['input']
  assert canonical(check(domain+':valid-typed',copy.deepcopy(good),'RAW_INITIAL_ONLY'))==canonical(y['expected'])
  null=copy.deepcopy(good);null.update({k:None for k in fields})
  check(domain+':valid-null',null,'RAW_INITIAL_ONLY','INITIAL_CORRECT')
  wrong=base['P06_RAW',domain+':instruction-check'][0]['input']
  check(domain+':wrong-typed',copy.deepcopy(wrong),'RAW_FEEDBACK_RETEST_CANDIDATE')
  check(domain+':wrong-null',copy.deepcopy(base['P06_RAW',domain+':ambiguous'][0]['input']),'RAW_REQUEST_DISCRIMINATOR')
  for family,fixture in [('correct',good),('wrong',wrong),('null',null)]:
   for k,v in [('diagnostic_observation',{'unexpected':True}),('feedback_event',{'unexpected':True}),('diagnostic_pin',123),('feedback_pin',[]),('feedback_target',{})]:
    z=copy.deepcopy(fixture);z[k]=v;check(domain+':'+family+':review:'+k,z,'HOLD')
   for k in fields:
    z=copy.deepcopy(fixture);z[k]=None if fixture[k] is not None else good[k];check(domain+':'+family+':mixed:'+k,z,'HOLD')
  # Rehashing cannot bless changed structured evidence. Exact trusted values and order remain required.
  for k,field,pin,value in [('diag-extra','diagnostic_observation','diagnostic_pin',True),('feedback-extra','feedback_event','feedback_pin',True),('diag-actor','diagnostic_observation','diagnostic_pin','AI'),('feedback-target','feedback_event','feedback_pin','OTHER')]:
   z=copy.deepcopy(good);z[field]['extra' if 'extra' in k else 'actor' if k=='diag-actor' else 'target']=value;z[pin]=dig(z[field]);check(domain+':'+k,z,'HOLD')
  z=copy.deepcopy(good);foreign=base['P06_RAW',('MATH' if domain=='ZH' else 'ZH')+':instruction-check'][0]['input'];z.update({k:foreign[k] for k in fields});check(domain+':foreign',z,'HOLD')
  # Wire controls use the same malformed JSON object in encoded forms.
  z=copy.deepcopy(good);z['feedback_pin']=[]
  for kind,w in [('str',canonical(z)),('bytes',canonical(z).encode())]:
   r=engine.evaluate(w);assert r['status']=='HOLD' and r['details'] is None and all(v==0 for v in r['effects'].values());rows.append(dict(id=domain+':wire:'+kind,input=canonical(z),encoding=kind,actual=r))
finally:engine.close()
assert len({r['id'] for r in rows})==len(rows)
(H/'results.json').write_text(json.dumps(dict(status='AUTHOR_DELTA_PENDING_INDEPENDENT_REVIEW',count=len(rows),cases=rows,oracle_changed=False),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('RESIDUAL_CHECKS',len(rows),'ALL_MATCH')
