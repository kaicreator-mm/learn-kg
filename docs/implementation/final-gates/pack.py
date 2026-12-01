"""Deterministic transport and actual V02 preflight from the frozen local text files.
Run only as preflight until G04 is independently accepted and registered."""
import argparse,hashlib,json,os,shutil,sqlite3,subprocess,sys,tempfile,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def need(x,m):
 if not x:raise ValueError(m)
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def payload(b,contract):
 g=b/'g03-final-scope.json';need(sha(g)==contract['g03_exact_scope_sha256'],'SCOPE_HASH')
 m=load(g);files={rel:x['sha256'] for rel,x in m['local_files'].items()};files['g03-final-scope.json']=sha(g)
 for rel,h in files.items():
  p=b/rel;need(p.is_file() and sha(p)==h,'PAYLOAD:'+rel)
 return files
def archive(out,source,files,receipt,contract):
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  members={rel:source/rel for rel in files}|{'G03-acceptance.json':receipt,'G04-contract.json':contract}
  for rel,p in sorted(members.items()):
   i=zipfile.ZipInfo(rel,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16
   z.writestr(i,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
def check_sql(bundle):
 # Child interpreter imports the copied code, not the original repo.
 script=r"""import json,sys,sqlite3,hashlib
from pathlib import Path
p=Path.cwd();sys.path.insert(0,str(p));import reader
from tools.knowledge_import.importer import refs,ptr_escape,parse,canonical
d=reader.Reader()
def need(ok,m):
 if not ok:raise ValueError(m)
def q(s):return '"'+s.replace('"','""')+'"'
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
reports=[];handles=[]
try:
 for key,(manifest,mh,deps,data) in d.im.packages.items():
  c=d.im.connections[key];handles.append(c);expected=[];fields=0;allrows=[]
  for id,r in sorted(data.items()):
   kind=r['kind'];spec=d.im.mapping['record_tables'][kind];fs=spec['fields'];names=['package_id','version','stable_id','kind','owner',*fs]
   row=c.execute('SELECT '+','.join(map(q,names))+' FROM '+q(spec['table'])+' WHERE package_id=? AND version=? AND stable_id=?',(*key,id)).fetchone()
   need(row is not None,'ROW');a=dict(zip(names,row));need((a.pop('package_id'),a.pop('version'))==key,'KEY');a['status']=c.execute('SELECT status FROM local_registry WHERE package_id=? AND version=? AND stable_id=?',(*key,id)).fetchone()[0]
   for f in fs:
    if fs[f]['encoding']=='CANONICAL_JSON' or type(r[f]) is bool:a[f]=parse(a[f].encode())
   need(canonical(a)==canonical(r),'FIELD');fields+=len(r);allrows.append(a)
   for path,ref in refs(r):expected.append((*key,id,'/'+ '/'.join(ptr_escape(k) for k in path),ref['package_id'],ref['version'],ref['stable_id'],ref['kind'],ref['owner']))
  got=sorted(c.execute('SELECT * FROM typed_refs').fetchall());need(got==sorted(expected),'REFS')
  local=sorted(x for x in got if tuple(x[4:6])==key);need(local==sorted(c.execute('SELECT * FROM local_ref_targets').fetchall()),'LOCAL_REF')
  need(c.execute('SELECT COUNT(*) FROM local_registry').fetchone()[0]==len(data),'REGISTRY')
  need(sorted(c.execute('SELECT * FROM dependency_manifest').fetchall())==sorted((*k,v) for k,v in deps.items()),'DEPENDENCIES')
  need(c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',) and c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')),'MEMORY')
  first=next(iter(data));qp=c.execute('EXPLAIN QUERY PLAN SELECT * FROM local_registry WHERE package_id=? AND version=? AND stable_id=?',(*key,first)).fetchall();need(any('SEARCH' in x[3] and 'INDEX' in x[3] for x in qp),'PLAN')
  rqp=c.execute('EXPLAIN QUERY PLAN SELECT * FROM typed_refs WHERE target_package=? AND target_version=? AND target_id=?',(*key,first)).fetchall();need(any('refs_target' in x[3] for x in rqp),'REF_PLAN')
  reports.append(dict(package=list(key),records=len(data),fields=fields,typed_refs=len(got),local_refs=len(local),records_sha256=dig(allrows),refs_sha256=dig(got),query_plan=[x[3] for x in qp],reference_plan=[x[3] for x in rqp]))
 sel=json.load(open('selection.json'));t=d.task(sel['offers'][0]['ref']);pair=d.pair(sel['pairs'][0]['consumer'],sel['pairs'][0]['claim']);ref=d.reference(sel['pairs'][0]['claim'])
 need(t['status']=='SCOPED_CORE_RESEARCH_ONLY' and pair['active_premise_approval']=='NOT_GRANTED' and ref['active_premise']=='NOT_GRANTED','CONSUMER')
 need(d.dispatch(dict(subject='HSK',mode='APPROVED',op='task',ref=t['task']))['status']=='HOLD_APPROVAL_AUTHORITY_UNAVAILABLE','AUTH')
 need(d.dispatch(dict(subject='HSK',mode='RESTRICTED_RESEARCH',op='execute',ref=t['task']))['status']=='HOLD_UNSUPPORTED_OPERATION','EXEC')
 report=dict(packages=reports,record_total=sum(r['records'] for r in reports),field_total=sum(r['fields'] for r in reports),ref_total=sum(r['typed_refs'] for r in reports),actual_task=t['task'],actual_pair=sel['pairs'][0],reference_status=ref['status'],approved_refused=True,execute_refused=True,python=sys.version.split()[0],sqlite=sqlite3.sqlite_version)
finally:d.close()
for c in handles:
 try:c.execute('SELECT 1')
 except sqlite3.ProgrammingError:pass
 else:raise AssertionError('UNCLOSED')
report['closed']=len(handles);print(json.dumps(report,sort_keys=True,ensure_ascii=False))
"""
 r=subprocess.run([sys.executable,'-I','-B','-c',script],cwd=bundle,capture_output=True,text=True,timeout=60,check=True)
 return json.loads(r.stdout)
def main():
 p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 b=a.bundle.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),'OUTPUT_NOT_EMPTY')
 contract=H/'g04-contract.json';c=load(contract);files=payload(b,c)
 receipt=R/'evidence/tasks/G03/G03-OWNER-A-FORMAL-01.json';need(sha(receipt)==next(x['pin']['sha256'] for x in c['input'] if x['task_id']=='G03'),'G03_RECEIPT')
 zipfile_path=out/'learn-kg-v0.1.0-owner-a-local.zip';archive(zipfile_path,b,files,receipt,contract)
 second=out/'repeat.zip';archive(second,b,files,receipt,contract);need(sha(second)==sha(zipfile_path),'REPRODUCIBLE_ARCHIVE');second.unlink()
 with tempfile.TemporaryDirectory(prefix='learn-v02-preflight-') as td:
  q=Path(td);bundle=q/'bundle';bundle.mkdir()
  with zipfile.ZipFile(zipfile_path) as z:
   expected=set(files)|{'G03-acceptance.json','G04-contract.json'}
   need(set(z.namelist())==expected and len(z.namelist())==len(expected) and z.testzip() is None,'ZIP_INVENTORY')
   z.extractall(bundle)
  need(payload(bundle,c)==files and sha(bundle/'G03-acceptance.json')==sha(receipt) and sha(bundle/'G04-contract.json')==sha(contract),'EXTRACT')
  report=check_sql(bundle);need((report['record_total'],report['ref_total'],report['closed'])==(547,1521,2),'SQL_COUNTS')
  counts={}
  for f in c['reference_formats']:
   path=bundle/f['path'];need(sha(path)==f['sha256'],'REF_PIN');rr=[json.loads(l) for l in path.read_bytes().splitlines()]
   need(len(rr)==f['records'] and len({dig(x['ref']) for x in rr})==len(rr) and all(x['active_premise']=='NOT_GRANTED' for x in rr),'REF_CONTENT')
   counts[f['path']]=len(rr)
  need(sum(counts.values())==1440,'REF_COUNT')
  # Actual immutable manifest recovery: preserve good pointer, stage a corrupted candidate,
  # validate before replacing the pointer, then simulate an interrupted pointer and restore.
  active=q/'current.json';backup=q/'previous.json';pointer=dict(path='bundle',scope_sha256=c['g03_exact_scope_sha256'],transport_sha256=sha(zipfile_path));save(active,pointer);shutil.copyfile(active,backup)
  bad=q/'bad';shutil.copytree(bundle,bad);badfile=bad/'references/common.jsonl';badfile.write_bytes(badfile.read_bytes()+b'\n')
  try:payload(bad,c)
  except ValueError as e:need(str(e)=='PAYLOAD:references/common.jsonl','BAD_REASON');rejected=True
  else:raise ValueError('BAD_ACCEPTED')
  need(load(active)==pointer,'ACTIVE_CHANGED')
  save(active,dict(path='bad',scope_sha256=c['g03_exact_scope_sha256']))
  try:payload(q/load(active)['path'],c)
  except ValueError:pass
  else:raise ValueError('BAD_POINTER_ACCEPTED')
  restore=q/'restore.json';shutil.copyfile(backup,restore);os.replace(restore,active);need(load(active)==pointer and payload(q/load(active)['path'],c)==files,'RESTORE')
  need(not any(p.suffix.lower() in ('.sqlite','.sqlite3','.db') for p in bundle.rglob('*') if p.is_file()),'PERSISTENT_DB')
  # Invariant foreign and authority refusals without re-running the entire old matrix.
  probe=q/'request.json';save(probe,dict(subject='OTHER',mode='RESTRICTED_RESEARCH',op='task',ref=report['actual_task']))
  script="import sys,json;sys.path.insert(0,'.');import reader;reader.Importer.run=lambda *a,**k: (_ for _ in ()).throw(AssertionError('UNEXPECTED_IMPORT'));sys.argv=['reader.py','--request',sys.argv[1]];reader.main()"
  res=subprocess.run([sys.executable,'-I','-B','-c',script,str(probe)],cwd=bundle,capture_output=True,text=True,timeout=15,check=True);need(json.loads(res.stdout)=={'status':'HOLD_UNSUPPORTED_SUBJECT'},'PREIMPORT')
  report['actual_foreign_preimport']='REFUSED_ZERO_IMPORT'
 result=dict(status='ACTUAL_V02_PREFLIGHT_NOT_FORMAL_V02_RECEIPT',g04_contract_sha256=sha(contract),archive_sha256=sha(zipfile_path),archive_bytes=zipfile_path.stat().st_size,archive_files=len(files)+2,immutable_scope_sha256=c['g03_exact_scope_sha256'],actual_sql=report,actual_reference_counts=counts,archive_reproducible=True,rollback=dict(corrupt_candidate_refused=rejected,active_unchanged_on_failed_selection=True,restored_exact_known_scope=True,scope='ISOLATED_TEXT_MANIFEST_RECOVERY_NOT_PRODUCTION_RELEASE_ROLLBACK'),historical_cq_lc='REUSE_EXACT_G03_SCOPED_EVIDENCE_ONLY; NO_FULL_CQ_LC_PASS',physical_database='NOT_TESTED_NOT_CLAIMED',rights='LOCAL_ONLY_NOT_PUBLIC',formal='74/78',release='HOLD')
 save(H/'preflight-results.json',result);print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
