"""Six exact public corpus recordings and published annotations; no new human assessment."""
import sys,json,hashlib,wave,math,statistics
from pathlib import Path
from html.parser import HTMLParser
import numpy as np,parselmouth as pm
H=Path(__file__).resolve().parent;S=Path(sys.argv[1])
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(v):return sha(canon(v).encode())
def read(n,h):
 b=(S/n).read_bytes();assert sha(b)==h,(n,sha(b),h);return b
COMMIT='98df343ab6e0b1523c45720f8bcec512e689e35b'
base='https://raw.githubusercontent.com/phantomhsieh/OMPAL-corpus/'+COMMIT+'/'
files={
 'README.md':('README.md','107d0d7564dcc4256eedf496cf244980543bf3cf9d62955e439e9f612c5a9d45'),
 'LICENSE':('LICENSE','9e5f1b3c610b9c2da5c313bf81d577a7d1acec686bdb0384edefa6df0f90cd94'),
 'native_scores.json':('native_scores.json','c68cc7018a01824281e7312940e0f13a00f8cceeb9f9c9ed9a5cd3e9a50611e1'),
 'test4.json':('test/test_4_scores.json','a99ed6010fdf7e9cce79a9b47f1d989870cc5caadb2c627907c0f2a9af363678'),
 'paper.html':('https://www.isca-archive.org/interspeech_2025/hsieh25b_interspeech.html','10182690ab645e802e0af66281af276c0f02050643afab7a87292826e06a6b86')}
sources={};raw={}
for n,(p,h) in files.items():
 raw[n]=read(n,h);sources[n]=dict(url=p if p.startswith('https://') else base+p,sha256=h,bytes=len(raw[n]),path=p)
README=raw['README.md'].decode();lic=raw['LICENSE'].decode()
assert 'Creative Commons Attribution 4.0 International (CC BY 4.0) License' in README and lic.startswith('Attribution 4.0 International')
assert 'four seasoned experts' in README and '10.21437/Interspeech.2025-983' in README
class P(HTMLParser):
 def __init__(self):super().__init__();self.parts=[];self.active=False;self.depth=0;self.done=False
 def handle_starttag(self,t,a):
  if t=='div' and dict(a).get('id')=='abstract':self.active=True;self.depth=1
  elif self.active and t=='div':self.depth+=1
 def handle_endtag(self,t):
  if self.active and t=='div':
   self.depth-=1
   if self.depth==0:self.active=False;self.done=True
 def handle_data(self,s):
  if self.active and s.strip():self.parts.append(' '.join(s.split()))
p=P();p.feed(raw['paper.html'].decode());a=' '.join(p.parts)
assert p.done and '1,768 Mandarin utterances' in a and 'four experts' in a and 'commercial and non-commercial use' in a
sources['paper.html']['abstract_sha256']=sha(a.encode())
sources['README.md']['declared_license']='CC-BY-4.0'
native=json.loads(raw['native_scores.json']);test=json.loads(raw['test4.json']);assert len(native)==82 and len(test)==193
groups={
 '00100101':('native_scores.json','fea3d8a3c2b8994024712c7b7dd418dd211b6f1162ea986123220b7be66c8edc'),
 '00100102':('native_scores.json','252320274a0d4d1864de68b5edf229c38bb951aeb623aae079ae1ef625bfece4'),
 '00201501':('test4.json','a25aa29dda1006af40b57e919266cff0c268c053b0bf18d2a7033c1b6038ecee'),
 '00201502':('test4.json','cf36cca71b6ac9bdfd588b5073cf33135c9d43c2fc0bbaa7ff23fac292ebfa2e'),
 '00202201':('test4.json','7a5885b62b04ad7ee158e38e0b0c7bd7796f004994f253c5054a9882c6a20944'),
 '00202202':('test4.json','74bb956481d6042c6b625a615f1d6f307d9f5899a5bb3ad1164b49d1dc92bed7')}
assert pm.__version__=='0.4.6' and pm.PRAAT_VERSION=='6.1.38' and np.__version__=='2.2.6'
def f0(x,lo,hi):
 z=pm.Sound(x,sampling_frequency=16000).to_pitch_ac(time_step=.01,pitch_floor=lo,pitch_ceiling=hi)
 f=z.selected_array['frequency'];t=z.xs();assert len(f)==len(t)>0
 assert np.all(np.isfinite(f)) and np.all((f==0)|((f>=lo)&(f<=hi+1e-8)))
 v=f[f>0];assert len(v)>0
 def rd(x):return round(float(x),6)
 return dict(floor=lo,ceiling=hi,step_seconds=.01,frames=len(f),detected=len(v),undetected=len(f)-len(v),median_hz=rd(np.median(v)),p10_hz=rd(np.percentile(v,10)),p90_hz=rd(np.percentile(v,90)),track_sha256=dig([[rd(a),rd(b) if b else None] for a,b in zip(t,f)]))
def energy(x,db):
 # full nonoverlapping 20ms frames, relative to peak *frame RMS*; not linguistically identified pauses.
 n=len(x)//320;f=x[:n*320].reshape(n,320);r=np.sqrt(np.mean(f*f,axis=1));assert r.max()>0
 quiet=r<r.max()*10**(db/20);runs=[];start=None
 for i,v in enumerate(list(quiet)+[False]):
  if v and start is None:start=i
  if not v and start is not None:
   if i-start>=5:runs.append([start,i])
   start=None
 return dict(threshold_relative_peak_frame_rms_db=db,frame_ms=20,frames=n,tail_samples=len(x)-n*320,low_energy_frames=int(quiet.sum()),runs_min_100ms=runs,internal_runs=[r for r in runs if r[0]>0 and r[1]<n],scope='LOW_ENERGY_PROXY_NOT_LINGUISTIC_PAUSE')
