"""Pre-G03 exact scope inventory; no inferred qualification, freeze, or registration."""
import collections,hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
REG='996356965743f70480b4bd827f15ca035f22e1c1';TREE='00e26ca6ce3ed51af11e2ecbbffcb4b1ddd542f4'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def rel(p):return p.relative_to(ROOT).as_posix()
def exact(p):assert p.read_bytes()==git('show',REG+':'+rel(p)),rel(p)
def pin(p):exact(p);return dict(path=rel(p),sha256=sha(p))
def refs(x):
 if isinstance(x,dict):
  if set(('package_id','version','owner','kind','stable_id')).issubset(x):
   yield (x['package_id'],x['version'],x['owner'],x['kind'],x['stable_id'])
  else:
   for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def main():
 assert git('rev-parse',REG+'^{tree}').decode().strip()==TREE
 dag=D/'task-dag.json';exact(dag);ts={x['id']:x for x in load(dag)['tasks']}
 assert ts['V01']['status']=='READY' and ts['G03']['status']=='PLANNED'
 a=load(D/'v01-current-projection/current-assembly-results.json');assert a['registration_head']==REG and a['registration_tree']==TREE
 bind=a['bindings'];assert len(bind)==53
 ks={tuple(b['package']) for b in bind.values()};assert len(ks)==9
 manifests={};allrec={};recordloc={}
 for name in git('ls-tree','-r','--name-only',REG,'knowledge/v0.1.0').decode().splitlines():
  if not name.endswith('manifest.json'):continue
  p=ROOT/name;m=load(p);k=(m.get('package_id'),m.get('version'))
  if k not in ks:continue
  assert k not in manifests
  manifests[k]=dict(**pin(p),package=list(k),rights=m['rights'],status=m['status'],files=[],dependencies=m['dependencies'])
  for f in m['files']:
   assert f['format']=='JSONL_RECORDS'
   q=p.parent/f['path'];exact(q);assert sha(q)==f['sha256']
   rows=[json.loads(l) for l in q.read_text().splitlines()];assert len(rows)==f['record_count']
   manifests[k]['files'].append(dict(path=rel(q),sha256=f['sha256'],record_count=len(rows)))
   for i,r in enumerate(rows,1):
    rr=(*k,r['owner'],r['kind'],r['stable_id']);assert rr not in allrec;allrec[rr]=r;recordloc[rr]=(rel(q),i)
 assert set(manifests)==ks
 # Selected owner roots only. Do not infer acceptance of dependency packages or private files.
 own=collections.defaultdict(dict)
 for rr,r in allrec.items():
  if r['owner'] in bind:
   assert tuple(bind[r['owner']]['package'])==rr[:2]
   assert r['stable_id'] not in own[r['owner']];own[r['owner']][r['stable_id']]=(rr,r)
 assert set(own)==set(bind)
 historical={};hist_files=[]
 for p in sorted((ROOT/'docs/drafts/s01/depth/D3/convergence').glob('coverage-*.json')):
  d=load(p);hist_files.append(pin(p));assert d['row_columns']==['topic','requirement','original_claim_refs','depth_claim_refs','case_refs','historical_source_gap_refs','qualification']
  for m in d['modules']:
   for z in m['rows']:
    assert z[0] not in historical;historical[z[0]]=dict(zip(d['row_columns'],z))
 assert len(historical)==648
 assert sum(len(z['original_claim_refs']) for z in historical.values())==1348
 assert sum(len(z['depth_claim_refs']) for z in historical.values())==364
 owners=[];topics=[];historical_seen=set();tally=collections.Counter()
 for o,b in sorted(bind.items()):
  t=ts[o];rpath=ROOT/t['current_receipt'];r=load(rpath)
  assert t['current_receipt']==b['receipt_path'] and sha(rpath)==b['receipt_sha256'] and r['content_digest']==b['content_digest'];exact(rpath)
  k=tuple(b['package']);assert manifests[k]['sha256']==b['manifest_sha256']
  for v in r['output']:assert sha(ROOT/v['path'])==v['sha256']
  qp=t.get('qualification_receipt');q=None;s=None;explicit=set();excluded=set();limited=set();source=set()
  if qp:
   p=ROOT/qp;q=load(p);exact(p);assert sha(p)==b['qualification_sha256'] and q['state']=='QUALIFIED_LOCAL' and q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input']
   s=q.get('scope_restriction',q.get('scope'))
   if isinstance(s,dict):
    explicit=set(s.get('candidate_claim_ids',s.get('claim_ids',[])))
    excluded=set(s.get('excluded_claim_ids',[]))|set(s.get('excluded_hold_claim_ids',[]))
    limited=set(s.get('source_limited_candidate_claim_ids',[]));source=set(s.get('source_allowlist',[]))
    if 'scope_ledger' in s:assert sha(ROOT/s['scope_ledger'])==s['scope_ledger_sha256'];exact(ROOT/s['scope_ledger'])
   if o=='K01':excluded.add('K01.01.04.D4.04')
  else:assert b['qualification_sha256'] is None
  rec=own[o];claims={i:(rr,z) for i,(rr,z) in rec.items() if z['kind']=='Claim'}
  # KR02 source allowlist is shared across K05–K08; resolve the whole
  # exact package first, then use only this owner's identities.
  if source:
   package_claims={rr[4] for rr in allrec if rr[:2]==k and rr[3]=='Claim'}
   assert source <= package_claims,(o,'shared source identity missing',sorted(source-package_claims))
   source=source & set(claims)
  assert explicit|source|limited <= set(claims),(o,'qualification identity missing',sorted((explicit|source|limited)-set(claims)))
  # Some exclusion lists are historical IDs no longer present: retain and explicitly distinguish.
  def cscope(i,z):
   if i in excluded or z['status']!='CANDIDATE':return 'EXCLUDED_OR_NONCANDIDATE'
   if i in limited:return 'SOURCE_LIMITED_EXPLICIT_CANDIDATE'
   if i in explicit:return 'EXPLICIT_RESTRICTED_CLAIM_ID'
   if i in source:return 'SOURCE_ALLOWLIST_ONLY'
   if not q:return 'NO_LOCAL_QUALIFICATION'
   return 'CANDIDATE_NEEDS_EXACT_SCOPE_INTERPRETATION'
  summaries={}
  for i,(rr,z) in claims.items():
   loc,line=recordloc[rr]
   cases=[];valid=[]
   for x in refs(z.get('case_refs',[])):
    t0=allrec.get(x)
    cases.append(dict(identity=list(x),record_sha256=dig(t0) if t0 is not None else None,actual_status=t0.get('actual_status') if t0 is not None else None))
   for x in refs(z.get('validation_refs',[])):
    t0=allrec.get(x)
    valid.append(dict(identity=list(x),record_sha256=dig(t0) if t0 is not None else None,run_status=t0.get('run_status') if t0 is not None else None))
   summaries[i]=dict(id=i,record_sha256=dig(z),record_file=loc,line=line,canonical_status=z['status'],scope_class=cscope(i,z),source_status=z['source_status'],claim_type=z['claim_type'],condition_count=len(z['conditions']),negative_boundary=z['negative_boundary'],case_refs=cases,validation_refs=valid)
  counts=collections.Counter(v['scope_class'] for v in summaries.values());tally.update(counts)
  hist_count=0
  if o.startswith(('K','H')):
   reqp=ROOT/('docs/drafts/s01/'+o+'-requirements.json');exact(reqp);req=load(reqp)
   assert req['owner']==o
   for x in req['records']:
    id=x['d3_id'];h=historical[id];assert id not in historical_seen and h['requirement']==x['requirement_id'];historical_seen.add(id)
    candidates=[summaries[i] for i,(rr,z) in claims.items() if z['topic_id']==id]
    original_ids=h['original_claim_refs']+h['depth_claim_refs']
    historical_bindings=[]
    for i in original_ids:
     if i in claims:
      rr,z=claims[i];assert z['topic_id']==id
      historical_bindings.append(dict(id=i,disposition='SAME_ID_CURRENT_RECORD_NOT_SEMANTIC_EQUIVALENCE',record_sha256=dig(z),scope_class=summaries[i]['scope_class']))
     else:historical_bindings.append(dict(id=i,disposition='NO_CURRENT_SAME_ID_REQUIRES_EXPLICIT_RECONCILIATION'))
    present=any(v['canonical_status']=='CANDIDATE' and v['scope_class']!='EXCLUDED_OR_NONCANDIDATE' for v in candidates)
    explicit_present=any(v['scope_class'] in ('EXPLICIT_RESTRICTED_CLAIM_ID','SOURCE_LIMITED_EXPLICIT_CANDIDATE','SOURCE_ALLOWLIST_ONLY') for v in candidates)
    topics.append(dict(owner=o,d3_id=id,requirement_id=x['requirement_id'],requirement_source=rel(reqp),requirement_sha256=sha(reqp),research_requirement=x['research_requirement'],negative_boundary=x['negative_boundary'],historical_claims=historical_bindings,current_claims=candidates,has_current_candidate_claim=present,has_explicit_claim_or_source_scope=explicit_present,full_professional_depth='NOT_ADJUDICATED',freeze_disposition='PENDING_G03'))
    hist_count+=1
  owners.append(dict(owner=o,current_receipt=pin(rpath),content_digest=r['content_digest'],consumed_tuple_sha256=dig(r['input']),qualification=pin(ROOT/qp) if qp else None,qualification_scope=s,package=list(k),manifest_sha256=b['manifest_sha256'],records=len(rec),kind_counts=dict(collections.Counter(z['kind'] for rr,z in rec.values())),status_counts=dict(collections.Counter(z['status'] for rr,z in rec.values())),claim_scope_counts=dict(counts),explicit_exclusion_ids=sorted(excluded),historical_exclusion_ids_not_present=sorted(excluded-set(claims)),original_d3_topics=hist_count,freeze_disposition='PENDING_G03_NO_GRANT'))
 assert set(historical)==historical_seen and len(topics)==648
 assert sum(x['records'] for x in owners)==sum(len(z) for z in own.values())
 assert len([o for o in owners if o['qualification']])==36
 nonqualified=[o['owner'] for o in owners if o['qualification'] is None];assert set(nonqualified)=={f'F{i:02}' for i in range(1,9)}|{f'A{i:02}' for i in range(1,9)}|{'E01'}
 stats=dict(owners=len(owners),local_qualification_receipts=36,composition_owners_awaiting_G03=len(nonqualified),root_packages=len(manifests),root_owner_records=sum(o['records'] for o in owners),original_topics=len(topics),historical_original_claims=1348,historical_depth_claims=364,topics_without_current_nonexcluded_candidate=sum(not t['has_current_candidate_claim'] for t in topics),topics_without_explicit_claim_or_source_scope=sum(not t['has_explicit_claim_or_source_scope'] for t in topics),historical_same_id_missing=sum(z['disposition'].startswith('NO_CURRENT') for t in topics for z in t['historical_claims']),claim_scope_counts=dict(tally))
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',REG,'HEAD').strip()
 out=dict(status='G03_PREPARATION_INVENTORY_NOT_APPROVED_MANIFEST',registered_head=REG,registered_tree=TREE,dag_pin=pin(dag),V01='AWAITING_INDEPENDENT_CANDIDATE_ADJUDICATION_ISSUE_50',G03='PLANNED_NOT_ACCEPTED',historical_coverage_pins=hist_files,selected_root_manifests=[manifests[k] for k in sorted(ks)],owners=owners,topics=topics,stats=stats,limitations=['Scope class records receipt membership, not semantic adequacy or publication rights.','No automatic qualification of CANDIDATE or source-allowlist membership; local restricted scopes interpreted independently at G03.','Historical same-ID presence is structural, not semantic continuity; missing ID not automatically a defect.','Case and validation statuses are recorded from canonical rows, not rerun or independently accepted by this inventory. References outside selected roots remain unresolved here, not necessarily orphaned.','F/A/E current receipts are finite candidates, no local qualification; G03 adjudication required.','No private source access, activation, release, SQLite file or final G03 frozen manifest.'])
 (HERE/'inventory.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps(stats,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
