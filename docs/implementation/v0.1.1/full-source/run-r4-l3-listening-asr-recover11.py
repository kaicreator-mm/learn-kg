import pathlib,hashlib,json,subprocess,time
import numpy as np
from faster_whisper import WhisperModel
d=pathlib.Path('/tmp/learnkg-r4-dec10.JbgS9K');a=d/'level3/eleventh-lesson.mp3'
assert hashlib.sha256(a.read_bytes()).hexdigest()=='d5b810bfb51a32cc4801e6e4541e4f7464e343b392c1f1e8ead5614422187a18'
m=WhisperModel(str(d/'asr-pilot/model'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
results=[]
for start,end in [(420,475)]:
 t=time.monotonic()
 pcm=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-ss',str(start),'-i',str(a),'-t',str(end-start),'-ac','1','-ar','16000','-f','f32le','-'],check=True,capture_output=True).stdout
 segments,info=m.transcribe(np.frombuffer(pcm,dtype='<f4').copy(),language='zh',beam_size=5,temperature=0,condition_on_previous_text=False,vad_filter=False)
 rows=[dict(start=round(x.start+start,3),end=round(x.end+start,3),text=x.text,avg_logprob=x.avg_logprob,no_speech_prob=x.no_speech_prob) for x in segments]
 results.append(dict(interval=[start,end],elapsed_seconds=round(time.monotonic()-t,3),segments=rows))
 print(json.dumps(results[-1],ensure_ascii=False),flush=True)
p=d/'asr-pilot/lesson11-recovery.json';p.write_text(json.dumps(dict(source_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),vad_filter=False,beam_size=5,results=results),ensure_ascii=False,indent=2)+'\n');print(hashlib.sha256(p.read_bytes()).hexdigest())
