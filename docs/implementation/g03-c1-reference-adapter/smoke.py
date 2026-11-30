"""Author smoke only, not sealed expected evaluation. No private expected case values consumed."""
import copy,json,sys,hashlib,tempfile
from pathlib import Path
from adapter import evaluate,canon
from broker import Broker
H=Path(__file__).resolve().parent;D=H.parent
b=Broker(sys.argv[1],D/'g03-ompal-real-speech/results.json',sys.argv[2])
src=b.sources;ids=sorted(src);rows=[]
def request(id,op='SOURCE_REFERENCE_LOOKUP'):
 return dict(actor='RESEARCH_EVALUATOR',authority='UNBOUND',budget={'bytes':150000,'samples':75000,'ms':15000},clock={'id':b.clock_id,'now_ms':b.now_ms},consent=True,device='NO_PLAYBACK',exit=False,mode='OFFLINE_RESEARCH',operation=op,purpose='PUBLISHED_REFERENCE_IDENTITY',request_id='AUTHOR-SMOKE',response_origin='NONE',source=copy.deepcopy(src[id]))
def ck(name,q,status,read):
 n=len(b.log);m=len(b.metadata);attempts=len(b.attempts);original=canon(q)
 a=evaluate(q,src,b);assert a['status']==status and canon(q)==original and not a['effects'] and a['authority']=='UNBOUND' and a['release']=='NOT_GRANTED'
 obs=b.log[n:];assert bool(obs)==read and a['trace']==obs
 rows.append(dict(id=name,status=status,reason=a['reason'],observed=copy.deepcopy(obs),metadata_calls=len(b.metadata)-m,actual_open_attempts=len(b.attempts)-attempts,output_sha256=hashlib.sha256(canon(a).encode()).hexdigest()))
 return a
for id in ids:
 a=ck('ref:'+id,request(id),'RESEARCH_REFERENCE_CANDIDATE',True);assert a['result']['source']['id']==id
 a['result']['source']['id']='MUTATED'
 fresh=ck('ref-repeat:'+id,request(id),'RESEARCH_REFERENCE_CANDIDATE',True);assert fresh['result']['source']['id']==id
 z=ck('byte:'+id,request(id,'OFFLINE_REFERENCE_BYTE_CHECK'),'OFFLINE_IDENTITY_CANDIDATE',True);assert z['result']['wav_sha256']==src[id]['wav_sha256'] and z['result']['pcm_sha256']==src[id]['pcm_sha256']
id=ids[0]
for name,override,status in [('exit',{'exit':True},'STOP'),('refuse',{'consent':False},'REFUSE'),('shape',{'unexpected':True},'HOLD'),('bool-budget',{'budget':{'bytes':True,'samples':75000,'ms':15000}},'HOLD'),('real-authority',{'authority':'APPROVED'},'HOLD'),('public',{'mode':'PRODUCTION'},'HOLD'),('listening',{'operation':'LISTENING'},'HOLD'),('oral',{'operation':'ORAL_TASK'},'HOLD'),('discrimination',{'operation':'PHONETIC_DISCRIMINATION'},'HOLD'),('delivery',{'operation':'LEARNER_DELIVERY'},'HOLD'),('clock',{'clock':{'id':b.clock_id,'now_ms':True}},'HOLD'),('foreign-binding',{'source':dict(src[id],id='UNKNOWN')},'HOLD')]:
 q=request(id);q.update(override);ck(name,q,status,False)
q=request(id,'OFFLINE_REFERENCE_BYTE_CHECK');q['budget']['bytes']=1;ck('short-budget',q,'HOLD',False)
b.authorized=False;ck('broker-denied',request(id),'HOLD',False);b.authorized=True
b.available[id]=False;ck('missing-snapshot',request(id),'HOLD',False);b.available[id]=True
old=b.verified[id];b.verified[id]=dict(old,wav_sha256='0'*64);ck('snapshot-mismatch',request(id),'HOLD',False);b.verified[id]=old
# Real failed open in isolated missing path; no edit to source or sealed artifacts.
p=b.paths[id]
with tempfile.TemporaryDirectory(prefix='learn-c1-smoke-fault-') as tmp:
 b.paths[id]=Path(tmp)/'missing.wav'
 a=ck('actual-late-open-failure',request(id,'OFFLINE_REFERENCE_BYTE_CHECK'),'HOLD',True)
 assert a['result'] is None and len(a['trace'])==2 and a['trace'][0]['event']=='WAV_OPEN_ATTEMPT'
b.paths[id]=p
ck('recovery-after-fault',request(id,'OFFLINE_REFERENCE_BYTE_CHECK'),'OFFLINE_IDENTITY_CANDIDATE',True)
out=dict(status='AUTHOR_ACTUAL_C1_ADAPTER_SMOKE_NOT_INDEPENDENT_ORACLE_EVALUATION',checks=rows,actual_source_count=len(ids),actual_byte_checks=7,actual_late_fault=1,actual_learner=False,actual_playback=False,actual_delivery=False,authority='UNBOUND',full_c1='NOT_GRANTED')
(H/'smoke-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SMOKE',len(rows),'ACTUAL_SOURCE',len(ids),'BYTE_CHECKS',7,'LATE_FAULT',1)
