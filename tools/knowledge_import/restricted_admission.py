"""Finite G03 restricted reference gate, not approval or generic inference.
Only use this entry for candidate references; raw Importer remains research inspection.
"""
import hashlib,json,sqlite3
from collections import defaultdict,deque
from pathlib import Path
from .importer import refs
from .v00_prototype import load_record
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def key(r):
 if type(r)is not dict or set(r)!={'package_id','version','owner','kind','stable_id'} or any(type(v)is not str or not v for v in r.values()):return None
 return tuple(r[k] for k in ('package_id','version','owner','kind','stable_id'))
def ref(k):return dict(zip(('package_id','version','owner','kind','stable_id'),k))
def edge_role(r,path):
 # Claim annotations are not active premises. In particular lineage and
 # source locators may not be followed to expand the scope of a claim.
 if r['kind']=='Claim':
  if path[0] in ('refinement_of','supersedes_refs'):return 'LINEAGE_ONLY'
  if path[0]=='locator_refs':return 'SOURCE_METADATA_ONLY'
  if path[0] in ('case_refs','validation_refs'):return 'SUPPORT_BACKLINK_ONLY'
 # Evidence records themselves remain independently status-gated. All
 # other typed paths are conservatively potential consumption, not entailment.
 return 'POTENTIAL_CONSUMPTION'
