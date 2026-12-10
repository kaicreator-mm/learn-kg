import hashlib,json,pathlib,subprocess,time
import numpy as np
from faster_whisper import WhisperModel
d=pathlib.Path('/tmp/learnkg-r4-dec10.JbgS9K')
a=d/'level3/second-lesson.mp3'
assert hashlib.sha256(a.read_bytes()).hexdigest()=='e4d6aab2d506e45525f0574e3417092d2b87bfe6d9b11f649b36cd0bcf29ef36'
m=WhisperModel(str(d/'asr-pilot/model'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
start,end=218,272
pcm=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-ss',str(start),'-i',str(a),'-t',str(end-start),'-ac','1','-ar','16000','-f','f32le','-'],check=True,capture_output=True).stdout
t=time.monotonic()
segments,info=m.transcribe(np.frombuffer(pcm,dtype='<f4').copy(),language='zh',beam_size=5,temperature=0,condition_on_previous_text=False,vad_filter=False)
rows=[dict(start=round(x.start+start,3),end=round(x.end+start,3),text=x.text,avg_logprob=x.avg_logprob,no_speech_prob=x.no_speech_prob) for x in segments]
r=dict(source_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),interval=[start,end],vad_filter=False,beam_size=5,elapsed_seconds=time.monotonic()-t,segments=rows)
p=d/'asr-pilot/lesson02-q04-recovery.json';p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False));print(hashlib.sha256(p.read_bytes()).hexdigest())
