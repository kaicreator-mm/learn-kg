"""Successor index, retain original accepted artifacts unchanged."""
import json,hashlib,collections
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;R=H.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=D/'g03-fae-requirement-closure/results.json';assert sha(p)=='1367b34f1fe9e1947816b3a1e83b2a5544f7b7b71e308fc687ef4896efa2f3de'
v=json.loads(p.read_text());rows={x['id']:x for x in v['rows']}
changed=[];delta=[]
for l in (H/'corrected-map.tsv').read_text().splitlines():
 q,k,ids,scope,remaining=l.split('\t');r=rows[q]
 route={'P':'FINITE_PREDICATE_EVIDENCE','B':'BOUNDARY_OR_NARROW_SUBPREDICATE_ONLY','G':'NO_DIRECT_EVIDENCE_IDENTIFIED'}[k]
 assert r['remaining']==remaining
 actual=[z['id'] for z in r['refs']]
 assert actual==[q[:3]+('.R4.CASE.'+t[1:] if t.startswith('@') else '.'+t) for t in ids.split(',') if t]
 if r['scope']!=scope or r['route']!=route:
  changed.append(q);delta.append(dict(id=q,previous_scope=r['scope'],previous_route=r['route'],scope=scope,route=route))
 r.update(scope=scope,route=route)
assert set(changed)=={'F08.RQ02','F08.RQ03','E01.RQ01','A05.RQ02','A05.RQ03','A08.RQ01','A08.RQ02'}
cnt=collections.Counter(x['route'] for x in rows.values());assert list(sorted(cnt.values()))==[4,28,36]
out=dict(status='AUTHOR_CORRECTION_PENDING_SCOPED_DELTA_REVIEW',review_comment=7276347684,base_sha256=sha(p),changed=changed,counts=dict(cnt),delta=delta,unchanged_rows=61,new_full=0,active_premise='NOT_GRANTED')
(H/'corrected-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('CORRECTED',changed,cnt)
