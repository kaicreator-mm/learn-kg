"""Exact current closure and proposed per-claim/scope decision inputs.
Not an approval, qualification, new semantic evidence or frozen manifest."""
import json,hashlib,collections,subprocess,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
REG='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f';TREE='e8f559997a1465177f87908d76407d0912de6a3a'
PARENT='1b23d3b1034969d693663ddcab3924f2c0901004'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def pin(p,h=None):
 if h:assert p.read_bytes()==git('show',h+':'+rel(p)),rel(p)
 return dict(path=rel(p),sha256=sha(p))
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 assert git('rev-parse',REG+'^{tree}').decode().strip()==TREE
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',REG,'HEAD').strip()
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',REG).strip()
 invp=D/'g03-scope-inventory/inventory.json';inv=load(invp)
 assert sha(invp)=='744e11f2a667b4001025ff9330a00ada8a780ad21d148543f1dc89d7ed854c7e'
 dag=D/'task-dag.json';ts={t['id']:t for t in load(dag)['tasks']};pin(dag,REG)
 assert ts['G03']['status']=='READY' and ts['V01']['status']=='CANDIDATE_READY'
 receipts={o:load(ROOT/t['current_receipt']) for o,t in ts.items() if t.get('current_receipt')};assert len(receipts)==73
 counts=collections.Counter();consumption=[]
 for o,r in receipts.items():
  t=ts[o];p=ROOT/t['current_receipt'];pin(p,REG)
  expected=set(t['depends_on']);actual={x['task_id'] for x in r['input'] if 'task_id' in x}
  assert actual==expected|({'IF01'} if o=='DB02' else set()),o
  if o=='SRC01':
   assert sha(p)=='06022ab7502cb4e78249a5b8cc181e024b64106b518ea79a46b9ab41a8e3e188'
   assert len(r['input'])==6
   for z in r['input']:assert sha(ROOT/z['path'])==z['sha256'];counts['legacy_inputs']+=1
  else:
   assert r['content_digest']==dig(dict(input=r['input'],output=r['output'])),o
   counts['canonical_digests']+=1
   for z in r['input']:
    q=receipts[z['task_id']];assert z['receipt_id']==q['receipt_id'] and z['content_digest']==q['content_digest'] and z['version']==q.get('version',q['exact_head'])
    counts['current_consumed_tuples']+=1
    for f in z['specific_refs']:assert sha(ROOT/f['path'])==f['sha256'];counts['specific_refs']+=1
  for z in r['output']:assert sha(ROOT/z['path'])==z['sha256'];counts['outputs']+=1
  qp=t.get('qualification_receipt')
  if qp:
   q=load(ROOT/qp);pin(ROOT/qp,REG);assert q['state']=='QUALIFIED_LOCAL' and q['reviewed_content_digest']==r['content_digest'] and q['consumed_tuple']==r['input']
   counts['qualification_tuples']+=1
   for f in q['output']:assert sha(ROOT/f['path'])==f['sha256'];counts['qualification_outputs']+=1
  consumption.append(dict(task=o,receipt=pin(p,REG),content_digest=r['content_digest'],state=t['status'],input_digest=dig(r['input']),qualification=pin(ROOT/qp,REG) if qp else None))
 assert len(consumption)==73 and counts['canonical_digests']==72 and counts['qualification_tuples']==36
 assert all(ts[z['task_id']]['status']==z['receipt'] for z in ts['G03']['requirements']) and len(ts['G03']['depends_on'])==22
 # Current actual SQL import (not release authorization). Use established
 # actual current closure, then add separate exact shopping supplementary root.
 st=mod('g03_comp',D/'g03-structural-transfer/run.py');w=st.w;dur=w.dur
 from tools.knowledge_import.importer import refs
 from tools.knowledge_import.v00_prototype import load_record
 im=dur.imp()
 try:
  root_closure=dict(packages=len(im.packages),records=sum(len(z[3]) for z in im.packages.values()),typed_refs=sum(len(im._validate_refs(k)) for k in im.packages))
  assert root_closure==dict(packages=18,records=12568,typed_refs=29902)
  w.load_shop(im);w.memory(im)
  packages=[]
  for k,(m,h,deps,rs) in sorted(im.packages.items()):
   p=ROOT/im.catalog[k].path;assert sha(p)==h
   packages.append(dict(package=list(k),manifest=pin(p,REG),dependencies=sorted([list(x) for x in deps]),records=len(rs),typed_refs=len(im._validate_refs(k)),rights=m['rights'],status=m['status'],use='RESEARCH_LOAD_ONLY_NOT_APPROVED'))
  owners={x['owner']:x for x in inv['owners']};assert len(owners)==53
  rawclaims={};rows=[]
  for o,b in owners.items():
   assert pin(ROOT/b['current_receipt']['path'],REG)==b['current_receipt']
   if b['qualification']:assert pin(ROOT/b['qualification']['path'],REG)==b['qualification']
   k=tuple(b['package']);m,h,deps,rs=im.packages[k];assert h==b['manifest_sha256']
   own=[r for r in rs.values() if r['owner']==o];assert len(own)==b['records']
   for r in own:
    if r['kind']!='Claim':continue
    ref=dict(package_id=k[0],version=k[1],owner=o,kind='Claim',stable_id=r['stable_id'])
    key=(o,r['stable_id']);assert key not in rawclaims;rawclaims[key]=(ref,r)
  assert len(rawclaims)==2208
  qmap={}
  for t in inv['topics']:
   for c in t['current_claims']:
    key=(t['owner'],c['id']);assert key not in qmap;qmap[key]=c
  kr=load(ROOT/'knowledge/v0.1.0/practice-teaching-r10/source-consumer-dispositions.json')
  assert len(kr['active_source_dependent_scope'])==33
  for key,(ref,r) in sorted(rawclaims.items()):
   o,id=key;b=owners[o];q=b['qualification_scope'];scope=qmap.get(key)
   actual=load_record(im,ref)
   deps=[]
   for path,v in refs(r):
    k=(v['package_id'],v['version']);rr=im.packages[k][3][v['stable_id']]
    assert rr['kind']==v['kind'] and rr['owner']==v['owner']
    deps.append(dict(path=list(path),ref=v,status=rr['status'],record_sha256=dig(rr)))
   if scope:assert scope['record_sha256']==dig(r)
   cls=scope['scope_class'] if scope else None
   if r['status']!='CANDIDATE' or cls=='EXCLUDED_OR_NONCANDIDATE':decision='EXCLUDE_NONCANDIDATE_OR_PRIOR_EXCLUSION'
   elif cls=='EXPLICIT_RESTRICTED_CLAIM_ID':decision='REVIEW_EXACT_PRIOR_RESTRICTED_SCOPE_ONLY'
   elif cls in ('SOURCE_LIMITED_EXPLICIT_CANDIDATE','SOURCE_ALLOWLIST_ONLY'):decision='REVIEW_NARROW_SOURCE_SCOPE_ONLY'
   elif o in ('K01','K02','K03','K04'):decision='INTERPRET_PROSE_RESTRICTED_QUALIFICATION'
   elif o in ('K05','K06','K07','K08'):
    if r['claim_type']=='PROJECT_RULE' and r['source_status']=='PROJECT_POLICY':decision='REVIEW_ORIGINAL_POLICY_ONLY_NOT_EMPIRICAL'
    elif r['claim_type']=='ORIGINAL_METHOD_DERIVATION' and r['source_status']=='ORIGINAL_METHOD_DERIVATION_NOT_EMPIRICAL_FINDING':decision='REVIEW_ORIGINAL_METHOD_ONLY_NOT_EMPIRICAL'
    else:decision='HOLD_UNRESOLVED_SOURCE_SCOPE'
   else:decision='HOLD_NO_EXACT_CLAIM_SCOPE'
   # Entire candidate packet remains proposed. No record admitted by this builder.
   rows.append(dict(ref=ref,canonical_sha256=dig(r),sql_payload_sha256=dig(actual),canonical_status=r['status'],source_status=r['source_status'],claim_type=r['claim_type'],statement=r['statement'],conditions=r['conditions'],negative_boundary=r['negative_boundary'],topic_id=r['topic_id'],requirement_id=r['requirement_id'],qualification=b['qualification'],prior_scope_class=cls,proposed_review_route=decision,typed_dependencies=deps,approved=False))
  byid={(z['ref']['owner'],z['ref']['stable_id']):z for z in rows}
  topics=[]
  for t in inv['topics']:
   o=t['owner'];current=[byid[(o,c['id'])] for c in t['current_claims']]
   decisions=[dict(id=z['ref']['stable_id'],route=z['proposed_review_route'],sha256=z['canonical_sha256']) for z in current]
   status='HOLD_REQUIRED_PROFESSIONAL_DEPTH' if not t['has_current_candidate_claim'] else 'REVIEW_DEPTH_AND_APPLICABILITY_NOT_COMPLETE'
   topics.append(dict(owner=o,d3_id=t['d3_id'],requirement_id=t['requirement_id'],requirement_source=t['requirement_source'],requirement_sha256=t['requirement_sha256'],research_requirement=t['research_requirement'],negative_boundary=t['negative_boundary'],claim_routes=decisions,disposition=status,full_depth='NOT_GRANTED'))
  # Resolve 15 absent historical IDs to actual historical text, no invented replacement.
  hp=ROOT/'docs/drafts/s01/depth/D2/H05/claims.json';hist=load(hp);pin(hp,REG)
  old={r['stable_id']:r for r in hist['records']};gaps=[]
  for t in inv['topics']:
   for h in t['historical_claims']:
    if not h['disposition'].startswith('NO_CURRENT'):continue
    r=old[h['id']];assert r['owner']==t['owner']=='H05' and r['d3_id']==t['d3_id']
    gaps.append(dict(historical_id=h['id'],historical_artifact=pin(hp,REG),historical_record_sha256=dig(r),historical_claim=r,current_same_id=False,current_topic_claims=[dict(id=c['id'],sha256=c['record_sha256'],status=c['canonical_status']) for c in t['current_claims']],proposed_disposition='HISTORICAL_DRAFT_PRESERVED_NOT_IMPORTED_NO_EQUIVALENT_REPLACEMENT_ESTABLISHED',review_required='Determine explicit justified retirement/restricted exclusion or rebuild source-grounded professional claim; no full topic depth or source validity from old draft.'))
  assert len(gaps)==15 and set(old)=={x['historical_id'] for x in gaps}
  # Actual prior finite evidence per F/A/E and all newly executed case identities.
  va=load(D/'v01-cumulative-closeout/adjudication-input.json')
  supplemental=[]
  for folder,n,review,adopt,expected in [('g03-structural-transfer',28,7253712356,'4ce147ca7da73b39ba0c9996076d50105cd3226f','c803c74337a88934707a512ee98418a252174aca529289557330bd2a22ac3514'),('g03-structural-and-text-composition',37,7254012115,PARENT,'377e3cade57085f821a6b3b67abd3567285f941ae57463303ae65f75396a395e')]:
   d=D/folder/'execution';rp=d/'results.json';r=load(rp);o=load(d/'oracle.json')
   assert sha(rp)==expected and r['passed']==r['total']==n and r['oracle_comment']==review
   for f in d.iterdir():pin(f,adopt)
   for c in r['cases']:assert c['passed'] and c['actual']==o['expected'][c['id']]['assertions'][0]['equals']
   supplemental.append(dict(folder=folder,results=pin(rp,adopt),oracle=pin(d/'oracle.json',adopt),execution_receipt=pin(d/'receipt.json',adopt),oracle_comment=review,cases=[dict(id=c['id'],actual_sha256=dig(c['actual'])) for c in r['cases']],execution_acceptance='INDEPENDENT_ACCEPT_SCOPED_52' if n==28 else 'PENDING_INDEPENDENT_EXECUTION_ACCEPTANCE'))
  cs=[]
  for o in sorted(owners):
   if o[0] not in ('F','A','E'):continue
   b=owners[o];assert not b['qualification'];r=receipts[o];q=r['scope_restriction'];k=tuple(b['package']);records=im.packages[k][3]
   comps=[z for z in records.values() if z['owner']==o and z['kind'] in ('CompositionSpec','EvaluationProtocol')]
   assert comps
   cb=[]
   for z in comps:
    rr=dict(package_id=k[0],version=k[1],owner=o,kind=z['kind'],stable_id=z['stable_id'])
    sql=load_record(im,rr);targets=[]
    for path,v in refs(z):
     raw=im.packages[(v['package_id'],v['version'])][3][v['stable_id']]
     d=dict(path=list(path),ref=v,canonical_sha256=dig(raw),status=raw['status'])
     if v['kind']=='Claim':
      row=byid.get((v['owner'],v['stable_id']))
      d['claim_review_route']=row['proposed_review_route'] if row else 'HOLD_NOT_CURRENT_OWNER_CLAIM'
      if row:assert row['ref']==v
     targets.append(d)
    cb.append(dict(ref=rr,canonical_sha256=dig(z),sql_payload_sha256=dig(sql),dependencies=targets))
   cq=[dict(cq=z['cq'],lc=z['lc'],actual_cases=z['actual_cases'],scope_limit=z['scope_limit'],blocked_positive=z['blocked_positive']) for z in va['rows'] if o in z['requirement']['route']]
   cs.append(dict(owner=o,current_receipt=b['current_receipt'],prior_finite_review_scope=q['reviewed_scope'],prior_review=r['validation'],composition_records=cb,linked_V01_routes=cq,local_qualification='NONE',proposed='INDEPENDENT_FINITE_SCOPE_ADJUDICATION_REQUIRED_NOT_FULL_QUALIFICATION'))
  assert len(cs)==17
  # Distinguish engineering holds from empirical/deployment scope; no waiver.
  boundaries=[
   dict(id='G03-S01',state='BOUNDED_ENGINEERING_WITNESSES_EXECUTED_PENDING_FINAL_SCOPE',evidence=['g03-structural-transfer','g03-structural-and-text-composition:SHOP'],remaining='Same-source synthetic prerequisite can cue answer; not pure construct equivalence. Independent adjudicate bounded text composite versus additional noncueing prerequisite/general task requirements.'),
   dict(id='G03-S02',state='BLOCKED_LAWFUL_AUDIO_POSITIVE',evidence=['v01-resource-authority','v01-full-w23:CQ17'],remaining='Actual exact media license, independent phonetic correctness, task/device suitability and audio delivery. No text substitute. Explicit restricted exclusion requires independent decision; do not assume lawful authorization.'),
   dict(id='G03-S03',state='PARTIAL_TEXT_ENGINEERING_ONLY',evidence=['g03-structural-and-text-composition:TEXT','v01-full-w23'],remaining='Listening/speaking, tone and task-comprehension discriminator, actual task-specific environment and support/supervision/authority, actual learner-facing delivery not established. Offline projection and synthetic grants are distinct; evaluate applicable engineering predicates or explicit justified restrictions.'),
   dict(id='G03-S04',state='PROFESSIONAL_SCOPE_NOT_ADJUDICATED',evidence=['per-claim','per-topic','17-compositions','historical-H05'],remaining='141 H topics with no nonexcluded candidate, 67 K05–08 unresolved topics per KR02, source-limited claims, 15 historical absent IDs and exact scope of remaining professional claims; no full professional coverage or approval by counts. Determine required remediation or justified restricted exclusion against original D3/D4 and CQ/LC.') ]
  out=dict(status='G03_REVIEW_INPUT_NOT_APPROVED_MANIFEST',registered_head=REG,registered_tree=TREE,preparation_parent=PARENT,inventory=pin(invp,'d4ccd63e87833eac4a23713c9111a6a15f3044e9'),consumption=consumption,receipt_counts=dict(counts),G03_inputs=[z for z in consumption if z['task'] in ts['G03']['depends_on']],root_closure=root_closure,loaded_packages=packages,claim_rows=rows,topic_rows=topics,historical_H05=gaps,composition_owners=cs,supplemental=supplemental,boundaries=boundaries,counts=dict(claims=len(rows),topics=len(topics),HOLD_topics=sum(t['disposition']=='HOLD_REQUIRED_PROFESSIONAL_DEPTH' for t in topics),claim_routes=dict(collections.Counter(z['proposed_review_route'] for z in rows)),historical_gaps=len(gaps),F_A_E=len(cs)),approval='NOT_GRANTED',G03='READY_NOT_ACCEPTED',publication='NOT_AUTHORIZED')
  (HERE/'adjudication-input.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('CLOSURE',root_closure,'PLUS_SHOP',len(packages),'RECEIPTS',dict(counts),'SCOPE',out['counts'])
 finally:im.close()
if __name__=='__main__':main()
