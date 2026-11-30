"""Bounded candidate-only consumption interface; no approved or raw-query path."""
import json,hashlib,math
from pathlib import Path
from .restricted_admission import canonical,dig,key
from .v00_prototype import load_record

def strict_json(b):
 def pairs(xs):
  out={}
  for k,v in xs:
   if k in out:raise ValueError('duplicate key')
   out[k]=v
  return out
 def invalid(x):raise ValueError('nonfinite')
 def finite_float(x):
  v=float(x)
  if not math.isfinite(v):raise ValueError('nonfinite')
  return v
 return json.loads(b,object_pairs_hook=pairs,parse_constant=invalid,parse_float=finite_float)
def same(a,b):
 try:return canonical(a)==canonical(b)
 except (ValueError,TypeError,RecursionError):return False
def fields(x,keys):return type(x)is dict and set(x)==set(keys.split())
def sha(b):return hashlib.sha256(b).hexdigest()
def result(status,trace=(),payload=None):
 return dict(status=status,trace=list(trace),payload=payload,active_premise_approval='NOT_GRANTED',condition_satisfaction='NOT_ESTABLISHED',release_approval='NOT_GRANTED',unrelated_domain_opens=0,raw_handle_exposed=False)
class CandidateAdmission:
 """Only bind_manifest and lookup are public. Trusted private loader owns gate."""
 def __init__(self,gate,role_bytes):
  self._gate=gate
  self._manifest=(json.dumps(gate.manifest(),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
  self._manifest_pin=sha(self._manifest)
  if self._manifest_pin!='199edc5340bf9874cd6ae4d1c4d5463590b06702e97cabd3be9bab0bde2c2713':raise ValueError('manifest')
  self._role_pin=sha(role_bytes)
  if self._role_pin!='1e9de2e5608a5cf09c8514615a36e132837ac50fa65e4d1c66cbae6f5b187e8d':raise ValueError('role policy')
  self._policy=strict_json(role_bytes);self._bound=False
 def bind_manifest(self,raw,claimed):
  self._bound=False
  if type(raw)is not bytes or type(claimed)is not str or sha(raw)!=claimed or raw!=self._manifest:return 'HOLD_MANIFEST_PIN_OR_POLICY'
  if self._gate.bound_manifest_sha256!=self._manifest_pin:return 'HOLD_MANIFEST_PIN_OR_POLICY'
  self._bound=True
  return 'BOUND_RESTRICTED_RESEARCH_ONLY'
 def lookup(self,x):
  if not self._bound or self._gate.bound_manifest_sha256!=self._manifest_pin:
   self._bound=False
   return result('HOLD_MANIFEST_UNBOUND')
  if type(x) in (bytes,str):
   try:x=strict_json(x)
   except (ValueError,TypeError,UnicodeError,RecursionError):return result('HOLD_REQUEST')
  if type(x)is not dict:return result('HOLD_REQUEST')
  route=x.get('route')
  if route not in ('REFERENCE','METADATA'):return result('HOLD_ROUTE')
  shape='route request policy_manifest_sha256 consumer_sha256 consumer_manifest_sha256 purpose' if route=='REFERENCE' else 'route policy_manifest_sha256 role_policy_sha256 prior_route input_sha256 semantic_output_sha256 edge purpose'
  if not fields(x,shape):return result('HOLD_REQUEST')
  if x['policy_manifest_sha256']!=self._manifest_pin:return result('HOLD_MANIFEST_PIN')
  t=['MANIFEST_PIN_VERIFIED']
  if route=='METADATA':return self._metadata(x,t)
  if x['purpose']!='RESEARCH_REFERENCE':return result('HOLD_PURPOSE',t)
  q=x['request'];g=self._gate
  if not fields(q,'mode operation ref manifest_sha256 record_sha256 consumer conditions negative_boundary'):return result('HOLD_REQUEST',t)
  if q['mode']!='RESTRICTED_RESEARCH':return result('HOLD_APPROVAL_AUTHORITY_UNAVAILABLE',t)
  a,k=key(q['consumer']),key(q['ref'])
  if a not in g.records or k not in g.records:return result('HOLD_IDENTITY',t)
  if x['consumer_sha256']!=dig(g.records[a]) or x['consumer_manifest_sha256']!=g.manifests[a[:2]]:return result('HOLD_CONSUMER_PIN',t)
  if q['record_sha256']!=dig(g.records[k]) or q['manifest_sha256']!=g.manifests[k[:2]]:return result('HOLD_PIN',t)
  t.append('IDENTITIES_AND_PINS_VERIFIED')
  # Existing trusted gate validates exclusion, taint, exact pair, conditions and actual SQL pin.
  if g.bound_manifest_sha256!=self._manifest_pin:return result('HOLD_MANIFEST_UNBOUND')
  v=g.lookup(q);s=v['status']
  if s!='RESTRICTED_RESEARCH_REFERENCE_ONLY':return result(s,t)
  t.append('EXACT_PAIR_SCOPE_SQL_PIN_VERIFIED')
  return result(s,t,json.loads(canonical({k:v[k] for k in ('ref','consumer','record_sha256','sql_payload_sha256','statement','conditions','negative_boundary')})))
 def _metadata(self,x,t):
  if x['purpose']!='METADATA_ONLY':return result('HOLD_STANDARD_SEMANTIC_USE',t)
  if x['role_policy_sha256']!=self._role_pin:return result('HOLD_ROLE_POLICY_PIN',t)
  n=x['prior_route'];p=self._policy
  r=p['routes'].get(n) if type(n)is str else None
  e=next((e for e in p['edges'] if same(e,x['edge'])),None)
  if not r or not e or x['input_sha256']!=r['input_sha256'] or x['semantic_output_sha256']!=r['semantic_output_sha256']:return result('HOLD_METADATA_BINDING',t)
  allowed={'W1.goal.positive':{'F01','A01','H07'},'W1.goal.level_only':{'F01','H07'},'W4.routes.both':{'A01','A05','F01','H07'},'SHOP.positive':{'A05','F01','H07'}}
  if e['origin']['owner'] not in allowed[n]:return result('HOLD_METADATA_ROUTE_EDGE',t)
  g=self._gate;a,b=key(e['origin']),key(e['target'])
  if not any((a,e['pointer'],b)==v[:3] for v in g.edges):return result('HOLD_METADATA_BINDING',t)
  for label,k in [('origin',a),('target',b)]:
   if dig(g.records[k])!=e[label+'_sha256'] or g.manifests[k[:2]]!=e[label+'_manifest_sha256'] or dig(load_record(g.im,e[label]))!=e[label+'_sql_sha256']:return result('HOLD_METADATA_BINDING',t)
  payload=dict(edge=e,prior_route=n,input_sha256=r['input_sha256'],semantic_output_sha256=r['semantic_output_sha256'],active_standard_premise='NOT_ADMITTED',level='UNKNOWN',mastery='UNKNOWN')
  return result('RESTRICTED_METADATA_ROLE_ONLY',t+['EXACT_METADATA_EDGE_ROUTE_VERIFIED'],json.loads(canonical(payload)))
