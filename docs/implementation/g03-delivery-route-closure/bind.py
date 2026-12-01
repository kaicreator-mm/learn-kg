"""Bind historical CQ tuples and prepare a standalone, read-only delivery entry.
Reference knowledge is not an active premise; no production task execution."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def ident(r):return tuple(r[k] for k in ('package_id','version','kind','owner','stable_id'))
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipts',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True);a=p.parse_args()
 q=load(a.receipts/'review121.json');need(q['id']==7311525991 and hashlib.sha256(q['body'].encode()).hexdigest()=='bc998dcaade143f2d9155fd446ac81440e2899ff2cd12a75d0ea62df45184b82' and 'EXACT_CANDIDATE_ADOPTION=AUTHORIZED_PINNED_LOCAL_REFERENCE_AND_CANONICAL_RESEARCH_ONLY' in q['body'],'REVIEW121')
 pins={'g03-hsk-registration-delta/transition.json':'9a13398f16eb0a97fe83a94c2704d401c76fdc9a78c580a3f513693e2fcfec8a','g03-hsk-registration-delta/sc89-consumption-map.json':'d5d840a5ae37a08a4b1417a229fa1e27be2a6b17740e3c043bf33815dca22d3d','g03-registration-activation/controller.py':'12253f5a99e77950b3266675219aad533b6ddc24d0c7e86dce801c2e07df806f','v01-cumulative-closeout/adjudication-input.json':'3e0c95eda40774b76c2b4e0330d86cbf476f77570a416e13711f78541d71c3a4','g03-restricted-delivery-reader/delivery-results.json':'e20a00a1eeffd0e26b46a6c614a841798c69ded209a8e3c4abedddb6596c2424','g03-hsk-core-delivery-preview/catalog.json':'7ce7e77abae00402ee02fa285bb883f40c0502e81993b9ec8d4eda4d9a77b599','g03-hsk-live-s2-retest/design.json':'47f2b85db98b48a2e283d0610d2607774303c9e35b873c7098296c50ecc21be1','g03-r05-admission/admission-manifest.json':'199edc5340bf9874cd6ae4d1c4d5463590b06702e97cabd3be9bab0bde2c2713','g03-owner-a-process-closure/registration.json':'6181e3113152b1a1818bd29907cc5b6a5f50d8d688a26ff7556a1e924037bd64','g03-readable-delivery-candidate/manifest.json':'98ca2b4b6bb286f1e3a7af05fc7055cca26b310829da18b3a091284537dd34a2'}
 for f,h in pins.items():need(sha(D/f)==h,'PIN:'+f)
 bundle=a.bundle.resolve();m=load(bundle/'delivery-manifest.json');need(sha(bundle/'delivery-manifest.json')=='fcc94255c72cd4dc5e7aadcd6a6d2e465b06111a94a34cc8372f2a79ca9f35a4','BUNDLE')
 for path,x in m['files'].items():need(sha(bundle/path)==x['sha256'],'PAYLOAD')
 s=importlib.util.spec_from_file_location('controller',D/'g03-registration-activation/controller.py');ctl=importlib.util.module_from_spec(s);s.loader.exec_module(ctl);active,tasks,current=ctl.resolve()
 trans=load(D/'g03-hsk-registration-delta/transition.json');changes={x['task']:x for x in trans['changed_tasks']};hist=load(D/'v01-cumulative-closeout/adjudication-input.json');rows=[]
 # One exact old->successor reconciliation, do not confuse receipt compatibility with final route acceptance.
 for row in hist['rows']:
  routes=[]
  for x in row['required_current_receipts']:
   t=x['task'];z=changes[t];old=ctl.read_pin(z['old']);new=ctl.current(tasks,current,t)
   need(z['old']['sha256']==x['receipt_sha256'] and z['old_content_digest']==x['content_digest']==old['content_digest'] and (z['old_qualification'] or {}).get('sha256')==x['qualification_sha256'],'HISTORICAL_ID')
   need(current[t]==z['new'] and new['content_digest']==z['new_content_digest'],'SUCCESSOR_ID')
   if z['new_qualification']:
    qu=ctl.read_pin(z['new_qualification']);need(qu['task_id']==t and qu['reviewed_content_digest']==new['content_digest'],'QUALIFICATION')
   else:need(z['old_qualification'] is None,'MISSING_SUCCESSOR_QUALIFICATION')
   if z['old_qualification']:ctl.read_pin(z['old_qualification'])
   routes.append(dict(task=t,old=z['old'],old_digest=old['content_digest'],old_qualification=z['old_qualification'],current=current[t],current_receipt_id=new['receipt_id'],current_digest=new['content_digest'],current_version=new.get('version',new['exact_head']),current_qualification=z['new_qualification'],registration_disposition=z['disposition'],scope='HISTORICAL_ACCEPTED_SCOPE_REBIND_ONLY_NOT_FINAL_EXECUTION'))
  rows.append(dict(cq=row['cq'],lc=row['lc'],routes=routes,case_ids=[x['id'] for x in row['actual_cases']],historical_oracle='ACCEPT_SCOPED_50',final_eligibility='HOLD_UNTIL_EXACT_OFFERED_ROUTE_AND_APPLICABLE_PREDICATE'))
 need(len(rows)==26 and sum(len(x['routes']) for x in rows)==102,'COUNTS')
 save('route-rebind.json',dict(status='EXACT_102_HISTORICAL_TO_REGISTERED_SUCCESSOR_TUPLES',review121=7311525991,registration_review=7291969292,final_selection='fcc94255c72cd4dc5e7aadcd6a6d2e465b06111a94a34cc8372f2a79ca9f35a4',rows=rows,full_cq='0/26',full_lc='0/12',original_p1='4_OPEN'))
 # Select exact already admitted reference pairs, no new claim or old entity admitted.
 refs={}
 for f in ('common','process','hsk-source-linked'):
  for l in (bundle/('references/'+f+'.jsonl')).read_bytes().splitlines():
   x=json.loads(l);k=ident(x['ref']);need(k not in refs,'DUP');refs[k]=x
 pairs=[]
 for x in load(D/'g03-r05-admission/admission-manifest.json')['explicit_composition_references']:
  c,k=ident(x['consumer']),ident(x['claim'])
  need(c in refs and k in refs and refs[k]['canonical_sha256']==x['canonical_sha256'],'PAIR')
  pairs.append(x)
 need(len(pairs)==145,'PAIR_COUNT')
 old=load(D/'g03-restricted-delivery-reader/delivery-results.json');catalog={x['id']:x for x in load(D/'g03-hsk-core-delivery-preview/catalog.json')['items']};core={x['id']:x for x in load(bundle/'docs/implementation/g03-hsk-core-semantics-r2/core.json')['constructions']};design=load(D/'g03-hsk-live-s2-retest/design.json')['retest']
 offers=[]
 for x in old['task_index']:
  id=x['ref']['stable_id'];g=core[x['goal']]
  if id in catalog:
   c=catalog[id];kind=c['modality'];good,bad=(g['key'],g['distractor']) if kind=='READ' else (g['fill'],g['wrong']);opts=[good,bad] if int(g['id'][1:])%2 else [bad,good];v=c['task_version'];prompt=g['example']+'\n'+g['question'] if kind=='READ' else g['cloze']
  else:opts=design['options'];v='T1';prompt=design['prompt']
  presentation=dict(id=id,modality='TEXT',prompt=prompt,options=opts,task_version=v)
  need(dig(presentation)==x['presentation_sha256'],'PROJECTION')
  offers.append(x|{'presentation':presentation})
 need(len(offers)==73,'OFFER')
 save('selection.json',dict(status='EXACT_LOCAL_READER_CANDIDATE',bundle_sha256=sha(bundle/'delivery-manifest.json'),review121=7311525991,canonical_index=old['core_index'],offers=offers,pairs=pairs,reference_count=1294,allowed=['exact core record','exact finite text presentation','non-executable reference definition','exact restricted composition claim reference'],denied=['active premises','production scoring or authority','other subjects','official HSK membership','unselected old entities and claims','public redistribution'],rights='HOLD_FINAL_ARTIFACT_ADJUDICATION',route_rebind_sha256=sha(H/'route-rebind.json')))
 print('102 exact receipt and qualification successor bindings; 26 routes, 73 exact presentations, 145 existing reference pairs, no new claim admitted')
if __name__=='__main__':main()
