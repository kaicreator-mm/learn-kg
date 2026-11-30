"""Explicit requirement-level evidence/gap routing, not active admission."""
import json,hashlib,subprocess,collections
from pathlib import Path
if not __debug__:raise RuntimeError('No optimized Python')
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;K=R/'knowledge/v0.1.0/learning-process-cumulative-r4'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def pin(p):return dict(path=str(p.relative_to(R)),sha256=sha(p))
def reg(p):assert p.read_bytes()==git('show','cfe5f7b9aa17be325c46dc273b7fe45fd469f32f:'+str(p.relative_to(R)));return pin(p)
p=D/'g03-hsk-version-process/process-cq-map.json';old=load(p)
p2=D/'g03-hsk-body-p-reuse/p-evidence-map.json';old2=load(p2)
assert len(old['process'])==108 and len(old2['new'])==24
orig={z['id']:z for z in old['process']};already={z['id'] for z in old['process'] if 'evidence' in z}|{z['id'] for z in old2['new']};assert len(already)==40
dag=D/'task-dag.json';reg(dag);by={z['id']:z for z in load(dag)['tasks']}
mf=K/'learning-process.manifest.json';reg(mf);assert sha(mf)=='7e2c3cfdc29f70d715e009fdb06b987c30e2a7432b418b95efa0a04a861f51b3'
a=D/'f-a-batch/results.json';b=D/'f-a-batch/cumulative-evidence.json';reg(a);reg(b)
ar=load(a)['results'];br=load(b)['prior_case_results'];assert len(ar)==107 and len(br)==121
result={}
for f,name,rs in [(a,'results',ar),(b,'prior_case_results',br)]:
 for i,z in enumerate(rs):
  cid=z.get('case_id',z.get('id'));o=z.get('owner',cid.split('.')[0]);assert (o,cid) not in result
  result[o,cid]=(f,name,i,z)
assert len(result)==228
owners=sorted({z['owner'] for z in orig.values() if z['id'] not in already});assert len(owners)==17
records={};tuples={};ninput=nrefs=0
for o in owners:
 f=K/(o+'.jsonl');reg(f)
 cp=R/by[o]['current_receipt'];reg(cp);c=load(cp)
 assert c['task_id']==o and c['state']=='CANDIDATE_READY' and c['validation']['comment_id']==7244264589
 assert not by[o].get('qualification_receipt')
 assert any(z['path']==str(f.relative_to(R)) and z['sha256']==sha(f) for z in c['output'])
 assert any(z['path']==str(mf.relative_to(R)) and z['sha256']==sha(mf) for z in c['output'])
 for z in c['input']:
  prev=R/by[z['task_id']]['current_receipt'];u=load(prev)
  assert all(u[k]==z[k] for k in ('receipt_id','content_digest','version'))
  ninput+=1
  for v in z['specific_refs']:assert sha(R/v['path'])==v['sha256'];nrefs+=1
 rec={z['stable_id']:(i,z) for i,z in enumerate(json.loads(l) for l in f.read_text().splitlines())};records[o]=rec
 tuples[o]=dict(receipt=pin(cp),scope=c['scope_restriction'],manifest=pin(mf),shard=pin(f),consumed=c['input'],local_full='NOT_GRANTED')
def cite(o,token):
 cid=o+'.R4.CASE.'+token[1:] if token.startswith('@') else o+'.'+token
 f,name,i,z=result[o,cid];j,c=records[o][cid];assert c['kind']=='Case'
 e=c['expected_spec']
 try:e=json.loads(e)
 except (ValueError,TypeError):pass
 assert dig(e)==dig(z['actual']),(cid,e,z['actual'])
 targets=[]
 for ref in c.get('target_refs',[])+([c['oracle_ref']] if c.get('oracle_ref') else []):
  assert ref['owner']==o and ref['version']=='0.1.0-process-candidate-4' and ref['package_id']=='learning-process'
  k,t=records[o][ref['stable_id']];assert t['kind']==ref['kind']
  targets.append(dict(ref=ref,line=k,record_sha256=dig(t)))
 return dict(id=cid,result=pin(f),pointer='/'+name+'/'+str(i),actual=z['actual'],actual_sha256=dig(z['actual']),result_sha256=dig(z),case_line=j,case_sha256=dig(c),input_spec_sha256=dig(c['input_spec']),targets=targets)
rows=[];seen=set()
for line in (H/'map.tsv').read_text().splitlines():
 q,kind,ids,scope,gap=line.split('\t');o=q[:3]
 assert q in orig and q not in already and q not in seen and kind in ('P','B','G');seen.add(q)
 refs=[cite(o,k) for k in ids.split(',')] if ids else []
 assert bool(refs)==(kind!='G') and scope and gap and len({z['id'] for z in refs})==len(refs)
 rows.append(dict(id=q,original=orig[q],route={'P':'FINITE_PREDICATE_EVIDENCE','B':'BOUNDARY_OR_NARROW_SUBPREDICATE_ONLY','G':'NO_DIRECT_EVIDENCE_IDENTIFIED'}[kind],scope=scope,remaining=gap,refs=refs,necessity='RETAIN_ORIGINAL',full='NOT_GRANTED',active_premise='NOT_GRANTED'))
assert seen==set(orig)-already and len(rows)==68
cnt=collections.Counter(z['route'] for z in rows);print('FAE',cnt,'DISTINCT',len({v['id'] for z in rows for v in z['refs']}),'REFS',sum(len(z['refs']) for z in rows),'INPUTS',ninput,'FILE_PINS',nrefs)
out=dict(status='AUTHOR_RESTRICTED_REQUIREMENT_EVIDENCE_AND_GAP_ROUTING_PENDING_INDEPENDENT_REVIEW',review_comment=7244264589,prior_reviews=[7274717843,7275706006],prior_maps=[pin(p),pin(p2)],tuples=tuples,source_results=[pin(a),pin(b)],rows=rows,counts=dict(cnt),requirements_total=108,already_mapped=40,new_mapped_with_evidence=sum(bool(z['refs']) for z in rows),remaining_no_direct=sum(not z['refs'] for z in rows),reference_occurrences=sum(len(z['refs']) for z in rows),distinct_cases=len({v['id'] for z in rows for v in z['refs']}),receipt_inputs=ninput,specific_file_pins=nrefs,no_new_execution=True,full_cq=0,full_lc=0,release='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
