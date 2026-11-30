"""P2-84-01 actual source identity mutation regression. No historical outputs changed."""
import json,subprocess,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;B=D/'g03-h05-discourse';builder=D/'g03-finite-batch-tools/build.py'
p=B/'results.json';original=p.read_bytes();cases=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out=[B/'package-results.json',*H.parents[2].glob('knowledge/v0.1.0/g03-h05-discourse-*/*')]
pins={str(f):sha(f) for f in out if f.is_file()}
def run(args,expected,reason):
 r=subprocess.run([sys.executable,*args],capture_output=True,text=True)
 assert (r.returncode==0)==expected,(r.returncode,r.stdout,r.stderr)
 if reason:assert reason in r.stderr,(reason,r.stderr)
 return r.returncode
try:
 for field,mut in [('url','https://example.invalid/'),('sha256','0'*64),('bytes',1),('anchors',[]),('rights','APPROVED')]:
  for mode in ('replace','delete'):
   x=json.loads(original)
   if mode=='replace':x['source'][field]=mut
   else:del x['source'][field]
   p.write_text(json.dumps(x,ensure_ascii=False))
   cases.append(dict(field=field,mode=mode,returncode=run(['-B',str(builder),str(B)],False,'SOURCE_IDENTITY_MISMATCH')))
 x=json.loads(original);x['source']['fake_identity']='unbound';p.write_text(json.dumps(x));cases.append(dict(field='fake_identity',mode='insert',returncode=run(['-B',str(builder),str(B)],False,'SOURCE_UNDECLARED_FIELDS')))
 x=json.loads(original);x['source']['scope']='';p.write_text(json.dumps(x));cases.append(dict(field='scope',mode='empty',returncode=run(['-B',str(builder),str(B)],False,'SOURCE_SCOPE_OR_RIGHTS')))
finally:p.write_bytes(original)
cases.append(dict(field='python',mode='optimized',returncode=run(['-O','-B',str(builder),str(B)],False,'Optimized Python is not supported')))
assert all(sha(Path(f))==h for f,h in pins.items())
run(['-B',str(builder),str(B)],True,None)
assert all(sha(Path(f))==h for f,h in pins.items())
(H/'guard-results.json').write_text(json.dumps(dict(status='AUTHOR_SCOPED_DELTA_ONLY',checks=cases,positive_replay=True,outputs_unchanged=True),indent=2,sort_keys=True)+'\n')
print('SOURCE_DELTA',len(cases),'PASS')
