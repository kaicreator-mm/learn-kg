"""REL01: exact owner-local delivery release. Does not grant public redistribution."""
import argparse,hashlib,importlib.util,json,re,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
s=importlib.util.spec_from_file_location('closeout',H/'closeout.py');reg=importlib.util.module_from_spec(s);s.loader.exec_module(reg)
sha,load,pin,need,save,dig=reg.sha,reg.load,reg.pin,reg.need,reg.save,reg.dig
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--restored',type=Path,required=True);p.add_argument('--owner',type=Path,required=True);p.add_argument('--head');p.add_argument('--tree');args=p.parse_args()
 c,a,t,ps,g=reg.resolve();need(g['formal']=='77/78','STATE');ad=c.admit(a,t,ps,'REL01');ins=reg.reg.inputs(c,t,ps,ad)
 need(len(ins)==1 and ps['G05']['sha256']=='5b62eae023de4da7a2bfb3c7fb51ba7d8ce71d59e3bfe3d8ca6990b91af87474','G05')
 owner=load(args.owner);need(owner['id']==7309878492 and hashlib.sha256(owner['body'].encode()).hexdigest()=='9782dcea284c75e77c46a3c33d879e436a9684fbb053410ed7797a8a085f8a50' and 'OWNER_SCOPE_DECISION=A' in owner['body'],'OWNER')
 result=load(H/'v02-delivery.json');need(sha(H/'v02-delivery.json')==reg.DELIVERY and sha(args.archive)==sha(args.restored)==result['archive_sha256']==reg.ARCHIVE and args.archive.stat().st_size==args.restored.stat().st_size==642042,'EXACT_BYTES')
 with zipfile.ZipFile(args.archive) as z:
  names=z.namelist();need(len(names)==41 and len(set(names))==41 and set(names)==set(result['all_members']) and z.testzip() is None,'ZIP')
  for n,v in result['all_members'].items():
   b=z.read(n);need(hashlib.sha256(b).hexdigest()==v['sha256'] and len(b)==v['bytes'] and Path(n).suffix.lower() not in ('.sqlite','.sqlite3','.db'),'MEMBER')
  scope=json.loads(z.read('g03-final-scope.json'));need(scope['rights']=={'audio':'CC_BY_2_0_FRANCE_EXACT_ATTRIBUTION_RETAINED','official_hsk_membership':'UNKNOWN_HOLD','owner_original':'LOCAL_INTENDED_USE_TO_EXTENT_OWNED','public_release':'NOT_GRANTED','raw_private_sources':'EXCLUDED','source_linked':'LOCAL_RESTRICTED_SUMMARIES_ONLY'},'RIGHTS')
  need(set(scope['local_files'])|{'g03-final-scope.json','G03-acceptance.json','G04-contract.json','G04-acceptance.json','delivery-version.json'}==set(names),'SCOPE')
  aud='docs/implementation/g03-hsk-core-text-loop/audio-reference/';audio=json.loads(z.read(aud+'sources.json'));need(audio['license']=='CC BY 2.0 France' and audio['license_url']=='https://creativecommons.org/licenses/by/2.0/fr/' and bool(audio['attribution']) and len(audio['records'])==2,'LICENSE')
  for row in audio['records']:need(hashlib.sha256(z.read(aud+row['file'])).hexdigest()==row['sha256'],'AUDIO')
  metadata=json.loads(z.read('delivery-version.json'));need(metadata['rights'].startswith('LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED') and metadata['full_cq']=='0/26' and metadata['full_lc']=='0/12','SCOPE_META')
  # Actual approved per-file local scope, no changes to license or candidate canonical manifests.
  rights={n:dict(sha256=v['sha256'],bytes=v['bytes'],use=scope['local_files'][n]['use'] if n in scope['local_files'] else 'LOCAL_RELEASE_METADATA_ONLY') for n,v in sorted(result['all_members'].items())}
 manifest=dict(status='OWNER_LOCAL_RELEASE_DELIVERED',version='0.1.0',release_scope='OWNER_LOCAL_ONLY',owner_scope_receipt=7309878492,owner_scope_body_sha256='9782dcea284c75e77c46a3c33d879e436a9684fbb053410ed7797a8a085f8a50',g05_review=7315016803,g05_input=ins,accepted_source=dict(head='60679a0f43b5faf6658b08e70bd5196051124068',tree='bd5230f3ae96995123514838155918ae0eaed6fa'),archive=dict(name=result['archive_name'],sha256=result['archive_sha256'],bytes=642042,members=41),files=rights,delivery=dict(method='OWNER_DOWNLOAD_GATEWAY_TRANSFER_READY',job='job_01M8S1X24J00RS676TM1ZN6MR8',artifact_id='fil_01M8S1X7B300V0Z9QX62648NJT',verified_sha256=reg.ARCHIVE,expires_at_unix=1796223610,download_url_not_stored_in_public_repo=True,user_save_confirmed=False),recovery=dict(job='job_01M8S22Z5N00C3J975XM02400M',status='ACTUAL_EXACT_SOURCE_RECONSTRUCTION_SUCCEEDED',source_head='60679a0f43b5faf6658b08e70bd5196051124068',source_tree='bd5230f3ae96995123514838155918ae0eaed6fa',restored_sha256=sha(args.restored),preflight_sha256='b7b53194974de6ad125b088ebe8bd166e9530c1efa4b1f4ac14f462b2857868e',recipe=pin(H/'recover_local.py'),prior_isolated_manifest_recovery=result['inherited_actual_recovery'],historical_source_retention='append-only version branch and source-only tag; no durable generated ZIP on jump host'),rights=dict(owner_original='LOCAL_INTENDED_USE_TO_EXTENT_OWNED',source_linked='LOCAL_RESTRICTED_SUMMARIES_ONLY_NO_PUBLIC_REDISTRIBUTION',audio_license=audio['license'],audio_attribution=audio['attribution'],audio_license_url=audio['license_url'],raw_private_sources='EXCLUDED',public_release='NOT_GRANTED'),original_denominators=dict(gap=208,complement=440,process=108,cq=26,lc=12,tasks=78),original_p1='CLOSED_SCOPED_4_OF_4',full_cq='0/26',full_lc='0/12',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS',physical_database='NOT_TESTED_NOT_CLAIMED',persistent_sqlite=False,public_release='NOT_GRANTED',source_tag='v0.1.0-owner-a-local')
 path=H/'release-manifest.json'
 if args.head or args.tree:
  need(args.head and args.tree and all(re.fullmatch('[0-9a-f]{40}',x) for x in (args.head,args.tree)),'EXACT_IMPLEMENTATION')
  need(load(path)==manifest,'UNCHANGED_RELEASE_MANIFEST')
  outs=[pin(H/f) for f in ('release-manifest.json','recover_local.py','release_local.py','RELEASE-LOCAL.md','v02-delivery.json')]
  receipt=R/'evidence/tasks/REL01/REL01-OWNER-A-LOCAL-01.json'
  save(receipt,dict(task_id='REL01',attempt_id='REL01-OWNER-A-LOCAL-01',receipt_id='TASK:REL01:REL01-OWNER-A-LOCAL-01',role='CONTROLLER_RELEASE',exact_head=args.head,tree=args.tree,version=args.head,state='RELEASED',receipt_type='RELEASED',input=ins,output=outs,content_digest=dig(dict(input=ins,output=outs)),owner_scope=7309878492,scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',release_scope='OWNER_LOCAL_ONLY',archive_sha256=reg.ARCHIVE,public_release='NOT_GRANTED',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED',full_cq='0/26',full_lc='0/12',original_p1='CLOSED_SCOPED_4_OF_4',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS'))
  g['gate_receipts']['REL01']=pin(receipt);g.update(formal='78/78',next=None,future_gates=[],release='RELEASED_OWNER_LOCAL_ONLY',public_release='NOT_GRANTED');save(D/'active-gate-registration.json',g)
  c,a,t,ps,g=reg.resolve();print(json.dumps(dict(formal=g['formal'],release=g['release'],public_release=g['public_release'],gate_receipts=g['gate_receipts']),sort_keys=True))
 else:save(path,manifest);print('EXACT_OWNER_LOCAL_RELEASE_MANIFEST; actual transfer ready; exact source restore; no public release')
if __name__=='__main__':main()
