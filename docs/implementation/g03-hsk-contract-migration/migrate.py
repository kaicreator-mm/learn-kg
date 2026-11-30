"""Build successor contracts without changing any historical receipt-bound bytes."""
import json,hashlib,copy,subprocess
from impact import analyze
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def rel(p):return p.relative_to(R).as_posix()
def pin(p):return dict(path=rel(p),sha256=sha(p))
def old(path):
 return json.loads(subprocess.check_output(['git','show','f2975f5181dfd17b475a90278e2947936299a51a:'+path],cwd=R))
base=old('docs/implementation/task-dag.json');ts={t['id']:t for t in base['tasks']};assert len(ts)==78 and 'S03' not in ts
affected=['S01','A01','A02','A05','DB03','V01']
# Actual current receipt pins and consumption edges; historical receipt remains authoritative for its old scope.
rows=[];consumers={}
for id,t in ts.items():
 for dep in t['depends_on']:consumers.setdefault(dep,set()).add(id)
 if not t.get('current_receipt'):continue
 p=R/t['current_receipt'];r=load(p)
 for z in r['output']:assert sha(R/z['path'])==z['sha256'],(id,z['path'])
 for v in r['input']:
  for z in v.get('specific_refs',[]):assert sha(R/z['path'])==z['sha256'],(id,z['path'])
 if id in affected:
  rows.append(dict(task=id,old_receipt=pin(p),old_receipt_id=r['receipt_id'],old_content_digest=r['content_digest'],old_output_count=len(r['output']),old_input_count=len(r['input']),state='SUCCESSOR_REQUALIFICATION_REQUIRED',successor_receipt=None,old_scope='HISTORICAL_RESTRICTED_ONLY'))
assert len(rows)==6
union=analyze(ts,affected);save(H/'impact-plan.json',union)
impact=set(affected);changed=True
while changed:
 n=impact|{c for d in impact for c in consumers.get(d,set())};changed=n!=impact;impact=n
# Direct actual receipt pin dependencies differ from graph edges: both retained.
v=load(R/ts['V01']['current_receipt'])
s03=next(x for x in v['scope_restriction']['mandatory_downstream'] if x['id']=='G03-S03')
assert len(s03['cq'])==8
orig=R/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json'
cq=load(orig);assert len(cq['items'])==26
replacements={
'CQ09':('HSK相关明确任务构念、评价条件及信度/误差独立算例（适用时）','保留效度构念、信度/误差适用时独立oracle及公平反例'),
'CQ11':('HSK购物与时间确认任务的同类型策略、独立任务/构念/量规及不同条件','共享策略类型、保留任务语义和适用条件；两具体学科正向见证延期'),
'CQ25':('HSK及通用包实际依赖闭包、不同HSK任务类型绑定、按需路由日志','类型复用、实体及条件分离、无关学科库零打开；两具体学科正向见证延期')}
for z in cq['items']:
 if z['id'] in replacements:
  z['historical_positive']=copy.deepcopy(z['fixture_spec'])
  z['historical_expected_positive']=z['original_expected_positive']
  z['fixture_spec']['positive_input'],z['fixture_spec']['expected_positive']=replacements[z['id']]
  z['original_expected_positive']=replacements[z['id']][1]
  z['scope']='HSK_SUCCESSOR_PENDING_REQUALIFICATION'
  if z['id']!='CQ09':z['deferred_positive']='TWO_CONCRETE_SUBJECT_WITNESS_FUTURE_VERSION'
  if z['id']=='CQ25':
   z['fixture_spec']['negative_input']+='；未知/非HSK具体学科请求'
   z['fixture_spec']['expected_negative']+='；不支持学科在导入前拒绝'
cq['status']='HSK_ONLY_SUCCESSOR_CONTRACT_PENDING_INDEPENDENT_REGISTRATION'
cq['historical_contract']=pin(orig)
save(H/'cq-contract.json',cq)
coverage=load(D/'coverage-ledger.json')
for z in coverage['items']:
 if z['id'] in replacements:
  z['historical_expected_positive']=z['expected_positive'];z['expected_positive']=replacements[z['id']][1];z['hold_or_na_reason']='HSK successor exact fixture/oracle and independent requalification required; no automatic PASS/NA'
for z in coverage['items']:
 if z['id']=='CQ25':
  z['historical_expected_negative']=z['expected_negative'];z['expected_negative']+='；不支持学科在导入前拒绝'
coverage['status']='HSK_SUCCESSOR_PENDING_INDEPENDENT_REQUALIFICATION';coverage['historical_contract']=pin(D/'coverage-ledger.json')
save(H/'coverage-ledger.json',coverage)
s01=load(D/'s01/scope-candidate.json');s01['historical_scope']=pin(D/'s01/scope-candidate.json');s01['scope_policy']+=' Concrete subject HSK only; retain all general K/H/P/F/A/E predicates, defer only second-subject positive witness; no automatic NA.';s01['cq_lc']['successor_fixture_plan']=pin(H/'cq-contract.json');s01['status']='HSK_SUCCESSOR_PENDING_INDEPENDENT_REQUALIFICATION';save(H/'s01-successor.json',s01)
inv=load(R/'docs/drafts/s01-scope-inventory.json');assert len(inv['topics'])==823
# Preserve all topic IDs and general teaching/learning methods. Concrete-subject examples in K14 not removed or marked NA.
inv['concrete_subject_scope']='HSK_ONLY';inv['historical_inventory']=pin(R/'docs/drafts/s01-scope-inventory.json')
inv['subject_example_policy']='K14 and other common methods retained; no new non-HSK concrete curriculum; assess applicability per predicate, no blanket NA.'
inv['status']='HSK_SUCCESSOR_PENDING_INDEPENDENT_REQUALIFICATION'
save(H/'scope-inventory.json',inv)
# Actual successor DAG preserves all states/receipts/edges until independent registration.
dag=copy.deepcopy(base)
for t in dag['tasks']:
 if t['id']=='V01':t['acceptance']=t['acceptance'].replace('HSK与最小第二学科','当前具体学科仅HSK；逐CQ/LC适用正负例、显式延期及独立oracle，第二学科正向见证延期')
 if t['id']=='DB03':t['acceptance']+='；当前HSK/通用包精确闭包，不支持学科在导入前拒绝，无关包零打开；保留通用扩展及负例'
 if t['id']=='S01':t['acceptance']+='；具体学科仅HSK，历史分类保留，逐谓词适用性裁决'
 if t['id'] in ('A01','A02','A05'):t['acceptance']+='；HSK不同任务类型/构念/条件分离，第二学科正向见证延期，保留类型与路由隔离'
 if t['id'] in ('G03','G04','V02','G05','REL01'):t['acceptance']+='；须绑定经独立注册的HSK范围合同、当前受影响收据及逐项显式延期，不改变原门禁'
