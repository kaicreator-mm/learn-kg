"""Recover exact v0.1.0 Owner A local delivery from the immutable #125 source snapshot."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
EXPECTED='a1a4af105a6634dfbdcb28be5f1be7359eeed11ecd4a5a4e859e4e473c157eeb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True,help='Extract exact #125 HEAD60679a0f43b5faf6658b08e70bd5196051124068');p.add_argument('--receipts',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 src=a.source.resolve();receipts=a.receipts.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),'OUTPUT_NOT_EMPTY')
 with tempfile.TemporaryDirectory(prefix='learn-owner-a-recover-') as td:
  root=Path(td);repo=root/'repo';shutil.copytree(src,repo,ignore=shutil.ignore_patterns('.git','__pycache__'))
  d=repo/'docs/implementation';f=d/'final-gates'
  need(sha(d/'active-gate-registration.json')=='2653fea8eb74765dd227a6796aa33cd23a925a6c930c58927e4ad9baddc6e20a','SOURCE76')
  checks={'g03-original-reference-selection/results.json':'9a2e350a5d34b0c1a16a59d4e8927352343b2cdfd9951a5708742f71a4694465','g03-readable-delivery-candidate/manifest.json':'98ca2b4b6bb286f1e3a7af05fc7055cca26b310829da18b3a091284537dd34a2','g03-delivery-route-closure/selection.json':'4f4d1029ab9281b84895eb385df8f51f60568c89cd13027903d1f67f473f92da','g03-delivery-route-closure/route-rebind.json':'546d434faabce21431e5517dbe15c89a99eb40a3cd20c58e0d131d3b48ed47c4','g03-final-freeze/final-manifest.json':'64d0fb4ac6134252e1346d57d00c2132bb63068d28dd0e1ea8d972e876e95de6','final-gates/g04-contract.json':'38c4370be2fc2a684a9c963fae6d844fbea849f9c5c36aff0834df4db87be563','final-gates/v02-delivery.json':'ab6073229cdd408fafe4d56d32fd969585a54addc7a4794e13d32e7816b7c53f'}
  for path,h in checks.items():need(sha(d/path)==h,'SOURCE_PIN:'+path)
  def run(rel,*args):
   r=subprocess.run([sys.executable,'-B',str(d/rel),*map(str,args)],cwd=repo,capture_output=True,text=True,timeout=120)
   if r.returncode:raise RuntimeError(rel+' '+r.stderr[-3000:]+' '+r.stdout[-1000:])
   print('RECOVERED '+rel,flush=True)
  common=root/'common'
  run('g03-original-reference-selection/build.py','--owner',receipts/'owner118.json','--review106',receipts/'review106.json','--review117',receipts/'review117.json','--output',common)
  b=root/'base'
  run('g03-readable-delivery-candidate/build.py','--receipts',receipts,'--common',common/'common-reference.jsonl','--output',b)
  run('g03-delivery-route-closure/bind.py','--receipts',receipts,'--bundle',b)
  for name in ['reader.py','selection.json','route-rebind.json']:shutil.copyfile(d/'g03-delivery-route-closure'/name,b/name)
  final=root/'frozen'
  run('g03-final-freeze/build.py','--receipts',receipts,'--bundle',b,'--output',final)
  spec=importlib.util.spec_from_file_location('historical_pack',f/'pack.py');pack=importlib.util.module_from_spec(spec);spec.loader.exec_module(pack)
  contract=f/'g04-contract.json';files=pack.payload(final,json.loads(contract.read_text()));pre=root/'preflight.zip'
  pack.archive(pre,final,files,repo/'evidence/tasks/G03/G03-OWNER-A-FORMAL-01.json',contract)
  need(sha(pre)=='b7b53194974de6ad125b088ebe8bd166e9530c1efa4b1f4ac14f462b2857868e','PREFLIGHT_ARCHIVE')
  run('final-gates/finalize_v02.py','--preflight',pre,'--output',out)
  archive=out/'learn-kg-v0.1.0-owner-a-local.zip';need(sha(archive)==EXPECTED and archive.stat().st_size==642042,'RECOVERED_ARCHIVE')
  for path,h in checks.items():need(sha(d/path)==h,'REBUILT_PIN:'+path)
  print(json.dumps(dict(status='EXACT_RECONSTRUCTION_FROM_PINNED_SOURCE',archive_sha256=sha(archive),bytes=archive.stat().st_size,source_head='60679a0f43b5faf6658b08e70bd5196051124068',source_tree='bd5230f3ae96995123514838155918ae0eaed6fa',preflight_sha256=sha(pre),reconstructed_pins=len(checks),python=sys.version.split()[0],no_public_export=True),sort_keys=True))
if __name__=='__main__':main()
