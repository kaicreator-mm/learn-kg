"""Local CPU-only ASR pilot; raw transcripts are temporary private working data."""
import json,hashlib,pathlib,sys,time,importlib.metadata,os,subprocess
import numpy as np
from faster_whisper import WhisperModel
P=pathlib.Path
root,model,inventory,out=map(P,sys.argv[1:5])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[r for r in json.load(inventory.open())['records'] if 7<=r['lesson']<=10]
assert len(rows)==30
pins={p.name:sha(p) for p in model.iterdir() if p.is_file()}
assert pins=={'config.json':'a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8','model.bin':'dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1','tokenizer.json':'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab','vocabulary.txt':'34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913'}
asr=WhisperModel(str(model),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
results=[]
for r in rows:
 p=root/r['filename'];assert sha(p)==r['sha256'] and r['decode_status']=='PASS'
 t=time.monotonic()
 # No reference text prompts: avoid conditioning recognition on expected content.
 pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','-'])
 samples=np.frombuffer(pcm,dtype='<f4').copy();assert len(samples)>0 and abs(len(samples)/16000-r['duration_seconds'])<0.2
 segments,info=asr.transcribe(samples,language='zh',beam_size=3,condition_on_previous_text=False,vad_filter=False,temperature=0.0)
 ss=[{'start':round(x.start,3),'end':round(x.end,3),'text':x.text,'avg_logprob':round(x.avg_logprob,4),'no_speech_prob':round(x.no_speech_prob,4)} for x in segments]
 results.append({'lesson':r['lesson'],'track':r['track'],'filename':p.name,'audio_sha256':r['sha256'],'duration_seconds':r['duration_seconds'],'elapsed_seconds':round(time.monotonic()-t,3),'segments':ss})
 out.write_text(json.dumps({'model_files':pins,'packages':{n:importlib.metadata.version(n) for n in ('faster-whisper','ctranslate2','av','tokenizers')},'settings':{'device':'cpu','compute_type':'int8','cpu_threads':2,'language':'zh','beam_size':3,'condition_on_previous_text':False,'vad_filter':False,'temperature':0.0,'reference_prompt':None,'decoder':'ffmpeg mono float32 16kHz','initial_failure':'PyAV 19.1.0 av.open metadata_errors unsupported; bypassed using already validated ffmpeg decode'},'results':results},ensure_ascii=False,indent=2)+'\n')
 print(p.name,len(ss),round(time.monotonic()-t,2),flush=True)
