import pathlib,hashlib,json,subprocess,time
import numpy as np
from faster_whisper import WhisperModel
d=pathlib.Path('.');a=d/'mock-test.mp3'
assert hashlib.sha256(a.read_bytes()).hexdigest()=='92bcbede3d9c004c889247d56bd0af92e96391bbf4181392bdbccd4c4df4992c'
m=WhisperModel(str(d/'model'),device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
start,end=245,281
pcm=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-ss',str(start),'-i',str(a),'-t',str(end-start),'-ac','1','-ar','16000','-f','f32le','-'],check=True,capture_output=True).stdout
t=time.monotonic()
segs,info=m.transcribe(np.frombuffer(pcm,dtype='<f4').copy(),language='zh',beam_size=5,temperature=0,condition_on_previous_text=False,vad_filter=False)
rows=[dict(start=round(x.start+start,3),end=round(x.end+start,3),text=x.text,avg_logprob=x.avg_logprob,no_speech_prob=x.no_speech_prob) for x in segs]
r=dict(source_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),interval=[start,end],vad_filter=False,beam_size=5,elapsed_seconds=round(time.monotonic()-t,3),segments=rows)
p=d/'mock-q06-recovery.json';p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(r,ensure_ascii=False));print(hashlib.sha256(p.read_bytes()).hexdigest())
