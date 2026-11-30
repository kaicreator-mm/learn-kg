"""Exact 24 original P requirement mappings from registered #40 scope; no new execution or approval."""
import json,hashlib,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;K=R/'knowledge/v0.1.0/learning-process-cumulative-r4'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def pin(p):return dict(path=str(p.relative_to(R)),sha256=sha(p))
def registered(p):assert p.read_bytes()==git('show','cfe5f7b9aa17be325c46dc273b7fe45fd469f32f:'+str(p.relative_to(R)));return pin(p)
p=D/'g03-hsk-version-process/process-cq-map.json';assert sha(p)=='431be9e11ebfdd0b524f8e0492fed5d49df71234ab0703a96cd37ec8474464da'
old=load(p);rows={z['id']:z for z in old['process']};assert len(rows)==108 and old['counts']['process_specific_new_mapping']==16
rp=D/'f-a-batch/p-rebind-regression.json';assert sha(rp)=='1d0db3d853e51d7d5a3c5c2f84dd877439c532003151b4420950c325c11f03aa';registered(rp);r=load(rp)
assert len(r['current_results'])==360 and len(r['inherited_results'])==143
manifest=K/'learning-process.manifest.json';assert sha(manifest)=='7e2c3cfdc29f70d715e009fdb06b987c30e2a7432b418b95efa0a04a861f51b3';registered(manifest);mf=load(manifest)
by={z['id']:z for z in load(D/'task-dag.json')['tasks']}
look={(z['owner'],z['case_id']):(name,i,z) for name in ('current_results','inherited_results') for i,z in enumerate(r[name])};assert len(look)==503
owners=['P01','P02','P03','P04','P09','P10'];tuples={};records={}
for o in owners:
 f=K/(o+'.jsonl');registered(f)
 d=by[o];cp=R/d['current_receipt'];qp=R/d['qualification_receipt'];registered(cp);registered(qp)
 c,q=load(cp),load(qp)
 assert c['task_id']==q['task_id']==o and c['validation']['comment_id']==7244264589 and q['state']=='QUALIFIED_LOCAL'
 assert q['scope_restriction']['status']=='QUALIFIED_LOCAL_RESTRICTED' and q['scope_restriction']['rights']=='HOLD'
 assert q['scope_restriction']['manifest_sha256']==sha(manifest) and q['scope_restriction']['module_shard_sha256']==sha(f)
 assert q['consumed_tuple']==c['input']
 for x in c['input']:
  prev=R/by[x['task_id']]['current_receipt'];u=load(prev)
  assert all(u[k]==x[k] for k in ('receipt_id','content_digest','version'))
  for y in x['specific_refs']:assert sha(R/y['path'])==y['sha256']
 assert any(y['path']==str(f.relative_to(R)) and y['sha256']==sha(f) for y in c['output'])
 assert any(y['path']==str(rp.relative_to(R)) and y['sha256']==sha(rp) for y in c['output'])
 assert any(y['path']==str(cp.relative_to(R)) and y['sha256']==sha(cp) for y in q['output'])
 rec={x['stable_id']:(i,x) for i,x in enumerate(json.loads(l) for l in f.read_text().splitlines())};records[o]=rec
 tuples[o]=dict(current_receipt=pin(cp),qualification_receipt=pin(qp),manifest=pin(manifest),shard=pin(f),receipt_id=c['receipt_id'],content_digest=c['content_digest'],consumed=c['input'],scope=q['scope_restriction'])
def refs(o,ids):
 out=[]
 for id in ids:
  name,i,x=look[o,id];j,c=records[o][id];assert c['kind']=='Case'
  expected=c['expected_spec']
  try:expected=json.loads(expected)
  except (TypeError,ValueError):pass
  assert dig(expected)==dig(x['actual']),(o,id,expected,x['actual'])
  targets=[]
  for ref in c.get('target_refs',[])+([c['oracle_ref']] if c.get('oracle_ref') is not None else []):
   assert ref['owner']==o and ref['package_id']=='learning-process' and ref['version']=='0.1.0-process-candidate-4'
   ti,t=records[o][ref['stable_id']];assert t['kind']==ref['kind']
   targets.append(dict(ref=ref,line_index=ti,record_sha256=dig(t)))
  out.append(dict(target_and_validation_refs=targets,id=id,result_pointer='/'+name+'/'+str(i),result_sha256=dig(x),actual_sha256=dig(x['actual']),actual=x['actual'],case_line_index=j,case_sha256=dig(c),input_spec_sha256=dig(c['input_spec']),evidence_class='INHERITED_STRUCTURAL_REBIND' if name=='inherited_results' else 'CURRENT_REBIND_EXECUTION'))
 return out
new=[];seen=set();modes=sorted(z['stable_id'] for _,z in records['P01'].values() if z['kind']=='Mode');assert len(modes)==6
for line in (H/'p-requirements.tsv').read_text().splitlines():
 q,cs,res=line.split('\t');o=q[:3];assert o in owners and q not in seen and rows[q]['disposition']=='OWNER_ROUTE_ONLY_NOT_INDIVIDUAL_PREDICATE_ADJUDICATED';seen.add(q)
 ids=[]
 for k in cs.split(','):
  if k.startswith('MODE:'):ids.extend(sorted(i for owner,i in look if owner==o and i.endswith('_'+k.split(':')[1])))
  elif k=='ACT:F01':ids.extend(sorted(i for owner,i in look if owner==o and i.endswith('.F01')))
  else:ids.append(k)
 assert ids and len(set(ids))==len(ids)
 x=refs(o,ids)
 new.append(dict(id=q,owner=o,original=rows[q],case_refs=x,requirement_specific_remaining=res,disposition='PROPOSED_RESTRICTED_REQUIREMENT_EVIDENCE_NOT_FULL',active_premise='NOT_GRANTED',full='NOT_GRANTED'))
assert len(new)==24 and set(seen)=={q for q in rows if q[:3] in owners}
out=dict(status='AUTHOR_REQUIREMENT_MAPPING_PENDING_INDEPENDENT_REVIEW',prior_map=pin(p),result=pin(rp),review_comment=7244264589,prior_map_receipt=7274717843,tuples=tuples,new=new,counts=dict(new_rq=len(new),distinct_case_count=len({(z['owner'],v['id']) for z in new for v in z['case_refs']}),case_references=sum(len(z['case_refs']) for z in new),prospective_specific=40,remaining_owner_route_only=68,process_total=108,full_cq=0,full_lc=0),no_new_execution=True,full='NOT_GRANTED',release='NOT_GRANTED')
(H/'p-evidence-map.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('P_MAP',out['counts'])
