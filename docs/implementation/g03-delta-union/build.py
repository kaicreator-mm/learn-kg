import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def pin(p,ptr=None):
 p=ROOT/p;r=dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 if ptr is not None:
  v=load(p)
  for k in ptr.split('/')[1:]:v=v[int(k)] if type(v)is list else v[k]
  r.update(pointer=ptr,value_sha256=dig(v))
 return r
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
p=D/'g03-d2-applicability/claim-crosswalk.json';x=load(p);rows={r['id']:r for r in x['rows']}
a=load(D/'g03-d2-priority/anchor-overlay.json')
k=load(D/'g03-d2-applicability/k10-semantic.json');w=load(D/'g03-d2-priority/semantic-results.json')
used={r['id'] for r in k['rows']}|{r['id'] for r in w['rows']};assert len(used)==55
direct={i['requirement'] for i in a['index'] if i['direct_P_consumers'] or i['direct_FAE_consumers']}
pending=direct-used;assert len(pending)==34
out=[]
for l in (H/'direct-semantic.tsv').read_text().splitlines():
 i,s,missing=l.split('\t');i+='.RQ01';r=rows[i];assert i in pending
 cs=[]
 for c in r['claims']:
  cs.append({z:c[z] for z in ('ref','raw_sha256','sql_sha256','statement','conditions','negative','source_status','qualification','disposition','prior_route','active_premise')})
 out.append(dict(id=i,scope=r['scope'],negative=r['negative'],semantic_scope=s,residual=missing,claim_evidence=cs,direct_anchors=[j for j in a['index'] if j['requirement']==i],disposition='PROSE_SCOPE_STILL_UNRESOLVED' if all(c['disposition']=='REQUIRES_PROSE_SCOPE_INTERPRETATION' for c in cs) else 'PROPOSED_RESTRICTED_REUSE_WITH_RESIDUAL',full_requirement='NOT_GRANTED',release='HOLD'))
assert {r['id'] for r in out}==pending and len(out)==34
save('direct-semantic.json',dict(status='AUTHOR_PENDING_INDEPENDENT_SEMANTIC_DISPOSITION',prior_review=7267144449,crosswalk_sha256=sha(p),rows=out,actual_FAE_P_requirement_union=len(direct),already_reviewed_direct=len(direct&used),new_direct_rows=34,prospective_reviewed_complement=89,untouched_after_acceptance=351))
gf='docs/implementation/g03-h07-gf-body/source-receipt.json'
assert load(ROOT/gf)['cover']['normative_id']=='GF 0025—2021'
save('h07-finite-adoption.json',dict(status='CONTROLLER_ADOPTS_EXACT_INDEPENDENT_FINITE_SOURCE_IDENTITY_ONLY_NOT_REGISTERED',id='H07.01.01.RQ01',review_comment=7267144449,prior_source_review=7260556962,scope='GF0025—2021 identity, issuer, issue date 2021-03-24, effective date 2021-07-01, section1 applicability international Chinese education learning/teaching/testing/evaluation reference; not exam syllabus identity',source_pins=[pin(gf,'/cover'),pin(gf,'/locators/0'),pin(gf,'/locators/1'),pin(gf,'/source_predicates/0'),pin('docs/implementation/g03-h07-gf-p3/erratum.json')],claim=next(c for c in rows['H07.01.01.RQ01']['claims'] if c['disposition']=='REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY')['ref'],rights='HOLD_CONSULT_ONLY_NOT_PUBLICATION_GRANT',release='NOT_GRANTED',complement_counts=dict(reviewed=55,full_finite=3,partial=52,unreviewed=385)))
print('DIRECT',len(direct),'NEW',len(out),'CLAIMS',sum(len(r['claim_evidence']) for r in out),'MODULES',len({r['id'][:3] for r in out}))
