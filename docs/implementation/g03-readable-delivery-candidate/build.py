"""Build and check a local immutable knowledge delivery candidate; never grants activation or release."""
import argparse,collections,hashlib,importlib.util,json,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def ref(k,r):return dict(package_id=k[0],version=k[1],kind=r['kind'],owner=r['owner'],stable_id=r['stable_id'])
def ident(r):return tuple(r[k] for k in ('package_id','version','kind','owner','stable_id'))
def refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipts',type=Path,required=True);p.add_argument('--common',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();need(not out.exists() or not any(out.iterdir()),'OUTPUT_NOT_EMPTY');out.mkdir(parents=True,exist_ok=True)
 receipts=[('owner118.json',7309878492,'9782dcea284c75e77c46a3c33d879e436a9684fbb053410ed7797a8a085f8a50'),('review119.json',7310486819,'f1c968581acc4e7c760d216bba848d3951736b6b78d3f4a7c9519adf48b86e16'),('review120.json',7310852303,'67bec03d5a66deb7aea5e10a24a9c1212055262cae784fe6532a9e503d3c1dc5'),('review50.json',7253164193,'f1659f6e0e2d3c455dbf58a64b908692b45b35b9a53e8c9ab88833ef052444b7')]
 for f,i,h in receipts:
  q=load(a.receipts/f);need(q['id']==i and hashlib.sha256(q['body'].encode()).hexdigest()==h,'RECEIPT')
 pins={'g03-restricted-delivery-reader/delivery-manifest.json':'f617c17c49956c295bbafd92d40e5e3f5f7d33f05a9f9a04d6305305546d9b0c','g03-owner-a-process-closure/registration.json':'6181e3113152b1a1818bd29907cc5b6a5f50d8d688a26ff7556a1e924037bd64','g03-owner-a-process-closure/activities.json':'8e79764d1128da30679d4d391ea27caa67bb3decdc4a2810c36cdeca988aab8b','g03-owner-a-process-closure/results.json':'c0a683d8008bb358826552a74a703e2684ba3b3a7267c955b517010aeea40ec9','g03-original-reference-selection/results.json':'9a2e350a5d34b0c1a16a59d4e8927352343b2cdfd9951a5708742f71a4694465','g03-hsk-contract-migration/cq-contract.json':'f6f43bf4bdf647cefd086d22c638ef044df8d220dc19fdffab25bbd894217479','v01-cumulative-closeout/adjudication-input.json':'3e0c95eda40774b76c2b4e0330d86cbf476f77570a416e13711f78541d71c3a4','g03-delivery-replan/process-worklist.json':'91a18ded98a0152bb0bd77c53e97c6231b2c20d10f6f49690d605cf53823e168','g03-hsk-delivery-closure/delivery-inputs.json':'f649fee0012a8551fc3dc1246fe6111530aa63f2ff3b5c4afaa9b8929fa93b26','g03-registration-activation/controller.py':'12253f5a99e77950b3266675219aad533b6ddc24d0c7e86dce801c2e07df806f'}
 for f,h in pins.items():need(sha(D/f)==h,'PIN:'+f)
 files={}
 def write(rel,b,scope):
  dest=out/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);files[rel]=dict(sha256=sha(dest),bytes=len(b),scope=scope)
 def copy(rel,scope,expected=None):
  src=R/rel;need(src.is_file() and (expected is None or sha(src)==expected),'COPY_PIN:'+rel);write(rel,src.read_bytes(),scope)
 def emit(rel,x,scope):write(rel,canon(x)+b'\n',scope)
 def lines(rel,x,scope):write(rel,b''.join(canon(v)+b'\n' for v in x),scope)
 original='ORIGINAL_EXPRESSION_LOCAL_CANDIDATE_RIGHTS_FINAL_HOLD';local='RESTRICTED_LOCAL_REFERENCE_ONLY_NO_PUBLIC_REDISTRIBUTION';evidence='EXACT_LOCAL_EVIDENCE_CONTRACT_NOT_APPROVAL'
 data={};entries={}
 for e in load(D/'g03-restricted-delivery-reader/delivery-manifest.json')['packages']:
  path=R/e['manifest']['path'];need(sha(path)==e['manifest']['sha256'],'MANIFEST');m=load(path);k=tuple(e['package']);entries[k]=(e,m);data[k]={}
  for f in m['files']:
   if f['format']!='JSONL_RECORDS':continue
   q=path.parent/f['path'];need(sha(q)==f['sha256'],'SHARD')
   for r in map(json.loads,q.read_bytes().splitlines()):
    need(r['stable_id'] not in data[k],'DUP');data[k][r['stable_id']]=r
 def get(r):
  q=data[(r['package_id'],r['version'])][r['stable_id']];need(q['kind']==r['kind'] and q['owner']==r['owner'],'TYPED');return q
 corekeys=[('chinese','0.1.0-hsk-core-semantics-candidate-3'),('learning-process','0.1.0-f05-s2-candidate-1')]
 canonical=[];coreids=set()
 for k in corekeys:
  e,m=entries[k];path=Path(e['manifest']['path']);copy(str(path),original,e['manifest']['sha256']);canonical.append(e['manifest'])
  for f in m['files']:copy(str(path.parent/f['path']),original,f['sha256'])
  for r in data[k].values():
   coreids.add(ident(ref(k,r)))
   for pv in r['provenance']:copy(pv['source_path'],original,pv['source_sha256'])
 need(len(coreids)==547,'CORE_COUNT')
 common=a.common.read_bytes();need(hashlib.sha256(common).hexdigest()=='fc67dd75f7bb36d9a814052f05e436c7feb8fe1769427e6fcec03599a67436b2','COMMON_PIN')
 cr=[json.loads(l) for l in common.splitlines()];need(len(cr)==751,'COMMON_COUNT');write('references/common.jsonl',common,original);commonids={ident(r['ref']) for r in cr}
 # Existing module definitions only; do not turn historical templates or claim dependencies into execution permissions.
 s=importlib.util.spec_from_file_location('controller',D/'g03-registration-activation/controller.py');ctl=importlib.util.module_from_spec(s);s.loader.exec_module(ctl);active,tasks,current=ctl.resolve()
 pk=('learning-process','0.1.0-process-candidate-4');pe,pm=entries[pk];process=[]
 for owner in pm['owners']:
  receipt=ctl.current(tasks,current,owner);f=next(x for x in pm['files'] if x['path']==owner+'.jsonl');shard=str(Path(pe['manifest']['path']).parent/f['path'])
  need(any(x.get('path')==shard and x.get('sha256')==f['sha256'] for x in receipt['output']),'MODULE_PIN:'+owner)
  for r in data[pk].values():
   if r['owner']!=owner or r['kind'] in ('Case','Validation'):continue
   need(r['status']=='CANDIDATE','PROC_STATUS')
   for pv in r['provenance']:copy(pv['source_path'],original,pv['source_sha256'])
   process.append(dict(ref=ref(pk,r),canonical_sha256=dig(r),definition=r,module_receipt=current[owner],use='EXACT_ORIGINAL_DEFINITION_REFERENCE_CANDIDATE_NOT_EXECUTABLE',active_premise='NOT_GRANTED'))
 need(len(process)==511 and len({q['ref']['owner'] for q in process})==27,'PROC_COUNT')
 # Exact independently qualified H claims only, source-linked summaries local restricted use.
 hk=('chinese','0.1.0-chinese-cumulative-candidate-2');hp=entries[hk][0]['manifest'];hsk=[]
 for i in range(1,8):
  o=f'H{i:02d}';qp=R/f'evidence/tasks/{o}/{o}-HSK-QUALIFICATION-01.json';q=load(qp);scope=q['scope'];need(scope['manifest_sha256']==hp['sha256'],'H_MANIFEST')
  rr={x['id']:x for x in scope['exact_claim_evidence']};need(set(rr)==set(scope['claim_ids']),'H_IDS')
  for id in scope['claim_ids']:
   r=data[hk][id];e=rr[id];need(r['status']=='CANDIDATE' and dig(r)==e['record_sha256'] and r['conditions']==e['conditions'] and r['negative_boundary']==e['negative_boundary'],'H_CLAIM')
   locs=[]
   for z in r['locator_refs']:
    l=get(z);src=get(l['source_ref']);locs.append(dict(locator=z,locator_sha256=dig(l),location=l['location'],source=l['source_ref'],source_sha256=dig(src),identifier=src['identifier'],recorded_rights=src['recorded_rights']))
   hsk.append(dict(ref=ref(hk,r),canonical_sha256=dig(r),statement=r['statement'],conditions=r['conditions'],negative_boundary=r['negative_boundary'],provenance=r['provenance'],source_status=r['source_status'],sources=locs,qualification=dict(path=qp.relative_to(R).as_posix(),sha256=sha(qp)),use='EXACT_BOUNDED_SOURCE_REFERENCE_LOCAL_ONLY',active_premise='NOT_GRANTED',rights='HOLD',official_membership='UNKNOWN_HOLD'))
 need(len(hsk)==32,'H_COUNT')
 # Resolve links only to actual selected identities, and preserve unavailable dependencies as explicit HOLD.
 processids={ident(x['ref']) for x in process};hids={ident(x['ref']) for x in hsk};allids=coreids|commonids|processids|hids
 dependency_counts=collections.Counter()
 for q in process:
  deps=[]
  for rr in refs(q['definition']):
   raw=get(rr);st='LOCAL_REFERENCE_ONLY' if ident(rr) in allids else 'HOLD_NOT_IN_SELECTED_DELIVERY'
   if rr['kind']=='Claim':st='REFERENCE_NOT_ACTIVE_PREMISE' if ident(rr) in commonids|hids|coreids else 'HOLD_CLAIM_NOT_SELECTED'
   dependency_counts[st]+=1;deps.append(dict(ref=rr,canonical_sha256=dig(raw),status=st))
  q['dependency_disposition']=deps
 lines('references/process.jsonl',sorted(process,key=lambda x:ident(x['ref'])),original);lines('references/hsk-source-linked.jsonl',sorted(hsk,key=lambda x:ident(x['ref'])),local)
 # The already accepted two attributed audio references remain available for reference, not assessment.
 audio=Path('docs/implementation/g03-hsk-core-text-loop/audio-reference');ap=audio/'sources.json'
 copy(str(ap),local,'b69915bcaba448c5df71c0d7c37a9084ceb29f9f2db2170780e6d0333f8a8197');aa=load(R/ap)
 need(aa['license']=='CC BY 2.0 France' and len(aa['records'])==2,'AUDIO_LICENSE')
 for row in aa['records']:
  copy(str(audio/row['file']),'ATTRIBUTED_CC_BY_2_0_FRANCE_EXACT_REFERENCE_NOT_HEARING_EVIDENCE',row['sha256']);need(files[str(audio/row['file'])]['bytes']==row['bytes'],'AUDIO_SIZE')
 # Exact #120 finite binding and registration documents, no new experiment.
 for f in ('registration.json','activities.json','results.json'):
  rel='docs/implementation/g03-owner-a-process-closure/'+f;copy(rel,evidence,pins['g03-owner-a-process-closure/'+f])
 # Retain exact CQ/LC contracts, historical oracle and fixture identities; no claim that old tests qualify changed package.
 hist=load(D/'v01-cumulative-closeout/adjudication-input.json');contracts=load(D/'g03-hsk-contract-migration/cq-contract.json')['items'];prior={x['cq']:x for x in hist['rows']};need(len(contracts)==26 and sum(bool(x['lc_id']) for x in contracts)==12 and set(prior)=={x['id'] for x in contracts},'CQ')
 oracle_sets=[]
 for ss in hist['source_sets']:
  for field in ('fixture','oracle','results','implementation'):
   path=ss[field+'_path'];h=ss[field+'_sha256'];need(sha(R/path)==h,'ORACLE_PIN:'+path)
  oracle_sets.append(ss|{'cumulative_scoped_review':7253164193,'adopted_status':'ACCEPT_SCOPED_HISTORICAL_EXECUTION_ONLY'})
 new={x['id']:x['restricted_evidence_pointer'] for x in load(D/'g03-hsk-delivery-closure/delivery-inputs.json')['cq_lc']}
 cq=[dict(id=x['id'],lc=x['lc_id'],contract=x,contract_sha256=dig(x),prior_cases=prior[x['id']]['actual_cases'],historical_independent_disposition=prior[x['id']]['independent_scope_disposition'],historical_required_receipts=prior[x['id']]['required_current_receipts'],additional_restricted_evidence=new[x['id']],final_result='NOT_GRANTED',final_selection_oracle='RETAINED_EXACT_ONLY_IF_TUPLE_MATCHES_OTHERWISE_HOLD') for x in contracts]
 emit('contracts/cq-lc.json',dict(source_sets=oracle_sets,rows=cq,actual_current_candidate_receipts={k:dict(pin=current[k],receipt_id=ctl.current(tasks,current,k)['receipt_id'],content_digest=ctl.current(tasks,current,k)['content_digest']) for k in ('V01','DB03','IF01')},historical_cumulative_review=7253164193,full_cq='0/26',full_lc='0/12',no_new_oracle=True),evidence)
 # Standalone canonical subset with original importer and contracts.
 toolpins={'tools/knowledge_import/importer.py':'3375388b3e3eef3b7ede1c25ac25a85851a4d1ef9644fe959331d4c7fe1f9110','docs/implementation/db01/canonical.schema.json':'909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd','docs/implementation/db01/mapping-contract.json':'f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a','docs/implementation/if01/interface-contract.json':'2fe5d0e90f83ac81848dbbc43151a844ac15b62a2f7eff87559a7c18ad376131'}
 for path,h in toolpins.items():copy(path,evidence,h)
 # New actual import from selected standalone bytes, not the 19-package historical closure.
 verify_script="""import json,sys,pathlib,hashlib
sys.path.insert(0,str(pathlib.Path.cwd()))
from tools.knowledge_import.importer import Importer,ManifestPin
r=pathlib.Path.cwd();cat={}
for p in json.loads(sys.argv[1]):
 f=r/p['path'];m=json.loads(f.read_text());cat[(m['package_id'],m['version'])]=ManifestPin(p['path'],p['sha256'])
im=Importer(r,mode='research',catalog=cat)
try:
 a=im.run(('learning-process','0.1.0-f05-s2-candidate-1'))
 assert [(x['records'],x['typed_refs']) for x in a['packages']]==[(533,1475),(14,46)]
 assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(q[2] for q in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
assert not im.connections
print(json.dumps(a,sort_keys=True))
"""
 cp=subprocess.run([sys.executable,'-I','-B','-c',verify_script,json.dumps(canonical)],cwd=out,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=30);imp=json.loads(cp.stdout)
 # Read each actual reference independently and verify exact original digest; do not execute definitions.
 for path,n in [('references/common.jsonl',751),('references/process.jsonl',511),('references/hsk-source-linked.jsonl',32)]:
  rows=[json.loads(l) for l in (out/path).read_bytes().splitlines()];need(len(rows)==n and len({ident(x['ref']) for x in rows})==n,'READBACK')
  for row in rows:need(dig(get(row['ref']))==row['canonical_sha256'],'RECORD_PIN')
 manifest=dict(status='LOCAL_DELIVERY_CANDIDATE_NOT_APPROVED_OR_RELEASED',base_head='4f5e3c8b5cc74e19171f9bc0d1180cf6a2384052',owner=7309878492,review119=7310486819,review120=7310852303,files=files,canonical_manifests=canonical,common=751,process=511,hsk_linked=32,canonical=547,dependency_status_counts=dict(dependency_counts),rights='HOLD_FINAL_ARTIFACT_AND_PROVENANCE_ADJUDICATION',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED',scope='COMMON_PLUS_HSK_ONLY',historical_whole_package_export=False,raw_private_hsk_export=False,third_party_audio_public_export=False,attributed_local_audio_references=2,final_gates='HOLD',formal='73/78')
 (out/'delivery-manifest.json').write_bytes(canon(manifest)+b'\n')
 need(all(sha(out/f)==x['sha256'] for f,x in files.items()),'FINAL_BYTES')
 summary=dict(status=manifest['status'],manifest_sha256=sha(out/'delivery-manifest.json'),file_count=len(files),bytes=sum(x['bytes'] for x in files.values()),canonical_import=imp,reference_readbacks=1294,owner_counts=dict(K=19,PFAE=27,H=7),definition_dependency_disposition=dict(dependency_counts),oracle_sources=len(oracle_sets),historical_oracle_cases=sum(len(x['prior_cases']) for x in cq),local_audio_references=2,hold_dependency_occurrences=sum(dependency_counts[k] for k in dependency_counts if k.startswith('HOLD')),cq=26,lc=12,final_scope='REVIEW_REQUIRED_NO_ACTIVE_OR_PUBLIC_RELEASE',formal='73/78')
 (H/'results.json').write_text(json.dumps(summary,sort_keys=True,ensure_ascii=False,indent=2)+'\n');(H/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:v for k,v in summary.items() if k!='canonical_import'},ensure_ascii=False))
if __name__=='__main__':main()
