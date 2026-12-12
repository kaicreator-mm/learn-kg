"""Bounded paired segmentation experiment on two failed word tracks. CPU only."""
import json,hashlib,pathlib,subprocess,re,time,sys
import numpy as np
from faster_whisper import WhisperModel
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
a=json.load(open('r5-l4-lesson02-asr-raw.json'));pins={p.name:sha(p) for p in P('asr-model').iterdir() if p.is_file()};assert pins==a['model_files']
inv={r['track']:r for r in json.load(open('r4-c4-audio-technical-inventory.json'))['records'] if r['lesson']==2}
asr=WhisperModel('asr-model',device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
results=[]
for t in (2,4):
 r=inv[t];p=P('c4-audio')/r['filename'];assert sha(p)==r['sha256']
 start=time.monotonic()
 pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','-'])
 x=np.frombuffer(pcm,dtype='<f4');dur=len(x)/16000
 proc=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(p),'-af','silencedetect=noise=-35dB:d=0.22','-f','null','-'],capture_output=True,text=True,check=True)
 pauses=[];b=None
 for l in proc.stderr.splitlines():
  if (m:=re.search(r'silence_start: ([\d.]+)',l)):b=float(m[1])
  if (m:=re.search(r'silence_end: ([\d.]+)',l)):
   assert b is not None;pauses.append((b,float(m[1])));b=None
 cuts=[0.]+[(a+b)/2 for a,b in pauses if a>0.05 and b<dur-.05]+[dur]
 windows=[(a,b) for a,b in zip(cuts,cuts[1:]) if b-a>=.2]
 assert 8<=len(windows)<=24,(t,windows)
 # Decode each speech window independently with the same model/settings, no reference prompt.
 seg=[]
 for a,b in windows:
  ss,_=asr.transcribe(x[round(a*16000):round(b*16000)].copy(),language='zh',beam_size=3,condition_on_previous_text=False,vad_filter=False,temperature=0.0)
  seg.append({'start':round(a,4),'end':round(b,4),'text':''.join(s.text for s in ss)})
 results.append({'track':t,'audio_sha256':r['sha256'],'duration_seconds':dur,'elapsed_seconds':round(time.monotonic()-start,3),'silence_intervals':pauses,'windows':seg})
 P('r5-l4-vocab-seg-raw.json').write_text(json.dumps({'model_files':pins,'results':results,'settings':{'silence_db':-35,'min_silence_seconds':.22,'padding':'midpoint_between_speech','beam_size':3,'language':'zh','reference_prompt':None,'device':'cpu','compute_type':'int8','cpu_threads':2}},ensure_ascii=False,indent=2)+'\n')
 print('TRACK',t,'WINDOWS',len(seg), 'SECONDS',results[-1]['elapsed_seconds'],flush=True)
