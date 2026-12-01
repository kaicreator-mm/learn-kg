"""Controller-owned adoption of the five #108 reviewed finite research bindings.
No client-controlled binding, event or receipt; no active product selection.
"""
import hashlib,json,subprocess,sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;B=D/'g03-hsk-local-binding';OLD=D/'g03-hsk-core-text-loop'
PIN='803f795025cfd61228c81eb99d6c533f4c3eb01f21118d527041161d3d07fccd'
REVIEW_ID=7297354494
REVIEW_SHA='52973a51ab2e5c44b18870e5f237ca7f11cd27cf6c89342d710ba19f4fa4a380'
# #108 RETEST digest text omits one '1'; exact independently approved full manifest is authoritative.
# Recomputed row digest from that unchanged manifest, no row edit.
APPROVED_ROWS={'INIT':'9dcc9399402bc06af7d1f6d9ff1dbd8890ddacca16408cb617e6ae511c6c832f','CHECK':'ddf1481fc990a463862b1b35884a36eecf340c0c4ac1cc977befcd3cb5e3675c','RETEST':'48f9f46050eb02da39fbb4815fa7ba7e1aa48e0b27efec7cca8e11f1f0eb1384','DELAY':'bf423d23e7d4b650e4d7d474ab99c01199d72f91f507de801caeaca33a2c093d','NOVEL':'d9cb63cb0de1a07e32da65211e288e317f64798a3ddf2fa98bb8bd9f3c645442'}
FILES={
 'docs/implementation/g03-hsk-local-binding/binding.py':'f1fa97317fa03166ba4debc25807d42ebd45807d6f740ee8ba82277b756f3219',
 'docs/implementation/process-cumulative/semantic_checks.py':'a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99',
 'docs/implementation/g03-hsk-core-text-loop/capture.py':'cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c',
 'docs/implementation/g03-hsk-core-text-loop/results.json':'f2db8b1c6da3d70171b8584256435dfd4e54bf7b1b6a863290b33297fd0c06b6',
 'knowledge/v0.1.0/chinese-cumulative-r2/H06.jsonl':'452c1ba5366083f8ba0312aca65fd77fc478405f9a90d0aec1c07b8cc4c67e89',
 'knowledge/v0.1.0/chinese-confirmation-text-v01/chinese.manifest.json':'cbc0cb9074add99a062eefa54d3a790abf0e3ac7a25010bdfe770b4843677847',
 'tools/knowledge_import/importer.py':'3375388b3e3eef3b7ede1c25ac25a85851a4d1ef9644fe959331d4c7fe1f9110',
 'docs/implementation/db01/canonical.schema.json':'909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd',
 'docs/implementation/db01/mapping-contract.json':'f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a',
 'docs/implementation/if01/interface-contract.json':'2fe5d0e90f83ac81848dbbc43151a844ac15b62a2f7eff87559a7c18ad376131'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def trusted_manifest(raw):
 need(raw is not None and sha(raw)==PIN,'MISSING_OR_UNAPPROVED_BINDING_MANIFEST')
 m=json.loads(raw);rows={x['id']:x for x in m['rows']}
 need(m['status']=='CANDIDATE_NOT_ACTIVE' and m['review']==7293163352 and set(rows)==set(APPROVED_ROWS),'SCOPE')
 for id,b in rows.items():need(sha(canon(b))==APPROVED_ROWS[id] and b['scope']=='FINITE_BINARY_CONFIRMATION_PARENT_RULE_ONLY','ROW_SCOPE')
 return rows
def main():
 receipt=json.loads(Path(sys.argv[1]).read_text())
 need(receipt['id']==REVIEW_ID and sha(receipt['body'].encode())==REVIEW_SHA,'UNAPPROVED_REVIEW')
 need('EXACT_BINDING_ADOPTION=AUTHORIZED_CONDITIONAL_EXTERNALLY_PINNED_RESEARCH_CONSUMER_ONLY' in receipt['body'],'NO_ADOPTION')
 for path,h in FILES.items():need(sha((R/path).read_bytes())==h,'PROVENANCE_PIN')
 raw=(B/'bindings.json').read_bytes();rows=trusted_manifest(raw)
 negatives=[]
 for name,b in [('missing',None),('stale',raw+b' ')]:
  try:trusted_manifest(b)
  except ValueError as e:negatives.append(dict(case=name,result='REFUSED',reason=str(e)))
  else:raise ValueError('UNSAFE_ADMISSION')
 # Only one actual representative valid controller path; previous five rows accepted unchanged.
 # Load pinned adapter only after all provenance and approval checks.
 sys.path.insert(0,str(B));import binding as adapter
 from tools.knowledge_import.importer import Importer,ManifestPin
 mpath='knowledge/v0.1.0/chinese-confirmation-text-v01/chinese.manifest.json';m=json.loads((R/mpath).read_text());key=(m['package_id'],m['version'])
 im=Importer(R,mode='research',catalog={key:ManifestPin(mpath,FILES[mpath])})
 try:
  ir=im.run(key);need(ir['packages'][0]['records']==54 and ir['packages'][0]['typed_refs']==103,'IMPORT')
  b=rows['RETEST'];t=adapter.verify_binding(im,b)
  projection=dict(id=b['id'],modality='TEXT',prompt=t['prompt'],options=['对','不对'],task_version=b['task_version'])
  need(sha(canon(projection))==b['projection_sha256'],'PROJECTION')
  cp=subprocess.run([sys.executable,'-I',str(OLD/'capture.py'),'不对'],input=canon(projection),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
  received=json.loads(cp.stdout);need(received['received_sha256']==sha(canon(projection)),'TRANSPORT')
  event=dict(binding_sha256=sha(canon(b)),task=b['local']['task']['ref'],construct=b['local']['construct']['ref'],observation=b['local']['observation']['ref'],task_version=b['task_version'],scoring_version=b['scoring_version'],projection_sha256=received['received_sha256'],response=received['response'])
  result=adapter.score(im,b,event,received);need(result['score']==1 and result['local_task']==event['task'],'VALID')
 finally:im.close()
 need(not im.connections,'CLOSE')
 out=dict(status='ADOPTED_EXACT_PINNED_RESEARCH_BINDINGS_ONLY',independent_review=REVIEW_ID,review_body_sha256=REVIEW_SHA,binding_manifest_sha256=PIN,approved_rows=APPROVED_ROWS,provenance_pins=FILES,actual_representative=dict(event=event,received=received,stdout_sha256=sha(cp.stdout),score=result),negative=negatives,active_selection='UNCHANGED',real_learner='NONE',release='HOLD')
 (H/'adoption-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print('adopted five exact research rows; one actual local scoring transport, two guard refusals')
if __name__=='__main__':main()
