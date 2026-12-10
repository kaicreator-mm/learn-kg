import hashlib,json,pathlib,sys,time,importlib.metadata,subprocess
import numpy as np
from faster_whisper import WhisperModel
root=pathlib.Path(sys.argv[1]); audio=pathlib.Path(sys.argv[2]); out=pathlib.Path(sys.argv[3])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(audio)=="441c1e6d9a9103ce9687bd38340b8507ddf1efae27370de1cd8a88f26a2a6ec5"
t=time.monotonic()
m=WhisperModel(str(root),device="cpu",compute_type="int8",cpu_threads=2,num_workers=1,local_files_only=True)
pcm=subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(audio),"-ac","1","-ar","16000","-f","f32le","-"],check=True,capture_output=True).stdout
samples=np.frombuffer(pcm,dtype="<f4").copy()
segs,info=m.transcribe(samples,language="zh",beam_size=3,temperature=0,condition_on_previous_text=False,vad_filter=True,word_timestamps=False)
rows=[]
for x in segs:
    rows.append(dict(start=round(x.start,3),end=round(x.end,3),text=x.text,avg_logprob=x.avg_logprob,no_speech_prob=x.no_speech_prob,compression_ratio=x.compression_ratio))
    if len(rows)%20==0:print("segments",len(rows),"end",x.end,flush=True)
assert rows and all(0<=r["start"]<=r["end"]<=info.duration+0.1 for r in rows)
assert all(a["start"]<=b["start"] for a,b in zip(rows,rows[1:]))
receipt=dict(status="ASR_CANDIDATE_NOT_VERIFIED",input_sha256=sha(audio),model_files={p.name:sha(p) for p in root.iterdir() if p.is_file()},engine={k:importlib.metadata.version(k) for k in ["faster-whisper","ctranslate2","onnxruntime"]},config=dict(device="cpu",compute_type="int8",cpu_threads=2,language="zh",beam_size=3,temperature=0,condition_on_previous_text=False,vad_filter=True,decode="ffmpeg mono 16kHz f32le"),duration=info.duration,duration_after_vad=info.duration_after_vad,elapsed=round(time.monotonic()-t,3),segments=rows,boundary="Blind audio-only candidate. No answer key, workbook or prompt supplied. No claim of transcription accuracy.")
out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({k:v for k,v in receipt.items() if k!="segments"},ensure_ascii=False),flush=True)
print("segments",len(rows),"sha",sha(out),flush=True)
