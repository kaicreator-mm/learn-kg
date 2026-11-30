"""Owner-directed HSK-only concrete subject scope; original obligations not silently removed."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=R/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json'
assert sha(p)=='0abd13aa2d8866785659ceb2d8c82ee77577c145b8bc1109c4bbf7c10f9fdc1f'
items=json.loads(p.read_text())['items'];assert len(items)==26
out=[]
for z in items:
 q=z['id'];action='RETAIN_ALL_ORIGINAL_PREDICATES'
 changed=None
 if q=='CQ11':
  action='DEFER_ONLY_SECOND_SUBJECT_POSITIVE_WITNESS_PENDING_AMENDMENT_REVIEW'
  changed='HSK shopping and confirmation: shared strategy type, distinct task/construct/rubric, wrong binding rejected; no claim of cross-subject portability. Retain original two-subject witness historically; defer new math and other specific subjects.'
 if q=='CQ25':
  action='DEFER_ONLY_SECOND_SUBJECT_POSITIVE_WITNESS_PENDING_AMENDMENT_REVIEW'
  changed='HSK-only dependency closure plus common process/core/evidence, reject unsupported subject before import, zero other-subject file opens; preserve typed binding/duplicate/foreign rejection and lazy routing contract. Not proof of positive cross-subject isolation under two admitted subjects.'
 if q=='CQ09':
  action='RETAIN_GENERIC_MEASUREMENT_REQUIREMENT_REPLACE_MATH_EXAMPLE_WITH_HSK'
  changed='Use exact HSK-related task construct and scoring version for any future CTT/SEM example. Retain numeric/statistical methods as general learning knowledge, not mathematics curriculum. No empirical validity or fairness claim.'
 out.append(dict(id=q,lc=z['lc_id'],original_positive=z['fixture_spec']['positive_input'],original_negative=z['fixture_spec']['negative_input'],original_expected_positive=z['original_expected_positive'],original_expected_negative=z['original_expected_negative'],action=action,proposed_new_positive=changed,approved=False,full='NOT_GRANTED'))
assert [x['id'] for x in out if x['action'].startswith('DEFER')]==['CQ11','CQ25']
d=json.loads((R/'docs/implementation/task-dag.json').read_text());assert len(d['tasks'])==78
x=dict(status='OWNER_DIRECTED_HSK_ONLY_WORK_SCOPE_CANDIDATE_FORMAL_AMENDMENT_REVIEW_REQUIRED',subject='HSK_ONLY',retain=['K01-K19 common learning science and methods','H01-H07 HSK-related Chinese','all P/F/A/E and database/source/import/governance obligations','general extensibility and isolation','historical second-subject artifacts and receipts'],defer=['new mathematics and other specific subjects','new cross-subject positive witness after HSK version'],registered_dag_changed=False,original_denominators=dict(professional=648,original_gap=208,complement=440,process=108,cq=26,lc=12,dag=78),original_p1_open=4,original_cq_full=0,original_lc_full=0,source_sha256=sha(p),dag_sha256=sha(R/'docs/implementation/task-dag.json'),cq=out,amendment_review='PENDING',release='NOT_GRANTED')
(H/'scope-results.json').write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SCOPE',len(out),'DEFER_SECOND_SUBJECT_POSITIVES',2,'RETAIN_QUALITY',True)
