"""Build scope-first G03 residual worklist, not a qualification ledger."""
from pathlib import Path
from collections import Counter
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
P=D/'g03-delivery-replan';A=D/'g03-tool-delta/adoption-index.json'
gap=load(P/'gap-ledger.json')['rows'];adopt={r['id']:r for r in load(A)['rows']}
assert len(gap)==len(adopt)==208
rows=[];inputs=[pin(P/'gap-ledger.json'),pin(A)]
def classify(id,owner):
 if owner.startswith('H'):return 'HSK_RELEVANT_REVIEW_REQUIRED'
 assert owner.startswith('K')
 if id.startswith(('K14.02.','K14.03.','K14.04.')):return 'COMMON_METHOD_RETAIN_NON_HSK_CONCRETE_WITNESS_DEFER'
 return 'COMMON_METHOD_REVIEW_REQUIRED'
for i,r in enumerate(gap):
 a=adopt[r['id']];assert a['owner']==r['owner']
 rows.append(dict(id=r['id'],owner=r['owner'],scope=classify(r['id'],r['owner']),source='GAP',source_index=i,historical_evidence=a['status'],action='REUSE_ACCEPTED_FINITE_SCOPE_THEN_CLOSE_ONLY_APPLICABLE_CORE_GAP',approved=False))
for p in sorted(P.glob('applicability-*.json')):
 inputs.append(pin(p))
 for i,r in enumerate(load(p)['rows']):
  rows.append(dict(id=r['id'],owner=r['owner'],scope=classify(r['id'],r['owner']),source=p.name,source_index=i,action='RECONCILE_EXISTING_REVIEW_AND_EXACT_REQUIREMENT; NO_NEW_SUBJECT_WITNESS',approved=False))
assert len(rows)==len({x['id'] for x in rows})==648
counts=Counter(x['scope'] for x in rows)
assert counts['COMMON_METHOD_RETAIN_NON_HSK_CONCRETE_WITNESS_DEFER']==13
# Not a semantic approval: mixed disciplinary learning-science predicates retain
# transferable common method and only defer concrete non-HSK positive examples.
proc=load(P/'process-worklist.json');inputs.append(pin(P/'process-worklist.json'))
assert (len(proc['process']),len(proc['cq']),len(proc['lc']))==(108,26,12)
cq=[]
for x in proc['cq']:
 cq.append(dict(id=x['id'],action='RETAIN_HSK_AND_COMMON_PREDICATES',defer='SECOND_CONCRETE_SUBJECT_POSITIVE_ONLY' if x['id'] in ('CQ11','CQ25') else None,approved=False))
lc=[dict(id=x if isinstance(x,str) else x['id'],action='RETAIN_HSK_AND_COMMON_PREDICATES',defer='SECOND_CONCRETE_SUBJECT_POSITIVE_ONLY' if (x if isinstance(x,str) else x['id'])=='LC11' else None,approved=False) for x in proc['lc']]
save(H/'g03-scope-screening.json',dict(status='SCOPE_ROUTING_CANDIDATE_NOT_APPLICABILITY_OR_QUALIFICATION_PASS',owner_scope_comment=7291353728,review_scope_comment=7291362401,inputs=inputs,counts=dict(counts),rows=rows,process_ids=[x['id'] for x in proc['process']],cq=cq,lc=lc,latest_aggregate=dict(gap='22 full finite / 186 partial per #95; adoption-index historical per-ID evidence may lag, do not infer new statuses',complement='89/440 historical review, reconcile exact dispositions before credit'),rule='Do not implement, import, or test a second subject. Keep common and HSK applicable obligations; split K14 mixed scope into reusable method and deferred concrete witness. Determine HSK applicability and unresolved semantic evidence per existing accepted receipt, not owner label alone. No automatic PASS, NA or full CQ/LC.'))
print('scope screened',len(rows),dict(counts),'108 process,26 CQ,12 LC; no new subject work or qualification')