dag['current_task_state_note']+='; HSK-only successor contract candidate, no state or receipt pointer promoted'
save(H/'task-dag.json',dag)
# Markdown successor matches all changed acceptance cells.
md=(D/'task-dag.md').read_text()
for oldt,t in zip(base['tasks'],dag['tasks']):
 if oldt['acceptance']!=t['acceptance']:
  # Some Markdown cells are shortened: preserve historical table and append exact authoritative acceptance delta.
  prefix='| '+t['id']+' |';lines=md.splitlines();i=next(i for i,line in enumerate(lines) if line.startswith(prefix));assert lines[i].endswith(' |');lines[i]=lines[i].rsplit(' | ',1)[0]+' | '+t['acceptance']+' |';md='\n'.join(lines)+'\n'
(H/'task-dag.md').write_text(md.replace('(task-execution-contract.md)','(../task-execution-contract.md)'))
l=(D/'learning-lifecycle-acceptance.md').read_text()
l=l.replace('能否复用通用过程到不同学科且隔离无关库？','能否复用通用过程到不同HSK任务且隔离无关学科库？').replace('复用辨别/反馈模板到汉语和另一个最小学科示范','复用辨别/反馈模板到HSK购物与时间确认不同任务；独立任务/构念/量规和条件，实际按需路由').replace('LC11第二学科可用原创且专业可核证的小切片，不要求全量英语/数学导入。','LC11当前HSK单学科；第二学科正向见证延期至后续版本，保留历史见证与通用扩展、隔离及拒绝合同。不支持具体学科在导入前拒绝。')
(H/'learning-lifecycle-acceptance.md').write_text(l)
(H/'source-calibration.md').write_text((R/'docs/drafts/s01-source-calibration.md').read_text()+'\n## HSK后继范围\n具体学科仅HSK；所有K01–K19通用方法与原来源权利/资格边界保持，不因延期其他具体学科而自动认定任一D3不适用。\n')
decision=R/'docs/product/decision-index.md'
add='\n- D007 R2（Owner明确，#97独立方向接受7284965662）：当前v0.1.0具体学科仅HSK；其他具体学科建设及新增两学科正向见证延期。保留通用学习科学、跨域类型/隔离、历史证据和文本优先合同。精确后继合同见 docs/implementation/g03-hsk-contract-migration；正式收据迁移待独立验收，非G03通过。\n'
# No changes to old receipt-bound files; append only once.
if 'D007 R2（Owner明确' not in decision.read_text():decision.write_text(decision.read_text()+add)
# Ensure no state/deps/receipt pointers changed in candidate.
for a,b in zip(base['tasks'],dag['tasks']):
 assert all(a.get(k)==b.get(k) for k in ('id','status','depends_on','requirements','current_receipt','qualification_receipt','output_receipt'))
for a,b in zip(load(orig)['items'],cq['items']):
 assert all(a[k]==b[k] for k in ('id','lc_id','owner','route','original_expected_negative','status'))
 if a['id'] not in replacements:assert a==b
out=dict(status='CANDIDATE_SUCCESSOR_NOT_REGISTERED',scope_review=7284965662,affected=rows,transitive_dag_impact=sorted(impact),impact_count=len(impact),old_dag=pin(D/'task-dag.json'),old_cq=pin(orig),s03_source=pin(R/ts['V01']['current_receipt']),s03=s03,mandatory_downstream=v['scope_restriction']['mandatory_downstream'],denominators=dict(dag=78,professional=648,original=208,complement=440,process=108,cq=26,lc=12),gate_accepted=False)
save(H/'migration-results.json',out)
for p in (H/'learning-lifecycle-acceptance.md',H/'source-calibration.md'):
 p.write_text('\n'.join(line.rstrip() for line in p.read_text().splitlines())+'\n')
s01=load(H/'s01-successor.json')
s01['authoritative_successor_contracts']={k:pin(H/f) for k,f in [('fixture','cq-contract.json'),('ledger','coverage-ledger.json'),('inventory','scope-inventory.json'),('source_calibration','source-calibration.md')]}
s01['contract_precedence']='After independent registration only, use these exact successor pins for HSK current scope; old fixture/ledger/inventory/source links are historical evidence, never alternative current contract. Before registration successor HOLD; no active gate changes.'
save(H/'s01-successor.json',s01)
out['receipt_graph_impact']=union['receipt_reachable'];out['union_impact']=union['union_reachable'];out['union_impact_count']=len(union['union_reachable']);out['impact_plan']=pin(H/'impact-plan.json')
save(H/'migration-results.json',out)
print('CONTRACTS',26,'DAG',78,'DIRECT',len(rows),'TRANSITIVE',len(impact),'S03',s03['id'])
