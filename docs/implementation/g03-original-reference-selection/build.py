"""Materialize only exact, already reviewed original-expression reference candidates.
Not a canonical package, active inference gate, rights clearance or general release."""
import argparse,collections,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def load(p):return json.loads(p.read_text())
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
PINS={
'g03-restricted-delivery-reader/delivery-manifest.json':'f617c17c49956c295bbafd92d40e5e3f5f7d33f05a9f9a04d6305305546d9b0c',
'g03-d2-applicability/claim-crosswalk.json':'ae9a266e950ca50c5558771704dc65748cec6e5ffd6cfe9438458d8a7491cda7',
'g03-hsk-applicability-closeout/complement-reconciliation.json':'787442ffcccbc5b3ff2660fbca59de9677456c491f28086cf8f1c1dbb3a5793b',
'g03-r05-admission/admission-manifest.json':'199edc5340bf9874cd6ae4d1c4d5463590b06702e97cabd3be9bab0bde2c2713'}
ALLOW={'PROJECT_POLICY','ORIGINAL_METHOD_DERIVATION_NOT_EMPIRICAL_FINDING','ORIGINAL_LOGICAL_OR_METHOD_DERIVATION'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--owner',type=Path,required=True);p.add_argument('--review106',type=Path,required=True);p.add_argument('--review117',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 for pth,id,h,marker in [(args.owner,7309878492,'9782dcea284c75e77c46a3c33d879e436a9684fbb053410ed7797a8a085f8a50','OWNER_SCOPE_DECISION=A'),(args.review106,7292602989,'ed09886c9087090f8e7484ae58b6b4e512b6070b9aeed780ba50255560b2c11c','COMPLEMENT_SCOPE_EVIDENCE_REVIEW=440/440'),(args.review117,7309583676,'0e706bdae910d7d6d7a27058a0c374f2a4804ef3327f77717ea916f38dc53460','VERDICT=ACCEPT_SCOPED_EXACT_COMMON_HSK_RESTRICTED_DELIVERY_READER')]:
  q=load(pth);need(q['id']==id and hashlib.sha256(q['body'].encode()).hexdigest()==h and marker in q['body'],'RECEIPT')
 for f,h in PINS.items():need(sha(D/f)==h,'PIN:'+f)
 data={};mf=load(D/'g03-restricted-delivery-reader/delivery-manifest.json')
 for e in mf['packages']:
  p=R/e['manifest']['path'];need(sha(p)==e['manifest']['sha256'],'MANIFEST');m=load(p);k=tuple(e['package']);need(k==(m['package_id'],m['version']) and m['rights']=='HOLD','MANIFEST_ID')
  if k[0] not in ('learning-core','learning-process','chinese'):continue
  data[k]={}
  for f in m['files']:
   if f['format']!='JSONL_RECORDS':continue
   path=p.parent/f['path'];need(sha(path)==f['sha256'],'SHARD')
   for r in map(json.loads,path.read_text().splitlines()):
    if r['kind']!='Claim':continue
    need(r['stable_id'] not in data[k],'CLAIM_ID');data[k][r['stable_id']]=r
 rows=load(D/'g03-hsk-applicability-closeout/complement-reconciliation.json')['rows'];cross={r['id']:r for r in load(D/'g03-d2-applicability/claim-crosswalk.json')['rows']}
 chosen={};omitted=collections.Counter();routes=collections.Counter();source_rows=set()
 def select(ref,h,scope):
  k=(ref['package_id'],ref['version'],ref['stable_id']);r=data[k[:2]][k[2]]
  need(r['kind']==ref['kind']=='Claim' and r['owner']==ref['owner'] and dig(r)==h,'EXACT_CLAIM')
  if r['source_status'] not in ALLOW or r['locator_refs'] or r['status']!='CANDIDATE' or not r['owner'].startswith('K'):
   omitted[scope['route']]+=1;return
  # No dependent claim or supersession promoted; original reference conditions are carried verbatim.
  q=dict(ref=ref,canonical_sha256=h,statement=r['statement'],conditions=r['conditions'],negative_boundary=r['negative_boundary'],source_status=r['source_status'],provenance=r['provenance'],use='EXACT_RESTRICTED_METHOD_POLICY_REFERENCE_ONLY',rights='OWNER_AUTHORIZED_ORIGINAL_EXPRESSION_CANDIDATE_PENDING_FINAL_RIGHTS_ADJUDICATION',active_premise='NOT_GRANTED',condition_satisfaction='NOT_ESTABLISHED',scope_bindings=[])
  if k not in chosen:chosen[k]=q
  else:need(all(chosen[k][x]==v for x,v in q.items() if x!='scope_bindings'),'DUP_SCOPE')
  chosen[k]['scope_bindings'].append(scope);routes[scope['route']]+=1
  if 'requirement' in scope:source_rows.add(scope['requirement'])
 for a in rows:
  if not a.get('new_review_required'):continue
  for name,route in [('exact_claim_indices','EXACT_PRIOR_RESTRICTED'),('source_only_indices','SOURCE_PREDICATE_ONLY'),('prose_pending_indices','PROSE_REFERENCE_ONLY'),('method_policy_pending_indices','METHOD_POLICY_ONLY')]:
   for i in a[name]:
    z=cross[a['id']]['claims'][i];select(z['ref'],z['raw_sha256'],dict(requirement=a['id'],route=route,index=i,review=7292602989,qualification=a['qualification'],original_row_sha256=dig(a)))
 # Adopt earlier exact reviewed K10 and exact restricted claim rows, not provisional or unresolved rows.
 k10=next(k for k in data if k[0]=='learning-core' and 'trace-adaptation' in k[1])
 for a in rows:
  if 'existing' not in a:continue
  e=a['existing'];p=R/e['source']['path'];need(sha(p)==e['source']['sha256'],'PRIOR_INDEX')
  row=load(p)['rows'][e['index']];need(row['id']==a['id'],'PRIOR_ID')
  if e['disposition']=='REVIEWED_UNRESOLVED':continue
  scope=dict(requirement=a['id'],route='PRIOR_EXACT_RESTRICTED',review=e['review_comment'],prior_source=e['source'],prior_index=e['index'],original_row_sha256=dig(row))
  if a['owner']=='K10':
   for z in row['prior_evidence']:
    ref=dict(package_id=k10[0],version=k10[1],owner='K10',kind='Claim',stable_id=z['id'])
    select(ref,z['sha256'],scope)
  else:
   for z in row.get('claim_evidence',[]):
    if z.get('disposition')=='REUSE_EXACT_PRIOR_CLAIM_RESTRICTED_ONLY':
     select(z['ref'],z.get('raw_sha256',z.get('sha256')),scope)
 # Add exact original composition-pair bindings only as provenance, not additional admission.
 adm=load(D/'g03-r05-admission/admission-manifest.json')
 for z in adm['explicit_composition_references']:
  select(z['claim'],z['canonical_sha256'],dict(route='EXACT_117_COMPOSITION_REFERENCE',review=7309583676,consumer=z['consumer']))
 records=[chosen[k] for k in sorted(chosen)]
 counts=collections.Counter(x['ref']['owner'] for x in records)
 need(set(counts)=={f'K{i:02d}' for i in range(1,20)},'COMMON_OWNER_COVERAGE')
 need(all(x['conditions'] and x['negative_boundary'] and x['active_premise']=='NOT_GRANTED' for x in records),'BOUNDARY')
 args.output.mkdir(parents=True,exist_ok=True);out=args.output/'common-reference.jsonl'
 out.write_bytes(b''.join(canon(q)+b'\n' for q in records))
 # Read actual projection back; no external package/material needed for finite reference lookup.
 loaded=[json.loads(l) for l in out.read_bytes().splitlines()]
 index={(q['ref']['package_id'],q['ref']['version'],q['ref']['stable_id']):q for q in loaded}
 need(len(index)==len(records) and all(index[k]==v for k,v in chosen.items()),'READBACK')
 checks=[next(q for q in loaded if q['ref']['owner']==o) for o in sorted(counts)]
 need(len(checks)==19,'READBACK_OWNERS')
 summary=dict(status='ACTUAL_ORIGINAL_EXPRESSION_COMMON_REFERENCE_PROJECTION_CANDIDATE',owner_comment=7309878492,reviews=[7292602989,7309583676],input_pins=PINS,records=len(records),owner_counts=dict(counts),distinct_rq_pointers=len(source_rows),scope_occurrences=dict(routes),omitted_occurrences=dict(omitted),projection_sha256=sha(out),projection_bytes=out.stat().st_size,actual_readback=len(loaded),representative_owner_reads=[dict(ref=q['ref'],sha256=dig(q)) for q in checks],active_premise='NOT_GRANTED',rights='HOLD_PENDING_FINAL_ADJUDICATION',release='HOLD',not_complete_common_or_HSK_coverage=True)
 (H/'results.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps({k:summary[k] for k in ('records','owner_counts','distinct_rq_pointers','scope_occurrences','omitted_occurrences','projection_sha256','projection_bytes','actual_readback')},ensure_ascii=False))
if __name__=='__main__':main()
