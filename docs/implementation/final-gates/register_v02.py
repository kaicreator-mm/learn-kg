"""Register V02 only after exact final archive evidence and G04 admission."""
import argparse,importlib.util,json,re,zipfile,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
s=importlib.util.spec_from_file_location('successor',H/'successor.py');reg=importlib.util.module_from_spec(s);s.loader.exec_module(reg)
sha,load,pin,need,save,dig=reg.sha,reg.load,reg.pin,reg.need,reg.save,reg.dig
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--head',required=True);p.add_argument('--tree',required=True);args=p.parse_args()
 need(all(re.fullmatch('[0-9a-f]{40}',x) for x in (args.head,args.tree)),'EXACT_IMPLEMENTATION')
 c,a,t,ps,g=reg.resolve();need(g['formal']=='75/78','STATE');ad=c.admit(a,t,ps,'V02');ins=reg.inputs(c,t,ps,ad)
 result=load(H/'v02-delivery.json');need(result['status']=='ACTUAL_FINAL_V02_LOCAL_TEXT_ARCHIVE' and result['g04_input']==ins and result['inherited_preflight_sha256']==reg.PREFLIGHT and result['g04_contract_sha256']==reg.G04_CONTRACT,'DELIVERY_TUPLE')
 need(sha(args.archive)==result['archive_sha256'] and args.archive.stat().st_size==result['archive_bytes'],'ARCHIVE')
 with zipfile.ZipFile(args.archive) as z:
  need(len(z.namelist())==41 and set(z.namelist())==set(result['all_members']) and z.testzip() is None,'INVENTORY')
  for k,v in result['all_members'].items():
   b=z.read(k);need(len(b)==v['bytes'] and hashlib.sha256(b).hexdigest()==v['sha256'],'PAYLOAD')
  need(hashlib.sha256(z.read('G04-acceptance.json')).hexdigest()==ps['G04']['sha256'],'G04_MEMBER')
 outs=[pin(H/f) for f in ('v02-delivery.json','finalize_v02.py','register_v02.py','v02-README.md','preflight-results.json','g04-contract.json')]
 path=R/'evidence/tasks/V02/V02-OWNER-A-FORMAL-01.json'
 receipt=dict(task_id='V02',attempt_id='V02-OWNER-A-FORMAL-01',receipt_id='TASK:V02:V02-OWNER-A-FORMAL-01',role='BUILDER_NON_REVIEWER',exact_head=args.head,tree=args.tree,version=args.head,state='CANDIDATE_READY',receipt_type='CANDIDATE_READY',input=ins,output=outs,content_digest=dig(dict(input=ins,output=outs)),owner_scope=7309878492,scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',validation=dict(actual_final_archive_sha256=result['archive_sha256'],inherited_preflight_sha256=reg.PREFLIGHT,preflight_independent_review=7313644085,actual_build_job='job_01M8S15A5C00TY9C2B9A59ZK6C',actual_final_extraction_smoke=result['actual_final_extraction_smoke'],field_occurrences=6477,canonical_records=547,typed_refs=1521,reference_records=1440,archive_files=41,archive_bytes=result['archive_bytes'],isolated_text_manifest_recovery=result['inherited_actual_recovery']),full_cq='0/26',full_lc='0/12',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS',physical_database='NOT_TESTED_NOT_CLAIMED',official_membership='UNKNOWN_HOLD',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED',active_premise='NOT_GRANTED')
 save(path,receipt);g['gate_receipts']['V02']=pin(path);g.update(formal='76/78',next='G05',future_gates=['G05','REL01']);save(D/'active-gate-registration.json',g)
 c,a,t,ps,g=reg.resolve();print(json.dumps(dict(formal=g['formal'],admission=c.admit(a,t,ps,'G05'),gate_receipts=g['gate_receipts']),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