def annotations(z):
 for k in ('accuracy','fluency','prosody'):assert type(z[k]) in (int,float) and math.isfinite(z[k]) and 1<=z[k]<=5
 assert type(z['text']) is str and z['text'] and type(z['words']) is list and z['words']
 assert ''.join(''.join(w['text']) for w in z['words'])==z['text']
 counts={}
 for k in ('phoneme_consonant','phoneme_vowel','tone'):
  vals=[w[k] for w in z['words']];assert all(type(v) is int and v in (0,1) for v in vals),(k,vals)
  counts[k]=dict(correct=sum(vals),denominator=len(vals),incorrect=len(vals)-sum(vals))
 return dict(record_sha256=dig(z),reference_sha256=sha(z['text'].encode()),reference_chars=len(z['text']),word_annotation_count=len(z['words']),published_sentence_scores={k:z[k] for k in ('accuracy','fluency','prosody')},published_segment_counts=counts)
rows=[]
for id,(scorefile,h) in groups.items():
 b=read(id+'.wav',h);z=(native if scorefile=='native_scores.json' else test)[id]
 ann=annotations(z)
 with wave.open(str(S/(id+'.wav')),'rb') as w:
  assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())==(1,2,16000,'NONE')
  n=w.getnframes();pcm=w.readframes(n);assert len(pcm)==n*2 and w.readframes(1)==b''
 x=np.frombuffer(pcm,dtype='<i2').astype(np.float64)/32768
 assert len(x)==n and n>1600 and np.max(np.abs(x))>0
 rows.append(dict(id=id,role='NATIVE_REFERENCE' if id.startswith('001') else 'PUBLISHED_LEARNER_RECORD',source_path='wav/SPEAKER'+id[1:6]+'/'+id+'.wav',url=base+'wav/SPEAKER'+id[1:6]+'/'+id+'.wav',file_sha256=h,bytes=len(b),pcm_sha256=sha(pcm),sample_rate=16000,channels=1,sample_width=2,samples=n,file_duration_s=round(n/16000,6),reference_chars_per_file_second=round(ann['reference_chars']*16000/n,6),rate_scope='REFERENCE_CHARACTERS_PER_WHOLE_FILE_SECOND_NOT_ACTUAL_SYLLABLE_RATE',score_source=scorefile,score_pointer='/'+id,annotations=ann,energy=[energy(x,-30),energy(x,-40)],pitch=[f0(x,75,500),f0(x,100,400)],scope='EXACT_FILE_AND_PUBLISHED_AGGREGATE_ANNOTATION_NOT_NEW_PHONETIC_JUDGMENT'))
assert len(rows)==6
pairs=[]
for suffix in ('01','02'):
 rs=[z for z in rows if z['id'].endswith(suffix)];assert len(rs)==3 and len({z['annotations']['reference_sha256'] for z in rs})==1
 pairs.append(dict(reference_sha256=rs[0]['annotations']['reference_sha256'],ids=[z['id'] for z in rs],duration_s=[z['file_duration_s'] for z in rs],fluency=[z['annotations']['published_sentence_scores']['fluency'] for z in rs],prosody=[z['annotations']['published_sentence_scores']['prosody'] for z in rs],scope='MATCHED_REFERENCE_TEXT_ONLY_NOT_MATCHED_SPEAKERS_OR_CAUSAL_EFFECT'))
# Verify metric pipeline on known synthetic calibration, not speech data or a phonetic judgment.
cal=[]
for hz in (150,250,320):
 x=.25*np.sin(2*np.pi*hz*np.arange(16000)/16000)
 for lo,hi in ((75,500),(100,400)):
  z=f0(x,lo,hi);assert abs(z['median_hz']-hz)<1 and z['detected']>80
  cal.append(dict(input_hz=hz,pitch=z))
out=dict(status='AUTHOR_ACTUAL_AUDIO_AND_PUBLISHED_ANNOTATION_CANDIDATE_PENDING_REVIEW',commit=COMMIT,sources=sources,attribution='Wen-Wei Hsieh et al., OMPAL (Interspeech 2025), DOI 10.21437/Interspeech.2025-983, https://github.com/phantomhsieh/OMPAL-corpus',license=dict(declared='CC-BY-4.0',url='https://creativecommons.org/licenses/by/4.0/',license_file_sha256=sources['LICENSE']['sha256'],changes='Read exact original WAV; derive PCM hashes, file duration, RMS threshold summaries and pitch measurements; no source audio or complete score dataset redistributed.',release='HOLD_INDEPENDENT_ARTIFACT_RIGHTS_AND_TASK_AUTHORITY_REVIEW'),engine=dict(numpy=np.__version__,parselmouth=pm.__version__,praat=pm.PRAAT_VERSION),score_file_counts={'native_scores':82,'test_4_scores_actual':193},split_identity='ACTUAL_TEST_FILE_MEMBERS_NOT_README_COMBINATION_NUMBER',rows=rows,pairs=pairs,calibration=cal,actual_new_human_phonetic_judgment=False,actual_task_delivery=False,full_RQ=0)
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('OMPAL',len(rows),'RECORDINGS',sum(z['samples'] for z in rows),'SAMPLES',len(pairs),'TEXT_MATCHED_GROUPS',len(cal),'CALIBRATIONS')
for z in rows:print(z['id'],z['file_duration_s'],z['annotations']['published_sentence_scores'],[(t['floor'],t['median_hz'],t['detected']) for t in z['pitch']])
