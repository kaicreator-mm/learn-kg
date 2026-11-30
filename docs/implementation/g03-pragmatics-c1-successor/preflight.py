"""Offline source-only transport and synthetic custody feasibility, not C1 target or actual seal access."""
import sys,json,hashlib,os,tempfile,subprocess,wave,io
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;S=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
def dig(x):return sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
prior=D/'g03-ompal-real-speech/results.json'
assert sha(prior.read_bytes())=='c2300ae19abbce30ad20941e14e099b23fa047efaa7ff48a11ce4d3991edf719'
r=json.loads(prior.read_text())
assert r['license']['declared']=='CC-BY-4.0'
# Only trusted fixed, already approved offline-research source IDs. No learner output, no playback, no target code.
worker="""import os,sys,json,hashlib
b=sys.stdin.buffer.read(1000000)
try:
 with open(sys.argv[1],'rb') as f:f.read(1)
 denied=False
except PermissionError:denied=True
print(json.dumps(dict(uid=os.getuid(),gid=os.getgid(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),dummy_private_read_denied=denied),sort_keys=True))
"""
assert os.geteuid()==0
out=[]
with tempfile.TemporaryDirectory(prefix='learn-custody-dummy-') as tmp:
 p=Path(tmp)/'synthetic.txt';p.write_bytes(b'ORIGINAL_SYNTHETIC_NON_ORACLE_SENTINEL');p.chmod(0o600)
 assert Path(tmp).stat().st_mode&0o777==0o700
 for z in r['rows']:
  id=z['id'];b=(S/(id+'.wav')).read_bytes()
  assert sha(b)==z['file_sha256'] and len(b)==z['bytes'] and len(b)<1000000
  with wave.open(io.BytesIO(b),'rb') as w:
   pcm=w.readframes(w.getnframes());assert sha(pcm)==z['pcm_sha256']
  src=S/z['score_source'];assert sha(src.read_bytes())==r['sources'][z['score_source']]['sha256']
  a=json.loads(src.read_text())[id];assert dig(a)==z['annotations']['record_sha256']
  k=subprocess.run(['runuser','-u','nobody','--','python3','-I','-c',worker,str(p)],input=b,capture_output=True,check=True,timeout=15)
  t=json.loads(k.stdout);assert t['uid']==65534 and t['dummy_private_read_denied'] is True and t['sha256']==z['file_sha256'] and t['bytes']==len(b)
  out.append(dict(id=id,source_path=z['source_path'],source_sha256=z['file_sha256'],pcm_sha256=z['pcm_sha256'],score_source_sha256=sha(src.read_bytes()),score_pointer=z['score_pointer'],score_record_sha256=dig(a),actual_transport=t))
out=dict(status='OFFLINE_TRUSTED_SOURCE_PREFLIGHT_ONLY',prior_result_sha256=sha(prior.read_bytes()),prior_review_comment=7280908134,records=out,source_license_scope='ACCEPT_SCOPED_DECLARED_CC_BY_4_0_RESEARCH',dummy_custody='ROOT_0700_DIR_0600_FILE_VS_UID65534_ONLY',actual_sc89_archive_access_tested=False,actual_sc89_custody_remediation=False,worker_isolation='NO_HOSTILE_ROOT_OR_NETWORK_SANDBOX_CLAIM',actual_playback=False,actual_delivery=False,real_authority='UNBOUND',listener_response='NOT_OBSERVED',active_premise='NOT_GRANTED')
(H/'preflight-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SOURCE_TRANSPORT',len(out['records']),'DUMMY_CUSTODY_NEGATIVE',len(out['records']))
