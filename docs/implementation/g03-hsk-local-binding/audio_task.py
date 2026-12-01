"""Audio-only task transport with scripted endpoint; source labels not independent hearing."""
import hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;A=H.parent/'g03-hsk-core-text-loop/audio-reference'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 m=(A/'sources.json').read_bytes();assert sha(m)=='b69915bcaba448c5df71c0d7c37a9084ceb29f9f2db2170780e6d0333f8a8197'
 src=json.loads(m);r=[]
 # Explicit task not identified with prior route-description LISTENING/SPEAKING task.
 contract=dict(task_id='HSK.AUDIO.WORD.CONTRAST.V1',subject='HSK',modality='AUDIO',task_version='T1',observation_id='HSK.AUDIO.WORD.CONTRAST.RESPONSE.V1',construct='FINITE_SOURCE_LABELLED_WORD_CHOICE_ONLY',prompt='听录音，选择买或卖。',options=['买','卖'],rubric='Source-declared label comparison for scripted engineering; no acoustic or independent learner score.',rights='CC BY 2.0 France source-declared; attribution retained at original path',scope='RESEARCH_CANDIDATE_NOT_ACTIVATED',independent_phonetic_hearing='HOLD')
 for i,z in enumerate(src['records']):
  raw=(A/z['file']).read_bytes();assert sha(raw)==z['sha256']
  pcm=subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-f','s16le','-ac','1','-ar','16000','pipe:1'],input=raw,stdout=subprocess.PIPE,check=True,timeout=10).stdout
  assert sha(pcm)==z['pcm_sha256']
  # Actual frame transmitted via stdin: header and raw PCM, no source path, label, key or transcript.
  public=dict(task_id=contract['task_id'],trial_id='TRIAL-'+str(i+1),modality='AUDIO',prompt=contract['prompt'],options=contract['options'],sample_rate=16000,encoding='PCM_S16LE',bytes=len(pcm))
  packet=canon(public)+b'\n'+pcm
  worker="import hashlib,json,sys; a=sys.stdin.buffer.read(65537); h,b=a.split(b'\\n',1); m=json.loads(h); assert set(m)=={'task_id','trial_id','modality','prompt','options','sample_rate','encoding','bytes'} and len(b)==m['bytes'] and m['modality']=='AUDIO'; assert sys.argv[1] in m['options']; print(json.dumps(dict(trial_id=m['trial_id'],pcm_sha256=hashlib.sha256(b).hexdigest(),packet_sha256=hashlib.sha256(a).hexdigest(),response=sys.argv[1],actor='SCRIPTED_TEST_ENDPOINT'),ensure_ascii=False,sort_keys=True))"
  response=('买','卖')[i]
  cp=subprocess.run([sys.executable,'-I','-c',worker,response],input=packet,stdout=subprocess.PIPE,check=True,timeout=5)
  q=json.loads(cp.stdout);assert q['pcm_sha256']==sha(pcm) and q['packet_sha256']==sha(packet) and q['trial_id']==public['trial_id']
  r.append(dict(public=public,source_identity=z['sha256'],capture=q,source_label_match=q['response']==z['declared_label'].split()[0],hearing='NOT_PERFORMED',score='NOT_ADMINISTERED'))
 # A separate response media ingest witness: use attributed existing fixture bytes, not new human speech.
 # Real received bytes checked, never interpret label or evaluate production.
 b=(A/src['records'][0]['file']).read_bytes()
 recv=subprocess.run([sys.executable,'-I','-c',"import sys,hashlib,json; b=sys.stdin.buffer.read(65537); assert b.startswith(b'OggS');print(json.dumps(dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())))"],input=b,stdout=subprocess.PIPE,check=True,timeout=5)
 capture=json.loads(recv.stdout);assert capture['sha256']==sha(b)
 save(H/'audio-task.json',dict(contract=contract,source_manifest_sha256=sha(m),trials=r,speech_response_capture=dict(task_id='HSK.AUDIO.RESPONSE.MEDIA.V1',fixture_capture=capture,source='EXISTING_LICENSED_FIXTURE_NOT_NEW_SPEECH',rubric='Intelligibility and target sound accuracy require independent hearing; neither scored',actual_learner='NONE',speech_performance='HOLD'),physical_playback='NOT_PERFORMED',authority='SCRIPTED_TEST_ONLY',release='HOLD'))
 print('2 actual audio task packet/response captures + 1 media response fixture ingest; phonetics, listening and speaking HOLD')
if __name__=='__main__':main()
