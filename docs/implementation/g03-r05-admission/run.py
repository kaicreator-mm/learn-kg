"""R05 exact closure audit, restricted admission enforcement and consumer impact."""
import sys,json,hashlib,importlib.util,collections,copy,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 p=D/'g03-scope-adjudication/adjudication-input.json';g=D/'g03-r01-r05-source-rebuild/results.json'
 packet=load(p);s=importlib.util.spec_from_file_location('dur_r05',D/'v01-durable-cq/run.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d);im=d.imp()
 try:
  # Original #53 packet includes the 18-root closure plus the separately loaded shopping root.
  shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
  gate=RestrictedAdmission(im,p,g)
  assert len(gate.records)==12601 and len(gate.edges)==29971 and len(gate.excluded)==1031
  assert len(gate.guard_edges)==106
  cases=[]
  def check(id,actual,expected):
   assert actual==expected,(id,actual,expected);cases.append(dict(id=id,actual=actual,author_expected=expected))
  a=next(iter(gate.pairs))[0]
  def request(k,consumer=a,op='EXACT_COMPOSITION_REFERENCE'):
   r=gate.records[k]
   return dict(mode='RESTRICTED_RESEARCH',operation=op,ref=ref(k),manifest_sha256=gate.manifests[k[:2]],record_sha256=dig(r),consumer=ref(consumer),conditions=r['conditions'],negative_boundary=r['negative_boundary'])
  # Persist the exact policy, then require a binding before any lookup.
  mp=H/'admission-manifest.json';save(mp,gate.manifest());pin=sha(mp)
  a0,k0=next(iter(gate.pairs));x0=request(k0,a0)
  check('manifest:unbound',gate.lookup(x0)['status'],'HOLD_MANIFEST_UNBOUND')
  check('manifest:bad_pin',gate.bind_manifest(mp,'0'*64),'HOLD_MANIFEST_PIN_OR_POLICY')
  with tempfile.TemporaryDirectory() as td:
   tamper=Path(td)/'manifest.json'
   m=gate.manifest();m['approval']='GRANTED';save(tamper,m)
   check('manifest:self_resealed_approval',gate.bind_manifest(tamper,sha(tamper)),'HOLD_MANIFEST_PIN_OR_POLICY')
   m=gate.manifest();m['excluded']=m['excluded'][1:];save(tamper,m)
   check('manifest:self_resealed_exclusion_removal',gate.bind_manifest(tamper,sha(tamper)),'HOLD_MANIFEST_PIN_OR_POLICY')
   check('manifest:missing',gate.bind_manifest(Path(td)/'absent',pin),'HOLD_MANIFEST_PIN_OR_POLICY')
  check('manifest:valid',gate.bind_manifest(mp,pin),'BOUND_RESTRICTED_RESEARCH_ONLY')
  for k in sorted(gate.excluded):
   check('excluded:'+str(k),gate.lookup(request(k))['status'],'HOLD_EXCLUDED_OR_NONCANDIDATE')
  # All explicit pair occurrences; no inferred eligibility for a whole owner.
  for (a,k) in sorted(gate.pairs):
   expected='HOLD_POTENTIAL_EXCLUDED_DEPENDENCY' if k in gate.tainted else 'RESTRICTED_RESEARCH_REFERENCE_ONLY'
   check('pair:'+str((a,k)),gate.lookup(request(k,a))['status'],expected)
  # Every potentially tainted nonclaim and every noncandidate record denied
  # in the query/view/derived interface; no view returned by default.
  view_kinds={'Case','Validation','Relation','ConditionSpec','CompositionSpec','EvaluationProtocol','FlowSpec','PolicySpec','TaskSpec','SkillType','LearningObject','ObservationSpec'}
  checked_views=0
  for k,r in sorted(gate.records.items()):
   if r['kind'] not in view_kinds:continue
   expected='HOLD_EXCLUDED_OR_NONCANDIDATE' if k in gate.nonactive else 'HOLD_POTENTIAL_EXCLUDED_DEPENDENCY' if k in gate.tainted else 'HOLD_NOT_EXPLICITLY_ADMITTED'
   check('view:'+str(k),gate.lookup(request(k,op='VIEW_OR_DERIVED'))['status'],expected);checked_views+=1
  for z in gate.guard_edges:
   k=key(z['source']);b=key(z['target']['ref']);v=gate.lineage(ref(k))
   assert v['active_premise_approval']=='NOT_GRANTED' and any(x['target']==ref(b) for x in v['links'])
  positive=next((a,k) for a,k in sorted(gate.pairs) if k not in gate.tainted)
  a,k=positive;x=request(k,a)
  for field,value,expected in [('mode','APPROVED','HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'),('mode','PUBLIC','HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'),('operation','ACTIVE_PREMISE','HOLD_NOT_EXPLICITLY_ADMITTED'),('record_sha256','0'*64,'HOLD_PIN'),('manifest_sha256','0'*64,'HOLD_PIN'),('conditions',[],'HOLD_SCOPE'),('negative_boundary','OTHER','HOLD_SCOPE'),('ref',dict(ref(k),version='STALE'),'HOLD_IDENTITY'),('consumer',dict(ref(a),version='STALE'),'HOLD_IDENTITY')]:
   check('probe:'+field+':'+str(value),gate.lookup(dict(x,**{field:value}))['status'],expected)
  check('probe:extra_approval',gate.lookup(dict(x,approved=True))['status'],'HOLD_REQUEST')
  check('probe:unbound_consumer',gate.lookup(dict(x,consumer=ref(k)))['status'],'HOLD_NOT_EXPLICITLY_ADMITTED')
  # Both exact D4 claims: whole reverse graph vs conservative consumption path.
  dc={k for k in gate.excluded if k[4] in ('K01.01.04.D4.04','K01.01.04.D4.06')}
  assert len(dc)==2
  def summarize(seeds):
   all_=gate.closure(seeds,False);act=gate.closure(seeds,True)
   def group(xs):return dict(sorted(collections.Counter(k[3] for k in xs).items()))
   return dict(seed_refs=[ref(k) for k in sorted(seeds)],all_reverse_count=len(all_),potential_consumption_count=len(act),all_reverse_by_kind=group(all_),potential_by_kind=group(act),all_reverse_refs=[ref(k) for k in sorted(all_)],potential_refs=[ref(k) for k in sorted(act)])
  target=summarize(dc);aggregate=summarize(gate.excluded)
  # Actual receipt consumption, not the declared DAG. Verify all pins.
  ts={t['id']:t for t in load(D/'task-dag.json')['tasks']};receipts={t:load(ROOT/z['current_receipt']) for t,z in ts.items() if z.get('current_receipt')}
  assert len(receipts)==73
  reverse=collections.defaultdict(set);input_n=0;legacy_n=0;output_n=0;specific_n=0
  for t,r in receipts.items():
   receipt_pin=next(v for v in packet['consumption'] if v['task']==t)
   assert sha(ROOT/ts[t]['current_receipt'])==receipt_pin['receipt']['sha256']
   assert r['content_digest']==receipt_pin['content_digest']
   for v in r['output']:assert sha(ROOT/v['path'])==v['sha256'];output_n+=1
   for i in r['input']:
    if 'task_id' not in i:
     assert t=='SRC01' and sha(ROOT/i['path'])==i['sha256'];legacy_n+=1;continue
    o=i['task_id'];rr=receipts[o];assert i['receipt_id']==rr['receipt_id'] and i['content_digest']==rr['content_digest'] and i['version']==rr.get('version',rr['exact_head'])
    for x in i['specific_refs']:assert sha(ROOT/x['path'])==x['sha256'];specific_n+=1
    reverse[o].add(t);input_n+=1
  assert (input_n,legacy_n,specific_n,output_n)==(393,6,895,1676)
  def consumer_closure(seeds):
   done=set(seeds);front=list(seeds)
   while front:
    o=front.pop()
    for t in reverse[o]:
     if t not in done:done.add(t);front.append(t)
   return sorted(done)
  # This is impact review worklist, not assertion every record is consumed
  # semantically by every downstream task.
  impacted=consumer_closure({k[2] for k in gate.closure(dc,False) if k[2] in receipts})
  # Trace the shortest actual typed reference chain to a nonactive seed
  # for each potentially affected composition. A chain is not proof of entailment.
  predecessor={};seen=set(gate.nonactive);q=collections.deque(sorted(seen))
  while q:
   node=q.popleft()
   for origin,pointer,role in sorted(gate.reverse[node]):
    if role!='POTENTIAL_CONSUMPTION' or origin in seen:continue
    seen.add(origin);predecessor[origin]=(node,pointer,role);q.append(origin)
  assert seen==gate.tainted
  def witness(k):
   trail=[]
   while k in predecessor:
    t,ptr,role=predecessor[k];trail.append(dict(origin=ref(k),pointer=ptr,target=ref(t),role=role));k=t
   return dict(path=trail,seed=ref(k),seed_status=gate.records[k]['status'],seed_excluded_claim=k in gate.excluded)
  comp=[]
  for row in packet['composition_owners']:
   for z in row['composition_records']:
    k=key(z['ref']);comp.append(dict(ref=z['ref'],potential_exclusion= k in gate.tainted,reverse_exclusion_impact=k in gate.impact,potential_witness=witness(k) if k in gate.tainted else None,direct_excluded_claims=[v['ref'] for v in z['dependencies'] if key(v['ref']) in gate.excluded]))
  assert len(comp)==18 and all(not v['direct_excluded_claims'] for v in comp)
  # All648 topics receive explicit current partition; not professional closure.
  topics=[]
  for t in packet['topic_rows']:
   ks=[k for k,z in gate.claimrows.items() if z['requirement_id']==t['requirement_id']]
   assert len(ks)==len(t['claim_routes'])
   topics.append(dict(requirement=t['requirement_id'],owner=t['owner'],original_depth=t['full_depth'],excluded=sum(k in gate.excluded for k in ks),remaining_restricted_or_review_only=sum(k not in gate.excluded for k in ks),approved=0,view_admission='DEFAULT_DENY_UNLESS_FUTURE_EXACT_APPROVAL',professional_closure='NOT_ADJUDICATED_BY_THIS_GATE'))
  assert len(topics)==648
  assert sha(mp)==pin and gate.bound_manifest_sha256==pin
  save(H/'impact.json',dict(status='ACTUAL_REVERSE_REFERENCE_AND_RECEIPT_IMPACT_NOT_REQUALIFICATION',edge_roles=dict(collections.Counter(v[3] for v in gate.edges)),target_D4_04_D4_06=target,all_excluded=aggregate,nonactive_records=len(gate.nonactive),potential_tainted_records=len(gate.tainted),actual_receipt_inputs=input_n,legacy_inputs=legacy_n,specific_refs=specific_n,outputs_checked=output_n,receipts_checked=len(receipts),target_affected_task_review_worklist=impacted,all_exclusion_affected_task_review_worklist=consumer_closure({k[2] for k in gate.impact if k[2] in receipts}),composition_records=comp,topics=topics))
  save(H/'results.json',dict(status='AUTHOR_RESTRICTED_GATE_EXECUTED_PENDING_INDEPENDENT_REVIEW',manifest_sha256=sha(H/'admission-manifest.json'),impact_sha256=sha(H/'impact.json'),records=len(gate.records),edges=len(gate.edges),excluded=len(gate.excluded),lineage_edges_checked=len(gate.guard_edges),pairs=len(gate.pairs),pair_occurrences=len(load(g)['scope_guard']['direct_composition_claim_occurrences']),views_checked=checked_views,cases=cases,case_count=len(cases),approved=0,formal_registration='NOT_PERFORMED'))
  print('GATE',len(gate.records),len(gate.edges),'EXCLUDED',len(gate.excluded),'PAIRS',len(gate.pairs),'VIEWS',checked_views,'CHECKS',len(cases),'TARGET',target['all_reverse_count'],target['potential_consumption_count'],'ALL',aggregate['all_reverse_count'],aggregate['potential_consumption_count'],'TASKS',len(impacted),'RECEIPT_INPUTS',input_n)
 finally:im.close()
if __name__=='__main__':main()
