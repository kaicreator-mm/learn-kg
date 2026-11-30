"""Two representative late failures, real bounded operations; not independent review."""
import copy,json,subprocess,sys,tempfile,os
from pathlib import Path
from adapter import evaluate
from broker import Broker
H=Path(__file__).resolve().parent
b=Broker(sys.argv[1],H.parent/'g03-ompal-real-speech/results.json',sys.argv[2]);id=sorted(b.sources)[0];s=b.sources[id]
q=dict(actor='RESEARCH_EVALUATOR',authority='UNBOUND',budget={'bytes':150000,'samples':75000,'ms':15000},clock={'id':b.clock_id,'now_ms':b.now_ms},consent=True,device='NO_PLAYBACK',exit=False,mode='OFFLINE_RESEARCH',operation='OFFLINE_REFERENCE_BYTE_CHECK',purpose='PUBLISHED_REFERENCE_IDENTITY',request_id='FAULT-SMOKE',response_origin='NONE',source=copy.deepcopy(s))
rows=[];p=b.paths[id];real=subprocess.run
def run(label,status):
 n=len(b.log);m=len(b.attempts);a=evaluate(q,b.sources,b);assert a['status']==status and a['trace']==b.log[n:] and a['effects']==[]
 if status=='HOLD':assert a['reason']=='LATE_IO_FAILURE' and a['result'] is None
 rows.append(dict(id=label,status=status,attempts=len(b.attempts)-m,events=[x['event'] for x in b.log[n:]],reason=a['reason']))
with tempfile.TemporaryDirectory(prefix='c1-corrupt-') as tmp:
 f=Path(tmp)/'changed.wav';raw=bytearray(p.read_bytes());raw[-1]^=1;f.write_bytes(raw);b.paths[id]=f;run('real_corrupt_copy','HOLD')
b.paths[id]=p
def timeout_child(*args,**kwargs):
 # Inject a slow actual child and shortened test deadline; not production 15s budget measurement.
 return real([sys.executable,'-I','-c','import time; time.sleep(1)'],timeout=.02,capture_output=True,check=True)
try:
 subprocess.run=timeout_child;run('injected_real_subprocess_timeout','HOLD')
finally:subprocess.run=real
run('recovery','OFFLINE_IDENTITY_CANDIDATE')
assert rows[0]['attempts']==rows[1]['attempts']==rows[2]['attempts']==1
(H/'r2-fault-results.json').write_text(json.dumps(dict(status='AUTHOR_FAULT_SMOKE',rows=rows,actual_delivery=False),sort_keys=True,indent=2)+'\n')
print('C1 FAULTS 2 + RECOVERY 1')
