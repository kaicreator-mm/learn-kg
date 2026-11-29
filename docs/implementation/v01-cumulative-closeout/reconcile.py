"""Cumulative byte/identity/assertion reconciliation, not a new oracle or formal receipt."""
import json,hashlib,subprocess,collections,base64,gzip
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
REG='996356965743f70480b4bd827f15ca035f22e1c1'
TREE='00e26ca6ce3ed51af11e2ecbbffcb4b1ddd542f4'
MERGE='6a2ec5a27be5b0a7866ab9a20a83d373f16cb797'
SETS=[
 ('v01-full-w145','cff8e5626b959fc57efb34204ed1fc2da1135013','7f359133d82e7e979fe15300a0b59848d15750cc','1efc300e12c216afcac257dfc9c0413d330f0344','17544dbceaedffc4164cf22564fa33b679dc4f34',48,7251151563,'09c392bd3c87f289351f52d801012eee85d9a2e2076f65580c8f79b90c648c5e','1395273df615cdcedce72d28e305aac94892da21ff6ed9f818e997ad3d44722a','c5a6ef40cf307e0498cbf5bc2aac57b283d65c90e1933789f8e298af53275824',40,92),
 ('v01-full-w23','6e9bbe1e1539a1e29042d5ddc6a1590e6b4e6224','2bd16e5d3c94226fd80db9bfca51e1fe20e93ba0','2d66440accffd86aec3b40f10f64136838bc6588','5a7fda519b02aa0feac8095755298c3eec677875',49,7251827870,'5fce394357c9e27c728a847d9dc220c198614dd4954b563338d3ca84670833f5','1f932c5d621aca60650545b556e6db4b05d564e2f875dfd4fb3f3a9b497c2e79','d0f6b06c812af51e1ec32015a098e6bb738cf37c221c60d733a90263781c76b6',54,54)]
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/kaicreator-mm/learn-kg/'+path],cwd=ROOT))
def check_tree(h,t):assert git('rev-parse',h+'^{tree}').decode().strip()==t
def unchanged(path,h):assert path.read_bytes()==git('show',h+':'+rel(path))
def main():
 check_tree(REG,TREE)
 assert git('rev-parse',MERGE+'^1',MERGE+'^2').decode().split()==[SETS[1][3],SETS[0][3]]
 subprocess.check_call(['git','merge-base','--is-ancestor',MERGE,'HEAD'],cwd=ROOT)
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',REG,'HEAD').strip()
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',REG).strip()
 required=load(ROOT/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json')['items']
 work=load(D/'v01-resource-authority/full-suite-worklist.json')
 pre=load(D/'v01-resource-authority/preflight-results.json')
 assert pre['registered_head']==REG and pre['registered_tree']==TREE and pre['current_receipts']==72
 current={x['task']:x for x in pre['rows']}
 ts={x['id']:x for x in load(D/'task-dag.json')['tasks']}
 assert ts['V01']['status']=='READY' and len(ts['V01']['depends_on'])==21
 for o in ts['V01']['depends_on']:
  z=current[o];p=ROOT/ts[o]['current_receipt'];assert sha(p)==z['receipt_sha256'];unchanged(p,REG)
  r=load(p);assert r['content_digest']==z['content_digest']
  for x in r['output']:assert sha(ROOT/x['path'])==x['sha256']
 bindings=[];allcases={};original={}
 for folder,head,tree,adopt,adopt_tree,issue,comment_id,oh,rh,eh,n,a in SETS:
  check_tree(head,tree);check_tree(adopt,adopt_tree)
  assert git('rev-parse',adopt+'^').decode().strip()==head
  base=D/folder;ex=base/'execution';f=load(base/'fixtures.json');o=load(ex/'oracle.json');r=load(ex/'results.json');rc=load(ex/'receipt.json')
  assert sha(ex/'oracle.json')==oh and sha(ex/'results.json')==rh and sha(ex/'receipt.json')==eh
  assert o['exact_head']==head and o['tree']==tree and o['task_issue']==issue and o['registered_head']==REG
  assert o['fixture_sha256']==sha(base/'fixtures.json')==r['fixture_sha256']
  assert o['implementation_sha256']==sha(base/'run.py')==r['implementation_sha256']
  assert r['reviewed_head']==head and r['reviewed_tree']==tree and r['oracle_review_comment']==comment_id and r['oracle_sha256']==oh
  assert r['passed']==r['total']==len(r['cases'])==n and rc['passed']==n
  for p in (base/'fixtures.json',base/'run.py',base/'build_fixtures.py',base/'README.md'):unchanged(p,head)
  for p in ex.iterdir():unchanged(p,adopt)
  for p,h in f['source_pins'].items():assert sha(ROOT/p)==h
  c=api('issues/comments/'+str(comment_id));assert c['issue_url'].endswith('/issues/'+str(issue))
  body=c['body'];assert 'RESULT=INDEPENDENT_ORACLE_SEALED' in body and 'ORACLE_SHA256='+oh in body
  if issue==48:raw=body.split('## Canonical oracle JSON')[1].split('```json\n')[1].split('\n```')[0].encode()
  else:
   t=''.join(body.split('\nORACLE_PAYLOAD_BEGIN\n')[1].split('\nORACLE_PAYLOAD_END')[0].split());assert hashlib.sha256(t.encode()).hexdigest()=='21ffb98d8bfae0e617ce8440e8c8abbbc119663722b0996fd83de8ac5357bcd4';raw=gzip.decompress(base64.b64decode(t,validate=True))
  assert raw==(ex/'oracle.json').read_bytes()
  fc={v['id']:v for v in f['cases']};assert set(fc)==set(o['expected'])=={v['id'] for v in r['cases']}
  count=0
  for v in r['cases']:
   id=v['id'];assert id not in allcases
   assert v['cq']==fc[id]['cq'] and v['input_sha256']==fc[id]['input_sha256']==dig(fc[id]['input'])
   checks=o['expected'][id]['assertions'];assert len(checks)==len(v['checks']) and checks
   for x,y in zip(checks,v['checks']):
    z=v['actual']
    for k in x['path']:z=z[k]
    assert canon(z)==canon(x['equals'])==canon(y['actual'])==canon(y['expected']) and y['path']==x['path'] and y['pass_'] is True
    count+=1
   assert v['passed'] is True
   allcases[id]=dict(cq=v['cq'],input_sha256=v['input_sha256'],actual_sha256=dig(v['actual']),oracle_assertions=len(checks),assertions_pass=True,actual_status=v['actual'].get('status',v['actual'].get('decision','STRUCTURED_RESULT')) if isinstance(v['actual'],dict) else v['actual'],source=folder)
  assert count==a
  for x in f['requirements']:
   assert x['id'] not in original;original[x['id']]=x
  bindings.append(dict(folder=folder,tested_head=head,tested_tree=tree,evidence_head=adopt,evidence_tree=adopt_tree,oracle_comment=comment_id,oracle_path=rel(ex/'oracle.json'),oracle_sha256=oh,fixture_path=rel(base/'fixtures.json'),fixture_sha256=sha(base/'fixtures.json'),implementation_path=rel(base/'run.py'),implementation_sha256=sha(base/'run.py'),results_path=rel(ex/'results.json'),results_sha256=rh,execution_receipt_sha256=eh,cases=n,assertions=a,execution_scope='INDEPENDENT_ACCEPT_SCOPED' if issue==48 else 'AUTHOR_EXECUTED_PENDING_INDEPENDENT_ACCEPTANCE',execution_review_comment=7251827870 if issue==48 else None))
 assert len(allcases)==94 and sum(v['oracle_assertions'] for v in allcases.values())==146
 assert len(required)==len(original)==26 and sum(x['lc_id'] is not None for x in required)==12
 scope=load(HERE/'scope.json')['entries'];assert set(scope)==set(original)
 rows=[]
 for req,w in zip(required,work['rows']):
  id=req['id'];assert id==w['id'] and original[id]==w
  assert req['fixture_spec']==w['original_fixture_spec'] and req['route']==w['route'] and req['lc_id']==w['lc_id']
  for b in w['required_current_receipts']:
   z=current[b['task']];assert z['receipt_sha256']==b['receipt_sha256'] and z['content_digest']==b['content_digest'] and z['qualification_sha256']==b['qualification_sha256']
  q=scope[id];caseids=[k for k,v in allcases.items() if v['cq']==id]
  used=q['positive']+q['negative'];assert len(set(used))==len(used) and set(used).issubset(caseids) and q['negative']
  assert q['positive'] or q.get('blocked')
  rows.append(dict(cq=id,lc=req['lc_id'],requirement=req,required_current_receipts=w['required_current_receipts'],actual_cases=[dict(id=k,**allcases[k]) for k in caseids],positive_scope_case_ids=q['positive'],negative_or_boundary_case_ids=q['negative'],other_case_ids=[k for k in caseids if k not in used],blocked_positive=q.get('blocked'),scope_limit=q['limit'],assertion_replay='PASS',full_positive='NOT_RUN_BLOCKED' if not q['positive'] else 'PARTIAL_POSITIVE_BLOCKED' if q.get('blocked') else 'SCOPED_POSITIVE_ONLY',full_CQ_LC='NOT_GRANTED',independent_scope_disposition='PENDING_CUMULATIVE_REVIEW'))
 # All case evidence is mapped exactly once, including any supplemental boundary case.
 assert sum(len(r['actual_cases']) for r in rows)==94
 out=dict(status='CANDIDATE_V01_ADJUDICATION_INPUT_NOT_FORMAL_RECEIPT',registered_head=REG,registered_tree=TREE,adopted_merge=MERGE,requirements_sha256=sha(ROOT/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json'),worklist_sha256=sha(D/'v01-resource-authority/full-suite-worklist.json'),preflight_sha256=sha(D/'v01-resource-authority/preflight-results.json'),scope_sha256=sha(HERE/'scope.json'),registered_paths_unchanged=len(git('ls-tree','-r','--name-only',REG).splitlines()),V01_current_predecessors=[current[o] for o in ts['V01']['depends_on']],source_sets=bindings,cases=94,assertions=146,full_CQ_LC_pass=0,blocked_positive_CQ=[r['cq'] for r in rows if r['blocked_positive']],rows=rows,formal_registration='NOT_PERFORMED',actual_authority='UNBOUND',publication='NOT_AUTHORIZED')
 (HERE/'adjudication-input.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('RECONCILED',len(rows),'CQ',sum(r['lc'] is not None for r in rows),'LC',len(allcases),'cases',146,'assertions',len(out['V01_current_predecessors']),'predecessors')
 print('BLOCKED',out['blocked_positive_CQ'],'FULL_CQ_LC_PASS=0')
if __name__=='__main__':main()
