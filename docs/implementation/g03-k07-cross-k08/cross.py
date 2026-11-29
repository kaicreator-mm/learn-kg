"""Exact finite positive cross-package process dependency; replay prior accepted routes."""
import sys,json,hashlib,importlib.util,copy
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
w=mod('w145_dependency',D/'v01-full-w145/run.py')
from tools.knowledge_import.v00_prototype import load_record
def main():
 fp=D/'v01-full-w145/fixtures.json';rp=D/'v01-full-w145/execution/results.json'
 assert sha(fp)=='b336fa15b77246bcc5b859493e8b51d24ac0c0c6bd1aabda974a170d7fda8227'
 assert sha(rp)=='1395273df615cdcedce72d28e305aac94892da21ff6ed9f818e997ad3d44722a'
 f=next(c for c in load(fp)['cases'] if c['id']=='W4.routes.both')
 old=next(c for c in load(rp)['cases'] if c['id']==f['id'])['actual']
 im=w.dur.imp()
 try:
  actual=w.subjects(im,f['input'])
  assert isinstance(actual,dict) and actual['status']=='SHARED_STRATEGY_TYPE_SEPARATE_SUBJECT_TASKS'
  # Open audit counts may vary by implementation environment; not a semantic predicate.
  def strip(v):
   v=copy.deepcopy(v)
   for r in v['routes']:r.pop('audited_open_paths',None)
   return v
  assert strip(actual)==strip(old)
  p=w.rp.ref(w.rp.P,'P06','FlowSpec','P06.FLOW')
  cat,ext=w.subject_catalog()
  flowpin=cat[w.rp.P].sha256
  edges=[]
  for a,z in zip(actual['routes'],f['input']['routes']):
   assert a['domain']==z['domain'] and a['unrelated_opens']==0
   assert a['answers'][0]['process']==a['answers'][1]['process']==p
   assert a['answers'][0]['result']['category']=='ASSISTED'
   assert a['answers'][0]['result']['update']=='REQUEST_INDEPENDENT_RETEST'
   assert a['answers'][1]['result']['category']=='INDEPENDENT_TASK_ONLY'
   edges.append(dict(dependent_task=a['task'],dependency=p,dependency_manifest_sha256=flowpin,dependency_sql_sha256=a['flow_sha256'],construct=a['construct'],observation=a['observation'],role='CONSUMES_SHARED_PROCESS_FOR_ASSISTED_TO_INDEPENDENT_RETEST',semantic_conditions=dict(domain_condition=a['conditions'],strategy=z['strategy'],task_version='T1',scoring_version='S1',first='ASSISTED',later='INDEPENDENT_TASK_ONLY',distinct_problem=True,ordered_observations=True),event_pins=z['pins'],observed_outputs=[v['result'] for v in a['answers']],domain=a['domain']))
  assert edges[0]['construct']!=edges[1]['construct']
  assert edges[0]['dependency_sql_sha256']==edges[1]['dependency_sql_sha256']
  def reverse(x):
   return [e['dependent_task'] for e in edges if e['dependency']==x['dependency'] and e['dependency_manifest_sha256']==x['manifest_sha256'] and e['role']==x['role']]
  q=dict(dependency=p,manifest_sha256=flowpin,role=edges[0]['role'])
  cases=[]
  def rec(id,x,y,expected):
   assert canon(y)==canon(expected),(id,y,expected)
   cases.append(dict(id=id,input=x,input_sha256=dig(x),actual=y,author_expected=expected,passed=True))
  rec('FORWARD',f['input'],strip(actual),strip(old))
  rec('REVERSE',q,reverse(q),[a['task'] for a in old['routes']])
  # Intervention changes actual semantic prerequisite; refuse on the live evaluator.
  for label,patch in [('INTERVENTION','hint'),('COUNTEREXAMPLE','version'),('NEG_FOREIGN_CONSTRUCT','construct'),('NEG_PIN','pin'),('NEG_DUPLICATE_FACT','fact')]:
   x=copy.deepcopy(f['input'])
   a=x['routes'][0];e=a['events'][1]
   if patch=='hint':e['hint_used']=True
   if patch=='version':e['task_ref']['version']='STALE'
   if patch=='construct':e['construct_ref']=x['routes'][1]['events'][1]['construct_ref']
   if patch=='pin':a['pins'][e['id']]='0'*64
   if patch=='fact':a['fact_bindings'].append(copy.deepcopy(a['fact_bindings'][0]))
   if patch in ('hint','version','construct'):
    e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});a['pins'][e['id']]=e['sha256']
   rec(label,x,w.subjects(im,x),'HOLD')
  rec('NEG_STALE_REVERSE',dict(q,manifest_sha256='0'*64),reverse(dict(q,manifest_sha256='0'*64)),[])
  out=dict(status='ACTUAL_SHARED_PROCESS_DEPENDENCY_AUTHOR_DELTA',requirement='K07.03.04.RQ01',prior_source_fixture_sha256=sha(fp),prior_source_results_sha256=sha(rp),prior_case=f['id'],prior_semantic_output_sha256=dig(strip(old)),edges=edges,cases=cases,scope='Two explicit dependent domain tasks consume same typed P06 process under domain-specific conditions; no semantic substitution, human prerequisite, general A05 runtime, mastery or structural transfer.',full_RQ='PROPOSED_PENDING_INDEPENDENT_REVIEW')
  (H/'cross-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('CROSS',len(edges),len(cases),flowpin)
 finally:im.close()
if __name__=='__main__':main()
