"""Assemble G03 final local knowledge candidate, not an approval of unreviewed scope."""
import argparse,collections,hashlib,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def need(x,m):
 if not x:raise ValueError(m)
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipts',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 review122=load(a.receipts/'review122.json')
 need(review122['id']==7312143276 and hashlib.sha256(review122['body'].encode()).hexdigest()=='7da7270b9b02932727f8257c0ecbf422e2d6dc6ae819f0d6caedf85e1c8906ab','REVIEW122')
 prior=[
 ('g03-supplement-learning-core','3f05a43adbd3adddedfbb67fad1ada94cf78cd8b06dcf52199309f9cd3c80c7d',7255329421,'599a90e4c5016f306f5b8013f12f705f5bcab90b8f36cea1f38b9c1bb9b520cf'),
 ('g03-h01-phonetics-chinese','53baa257ef458fa8906b40f46a6fdf336a1458d775530f746118906ae0cb03c7',7262122992,'b96abcaf0157364c630ac7398f526a0e50849af9cf5b59184d56efbe0b27e385'),
 ('g03-k07-module-learning-core','8ae98b28e4c1e0860b9972af66cac34202098d76859b487139d035cd823f5275',7256961676,'d49322f9416c946b2dceb71356944f57ab45e46ee282cea7c9db00e0e5f1a9a3'),
 ('g03-k07-cross-k08-learning-core','056f98d0bf6dff4ee1e1b7cbc0928441b78736e3e9d4cfe673ca92f868196162',7257796775,'82098fb0c8740468ae088543046e8c307d054b25576d02a18ce35a1bf7a00a93'),
 ('g03-hsk-version-process-chinese','01320c5457e2ebefa184c60c4c57da872d40685846f253dfc2953534d17c1e7a',7274717843,'f179ca332789ebbb9f3d110b3f7fbe3b03c121c63d47684415cc48b56f3847b7'),
 ('g03-h07-goal-dependency-chinese','8d9ccc8492f85a205b0db2cae3756c87530444b83de1d002c318eb2de44025b0',7279238059,'1ecdcf003f94bbdd41c0344dad5108bac96bc45467cdc1932d45e1938aca58b8'),
 ('g03-h01-h06-nonaudio-chinese','09afc8508e31c5bb110ce1b61b4fd47e088ce2339d6707637568237c49e91799',7280866050,'5c6a724277086100c6da5ed2abcbff2709de0e9656afa278237839bfc2692ff6'),
 ('g03-pragmatics-source-chinese','7ff0189a31ca1621714457e24b0ac48b9cf7b944c93ba40881f413f188237860',7281986884,'302d98084d813dff64378dd1eb14decea59e0f3256e2870a581bf8e1fe12b0d6'),
 ('g03-prosody-listening-sources-chinese','fee34492a762d31c77d98de951fcb102e9e96a5b4836147da701277f4c3bf626',7282656735,'c28d884ad9e3f294a11d24010d68a2914507300de864d58a80cbef9bcf313977'),
 ('g03-final-discrimination-source-chinese','106970d93fa696183716e6f1a57baa1d4ed1754f08bb3f14ba60b3ffb4a9d592',7283061156,'810b820e4d4fa1b21678ed8b248ac3808c026c2a16be80d6b4fd439bd482d171')]
 # Original requirement-level receipt is authority; a source or candidate file never independently grants qualification.
 index=D/'g03-tool-delta/adoption-index.json';need(sha(index)=='fd90c22c090a9b3555c3dc2d5887902a5a9c7ac3faf2c487ebca5f595c7ab196','ADOPTION')
 gap=D/'g03-hsk-applicability-closeout/original-gap-adoption.json';need(sha(gap)=='973031559b069fd93ed8bed0b47349961140f8affb9907fbbe0e183edb5d8c39','GAP')
 g=load(gap);old=load(index);ids={r['id']:r for r in g['rows']};need(len(ids)==208,'208')
 xrefs=[(r,d) for r in old['rows'] for d in r['accepted_delta'] if 'claim_ref' in d]
 need(len(xrefs)==84,'84')
 wanted={(d['claim_ref']['package_id'],d['claim_ref']['version']) for _,d in xrefs}
 named={n:(h,c,body) for n,h,c,body in prior};data={};manifest_pins={}
 for mp in sorted((R/'knowledge/v0.1.0').rglob('*.manifest.json')):
  m=load(mp);k=(m['package_id'],m['version']);name=mp.parent.name
  if k not in wanted and name not in named:continue
  need(k not in data,'DUP_MANIFEST')
  if name in named:need(sha(mp)==named[name][0],'REVIEWED_MANIFEST')
  need(m['rights']=='HOLD' and m['status']=='CANDIDATE','RIGHTS')
  rows={}
  for f in m['files']:
   if f['format']!='JSONL_RECORDS':continue
   p=mp.parent/f['path'];need(sha(p)==f['sha256'],'SHARD')
   for l in p.read_bytes().splitlines():
    r=json.loads(l)
    if r['kind']=='Claim':need(r['stable_id'] not in rows,'DUP');rows[r['stable_id']]=r
  data[k]=rows;manifest_pins[k]=pin(mp)
  if name in named:
   h,c,b=named[name];receipt=load(a.receipts/f'review-{c}.json')
   need(receipt['id']==c and hashlib.sha256(receipt['body'].encode()).hexdigest()==b,'PRIOR_RECEIPT')
 selected={}
 def add(k,r,rq,receipt,scope):
  need(rq in ids and ids[rq]['owner']==r['owner'] and r['status']=='CANDIDATE' and bool(r['conditions']) and bool(r['negative_boundary']),'SCOPE')
  key=k+(r['stable_id'],);need(key not in selected,'DUP_SELECTED')
  selected[key]=dict(ref=dict(package_id=k[0],version=k[1],kind='Claim',owner=r['owner'],stable_id=r['stable_id']),canonical_sha256=dig(r),requirement=rq,prior_review=receipt,prior_disposition=scope,statement=r['statement'],conditions=r['conditions'],negative_boundary=r['negative_boundary'],source_status=r['source_status'],provenance=r['provenance'],locator_refs=r['locator_refs'],manifest=manifest_pins[k],use='LOCAL_READABLE_SCOPED_METHOD_OR_SOURCE_SUMMARY_ONLY',rights='RESTRICTED_LOCAL_REFERENCE_NO_PUBLIC_OR_RAW_SOURCE_REPRODUCTION',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED')
 for r,d in xrefs:
  ref=d['claim_ref'];k=(ref['package_id'],ref['version']);row=data[k][ref['stable_id']];need(dig(row)==d['claim_sha256'],'ADOPTED_CLAIM')
  add(k,row,r['id'],d['comment'],dict(scope=d['scope'],remaining=d['remaining'],coverage=d['coverage']))
 # Prior exact scoped professional/method package rows for material core knowledge. Avoid cross-subject artifacts and protected corpus bytes.
 omitted=[]
 for k,rs in data.items():
  n=Path(manifest_pins[k]['path']).parent.name
  if n not in named:continue
  c=named[n][1]
  for id,r in sorted(rs.items()):
   rq='.'.join(id.split('.')[:3])+'.RQ01'
   if rq not in ids:continue
   row=ids[rq]
   # K07 original examples involving mathematics are historical evidence only. Use HSK-oriented common method guide instead.
   if n=='g03-k07-module-learning-core' and any(w in r['statement'] for w in ('分数','有理数','交叉乘积','正分母','异分母','共同分母')):
    omitted.append(dict(ref=id,requirement=rq,reason='HISTORICAL_NON_HSK_ILLUSTRATION_NOT_DELIVERED',review=c));continue
   if n=='g03-k07-cross-k08-learning-core' and r['owner']=='K07':
    omitted.append(dict(ref=id,requirement=rq,reason='HISTORICAL_SECOND_SUBJECT_WITNESS_NOT_DELIVERED',review=c));continue
   if n=='g03-h01-h06-nonaudio-chinese' and r['owner']=='H06' and '中译英' in r['statement']:
    # A retained translation method is available as a source reference; no English subject curriculum.
    pass
   dec=row.get('new_independent_decision');historical=old['rows'][row['historical_index']]
   need((dec and dec['comment_id']==c) or any(d['comment_id']==c for d in historical['decisions']),'RQ_RECEIPT:'+rq)
   add(k,r,rq,c,dict(scope='PRIOR_BOUNDED_REQUIREMENT_DECISION_NOT_FULL_CONTENT_ADMISSION',status=row['current_evidence_status'],original_requirement=historical['original'],historical_oracle_not_replayed=True))
 # Actual file, not new active-pair whitelist or a claim of full professional depth.
 records=[selected[k] for k in sorted(selected)]
 need(len(records)>120 and {r['ref']['owner'] for r in records}>={'H01','H04','H05','H06','H07','K05','K06','K07','K08'},'CORE_SELECTION')
 out=a.output.resolve();need(not out.exists() or not any(out.iterdir()),'OUTPUT')
 src=a.bundle.resolve();m=load(src/'delivery-manifest.json');need(sha(src/'delivery-manifest.json')=='fcc94255c72cd4dc5e7aadcd6a6d2e465b06111a94a34cc8372f2a79ca9f35a4','BASE_MANIFEST')
 out.mkdir(parents=True,exist_ok=True)
 # Copy only exact prior selected files (not arbitrary temporary files).
 dispositions={}
 for rel,z in m['files'].items():
  f=src/rel;need(sha(f)==z['sha256'],'BASE_PAYLOAD')
  q=out/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
  scope=z['scope']
  if scope.startswith('ATTRIBUTED_CC'):decision='LOCAL_AND_LICENSE_CONDITIONED_AUDIO_REFERENCE_ONLY'
  elif scope.startswith('ORIGINAL_EXPRESSION'):decision='OWNER_A_ORIGINAL_EXPRESSION_LOCAL_USE_TO_EXTENT_OWNED_NOT_PUBLIC_LICENSE'
  elif scope.startswith('RESTRICTED_LOCAL'):decision='LOCAL_CONSULTATION_REFERENCE_ONLY_NO_REDISTRIBUTION'
  else:decision='LOCAL_ENGINEERING_AND_AUDIT_USE_ONLY_NOT_SOURCE_LICENSE'
  dispositions[rel]=dict(sha256=sha(q),bytes=q.stat().st_size,use=decision,source_scope=scope)
 for rel,expected in [('delivery-manifest.json','fcc94255c72cd4dc5e7aadcd6a6d2e465b06111a94a34cc8372f2a79ca9f35a4'),('selection.json','4f4d1029ab9281b84895eb385df8f51f60568c89cd13027903d1f67f473f92da'),('route-rebind.json','546d434faabce21431e5517dbe15c89a99eb40a3cd20c58e0d131d3b48ed47c4')]:
  need(sha(src/rel)==expected,'OVERLAY');shutil.copyfile(src/rel,out/rel);dispositions[rel]=dict(sha256=expected,bytes=(out/rel).stat().st_size,use='LOCAL_EXACT_ENGINEERING_CONTRACT_ONLY')
 reader=D/'g03-delivery-route-closure/reader.py';need(sha(reader)=='9b2c77dc7af5d02c730080de07a8c84818e1d02e4e2569e73af251a7b992b2d2','FIXED_READER')
 shutil.copyfile(reader,out/'reader.py');dispositions['reader.py']=dict(sha256=sha(reader),bytes=reader.stat().st_size,use='LOCAL_REFERENCE_ONLY_PREIMPORT_SCOPE_GUARD')
 rel='references/retained-core-methods.jsonl';f=out/rel;f.write_bytes(b''.join(canon(x)+b'\n' for x in records));loaded=[json.loads(l) for l in f.read_bytes().splitlines()];need(loaded==records,'ACTUAL_READBACK')
 dispositions[rel]=dict(sha256=sha(f),bytes=f.stat().st_size,use='EXACT_PREVIOUSLY_SCOPED_METHOD_AND_SOURCE_SUMMARY_LOCAL_ONLY')
 # The user requested HSK only; no second discipline artifact, no underlying third-party raw source, no normative claim.
 guide=H/'core-usage.md';shutil.copyfile(guide,out/'core-usage.md');dispositions['core-usage.md']=dict(sha256=sha(guide),bytes=guide.stat().st_size,use='PROJECT_AUTHORED_HSK_METHOD_GUIDE_PENDING_FINAL_SCOPE_DECISION')
 # 26 concrete retained routes, existing predicates and version-bound receipts reused. No newly invented expectations.
 rb=load(out/'route-rebind.json');contract=load(out/'contracts/cq-lc.json');need(len(rb['rows'])==len(contract['rows'])==26,'CQ')
 mapping={
 'CQ01':([7254536871,7290764696,7310852303],'F02 grouping and explicit goal/necessary vs recommended; no level-as-prerequisite'),
 'CQ02':([7290764696,7303123211,7310852303],'multiple hypotheses, assisted vs independent, cause UNKNOWN; no learner diagnosis'),
 'CQ03':([7253164193,7290764696,7303123211],'fixed conditions and alternative choice; unknown or mismatch refuse'),
 'CQ04':([7254536871,7290764696,7303123211,7307414097],'historical SHOP structural and simulated delay separate; same-goal new item is not real transfer'),
 'CQ05':([7290764696,7303123211,7310852303],'prompted/independent/unknown separate; no mastery'),
 'CQ06':([7253164193],'fixed independent numeric Oracle under original parameter and observation assumptions only'),
 'CQ07':([7253164193,7303123211,7306617273],'fixed selection budget and unknown/refusal; no general scheduler'),
 'CQ08':([7290764696,7307414097,7310852303],'task identity, help and independent new item; no invalid item or answer exposure credit'),
 'CQ09':([7290764696,7253164193],'fixed numeric and group-only validity/fairness examples, no empirical individual conclusion'),
 'CQ10':([7253164193],'fixed confounding and invalid condition negative; no causal inference'),
 'CQ11':([7290764696,7312143276],'same-type HSK finite and incompatible; other concrete discipline witness deferred'),
 'CQ12':([7253164193,7303123211],'exact reasons, alternatives, version and refusal; no fabricated result'),
 'CQ13':([7253164193,7310852303],'finite choice/support and missing self-report; no actual motivation claim'),
 'CQ14':([7253164193],'fixed evaluation protocol and empirical/simulation distinction; real effects deferred'),
 'CQ15':([7254536871,7279238059,7310852303],'distinct communication goal and finite rubric; lexical coverage not competence'),
 'CQ16':([7310852303,7279238059],'actual finite unit/course/project and task bindings; no duplicate/derived prerequisite'),
 'CQ17':([7297354494,7306617273,7311525991],'two attributed exact references and transport; no text-as-audio; actual human assessment deferred'),
 'CQ18':([7277235715,7310852303],'finite role and structured production, generated response not learner evidence'),
 'CQ19':([7307414097,7310852303],'actual S2 channel composition; original S1 mismatch guard and unknown estimate'),
 'CQ20':([7303123211,7310852303],'cause UNKNOWN, candidate distinctions/assistance/retest/budget'),
 'CQ21':([7253164193,7310852303],'finite authority/environment/exit/refusal; real production authority deferred'),
 'CQ22':([7254536871,7290764696,7303123211,7307414097],'historical SHOP and simulated delay retained; distinct G19 same-goal item not real transfer'),
 'CQ23':([7253164193,7303123211,7306617273],'historical idempotent recovery/exit and actual finite budget; no real progress or forced check-in'),
 'CQ24':([7253164193,7312143276],'reference-only frozen candidate and no execute; applicable actual release rollback deferred to original V02/REL01 gate'),
 'CQ25':([7290764696,7312143276],'prior exact pair/type and foreign package isolation; actual fixed preimport zero-import probe; second subject deferred'),
 'CQ26':([7253164193,7312143276],'actual stable refs and stale/missing binding refusal; final bundle import/rollback remains original V02 obligation')}
 rows=[]
 for b,c in zip(rb['rows'],contract['rows']):
  id=b['cq'];need(id==c['id'] and b['lc']==c['lc'],'ROUTE_ID');rs,why=mapping[id]
  rows.append(dict(cq=id,lc=b['lc'],original_contract_sha256=c['contract_sha256'],historical_case_ids=b['case_ids'],exact_current_route_tuple_sha256=dig(b['routes']),scope_evidence_comments=rs,scope_compatibility=why,expectation='EXISTING_HISTORICAL_INDEPENDENT_SCOPE_ONLY',offered_path='READABLE_REFERENCE_OR_FINITE_HSK_PRESENTATION_NOT_GENERAL_RUNTIME',original_full_result='NOT_GRANTED',final_scope_decision='PROPOSED_FOR_ONE_FINAL_G03_DECISION'))
 pre=load(H/'preimport-result.json');need(pre['foreign']['imports']==0 and pre['hsk']['imports']==1 and pre['reader_sha256']==sha(reader),'PROBE')
 rows[24]['actual_changed_predicate']=dict(expectation='EXISTING_CQ25_PREIMPORT_FOREIGN_REFUSAL',result=pre,receipt_pin=pin(H/'preimport-result.json'))
 # Preserve prior original requirements rather than count partial predicates as PASS.
 final=dict(status='FINAL_G03_LOCAL_DELIVERY_SCOPE_DECISION_REQUEST_NOT_GATE_PASS',base_review=7312143276,owner_scope=7309878492,original_requirements=dict(professional=648,gap=208,complement=440,process=108,cq=26,lc=12,tasks=78),original_evidence=dict(gap=pin(gap),complement=pin(D/'g03-hsk-applicability-closeout/complement-reconciliation.json'),previous_751=pin(D/'g03-original-reference-selection/results.json'),registration=pin(D/'g03-owner-a-process-closure/registration.json'),actual_prior_bundle=pin(D/'g03-readable-delivery-candidate/manifest.json'),route_rebind=pin(D/'g03-delivery-route-closure/route-rebind.json')),local_files=dispositions,added_reference_records=len(records),added_reference_requirement_ids=sorted({r['requirement'] for r in records}),historical_other_subject_examples_excluded=omitted,route_dispositions=rows,rights=dict(owner_original='LOCAL_INTENDED_USE_TO_EXTENT_OWNED',source_linked='LOCAL_RESTRICTED_SUMMARIES_ONLY',audio='CC_BY_2_0_FRANCE_EXACT_ATTRIBUTION_RETAINED',public_release='NOT_GRANTED',raw_private_sources='EXCLUDED',official_hsk_membership='UNKNOWN_HOLD'),proposed_P1=[dict(id='P1-01',decision='SCOPED_REFERENCE_KNOWLEDGE_CLOSURE_FOR_A_PROPOSED',evidence='actual v03 core, H01–07 source summaries, retained core-methods and HSK guide; normative membership and actual human ability not granted',residual='professional depth remains bounded; reviewer determine materially missing retained core content, not exhaustive source coverage'),dict(id='P1-02',decision='SCOPED_METHOD_AND_FINITE_CONSUMPTION_CLOSURE_FOR_A_PROPOSED',evidence='751 common+retained methods, 511 definitions, 145 pair references, exact finite 120/115/110/89 evidence and common HSK guide',residual='only materially required applicable knowledge or finite predicate absent; no active inference or generic engine'),dict(id='P1-03',decision='SCOPED_AUDIO_REFERENCE_AND_FINITE_ENGINEERING_CLOSURE_FOR_A_PROPOSED',evidence='two attributed originals/transport, distinct modality and support/authority/role guards; #116 downstream deferral',residual='local artifact rights and no substitution scope; public license conditions at release; no actual learner/human positive'),dict(id='P1-04',decision='SCOPED_ACTUAL_DELIVERY_AND_REFERENCE_CONSUMER_CLOSURE_PROPOSED',evidence='actual selection, 102 exact tuples, 26 route mappings and corrected preimport predicate; final actual pack import/rollback in V02',residual='independent final scope/rights/qualification adequacy decision; no extra full historical Oracle matrix')],active_pointer_unchanged=True,formal='73/78',full_cq='0/26',full_lc='0/12',release='HOLD')
 save(out/'g03-final-scope.json',final);save(H/'final-manifest.json',final)
 need(all(sha(out/k)==v['sha256'] for k,v in dispositions.items()),'FILE_READBACK')
 result=dict(status='ACTUAL_LOCAL_FINAL_CANDIDATE_GENERATED',payload_files=len(dispositions),physical_files=len(dispositions)+1,bytes=sum(x['bytes'] for x in dispositions.values()),added_references=len(records),added_RQs=len({r['requirement'] for r in records}),owner_counts=dict(collections.Counter(r['ref']['owner'] for r in records)),preimport=pre,route_count=len(rows),reference_readbacks=len(loaded),manifest_sha256=sha(out/'g03-final-scope.json'),added_reference_sha256=sha(f),no_new_active_pairs=True,formal='73/78',release='HOLD')
 save(H/'results.json',result);print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
