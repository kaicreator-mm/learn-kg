"""Exact metadata-role evidence for prior F01/A01/A05 routes, no approval."""
import sys,json,hashlib,importlib.util,copy,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import key,ref,dig,sha
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 w=mod('w145_source_role',D/'v01-full-w145/run.py');t=mod('text_source_role',D/'g03-structural-and-text-composition/run.py')
 im=w.dur.imp()
 try:
  w.load_shop(im)
  impact=load(D/'g03-r05-admission/impact.json')
  edges={}
  for x in impact['composition_records']:
   if not x['potential_exclusion']:continue
   for e in x['potential_witness']['path']:
    a,b=key(e['origin']),key(e['target']);r=im.packages[a[:2]][3][a[4]];z=im.packages[b[:2]][3][b[4]]
    ptr=e['pointer'].split('/')[1:];v=r
    for n in ptr:v=v[int(n)] if isinstance(v,list) else v[n]
    assert v==e['target']
    edges[(a,e['pointer'],b)]=dict(origin=e['origin'],pointer=e['pointer'],target=e['target'],origin_sha256=dig(r),target_sha256=dig(z),origin_manifest_sha256=im.packages[a[:2]][1],target_manifest_sha256=im.packages[b[:2]][1],origin_sql_sha256=dig(load_record(im,e['origin'])),target_sql_sha256=dig(load_record(im,e['target'])),target_status=z['status'],role='IDENTITY_METADATA_ONLY_IN_EXACT_PRIOR_ROUTES',general_graph_role=e['role'],active_standard_premise='NOT_ADMITTED')
  assert len(edges)==4
  wp=D/'v01-full-w145/execution/results.json';wf=D/'v01-full-w145/fixtures.json';tp=D/'g03-structural-and-text-composition/execution/results.json';tf=D/'g03-structural-and-text-composition/fixtures.json'
  assert sha(wp)=='1395273df615cdcedce72d28e305aac94892da21ff6ed9f818e997ad3d44722a' and sha(tp)=='377e3cade57085f821a6b3b67abd3567285f941ae57463303ae65f75396a395e'
  cases=[];route={}
  for id,fp,rp,fn in [('W1.goal.positive',wf,wp,w.goal),('W1.goal.level_only',wf,wp,w.goal),('W4.routes.both',wf,wp,w.subjects),('SHOP.positive',tf,tp,t.shopping)]:
   f=next(x for x in load(fp)['cases'] if x['id']==id);old=next(x for x in load(rp)['cases'] if x['id']==id)['actual']
   actual=fn(im,f['input'])
   if id=='W4.routes.both':
    actual=copy.deepcopy(actual);old=copy.deepcopy(old)
    for a in (actual,old):
     for r in a['routes']:r.pop('audited_open_paths',None);assert r['unrelated_opens']==0
   assert actual==old,(id,actual,old)
   assert actual['mastery']=='UNKNOWN'
   if id.startswith('W1'):assert actual['level']=='UNKNOWN'
   if id=='SHOP.positive':assert actual['actual_transfer']=='UNKNOWN' and actual['A05']['mastery']=='UNKNOWN'
   route[id]=dict(fixture_sha256=sha(fp),result_artifact_sha256=sha(rp),input_sha256=dig(f['input']),semantic_output_sha256=dig(actual),level_assertion='NOT_GRANTED',mastery='UNKNOWN')
   cases.append(dict(id='replay:'+id,actual='EXACT_SEMANTIC_MATCH',expected='EXACT_SEMANTIC_MATCH'))
  policy=dict(status='RESTRICTED_METADATA_ROLE_NOT_APPROVAL',edges=list(edges.values()),routes=route,approved=False,standard_semantic_use='HOLD_PENDING_QUALIFIED_BODY_AND_SCOPE',negative_boundary='No level, band, mastery, standard mapping, or normative source premise; actual source HOLD unchanged.')
  def usage(x):
   if type(x)is not dict or set(x)!={'route','input_sha256','semantic_output_sha256','origin','pointer','target','purpose'}:return 'HOLD'
   if type(x['route'])is not str:return 'HOLD'
   r=route.get(x['route']);a=key(x['origin']);b=key(x['target'])
   if r is None or type(x['pointer'])is not str or (a,x['pointer'],b) not in edges:return 'HOLD'
   if (x['input_sha256'],x['semantic_output_sha256'])!=(r['input_sha256'],r['semantic_output_sha256']):return 'HOLD'
   allowed={'W1.goal.positive':{'F01','A01','H07'},'W1.goal.level_only':{'F01','H07'},'W4.routes.both':{'A01','A05','F01','H07'},'SHOP.positive':{'A05','F01','H07'}}
   # These are chain metadata dispositions, not assertion each edge was
   # dynamically traversed by each replay.
   if a[2] not in allowed[x['route']]:return 'HOLD'
   if x['purpose']!='METADATA_ONLY':return 'HOLD_STANDARD_SEMANTIC_USE'
   return 'RESTRICTED_METADATA_ROLE_ONLY'
  def check(id,x,y):
   a=usage(x);assert a==y,(id,a,y);cases.append(dict(id=id,input=x,actual=a,expected=y))
  e=next(x for x in edges.values() if x['origin']['stable_id']=='F01.COMPOSITION')
  rr=route['W1.goal.positive'];x=dict(route='W1.goal.positive',input_sha256=rr['input_sha256'],semantic_output_sha256=rr['semantic_output_sha256'],origin=e['origin'],pointer=e['pointer'],target=e['target'],purpose='METADATA_ONLY')
  check('exact',x,'RESTRICTED_METADATA_ROLE_ONLY')
  for purpose in ('LEVEL_MAPPING','PROFICIENCY','STANDARD_BODY_PREMISE','APPROVED'):
   check('purpose:'+purpose,dict(x,purpose=purpose),'HOLD_STANDARD_SEMANTIC_USE')
  for k,v in [('route','UNKNOWN'),('route',[]),('input_sha256','0'*64),('semantic_output_sha256','0'*64),('pointer','/input_refs/4'),('target',dict(x['target'],version='STALE'))]:
   check('binding:'+k,dict(x,**{k:v}),'HOLD')
  # Actual current receipt graph; no owner bytes or receipt replaced.
  ts={t['id']:t for t in load(D/'task-dag.json')['tasks']};rs={k:load(ROOT/v['current_receipt']) for k,v in ts.items() if v.get('current_receipt')}
  consumers={o:sorted(k for k,r in rs.items() if any(i.get('task_id')==o for i in r['input'])) for o in ('H07','F01','A01','A05')}
  assert consumers=={'H07':['F01','F02','HR02','V01'],'F01':['A01','A05','V01'],'A01':['V01'],'A05':['V01']}
  impacted=['A01','A02','A05','F01','F02','H07','HR02','V01']
  policy['receipt_pins']=[dict(task=o,path=ts[o]['current_receipt'],sha256=sha(ROOT/ts[o]['current_receipt']),content_digest=rs[o]['content_digest']) for o in impacted]
  policy['actual_direct_consumers']=consumers
  save(H/'source-role-policy.json',policy);save(H/'source-role-results.json',dict(status='AUTHOR_EXACT_ROLE_REPLAY_PENDING_REVIEW',policy_sha256=sha(H/'source-role-policy.json'),cases=cases,formal_adoption='NOT_PERFORMED'))
  print('ROLE_EDGES',len(edges),'ROUTES',len(route),'CHECKS',len(cases),'IMPACT',len(impacted))
 finally:im.close()
if __name__=='__main__':main()
