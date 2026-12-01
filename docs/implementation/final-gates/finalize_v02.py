"""Finalize the actual V02 local text archive from approved immutable preflight bytes.
No new knowledge, no public publication, no independent-gate self-approval."""
import argparse,hashlib,importlib.util,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
s=importlib.util.spec_from_file_location('current',H/'successor.py');reg=importlib.util.module_from_spec(s);s.loader.exec_module(reg)
sha,load,pin,need,save=reg.sha,reg.load,reg.pin,reg.need,reg.save
BASE_ZIP='b7b53194974de6ad125b088ebe8bd166e9530c1efa4b1f4ac14f462b2857868e'
SCOPE='64d0fb4ac6134252e1346d57d00c2132bb63068d28dd0e1ea8d972e876e95de6'
G04='04a72195015e9df8285f31511e44c97dbbc1992ad1183c4527fbe60eef9c7442'
def rawsha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def read_zip(z):
 with zipfile.ZipFile(z) as f:
  names=f.namelist();need(len(names)==len(set(names)) and f.testzip() is None,'ZIP')
  need(all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names),'PATH')
  return {n:f.read(n) for n in names}
def write_zip(z,rows):
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16
   f.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
def main():
 p=argparse.ArgumentParser();p.add_argument('--preflight',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 c,ac,t,ps,g=reg.resolve();ad=c.admit(ac,t,ps,'V02')
 need(ps['G04']['sha256']==G04 and len(ad['checked'])==1,'G04')
 # Reproducible after V02 registration as well; frozen G04 tuple remains current.
 need(sha(a.preflight)==BASE_ZIP and sha(H/'preflight-results.json')==reg.PREFLIGHT and sha(H/'g04-contract.json')==reg.G04_CONTRACT,'PREFLIGHT')
 rows=read_zip(a.preflight);need(len(rows)==39,'BASE_COUNT')
 m=json.loads(rows['g03-final-scope.json']);need(rawsha(rows['g03-final-scope.json'])==SCOPE,'SCOPE')
 expected={k:v['sha256'] for k,v in m['local_files'].items()}|{'g03-final-scope.json':SCOPE,'G03-acceptance.json':reg.G03,'G04-contract.json':reg.G04_CONTRACT}
 need(set(rows)==set(expected) and all(rawsha(rows[k])==h for k,h in expected.items()),'BASE_MEMBERS')
 # Bind the approved G04 receipt and a manifest of the inherited exact payload, not a new schema.
 rr=R/ps['G04']['path'];need(sha(rr)==G04,'RECEIPT')
 rows['G04-acceptance.json']=rr.read_bytes()
 metadata=dict(version='0.1.0',scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',status='V02_FINAL_LOCAL_DELIVERY_PENDING_G05',g03_review=7312770611,g04_review=7313644085,g03_scope_sha256=SCOPE,g04_contract_sha256=reg.G04_CONTRACT,g04_receipt_sha256=G04,g04_input=reg.inputs(c,t,ps,ad),inherited_preflight=dict(archive_sha256=BASE_ZIP,report_sha256=reg.PREFLIGHT,review=7313644085),files={n:dict(sha256=rawsha(b),bytes=len(b)) for n,b in sorted(rows.items())},content=dict(canonical_records=547,reference_records=1440,finite_text_tasks=73,attributed_audio=2),usage='Use python3 reader.py --request request.json with Python jsonschema installed; exact HSK RESTRICTED_RESEARCH typed reference. Reference JSONL and core-usage.md directly readable. No general execution, no active inference, no production scoring.',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED; retain original per-file rights and attribution',official_membership='UNKNOWN_HOLD',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS',full_cq='0/26',full_lc='0/12',persistent_sqlite=False)
 rows['delivery-version.json']=canon(metadata)
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),'OUTPUT_NOT_EMPTY')
 final=out/'learn-kg-v0.1.0-owner-a-local.zip';repeat=out/'repeat.zip'
 write_zip(final,rows);write_zip(repeat,rows);need(sha(final)==sha(repeat),'REPRODUCIBLE');repeat.unlink()
 got=read_zip(final);need(got==rows and len(got)==41,'FINAL_PAYLOAD')
 need(all(got[k]==rows[k] for k in expected) and rawsha(got['G04-acceptance.json'])==G04,'INHERIT')
 # Minimal actual extraction smoke of new transport; previous field/relation and rollback evidence inherited.
 with tempfile.TemporaryDirectory(prefix='learn-v02-final-') as td:
  path=Path(td)
  with zipfile.ZipFile(final) as z:z.extractall(path)
  need(all(sha(path/k)==rawsha(v) for k,v in got.items()),'EXTRACT')
  need(not any(x.suffix.lower() in ('.db','.sqlite','.sqlite3') for x in path.rglob('*') if x.is_file()),'DB')
  ref=json.loads(got['selection.json'])['offers'][0]['ref'];request=path/'request.json';save(request,dict(subject='HSK',mode='RESTRICTED_RESEARCH',op='task',ref=ref))
  r=subprocess.run([sys.executable,'-I','-B','reader.py','--request',str(request)],cwd=path,capture_output=True,text=True,check=True,timeout=45)
  task=json.loads(r.stdout);need(task['status']=='SCOPED_CORE_RESEARCH_ONLY' and task['task']==ref,'SMOKE')
  request.unlink()
 report=load(H/'preflight-results.json');need(report['actual_sql']['record_total']==547 and report['actual_sql']['field_total']==6477 and report['actual_sql']['ref_total']==1521 and sum(report['actual_reference_counts'].values())==1440 and report['rollback']['restored_exact_known_scope'],'PREFLIGHT_REPORT')
 result=dict(status='ACTUAL_FINAL_V02_LOCAL_TEXT_ARCHIVE',archive_name=final.name,archive_sha256=sha(final),archive_bytes=final.stat().st_size,archive_files=len(got),archive_reproducible=True,unchanged_preflight_members=39,new_members=['G04-acceptance.json','delivery-version.json'],all_members={k:dict(sha256=rawsha(v),bytes=len(v)) for k,v in sorted(got.items())},metadata_sha256=rawsha(got['delivery-version.json']),g04_input=metadata['g04_input'],g04_review=7313644085,g03_scope_sha256=SCOPE,g04_contract_sha256=reg.G04_CONTRACT,inherited_preflight_sha256=reg.PREFLIGHT,inherited_preflight_archive_sha256=BASE_ZIP,inherited_actual_sql=report['actual_sql'],inherited_actual_reference_counts=report['actual_reference_counts'],inherited_actual_recovery=report['rollback'],actual_final_extraction_smoke=dict(status=task['status'],task=task['task'],response_sha256=reg.dig(task)),applicable_cq_lc='EXACT_SCOPED_123_AND_124_EVIDENCE_INHERITED_NOT_FULL_PASS',physical_database='NOT_TESTED_NOT_CLAIMED',rights=metadata['rights'],full_cq='0/26',full_lc='0/12',release='HOLD')
 save(H/'v02-delivery.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ('all_members','inherited_actual_sql')},ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
