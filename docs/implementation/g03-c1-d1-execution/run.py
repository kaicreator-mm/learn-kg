"""Author execution of independently sealed cases; expected files used only by harness."""
import hashlib,importlib.util,json,sys,platform,sqlite3,socket,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,canonical,dig
from tools.knowledge_import.candidate_admission import CandidateAdmission
from tools.knowledge_import.candidate_audio import AudioCandidate
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def eq(a,b,tag):
 if canonical(a)!=canonical(b):raise AssertionError((tag,a,b))
S=Path(sys.argv[1])
PINS={'D1-inputs.json':'71280c9ff178fcdf67958ada236633402b7ca79181a5e70b151e1aa12bf24ebc','D1-expected.json':'7e5df74ff0e3e3c43e9db84ce510a884b1320b3590a5f8890ee4d14fdfdf98eb','C1-inputs.json':'d885a0d223ec2272fee9564f01fc2ec39795c2ff6703d9304b380580d7ff6d28','C1-expected.json':'56749a6b00fc9c543c57ab1b819532c5c0e93e9ae9d319bba8df61e68ee0ab54','CONTRACT.md':'6f7738e86659886afd8c524821a703033bca3d94f0b7975439de3510fee1cda3','environment.json':'7fc6c45ebd51ea61f7ad0dc807a785d37dcdb591f7d01ef2586a9192208f1dca','derive.py':'cca943cacbe30c7b3ca761145346ad541fd012d4050b89ab7d8ad03f84287c41','review-reuse-pointer-supplement.json':'3774215bcd14ea6f39fc7b6a5de53bc7a355079ac26022f7ec55a7d01e452ded'}
assert all(sha((S/f).read_bytes())==h for f,h in PINS.items())
env=load(S/'environment.json');print('ENV',env['python'],env['sqlite'],env['machine'])
assert sys.version==env['python'] and sqlite3.sqlite_version==env['sqlite'] and platform.machine()==env['machine']
# Adopt exact independent semantic line pins, no rewriting historical index.
supp=load(H/'reuse-pointer-supplement.json');assert sha((H/'reuse-pointer-supplement.json').read_bytes())==PINS['review-reuse-pointer-supplement.json']
rp=Path(sys.argv[2])
for p in supp['pins']:
 r=load(rp/(str(p['comment_id'])+'.json'));assert r['id']==p['comment_id'] and sha(r['body'].encode())==p['body_sha256'] and sha(r['body'].splitlines()[p['line']-1].encode())==p['line_sha256']
