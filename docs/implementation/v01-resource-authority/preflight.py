"""Read-only whole registered closure preflight, not G03/G04 or V01 acceptance."""
import json,hashlib,subprocess,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
HEAD='996356965743f70480b4bd827f15ca035f22e1c1';TREE='00e26ca6ce3ed51af11e2ecbbffcb4b1ddd542f4'
SRC_PIN='06022ab7502cb4e78249a5b8cc181e024b64106b518ea79a46b9ab41a8e3e188'
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def artifact(x):
 p=ROOT/x['path']
 assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT)
 assert sha(p)==x['sha256'],x['path']
def current(x,r):
 return all(x[k]==r.get(k,r['exact_head'] if k=='version' else None) for k in ('receipt_id','content_digest','version'))
def main():
 assert git('rev-parse',HEAD+'^{tree}').decode().strip()==TREE
 d=ROOT/'docs/implementation/task-dag.json';assert d.read_bytes()==git('show',HEAD+':'+d.relative_to(ROOT).as_posix())
 ts={x['id']:x for x in load(d)['tasks']};assert len(ts)==78
 rs={o:load(ROOT/t['current_receipt']) for o,t in ts.items() if t.get('current_receipt')};assert len(rs)==72
 counts=collections.Counter();rows=[]
 for o,r in rs.items():
  t=ts[o];rp=ROOT/t['current_receipt'];assert rp.read_bytes()==git('show',HEAD+':'+t['current_receipt'])
  assert r['task_id']==o
  actual={x['task_id'] for x in r['input'] if 'task_id' in x};expected=set(t['depends_on'])
  # Historical DB02 uses IF01 as an additional consumed typed receipt.
  assert actual==(expected|({'IF01'} if o=='DB02' else set())),(o,actual,expected)
  if o=='SRC01':
   assert sha(rp)==SRC_PIN and r['content_digest']=='8b5eaf476a1ff0cb61c3bcb79957ff5b01cad4bf2bfaf161b6cc3620ab8cfc96'
   assert len(r['input'])==6 and all('task_id' not in x for x in r['input'])
   # Legacy preservation contract records six source artifacts rather than task inputs.
   # Keep the exact independently accepted digest; do not assert uniform formula.
   assert r['scope_restriction']['rights']=='HOLD_NO_PUBLICATION_OR_REDISTRIBUTION'
   for x in r['input']:artifact(x);counts['legacy_source_inputs']+=1
   counts['legacy_digest_exception']+=1
  else:
   assert r['content_digest']==dig(dict(input=r['input'],output=r['output'])),o
   counts['canonical_content_digests']+=1
   for x in r['input']:
    assert current(x,rs[x['task_id']]),(o,x['task_id'])
    counts['current_task_inputs']+=1
    for v in x['specific_refs']:artifact(v);counts['input_specific_refs']+=1
  for v in r['output']:artifact(v);counts['output_artifacts']+=1
  qp=t.get('qualification_receipt');q=None
  if qp:
   p=ROOT/qp;q=load(p);assert p.read_bytes()==git('show',HEAD+':'+qp)
   assert q['state']=='QUALIFIED_LOCAL' and q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input']
   for v in q['output']:artifact(v);counts['qualification_output_artifacts']+=1
   counts['qualification_current_tuple']+=1
  rows.append(dict(task=o,state=t['status'],receipt_path=t['current_receipt'],receipt_sha256=sha(rp),content_digest=r['content_digest'],version=r.get('version',r['exact_head']),direct_predecessors=sorted(expected),consumed_tasks=sorted(actual),qualification_path=qp,qualification_sha256=sha(ROOT/qp) if qp else None))
 assert counts['current_task_inputs']==372 and counts['input_specific_refs']==872 and counts['output_artifacts']==1581 and counts['qualification_current_tuple']==36 and counts['canonical_content_digests']==71 and counts['legacy_source_inputs']==6
 req=ts['V01']['requirements'];assert len(req)==21 and all(ts[x['task_id']]['status']==x['receipt'] and x['task_id'] in rs for x in req)
 assert set(ts['V01']['depends_on'])=={x['task_id'] for x in req}
 assert ts['V01']['status']=='READY' and all(ts[o]['status']=='PLANNED' for o in ('G03','G04','V02','G05','REL01'))
 # Exact scope: no authorization or full professional coverage from receipt integrity.
 out=dict(status='AUTHOR_REGISTERED_CLOSURE_PREFLIGHT_NOT_GATE_ACCEPTANCE',registered_head=HEAD,registered_tree=TREE,task_dag_sha256=sha(d),task_count=78,current_receipts=72,counts=dict(counts),rows=rows,V01_direct_predecessors=[x for x in rows if x['task'] in ts['V01']['depends_on']],V01_state='READY',later_gate_states={o:ts[o]['status'] for o in ('G03','G04','V02','G05','REL01')},legacy_exceptions=[dict(task='SRC01',exact_receipt_sha256=SRC_PIN,review_comment=7226990636,scope='Reviewed restricted preservation, all six source input and three output pins actual, legacy content digest differs from uniform input/output canonical formula; not reclassified or rewritten, later freeze must explicitly account for this exception.'),dict(task='DB02',scope='Additional actual IF01 typed receipt is current; preserve actual consumed tuple, no DAG edge added.')],full_CQ_LC='NOT_RUN',professional_depth='NOT_ESTABLISHED',qualification_scope='RESTRICTED',publication='NOT_AUTHORIZED')
 (HERE/'preflight-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('PREFLIGHT',dict(counts),len(req),'V01 predecessors')
if __name__=='__main__':main()
