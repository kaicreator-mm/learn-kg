import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
x=json.loads((H/'claim-crosswalk.json').read_text());items={r['id']:r for r in x['rows'] if r['owner']=='K10'}
raw={}
for f in sorted((ROOT/'knowledge/v0.1.0/trace-adaptation-resources-r1/K10').glob('*.jsonl')):
 for n,l in enumerate(f.read_text().splitlines(),1):
  r=json.loads(l);raw[r['stable_id']]=(f,n,r)
out=[]
for line in (H/'k10-review.tsv').read_text().splitlines():
 t,covered,residual=line.split('\t');r=items[t+'.RQ01'];w=[]
 for c in r['claims']:
  if c['disposition']!='REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY':continue
  k=c['ref']['stable_id'];assert k in raw and dig(raw[k][2])==c['raw_sha256']
  a=[]
  for dep in c['dependencies']:
   i=dep['ref']['stable_id']
   if i in raw:
    f,n,v=raw[i];assert dig(v)==dep['sha256']
    a.append(dict(id=i,kind=v['kind'],status=v['status'],path=str(f.relative_to(ROOT)),line=n,sha256=dep['sha256']))
  w.append(dict(id=k,sha256=c['raw_sha256'],source_status=c['source_status'],statement=c['statement'],boundary=c['negative'],evidence=a))
 assert w and len({v['id'] for v in w})==len(w)
 out.append(dict(id=r['id'],original=r['scope'],original_negative=r['negative'],restricted_scope_reusable=covered,remaining_predicates=residual,prior_evidence=w,disposition='REUSE_RESTRICTED_SCOPE_RESIDUAL_REQUIRED',full_requirement='NOT_GRANTED',release='HOLD'))
assert len(out)==len(items)==29 and len({r['id'] for r in out})==29
(H/'k10-semantic.json').write_text(json.dumps(dict(status='AUTHOR_SEMANTIC_RECONCILIATION_PENDING_INDEPENDENT_REVIEW',crosswalk_sha256=sha(H/'claim-crosswalk.json'),rows=out),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('K10_SEMANTIC',len(out),'PRIOR_CLAIMS',sum(len(r['prior_evidence']) for r in out),'PINNED_DEPENDENCIES',sum(len(c['evidence']) for r in out for c in r['prior_evidence']))