print('SEMANTIC_PINS',len(supp['pins']))
# Real pinned importer + original gate, single trusted immutable read-only closure; each case fresh public binding context.
sp=importlib.util.spec_from_file_location('dur_c1d1_exec',D/'v01-durable-cq/run.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);im=m.imp()
watch={'on':False,'events':[]};sql=[]
def audit(event,args):
 if watch['on'] and event in ('open','sqlite3.connect','socket.__new__','socket.connect','os.remove','os.rename','os.mkdir','subprocess.Popen'):
  watch['events'].append([event,str(args[0]) if args and event not in ('socket.__new__',) else 'socket'])
sys.addaudithook(audit)
def begin():
 watch['events'].clear();sql.clear();watch['on']=True
def end():
 watch['on']=False
 return dict(audit_events=list(watch['events']),sql_reads=list(sql))
try:
 shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
 mp=D/'g03-r05-admission/admission-manifest.json';raw=mp.read_bytes();rh=sha(raw);role=(D/'g03-r05-r2/source-role-policy.json').read_bytes()
 g=RestrictedAdmission(im,D/'g03-scope-adjudication/adjudication-input.json',D/'g03-r01-r05-source-rebuild/results.json')
 assert g.bind_manifest(mp,rh)=='BOUND_RESTRICTED_RESEARCH_ONLY'
 allowed=set(im.connections);assert len(allowed)==19
 for k,c in im.connections.items():
  c.set_trace_callback(lambda s,k=k:sql.append([list(k),s]))
 def fresh():
  c=CandidateAdmission(g,role);assert c.bind_manifest(raw,rh)=='BOUND_RESTRICTED_RESEARCH_ONLY';return c
 def invoke(c,x):
  begin()
  try:v=c.lookup(x)
  finally:o=end()
  assert not o['audit_events'] and set(im.connections)==allowed and all(tuple(k) in allowed and s.lstrip().upper().startswith('SELECT') for k,s in o['sql_reads']),o
  if v['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY':assert o['sql_reads']
  if v['status']=='RESTRICTED_METADATA_ROLE_ONLY':assert len(o['sql_reads'])>=2
  return v,o
 out={}
 ins=load(S/'D1-inputs.json');ex=load(S/'D1-expected.json');rows=[]
 for a,b in zip(ins['cases'],ex['cases'],strict=True):
  assert a['id']==b['id'] and dig(a['input'])==a['input_sha256']==b['input_sha256']
  v,o=invoke(fresh(),a['input']);eq(v,b['expected'],a['id']);rows.append(dict(id=a['id'],input_sha256=a['input_sha256'],actual=v,observed=o))
 seq=[]
 for a,b in zip(ins['sequences'],ex['sequences'],strict=True):
  assert a['id']==b['id'] and dig(a['steps'])==a['steps_sha256']==b['steps_sha256'];c=fresh();rr=[];obs=[];last=None;original=None
  for step,expect in zip(a['steps'],b['expected'],strict=True):
   op=step['op'];o={}
   if op=='lookup':
    last,o=invoke(c,step['input']);v=json.loads(canonical(last))
    if original is None:original=json.loads(canonical(v))
   elif op=='mutate_returned_payload':
    last['payload']['conditions'].clear();assert last['payload']['conditions']==[];v='CALLER_COPY_ONLY'
   elif op=='bind_exact':v=c.bind_manifest(raw,rh)
   elif op=='bind_modified_rehashed':
    z=json.loads(raw);z.update(step['mutation']);z=(json.dumps(z,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();v=c.bind_manifest(z,sha(z))
   elif op=='inspect_public_surface':
    ops=sorted(k for k in dir(c) if not k.startswith('_') and callable(getattr(c,k)))
    v=dict(public_operations=ops,raw_importer=hasattr(c,'raw_importer') or hasattr(c,'im'),sql=hasattr(c,'sql'),lineage=hasattr(c,'lineage'))
   else:raise ValueError(op)
   eq(v,expect,a['id']+':'+op);rr.append(v);obs.append(o)
  effects={}
  if a['id']=='sequence:mutation':effects=dict(policy_bytes_unchanged=mp.read_bytes()==raw,prior_scope_unchanged=canonical(rr[-1])==canonical(original))
  elif a['id']=='sequence:resealed-manifest':effects=dict(policy_bytes_unchanged=mp.read_bytes()==raw,binding_cleared_on_failure=rr[2]['status']=='HOLD_MANIFEST_UNBOUND')
  elif a['id']=='sequence:no-raw-bypass':effects=dict(raw_handle_exposed=any(v.get('raw_handle_exposed',False) for v in rr if type(v)is dict),unrelated_domain_opens=sum(len(o.get('audit_events',[])) for o in obs))
  eq(effects,b['effects'],a['id']+':effects');seq.append(dict(id=a['id'],steps_sha256=a['steps_sha256'],actual=rr,observed=obs,effects=effects))
 # Wire duplicate/nonfinite guards separately, not new sealed oracle counts.
 wire=[]
 for x in ['{"route":"REFERENCE","route":"METADATA"}','{"route":NaN}','{']:
  v,o=invoke(fresh(),x);assert v['status']=='HOLD_REQUEST';wire.append(dict(input=x,actual=v,observed=o))
 out['D1']=dict(cases=rows,sequences=seq,wire_guards=wire)
 print('D1',len(rows),'sequences',len(seq),'wire',len(wire),flush=True)
finally:im.close()
# C1 real local socket-pair exchange observed, independent scratch state sentinel; no speech device implementation.
ac=load(D/'g03-h01-phonetics/results.json')['acoustic']['mai3']
resource=dict(mp3_sha256=ac['mp3_sha256'],pcm_sha256=ac['pcm_sha256'],source_label='mai3',label_status=ac['label_authentication'],rights=ac['rights'])
class Wire:
 def __init__(self):self.received=[];self.sent=[];self.override=None
 def __call__(self,b):
  self.sent.append(b.hex());payload=b if self.override is None else self.override
  a,c=socket.socketpair()
  with a,c:
   a.sendall(payload);a.shutdown(socket.SHUT_WR)
   parts=[]
   while True:
    v=c.recv(64)
    if not v:break
    parts.append(v)
   r=b''.join(parts)
  self.received.append(r.hex());return r
with tempfile.TemporaryDirectory() as tmp:
 td=Path(tmp)
 for f,x in [('events.json',[]),('budget.json',2),('checkpoint.json',None),('projection.json',None),('private.json',{'sentinel':'SYNTHETIC_ONLY'})]:save(td/f,x)
 def snapshot():return {p.name:sha(p.read_bytes()) for p in sorted(td.iterdir())}
 before=snapshot()
 def audio(c,w,x):
  begin()
  try:v=c.evaluate(x)
  finally:o=end()
  after=snapshot();assert after==before
  assert all(e[0]=='socket.__new__' for e in o['audit_events']),o
  assert not o['sql_reads']
  return v,dict(audit_events=o['audit_events'],state_unchanged=after==before,sent=list(w.sent),received=list(w.received))
 ins=load(S/'C1-inputs.json');ex=load(S/'C1-expected.json');rows=[]
 for a,b in zip(ins['cases'],ex['cases'],strict=True):
  assert a['id']==b['id'] and dig(a['input'])==a['input_sha256']==b['input_sha256']
  w=Wire();v,o=audio(AudioCandidate(resource,w),w,a['input']);eq(v,b['expected'],a['id'])
  assert (len(w.received)==1)==(v['status']=='TRANSPORT_ONLY')
  rows.append(dict(id=a['id'],input_sha256=a['input_sha256'],actual=v,observed=o))
 seq=[]
 for a,b in zip(ins['sequences'],ex['sequences'],strict=True):
  assert a['id']==b['id'] and dig(a['steps'])==a['steps_sha256']==b['steps_sha256'];w=Wire();c=AudioCandidate(resource,w);rr=[];obs=[]
  for step,expect in zip(a['steps'],b['expected'],strict=True):
   w.override=bytes.fromhex(step['received_hex']) if step['op']=='transport' else None
   v,o=audio(c,w,step['input']);eq(v,expect,a['id']);rr.append(v);obs.append(o)
  effects={}
  if a['id']=='sequence:transport-corruption':effects=dict(actual_loopback_bytes=w.received,event_writes=0,speech_device_writes=0)
  elif a['id']=='sequence:repeated-denial':effects=dict(consumed_events_added=len(load(td/'events.json')),speech_device_writes=0,state_unchanged=snapshot()==before)
  elif a['id']=='sequence:decline-exit':effects=dict(projection_writes=0,speech_device_writes=0,state_unchanged=snapshot()==before)
  eq(effects,b['effects'],a['id']+':effects');seq.append(dict(id=a['id'],steps_sha256=a['steps_sha256'],actual=rr,observed=obs,effects=effects))
 wire=[]
 for x in ['{"mode":"SYNTHETIC_LOCAL","mode":"SYNTHETIC_TRANSPORT_ONLY"}','{"mode":Infinity}','{']:
  w=Wire();v,o=audio(AudioCandidate(resource,w),w,x);assert v['status']=='HOLD_REQUEST';wire.append(dict(input=x,actual=v,observed=o))
 out['C1']=dict(cases=rows,sequences=seq,wire_guards=wire)
 print('C1',len(rows),'sequences',len(seq),'wire',len(wire),flush=True)
save(H/'results.json',dict(status='AUTHOR_EXECUTED_SEALED_CASES_PENDING_INDEPENDENT_FINAL_EVALUATION',seal=PINS,environment={'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'machine':platform.machine()},results=out,speech_positive='BLOCKED',approved=False))