class RestrictedAdmission:
 def __init__(self,im,packet_path,guard_path):
  if sha(packet_path)!='5e4652650fa98ee7d56f5376c04e5c3e9238bb3df77c6beb2b00865f541c10ba':raise ValueError('PACKET_PIN')
  if sha(guard_path)!='653b421a33d8033f2b830e4236c6aa498bc848cd7c2dfa37e266ffff2ad575a4':raise ValueError('GUARD_PIN')
  packet=json.loads(Path(packet_path).read_text());g=json.loads(Path(guard_path).read_text())['scope_guard']
  self.packet_sha256=sha(packet_path);self.guard_sha256=sha(guard_path);self.registered_head=packet['registered_head'];self.bound_manifest_sha256=None
  self.im=im;self.records={};self.manifests={};self.edges=[];self.reverse=defaultdict(list)
  expected={tuple(p['package']):p for p in packet['loaded_packages']}
  if set(im.packages)!=set(expected) or set(im.connections)!=set(expected):raise ValueError('CLOSURE_IDENTITY')
  for k,(m,h,deps,rs) in im.packages.items():
   if h!=expected[k]['manifest']['sha256'] or len(rs)!=expected[k]['records']:raise ValueError('MANIFEST_PIN')
   self.manifests[k]=h
   for r in rs.values():self.records[(*k,r['owner'],r['kind'],r['stable_id'])]=r
  for k,c in im.connections.items():
   if c.execute('PRAGMA query_only').fetchone()!=(1,) or any(x[2] for x in c.execute('PRAGMA database_list')):raise ValueError('SQL_MODE')
   actual=set(c.execute('SELECT origin_id,field_pointer,target_package,target_version,expected_owner,expected_kind,target_id FROM typed_refs'))
   exp=set()
   for r in im.packages[k][3].values():
    origin=(*k,r['owner'],r['kind'],r['stable_id'])
    for path,rr in refs(r):
     t=key(rr);assert t in self.records
     ptr='/'+'/'.join(str(x).replace('~','~0').replace('/','~1') for x in path)
     exp.add((r['stable_id'],ptr,*t))
     role=edge_role(r,path)
     self.edges.append((origin,ptr,t,role))
     self.reverse[t].append((origin,ptr,role))
   if actual!=exp:raise ValueError('SQL_EDGE_MISMATCH')
  self.claimrows={key(x['ref']):x for x in packet['claim_rows']}
  for k,z in self.claimrows.items():
   if dig(self.records[k])!=z['canonical_sha256'] or dig(load_record(im,ref(k)))!=z['sql_payload_sha256']:raise ValueError('CLAIM_PIN')
  # Scope is frozen as canonical immutable bytes, independently checked
  # against the exact raw claim. Never expose the packet's mutable objects.
  self._scope={}
  for k,z in self.claimrows.items():
   scope=dict(conditions=z['conditions'],negative_boundary=z['negative_boundary'])
   if scope!=dict(conditions=self.records[k]['conditions'],negative_boundary=self.records[k]['negative_boundary']):raise ValueError('SCOPE_PIN')
   self._scope[k]=canonical(scope)
  self.excluded={k for k,z in self.claimrows.items() if z['proposed_review_route']=='EXCLUDE_NONCANDIDATE_OR_PRIOR_EXCLUSION'}
  self.excluded.add(key(g['dependent_claim']))
  self.nonactive={k for k,r in self.records.items() if r['status']!='CANDIDATE'}|self.excluded
  # Distinguish complete reverse impact from conservative potential active use.
  self.impact=self.closure(self.excluded,False)
  self.tainted=self.closure(self.nonactive,True)
  self.pairs={}
  for z in g['direct_composition_claim_occurrences']:
   a,b=key(z['composition']),key(z['target'])
   if a not in self.records or b not in self.claimrows or dig(self.records[b])!=z['target_sha256'] or b in self.excluded:raise ValueError('PAIR_PIN')
   if self.claimrows[b]['proposed_review_route']!='REVIEW_EXACT_PRIOR_RESTRICTED_SCOPE_ONLY':raise ValueError('PAIR_SCOPE')
   if not any(key(rr)==b and path[0]=='claim_refs' for path,rr in refs(self.records[a])):raise ValueError('PAIR_EDGE')
   self.pairs[(a,b)]=z
  self.guard_edges=g['edges']
  for z in self.guard_edges:
   a,b=key(z['source']),key(z['target']['ref'])
   if dig(self.records[a])!=z['source_sha256'] or dig(self.records[b])!=z['target']['record_sha256']:raise ValueError('EDGE_PIN')
   p=tuple(z['target']['path'])
   if not any(tuple(path)==p and key(rr)==b for path,rr in refs(self.records[a])) or edge_role(self.records[a],p)=='POTENTIAL_CONSUMPTION' or z['active_inference_allowed'] is not False:raise ValueError('EDGE_ROLE')
 def closure(self,seeds,active_only):
  found=set(seeds);q=deque(sorted(seeds))
  while q:
   t=q.popleft()
   for a,p,role in self.reverse[t]:
    if active_only and role!='POTENTIAL_CONSUMPTION':continue
    if a not in found:found.add(a);q.append(a)
  return found
 def manifest(self):
  return dict(status='RESTRICTED_RESEARCH_MANIFEST_NOT_APPROVED',packet_sha256=self.packet_sha256,guard_sha256=self.guard_sha256,registered_head=self.registered_head,package_pins=[dict(package=list(k),manifest_sha256=h) for k,h in sorted(self.manifests.items())],excluded=[dict(ref=ref(k),canonical_sha256=dig(self.records[k])) for k in sorted(self.excluded)],explicit_composition_references=[dict(consumer=ref(a),claim=ref(k),canonical_sha256=dig(self.records[k]),scope='EXACT_PRIOR_RESTRICTED_REFERENCE_ONLY') for a,k in sorted(self.pairs)],approval='NOT_GRANTED',unknown='HOLD',lineage='PROVENANCE_ONLY',views='DEFAULT_DENY',production='FAIL_CLOSED')
 def bind_manifest(self,path,pin):
  # The caller's digest alone is not authority. Compare exact bytes to the
  # deterministic policy derived from the already checked fixed source pins.
  self.bound_manifest_sha256=None
  try:
   b=Path(path).read_bytes()
   expected=(json.dumps(self.manifest(),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
   if hashlib.sha256(b).hexdigest()!=pin or b!=expected:return 'HOLD_MANIFEST_PIN_OR_POLICY'
  except (OSError,TypeError,ValueError):return 'HOLD_MANIFEST_PIN_OR_POLICY'
  self.bound_manifest_sha256=pin
  return 'BOUND_RESTRICTED_RESEARCH_ONLY'
 def lookup(self,request):
  # No actual approved authority exists. Research gate cannot be switched
  # into approved mode by caller flags, and no raw SQL/lineage traversal.
  if type(request)is not dict or request.get('mode')!='RESTRICTED_RESEARCH':return {'status':'HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'}
  if self.bound_manifest_sha256 is None:return {'status':'HOLD_MANIFEST_UNBOUND'}
  if set(request)!={'mode','operation','ref','manifest_sha256','record_sha256','consumer','conditions','negative_boundary'}:return {'status':'HOLD_REQUEST'}
  k=key(request['ref']);a=key(request['consumer'])
  if k is None or k not in self.records or a is None or a not in self.records:return {'status':'HOLD_IDENTITY'}
  r=self.records[k]
  if request['manifest_sha256']!=self.manifests[k[:2]] or request['record_sha256']!=dig(r):return {'status':'HOLD_PIN'}
  if k in self.nonactive:return {'status':'HOLD_EXCLUDED_OR_NONCANDIDATE'}
  if k in self.tainted:return {'status':'HOLD_POTENTIAL_EXCLUDED_DEPENDENCY'}
  if request['operation']!='EXACT_COMPOSITION_REFERENCE' or r['kind']!='Claim' or (a,k) not in self.pairs:return {'status':'HOLD_NOT_EXPLICITLY_ADMITTED'}
  z=self.claimrows[k]
  scope=json.loads(self._scope[k])
  if request['conditions']!=scope['conditions'] or request['negative_boundary']!=scope['negative_boundary']:return {'status':'HOLD_SCOPE'}
  sql=load_record(self.im,ref(k))
  if dig(sql)!=z['sql_payload_sha256']:return {'status':'HOLD_SQL_PIN'}
  return {'status':'RESTRICTED_RESEARCH_REFERENCE_ONLY','ref':ref(k),'consumer':ref(a),'record_sha256':dig(r),'sql_payload_sha256':dig(sql),'statement':sql['statement'],'conditions':scope['conditions'],'negative_boundary':scope['negative_boundary'],'active_premise_approval':'NOT_GRANTED','condition_satisfaction':'NOT_ESTABLISHED'}
 def lineage(self,rr):
  k=key(rr)
  if k not in self.records:return {'status':'HOLD_IDENTITY'}
  return {'status':'PROVENANCE_ONLY_NOT_PREMISE','ref':ref(k),'links':[{'target':ref(t),'role':role,'target_status':self.records[t]['status']} for a,p,t,role in self.edges if a==k and role in ('LINEAGE_ONLY','SOURCE_METADATA_ONLY')],'active_premise_approval':'NOT_GRANTED'}
