"""Successor wording erratum; preserve original exact reviewed artifacts."""
from pathlib import Path
import json,hashlib,copy
H=Path(__file__).resolve().parent; D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=D/'g03-h07-gf-body/source-receipt.json';r=D/'g03-h07-gf-body/run.py'
assert sha(p)=='cfce2018a93e6cb82b86777ebfc3492b667758c908c8346d18679761b37186a9'
assert sha(r)=='53e43486d0fac3bf76ce6a5f1dc0d188fb2d77d986fe7956b19bb667dc1124d5'
x=json.loads(p.read_text());y=copy.deepcopy(x)
t=next(z for z in y['source_predicates'] if z['requirement']=='H07.01.03.RQ01')
assert t['statement'].count('出版日期')==1 and x['cover']['published']=='2021-03-24'
t['statement']=t['statement'].replace('出版日期','发布日期')
z=copy.deepcopy(y);z['source_predicates'][2]['statement']=x['source_predicates'][2]['statement'];assert z==x
out=dict(status='P3_02_WORDING_ERRATUM_PENDING_INDEPENDENT_DELTA',prior_receipt_sha256=sha(p),prior_run_sha256=sha(r),prior_review_comment=7260556962,corrected_receipt=y,interpretation='Official issuance date, not book publication date; cover published key retained as historical wire name, not separate book date.',changed_pointer='/source_predicates/2/statement',full_RQ_added=0)
(H/'erratum.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('P3-02 exact wording corrected; prior date, source hash, render and other predicates invariant')
