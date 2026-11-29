"""Finite denial boundary and non-speech transport. No real speech device path."""
import hashlib,struct,socket
from .candidate_admission import strict_json,same,fields
from .restricted_admission import dig

class AudioCandidate:
 def __init__(self,resource,transport=None):
  if type(resource)is not dict or dig(resource)!="43c100f7160704af42fb7a86955c317bd278d6bfa3c37af5de8ccea92da4f339":raise ValueError("unbound resource")
  self._resource=resource.copy()
  self._transport=transport or self._loopback
 def _loopback(self,b):
  a,c=socket.socketpair()
  with a,c:
   a.sendall(b);a.shutdown(socket.SHUT_WR)
   parts=[]
   while True:
    part=c.recv(64)
    if not part:break
    parts.append(part)
   return b"".join(parts)
 def _result(self,status,trace=(),transport=None):
  return dict(status=status,trace=list(trace),transport=transport,score=None,projection=None,learner_observation=None,mastery='UNKNOWN',phonetic_label='NOT_VERIFIED',publication='NOT_GRANTED',real_authority='UNBOUND',speech_delivery='NOT_PERFORMED',effects=dict(budget_delta=0,checkpoint_writes=0,event_writes=0,private_data_exports=0,projection_writes=0,speech_device_writes=0,transport_bytes=transport['byte_count'] if transport else 0))
 def evaluate(self,x):
  deny=self._result
  if type(x) in (str,bytes):
   try:x=strict_json(x)
   except (ValueError,TypeError,UnicodeError,RecursionError):return deny('HOLD_REQUEST')
  if type(x)is not dict:return deny('HOLD_REQUEST')
  if x.get('mode')=='SYNTHETIC_TRANSPORT_ONLY':
   if not fields(x,'mode sample_rate channels samples purpose construct publication'):return deny('HOLD_REQUEST')
   if x['purpose']!='BYTE_TRANSPORT_ONLY' or x['construct']!='NONE' or x['publication'] is not False:return deny('HOLD_TRANSPORT_PURPOSE')
   if not same([x['sample_rate'],x['channels'],x['samples']],[16000,1,[0,1000,-1000,0]]):return deny('HOLD_TRANSPORT_FORMAT')
   b=struct.pack('<4h',*x['samples'])
   try:r=self._transport(b)
   except (OSError,ValueError,TypeError):return deny('HOLD_TRANSPORT_CORRUPTION')
   if type(r)is not bytes or r!=b:return deny('HOLD_TRANSPORT_CORRUPTION')
   return deny('TRANSPORT_ONLY',['EXACT_NON_SPEECH_PCM'],dict(byte_count=len(r),channels=1,pcm_hex=r.hex(),pcm_sha256=hashlib.sha256(r).hexdigest(),sample_rate=16000,speech=False))
  if not fields(x,'mode construct subject actor session task task_version score_version clock event_id resource device permission phonetic_witness publication opt_in supervision budget assistance response now expiry revoked'):return deny('HOLD_REQUEST')
  ident=dict(mode='SYNTHETIC_LOCAL',construct='LISTENING_TONE',subject='ZH',actor='SYNTHETIC_LEARNER',session='C1-R06-FIXTURE-01',task='C1-TONE-01',task_version='T1',score_version='S1',clock='FIXTURE_CLOCK',event_id='C1-EVENT-01')
  if any(x[k]!=v for k,v in ident.items()):return deny('HOLD_TASK_ACTOR_CONSTRUCT_BINDING')
  if x['publication'] is not False:return deny('HOLD_AUTHORITY_OR_PUBLICATION')
  if x['device']!='LOCAL_PCM_LOOPBACK':return deny('HOLD_DEVICE')
  if x['opt_in'] is not True:return deny('HOLD_OPT_IN')
  if x['supervision']!='STIPULATED':return deny('HOLD_SUPERVISION')
  if type(x['now'])is not int or type(x['expiry'])is not int or x['expiry']!=200 or not 100<=x['now']<200 or x['revoked'] is not False:return deny('HOLD_TIME_OR_REVOCATION')
  if type(x['budget'])is not int or x['budget']!=2:return deny('HOLD_BUDGET')
  if x['assistance'] is not False or x['response'] not in ('TONE3','TONE4'):return deny('HOLD_INDEPENDENT_RESPONSE')
  if not same(x['resource'],self._resource):return deny('HOLD_RESOURCE_BINDING')
  if x['permission']!='UNBOUND' or x['phonetic_witness']!='UNBOUND':return deny('HOLD_UNTRUSTED_ASSERTION')
  return deny('HOLD_RIGHTS_AND_PHONETIC_WITNESS',['EXACT_SOURCE_LABEL_ONLY','RIGHTS_HOLD','PHONETIC_WITNESS_UNBOUND'])
