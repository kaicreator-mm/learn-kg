"""C1-R2 offline reference adapter. Trusted capability port; no raw filesystem API."""
import json,copy
from typing import Protocol
OPS={'SOURCE_REFERENCE_LOOKUP','OFFLINE_REFERENCE_BYTE_CHECK','LISTENING','PHONETIC_DISCRIMINATION','ORAL_TASK','LEARNER_DELIVERY'}
KEYS={'actor','authority','budget','clock','consent','device','exit','mode','operation','purpose','request_id','response_origin','source'}
SOURCE_KEYS={'contract_sha256','corpus_commit','id','license_sha256','pcm_sha256','reference_sha256','samples','score_file_sha256','score_path','score_pointer','score_record_sha256','source_manifest_sha256','source_path','wav_bytes','wav_sha256'}
def canon(v):
 return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def same(a,b):
 try:return canon(a)==canon(b)
 except (TypeError,ValueError):return False
def keys(v,s):return type(v)is dict and set(v)==s
class ReadFailure(Exception):
 """Actual attempted operation(s) reported by broker; never relabel as preflight denial."""
 def __init__(self,trace):self.trace=copy.deepcopy(trace)
class ReferencePort(Protocol):
 def snapshot(self,source_id:str)->dict:...
 def reference(self,source_id:str)->tuple:...
 def byte_check(self,source_id:str,budget:dict)->tuple:...
def evaluate(q,installed_sources,port:ReferencePort):
 def done(reason,status='HOLD',result=None,trace=None):
  return dict(status=status,reason=reason,result=copy.deepcopy(result),trace=copy.deepcopy(trace or []),effects=[],authority='UNBOUND',active_premise='NOT_GRANTED',release='NOT_GRANTED',normative_use='NOT_GRANTED',original_minimal_pair='HOLD_UNCHANGED',learner_delivery='NOT_GRANTED',listening_outcome='NOT_OBSERVED',oral_response='NOT_OBSERVED',phonetic_judgment='NOT_ESTABLISHED')
 if type(q)is not dict or type(q.get('operation'))is not str or q['operation'] not in OPS or type(q.get('exit'))is not bool or type(q.get('consent'))is not bool:return done('SHAPE')
 if q['exit']:return done('VOLUNTARY_EXIT','STOP')
 if not q['consent']:return done('NO_CONSENT','REFUSE')
 if not keys(q,KEYS) or not keys(q['source'],SOURCE_KEYS) or not keys(q['budget'],{'bytes','samples','ms'}) or not keys(q['clock'],{'id','now_ms'}) or type(q['request_id'])is not str or not q['request_id'] or q['request_id'].strip()!=q['request_id']:return done('SHAPE')
 if q['mode']!='OFFLINE_RESEARCH':return done('MODE')
 if q['purpose']!='PUBLISHED_REFERENCE_IDENTITY':return done('PURPOSE')
 if q['actor']!='RESEARCH_EVALUATOR' or q['authority']!='UNBOUND':return done('AUTHORITY')
 if q['device']!='NO_PLAYBACK':return done('DEVICE')
 if q['response_origin']!='NONE':return done('RESPONSE_ORIGIN')
 if q['operation'] not in ('SOURCE_REFERENCE_LOOKUP','OFFLINE_REFERENCE_BYTE_CHECK'):return done('ACTUAL_TASK_AUTHORITY_HOLD')
 # Trusted preflight is metadata only; not an actual semantic resource read.
 id=q['source']['id'];snap=port.snapshot(id if type(id)is str else None)
 c=q['clock']
 if type(c['id'])is not str or type(c['now_ms'])is not int or c['now_ms']<0 or c['id']!=snap['clock_id'] or c['now_ms']!=snap['now_ms']:return done('CLOCK')
 b=q['budget']
 if not all(type(b[k])is int and 1<=b[k]<=v for k,v in {'bytes':150000,'samples':75000,'ms':15000}.items()):return done('BUDGET')
 # Resource-specific capacity only compared to a known installed binding; never trust caller sizes.
 bind=installed_sources.get(id) if type(id)is str else None
 if q['operation']=='OFFLINE_REFERENCE_BYTE_CHECK' and bind is not None and (b['bytes']<bind['wav_bytes'] or b['samples']<bind['samples'] or b['ms']<15000):return done('BUDGET')
 if bind is None or not same(q['source'],bind):return done('SOURCE_BINDING')
 if not snap['score_available'] or not snap['source_available']:return done('RESOURCE_UNAVAILABLE')
 if snap['broker_authorized'] is not True:return done('BROKER_UNAUTHORIZED')
 if not same(snap['verified_source'],bind):return done('TRUSTED_PIN_MISMATCH')
 try:
  if q['operation']=='SOURCE_REFERENCE_LOOKUP':r,t=port.reference(id);return done('EXACT_PUBLISHED_REFERENCE_ONLY','RESEARCH_REFERENCE_CANDIDATE',r,t)
  r,t=port.byte_check(id,copy.deepcopy(b));return done('EXACT_PRIVATE_BYTES_ONLY','OFFLINE_IDENTITY_CANDIDATE',r,t)
 except ReadFailure as e:return done('LATE_IO_FAILURE',trace=e.trace)
