"""Actual CC-BY source decode and local PCM byte delivery; no auditory response claim."""
import hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;A=H/'audio-reference'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 m=json.loads((A/'sources.json').read_text());version=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0];rows=[]
 for z in m['records']:
  b=(A/z['file']).read_bytes();assert sha(b)==z['sha256'] and len(b)==z['bytes'] and b[:4]==b'OggS'
  pcm=subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-f','s16le','-ac','1','-ar','16000','pipe:1'],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=True).stdout
  assert sha(pcm)==z['pcm_sha256'] and len(pcm)==z['pcm_bytes'] and len(pcm)%2==0
  # Independent process receives actual raw audio samples, without source label or word metadata.
  code="import sys,hashlib,json; b=sys.stdin.buffer.read(65537); assert 0<len(b)<=65536 and len(b)%2==0; print(json.dumps({'received_sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'actor':'SCRIPTED_BYTE_ENDPOINT','listening':'NOT_PERFORMED'},sort_keys=True,separators=(',',':')))"
  p=subprocess.run([sys.executable,'-I','-c',code],input=pcm,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=True)
  q=json.loads(p.stdout);assert q['received_sha256']==sha(pcm) and q['bytes']==len(pcm)
  rows.append(dict(id=z['id'],source_sha256=sha(b),pcm_sha256=sha(pcm),sample_count=len(pcm)//2,sample_rate=16000,transport=q,declared_label_status='SOURCE_DECLARED_ONLY',phonetic_review='PENDING',physical_playback='NOT_PERFORMED',auditory_response='NOT_ADMINISTERED'))
 out=dict(status='ACTUAL_AUDIO_BYTES_AND_LICENSE_METADATA_CANDIDATE',ffmpeg=version,source_manifest_sha256=sha((A/'sources.json').read_bytes()),results=rows,actual_learner='NONE',hearing_or_speaking_qualification='NOT_GRANTED',release='NOT_GRANTED')
 (A/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print('AUDIO',len(rows),'actual decoded PCM transports; independent phonetic review pending')
if __name__=='__main__':main()
