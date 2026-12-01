"""Adopt latest actual per-requirement independent dispositions, not full adequacy."""
import json,hashlib
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(p.read_text())
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
base=D/'g03-tool-delta/adoption-index.json'
idx=load(base);assert idx['counts']=={'FULL_FINITE':22,'NO_ACCEPTED_SUPPLEMENT':27,'PARTIAL':159}
# Exact original RQ decisions from actual independent GitHub comments, not author forecasts.
batches=[
 (86,7274717843,['H07.01.02','H07.04.04','H07.05.01','H07.05.04']),
 (87,7275706006,['H07.03.01','H07.03.02','H07.03.04','H07.03.05']),
 (90,7279238059,['H07.04.01','H07.04.02']),
 (91,7280866050,['H01.05.02','H06.04.01','H06.05.02','H06.05.03']),
 (92,7280908134,['H01.04.04','H06.02.01','H06.02.02','H06.02.03']),
 (93,7281986884,['H05.05.03']),
 (94,7282656735,['H01.03.04','H01.03.05','H06.01.03','H06.01.04','H06.01.05','H06.02.05','H06.06.02']),
 (95,7283061156,['H06.01.01'])]
new={k+'.RQ01':dict(issue=n,comment_id=c,status='ACCEPT_PARTIAL') for n,c,keys in batches for k in keys}
assert len(new)==27 and set(new)=={x['id'] for x in idx['rows'] if x['status']=='NO_ACCEPTED_SUPPLEMENT'}
rows=[]
for i,x in enumerate(idx['rows']):
 d=new.get(x['id'])
 rows.append(dict(id=x['id'],owner=x['owner'],historical_index=i,historical_status=x['status'],current_evidence_status='PARTIAL' if d else x['status'],new_independent_decision=d,full_requirement='FINITE_SCOPE_ONLY' if x['status']=='FULL_FINITE' else 'NOT_GRANTED',active_premise='NOT_GRANTED'))
counts=Counter(x['current_evidence_status'] for x in rows);assert counts=={'FULL_FINITE':22,'PARTIAL':186}
# No new core obligation is waived. Group remaining substantive gate work by
# actual scope and what can be tested using one HSK task flow.
blockers=[
 dict(id='P1-01',scope='HSK professional depth H01-H07',evidence='All original H gaps have bounded source/method/finite evidence; no blanket full adequacy',action='Adjudicate actual HSK-specific use of each original H predicate; distinguish reference knowledge and independent learner assessment; prioritize vocabulary/character/grammar/task/rubric and listening/speaking source/rights, no new non-HSK corpus',status='OPEN'),
 dict(id='P1-02',scope='K05-K08 common practice/teaching/goal/motivation',evidence='Reuse 22 full finite and bounded source/methods; 67 original KR02 missing topics represented by prior partial/full evidence, not new qualification',action='Map original predicates to actual existing HSK learning, feedback, retrieval, motivation and retest paths; preserve 33 source allowlist, old source holds and historical view/sequence boundaries; no claim empirical effect',status='OPEN'),
 dict(id='P1-03',scope='S02/S03 engineering',evidence='CQ09/11/25-LC11 193+17, SC89 174, C1 140 scoped; existing actual text/session/structural evidence',action='Prioritize real HSK task delivery and independent audio/phonetic/authority restrictions; only lawful artifact scope may be admitted, unresolved positive must be explicitly restricted or fulfilled; no synthetic learner proof',status='OPEN'),
 dict(id='P1-04',scope='S04 cross-domain coverage and freeze',evidence='440 complement mapped to 89 accepted dispositions and 351 new evidence-backed candidate routes; 108 process evidence, 26 CQ/12 LC',action='Batch exact restricted reuse and remaining core semantic adequacy; prepare G04/V02 only after explicit approved content list and oracle identity, no automatic coverage PASS',status='OPEN')]
out=dict(status='EXACT_HISTORICAL_EVIDENCE_ADOPTION_CANDIDATE_NOT_NEW_QUALIFICATION',base=pin(base),review_95=7283061156,rows=rows,counts=dict(counts),original_p1=blockers,full_cq='0/26',full_lc='0/12',scope='COMMON_AND_HSK_ONLY',formal='73/78')
(H/'original-gap-adoption.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('208 original rows reconciled 22 full finite / 186 partial; 27 exact prior decisions mapped; original four P1 remain')
