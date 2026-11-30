"""Separate trusted broker. Actual source pins, byte/PCM verification, bounded subprocess.
Same-owner process boundary; no claim of technical ACL isolation or hostile-code sandbox."""
import copy,hashlib,io,json,os,shutil,subprocess,sys,wave
from pathlib import Path
from adapter import ReadFailure,canon,same
def sha(b):return hashlib.sha256(b).hexdigest()
def dig(v):return sha(canon(v).encode())
BINDINGS_SHA='3ec7171b8d926e38eaa6c86b3cfb3fa7ec86e93fe4a0967c8e2a429836e1c21f'
MANIFEST_SHA='c2300ae19abbce30ad20941e14e099b23fa047efaa7ff48a11ce4d3991edf719'
def read_pin(path,h,n=None):
 b=Path(path).read_bytes()
 if sha(b)!=h or (n is not None and len(b)!=n):raise ValueError('PIN_MISMATCH')
 return b
def decode(b,s):
 with wave.open(io.BytesIO(b),'rb') as w:
  if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())!=(1,2,16000,'NONE') or w.getnframes()!=s['samples']:raise ValueError('PCM_FORMAT')
  pcm=w.readframes(w.getnframes())
  if len(pcm)!=s['samples']*2 or sha(pcm)!=s['pcm_sha256']:raise ValueError('PCM_PIN')
  return pcm
class Broker:
 def __init__(self,binding_file,manifest_file,root):
  b=json.loads(read_pin(binding_file,BINDINGS_SHA));m=json.loads(read_pin(manifest_file,MANIFEST_SHA));self.root=Path(root);self.sources=copy.deepcopy(b['source_ids'])
  self.log=[];self.attempts=[];self.metadata=[];self.projections={};self.paths={};self.verified={};self.available={};self.authorized=True;self.clock_id='C1-FIXTURE-CLOCK';self.now_ms=100
  fs={k:json.loads(read_pin(self.root/k,v['sha256'],v['bytes'])) if k.endswith('.json') else read_pin(self.root/k,v['sha256'],v['bytes']) for k,v in m['sources'].items()}
  for z in m['rows']:
   id=z['id'];s=self.sources[id];p=self.root/(id+'.wav');self.paths[id]=p
   assert s['source_manifest_sha256']==MANIFEST_SHA and s['wav_sha256']==z['file_sha256'] and s['wav_bytes']==z['bytes'] and s['pcm_sha256']==z['pcm_sha256'] and s['samples']==z['samples']
   assert s['license_sha256']==m['sources']['LICENSE']['sha256'] and s['corpus_commit']==m['commit'] and s['reference_sha256']==z['annotations']['reference_sha256']
   assert s['score_file_sha256']==m['sources'][z['score_source']]['sha256'] and s['score_pointer']=='/'+id and s['score_record_sha256']==z['annotations']['record_sha256']
   a=fs[z['score_source']][id];assert dig(a)==s['score_record_sha256'] and sha(a['text'].encode())==s['reference_sha256']
   projection=copy.deepcopy(b['projections'][id]);assert same(projection['source'],s)
   assert same(projection['published_sentence_scores'],{k:a[k] for k in ('accuracy','fluency','prosody')}) and projection['reference_aligned_units']==len(a['words'])
   decode(read_pin(p,s['wav_sha256'],s['wav_bytes']),s)
   self.verified[id]=copy.deepcopy(s);self.available[id]=True;self.projections[id]=projection
  assert set(self.verified)==set(self.sources)
 def snapshot(self,id):
  self.metadata.append(dict(operation='TRUSTED_PREFLIGHT',source_id=id))
  return dict(clock_id=self.clock_id,now_ms=self.now_ms,source_available=self.available.get(id,False),score_available=self.available.get(id,False),broker_authorized=self.authorized,verified_source=copy.deepcopy(self.verified.get(id)))
 def reference(self,id):
  z=copy.deepcopy(self.projections[id]);t=dict(event='REFERENCE_PROJECTION',source_id=id,sha256=dig(z));self.log.append(t);return z,[copy.deepcopy(t)]
 def byte_check(self,id,budget):
  s=self.sources[id];path=self.paths[id];trace=[]
  def log(e,**kw):
   t=dict(event=e,source_id=id,**kw);self.log.append(copy.deepcopy(t));trace.append(t)
  try:
   if not(0<s['wav_bytes']<=budget['bytes'] and 0<s['samples']<=budget['samples'] and 0<budget['ms']<=15000):raise ValueError('BUDGET')
   self.attempts.append(dict(event='WAV_OPEN_ATTEMPT',source_id=id))
   with path.open('rb') as f:b=f.read(budget['bytes']+1)
   if len(b)!=s['wav_bytes'] or sha(b)!=s['wav_sha256']:raise ValueError('WAV_PIN')
   log('RESOURCE_READ',bytes=len(b),sha256=sha(b))
   pcm=decode(b,s);log('PCM_DECODE',samples=s['samples'],sha256=sha(pcm))
   worker="import os,sys,hashlib,json; b=sys.stdin.buffer.read(150001); print(json.dumps({'uid':os.getuid(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}))"
   command=[sys.executable,'-I','-c',worker]
   if os.geteuid()==0 and shutil.which('runuser'):command=['runuser','-u','nobody','--']+command
   p=subprocess.run(command,input=b,capture_output=True,timeout=budget['ms']/1000,check=True)
   t=json.loads(p.stdout)
   if set(t)!={'uid','bytes','sha256'} or type(t['uid'])is not int or not same(t['bytes'],len(b)) or t['sha256']!=sha(b):raise ValueError('TRANSPORT')
   log('PRIVATE_STDIN_TRANSPORT',bytes=t['bytes'],sha256=t['sha256'],uid=t['uid'])
   return dict(source_id=id,wav_bytes=len(b),wav_sha256=sha(b),pcm_sha256=sha(pcm),samples=s['samples'],transport='PRIVATE_EVALUATOR_ONLY'),copy.deepcopy(trace)
  except (OSError,ValueError,EOFError,wave.Error,subprocess.SubprocessError) as e:
   if not trace:log('WAV_OPEN_ATTEMPT')
   log('IO_FAILURE',category=type(e).__name__);raise ReadFailure(trace) from None
