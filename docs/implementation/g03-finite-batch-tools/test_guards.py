"""Bounded regression of new author tooling; preserve all original files."""
import json,hashlib,subprocess,sys,tempfile,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;B=D/'g03-h05-discourse';src=Path(sys.argv[1])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
index=H/'review-index.json';pr=B/'package-results.json';pins={p:sha(p) for p in (index,pr)}
checks=[]
def reject(name,cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode!=0,(name,r.stdout,r.stderr);checks.append(dict(id=name,returncode=r.returncode,reason=r.stderr.strip().splitlines()[-1].split(':',1)[0]))
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 for p in src.glob('*.json'):shutil.copy2(p,t/p.name)
 p=t/'7272601796.json';orig=p.read_bytes()
 for name,change in [('body',lambda x:x.update(body=x['body']+'\nforged')),('identity',lambda x:x.update(id=1)),('issue',lambda x:x.update(issue_url=x['issue_url'].replace('/83','/82')))]:
  x=json.loads(orig);change(x);p.write_text(json.dumps(x));reject('receipt-'+name,[sys.executable,'-B',str(H/'reconcile.py'),str(t)]);p.write_bytes(orig)
 p.unlink();reject('receipt-missing',[sys.executable,'-B',str(H/'reconcile.py'),str(t)])
# Mutable inputs are current uncommitted new batch only, restored in finally.
for name,path,change in [
 ('duplicate-case',B/'results.json',lambda x:x['cases'].append(x['cases'][0])),
 ('wrong-case-digest',B/'results.json',lambda x:x['cases'][0].update(input_sha256='0'*64)),
 ('wrong-case-result',B/'results.json',lambda x:x['cases'][0].update(actual='FORGED')),
 ('wrong-source-value-pin',B/'results.json',lambda x:x['source']['prior_artifact'].update(value_sha256='0'*64)),
 ('foreign-owner',B/'build-config.json',lambda x:x.update(owners=['H04']))]:
 orig=path.read_bytes()
 try:
  x=json.loads(orig);change(x);path.write_text(json.dumps(x));reject(name,[sys.executable,'-B',str(H/'build.py'),str(B)])
 finally:path.write_bytes(orig)
assert all(sha(p)==h for p,h in pins.items())
subprocess.run([sys.executable,'-B',str(H/'build.py'),str(B)],check=True)
subprocess.run([sys.executable,'-B',str(H/'reconcile.py'),str(src)],check=True)
assert all(sha(p)==h for p,h in pins.items())
(H/'guard-results.json').write_text(json.dumps(dict(status='AUTHOR_CHECKS_ONLY',cases=checks,successful_positive_replays=2),sort_keys=True,indent=2)+'\n')
print('GUARDS',len(checks),'PASS')
