"""Exact combined declared/observed receipt dependency analysis, no future receipt invented."""
import json,hashlib,heapq
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(p.read_text())
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def analyze(ts,affected):
 receipts={k:load(R/t['current_receipt']) for k,t in ts.items() if t.get('current_receipt')}
 es={};counts=Counter();cache={};record_cache={}
 def edge(a,b,source):
  assert a in ts and b in ts and a!=b
  es.setdefault((a,b),set()).add(source)
 def filecheck(z):
  p=z['path']
  if p not in cache:cache[p]=sha(R/p)
  assert cache[p]==z['sha256'],p
 def recordcheck(z):
  p=z['path']
  if p not in record_cache:
   rr=[json.loads(line) for line in (R/p).read_text().splitlines() if line.strip()]
   record_cache[p]=rr
  found=[r for r in record_cache[p] if r.get('stable_id')==z['stable_id'] and ('kind' not in z or r.get('kind')==z['kind']) and dig(r)==z['record_sha256']]
  assert len(found)==1,(p,z['stable_id'])
 for id,t in sorted(ts.items()):
  for dep in t['depends_on']:edge(dep,id,'DAG')
  if id not in receipts:continue
  r=receipts[id]
  for z in r['output']:filecheck(z);counts['output_pins']+=1
  for v in r['input']:
   if 'task_id' not in v:filecheck(v);counts['raw_inputs']+=1;continue
   p=v['task_id'];edge(p,id,'RECEIPT');counts['receipt_edges']+=1
   q=receipts[p]
   assert all(v[k]==q[k] for k in ('receipt_id','content_digest')),(id,p)
   if 'version' in q:assert v['version']==q['version'],(id,p)
   else:assert p=='SRC01' and v['version']==q['exact_head'],(id,p)
   for z in v['specific_refs']:
    filecheck(z);counts['specific_refs']+=1
    if 'record_sha256' in z:recordcheck(z);counts['record_refs']+=1
 def reachable(src):
  reached=set(affected)
  while True:
   nxt=reached|{b for (a,b),sources in es.items() if a in reached and sources&src}
   if nxt==reached:return reached
   reached=nxt
 dg=reachable({'DAG'});rg=reachable({'RECEIPT'});un=reachable({'DAG','RECEIPT'})
 assert len(dg)==75 and len(rg)==71 and len(un)==76 and set(ts)-un=={'DB01','SRC01'}
 assert es['IF01','DB02']=={'RECEIPT'} and 'RECEIPT' in es['DB02','DB03'] and 'RECEIPT' in es['DB02','V00']
 # Topological order on union; no edits to original graph.
 pred={k:set() for k in ts};succ={k:set() for k in ts}
 for a,b in es:pred[b].add(a);succ[a].add(b)
 q=[k for k in ts if not pred[k]];heapq.heapify(q);work={k:set(v) for k,v in pred.items()};order=[]
 while q:
  a=heapq.heappop(q);order.append(a)
  for b in sorted(succ[a]):
   work[b].remove(a)
   if not work[b]:heapq.heappush(q,b)
 assert len(order)==78
 plan=[];groups=Counter()
 for id in order:
  t=ts[id];r=receipts.get(id)
  cls='DIRECT_REQUALIFY' if id in affected else 'CONDITIONAL_REBIND' if id in un and r else 'FUTURE_GATE' if id in un else 'OUTSIDE_SCOPE_REUSE'
  groups[cls]+=1
  inp=[]
  for v in r['input'] if r else []:
   dep=v.get('task_id')
   if not dep:
    inp.append(dict(old=v,new=v,disposition='UNCHANGED_RAW_PIN'));continue
   changed=dep in un
   inp.append(dict(old=v,new=None if changed else v,disposition='HOLD_PENDING_ACCEPTED_SUCCESSOR_OR_EXPLICIT_COMPATIBILITY' if changed else 'UNCHANGED_PIN_REUSE_WITHIN_OLD_SCOPE',compare=['receipt_id','content_digest','version','specific_refs','record_sha256','scope_conditions','negative_boundaries','qualification_if_required']))
  unresolved=sorted(pred[id]&un)
  plan.append(dict(task=id,classification=cls,old_receipt=pin(R/t['current_receipt']) if r else None,old_receipt_id=r['receipt_id'] if r else None,old_content_digest=r['content_digest'] if r else None,old_version=r.get('version',r.get('exact_head')) if r else None,old_version_basis=('VERSION' if 'version' in r else 'LEGACY_EXACT_HEAD') if r else None,old_qualification=pin(R/t['qualification_receipt']) if t.get('qualification_receipt') else None,old_inputs=inp,predecessors=[dict(task=p,sources=sorted(es[p,id])) for p in sorted(pred[id])],pending_affected_predecessors=unresolved,new_receipt=None if id in un else pin(R/t['current_receipt']),new_selected_consumption=None if id in un else r['input'],state='HOLD_PENDING_EXACT_DELTA_DECISION' if id in un else 'REUSABLE_ORIGINAL_SCOPE_ONLY'))
 assert groups=={'DIRECT_REQUALIFY':6,'CONDITIONAL_REBIND':65,'FUTURE_GATE':5,'OUTSIDE_SCOPE_REUSE':2}
 assert counts=={'output_pins':1676,'specific_refs':895,'record_refs':282,'raw_inputs':6,'receipt_edges':393},counts
 return dict(status='EXACT_UNION_PLAN_NOT_ADMITTED',prior_review=7285541766,counts=dict(counts),current_receipts=len(receipts),dag_reachable=sorted(dg),receipt_reachable=sorted(rg),union_reachable=sorted(un),edge_sources=[dict(source=a,target=b,types=sorted(v)) for (a,b),v in sorted(es.items())],topological_order=order,classification_counts=dict(groups),db02_reconciliation=dict(path=['S01','IF01','DB02','DB03'],additional_consumer='V00',declared_DAG_missing_edge=['IF01','DB02'],disposition='MANDATORY_RECEIPT_EDGE_IN_SUCCESSOR_CONSUMPTION_PLAN; HISTORICAL_DAG_UNCHANGED; NO_DISPATCH_BEFORE_ACCEPTED_DEPENDENCY'),plan=plan,rule='Do not replace any current pointer before accepted exact successor or independently accepted explicit old-scope compatibility; compare all selected file and record pins, role/condition/negative boundaries; semantic change requires targeted requalification; missing successor HOLD.',registration='NOT_GRANTED')
