"""Prepare the exact G04 data contract and the V02 local text bundle. No gate self-approval."""
import argparse,hashlib,importlib.util,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def main():
 p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);a=p.parse_args()
 s=importlib.util.spec_from_file_location('gate_register',H/'register.py');reg=importlib.util.module_from_spec(s);s.loader.exec_module(reg);c,ac,t,ps,g=reg.resolve()
 admission=c.admit(ac,t,ps,'G04');need(len(admission['checked'])==3 and g['formal']=='74/78','G04_ADMISSION')
 b=a.bundle.resolve();scope=b/'g03-final-scope.json';h='64d0fb4ac6134252e1346d57d00c2132bb63068d28dd0e1ea8d972e876e95de6';need(sha(scope)==h,'FROZEN_G03');m=load(scope)
 need(len(m['local_files'])==36 and sum(x['bytes'] for x in m['local_files'].values())==5670199,'COUNTS')
 for f,x in m['local_files'].items():
  q=b/f;need(q.is_file() and sha(q)==x['sha256'] and q.stat().st_size==x['bytes'],'PAYLOAD:'+f)
 toolpaths=['docs/implementation/db01/canonical.schema.json','docs/implementation/db01/mapping-contract.json','docs/implementation/if01/interface-contract.json','tools/knowledge_import/importer.py','reader.py','delivery-manifest.json','selection.json','route-rebind.json','contracts/cq-lc.json']
 files={f:dict(sha256=sha(b/f),bytes=(b/f).stat().st_size) for f in toolpaths}
 i=load(b/toolpaths[2]);need(i['schema_sha256']==files[toolpaths[0]]['sha256'] and i['mapping_sha256']==files[toolpaths[1]]['sha256'],'IF01')
 for f in toolpaths[:4]:need(sha(R/f)==files[f]['sha256'],'UNCHANGED:'+f)
 canonical=load(b/'delivery-manifest.json')['canonical_manifests']
 for x in canonical:
  q=b/x['path'];need(sha(q)==x['sha256'],'CANONICAL');v=load(q);need(v['status']=='CANDIDATE' and v['rights']=='HOLD','STATUS')
 references=[]
 expected={'common':751,'process':511,'hsk-source-linked':32,'retained-core-methods':146}
 for k,n in expected.items():
  f='references/'+k+'.jsonl';q=b/f;rr=[json.loads(l) for l in q.read_bytes().splitlines()]
  need(len(rr)==n and len({dig(x['ref']) for x in rr})==n and all(x['active_premise']=='NOT_GRANTED' for x in rr),'REF:'+k)
  references.append(dict(path=f,sha256=sha(q),records=n,format='UTF8_JSONL_EXACT_REFERENCE_ONLY_NOT_CANONICAL_IMPORT',fields=sorted({key for x in rr for key in x}),external_historical_refs='PRESERVED_NOT_RUNTIME_DEPENDENCY'))
 contract=load(b/'contracts/cq-lc.json');rb=load(b/'route-rebind.json')
 need(len(contract['rows'])==len(rb['rows'])==len(m['route_dispositions'])==26,'ROUTES')
 # This is a direct binding to the already accepted G03 mapping, not a new oracle or 102-identity re-review.
 for x,y,z in zip(contract['rows'],rb['rows'],m['route_dispositions']):
  need(x['id']==y['cq']==z['cq'] and x['lc']==y['lc']==z['lc'] and x['contract_sha256']==z['original_contract_sha256'] and dig(y['routes'])==z['exact_current_route_tuple_sha256'],'ROUTE')
 need(sum(bool(x['lc']) for x in contract['rows'])==12,'LC')
 # Existing historical fixtures/oracles remain external exact audit evidence.
 for q in contract['source_sets']:
  for k in ('fixture','oracle','results','implementation'):
   path=q[k+'_path'];need(sha(R/path)==q[k+'_sha256'],'HISTORICAL_ORACLE_PIN')
 inp=[]
 for z in admission['checked']:
  k=z['task_id'];v=c.current(t,ps,k);inp.append(dict(task_id=k,receipt_id=v['receipt_id'],content_digest=v['content_digest'],version=v.get('version',v['exact_head']),pin=ps[k]))
 v=dict(status='G04_EXACT_FREEZE_PROPOSAL_PENDING_REQUIRED_INDEPENDENT_DECISION',version='0.1.0',scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',g03_review=7312770611,g03_exact_scope_sha256=h,g03_registration_commit='6497b73c9946538f04b5c85c05b26c44360146bc',current_gate_registration=pin(D/'active-gate-registration.json'),input=inp,contracts=files,canonical_manifests=canonical,reference_formats=references,layout='37 frozen files at relative paths + exact G03 receipt + this G04 contract; no canonical content change',format='UTF8 JSON/JSONL/Markdown; unchanged attributed Ogg references; deterministic ZIP is transport only',oracle_scope=dict(historical_source_sets=contract['source_sets'],route_count=26,lc_count=12,case_count=sum(len(r['case_ids']) for r in rb['rows']),route_disposition_pin=h,expectations='INHERIT_EXACT_SCOPE_ONLY_NO_NEW_EXPECTATIONS',actual_changed_CQ25='MET_BY_123_ZERO_IMPORT'),validation_plan=dict(canonical='actual full 547 field roundtrip and 1521 typed-ref SQL equality, local FK/integrity/read-only/close, query-plan evidence',references='1440 exact non-executable reference rows, separate from canonical and no active premise',reader='representative admitted HSK task, pair and reference; unsupported subject before import; inherited 123 full exact path results',rollback='actual isolated valid manifest selection, reject changed bytes, restore exact known G03 manifest; no production or historical-release rollback claim',public_boundary='reject publication or approved/other-subject request; no raw source or private corpus'),formal='74/78',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED',full_cq='0/26',full_lc='0/12',persistent_sqlite=False,release='HOLD')
 save(H/'g04-contract.json',v);print('G04 exact contracts, two canonical manifests, four reference formats, 26/12 and prior oracle pins; pending required review')
if __name__=='__main__':main()
