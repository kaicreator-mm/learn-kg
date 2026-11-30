"""Author evaluator; expected bytes only used for comparison, never target construction."""
import json,sys,platform,sqlite3,hashlib,copy,tempfile,os
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];sys.path.insert(0,str(ROOT))
from tools.knowledge_import.candidate_composition import CandidateComposition,CandidateSession
from tools.knowledge_import.restricted_admission import dig,canonical
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=Path(sys.argv[1])
assert sha(S/'SHA256SUMS')=='6498774a6f7790e2b4271562658b9611395a1483fa0a7783def3b5568eac127a'
for l in (S/'SHA256SUMS').read_text().splitlines():
 h,n=l.split();assert sha(S/n)==h
env=load(S/'environment.json');assert (sys.version,sqlite3.sqlite_version,platform.machine())==(env['python'],env['sqlite'],env['machine'])
c=CandidateComposition(ROOT,(S/'trusted-fixtures.json').read_bytes())
a=load(S/'inputs.json')['cases'];b=load(S/'expected.json')['cases'];out=[];fail=[]
# Trace actual SELECT on already-materialized private subject connections. Initial materialization
# builds a memory DB; its writes are not learner effects. Monitor first-load paths separately.
tracker={'domain':None,'opens':[],'events':[],'sql':[]}
def audit(ev,args):
 if tracker['domain'] is None:return
 if ev=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]))
  if p.is_absolute():
   try:p=p.relative_to(ROOT)
   except ValueError:pass
  tracker['opens'].append(str(p))
  if tracker['domain']=='ZH' and 'other-subject-math-v01' in p.parts:raise RuntimeError('foreign subject')
  if tracker['domain']=='MATH' and any(v.startswith('chinese-') for v in p.parts):raise RuntimeError('foreign subject')
  if len(args)>2 and type(args[2]) is int and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise RuntimeError('unexpected write')
 elif ev in ('socket.__new__','socket.connect','subprocess.Popen','os.remove','os.rename','os.mkdir'):tracker['events'].append(ev);raise RuntimeError('external effect')
sys.addaudithook(audit)
# Attach trace at load_record entry, including the first actual lookup after materialization.
import tools.knowledge_import.candidate_composition as target
original=target.load_record
def traced(im,ref):
 for k,conn in im.connections.items():
  conn.set_trace_callback(lambda sql,k=k:tracker['sql'].append([list(k),sql]) if tracker['domain'] is not None else None)
 return original(im,ref)
target.load_record=traced
td=tempfile.TemporaryDirectory()
sentinel=Path(td.name)/'observer.json';sentinel.write_text('{"events":[],"projection":null,"private":"SYNTHETIC_SENTINEL","delivery":null}')
sentinel_hash=sha(sentinel)
def observe(domain,fn):
 tracker.update(domain=domain or 'INVALID',opens=[],events=[],sql=[])
 try:v=fn()
 finally:tracker['domain']=None
 assert sha(sentinel)==sentinel_hash and not tracker['events']
 assert all(q.lstrip().upper().startswith('SELECT') for k,q in tracker['sql'])
 assert all(not (('other-subject'==k[0] and domain=='ZH') or ('chinese'==k[0] and domain=='MATH')) for k,q in tracker['sql'])
 return v,dict(open_paths=sorted(set(tracker['opens'])),sql_reads=len(tracker['sql']),sql_packages=sorted({tuple(k) for k,q in tracker['sql']}),external_events=tracker['events'],observer_unchanged=True)

try:
 for x,y in zip(a,b,strict=True):
  assert (x['group'],x['id'],x['input_sha256'])==(y['group'],y['id'],y['input_sha256']) and dig(x['input'])==x['input_sha256']
  inp=x['input'];inp=inp.encode() if x.get('wire_encoding')=='utf8_bytes' else inp
  domain=x['input'].get('domain') if type(x['input']) is dict else None
  if type(domain) is not str or domain not in ('MATH','ZH'):domain=None
  # Wire requests are independently decoded only to choose observer context; original bytes go to API.
  if type(inp) in (str,bytes):
   try:
    q=target.strict_json(inp);domain=q.get('domain') if type(q)is dict and q.get('domain') in ('ZH','MATH') else None
   except (ValueError,TypeError,UnicodeError):domain=None
  v,obs=observe(domain,lambda:c.evaluate(inp))
  if canonical(v)!=canonical(y['expected']):fail.append(dict(id=x['id'],group=x['group'],actual=v,expected=y['expected']))
  out.append(dict(id=x['id'],group=x['group'],input_sha256=x['input_sha256'],actual=v,observed=obs,match=canonical(v)==canonical(y['expected'])))
 print('CASES',len(out),'FAIL',len(fail),flush=True)
 seq=[]
 for x,y in zip(load(S/'sequence-inputs.json')['sequences'],load(S/'sequence-expected.json')['sequences'],strict=True):
  s=CandidateSession(c,x['initial']);rr=[]
  for i,(cmd,e) in enumerate(zip(x['steps'],y['expected'],strict=True)):
   before=copy.deepcopy(s._state);v,obs=observe(x['initial']['domain'],lambda:s.step(cmd));after=copy.deepcopy(s._state)
   assert canonical(after)==canonical(v['state'])
   assert v['effects']['simulated_budget_delta_seconds']==after['remaining_seconds']-before['remaining_seconds']
   assert v['effects']['simulated_ledger_additions']==len(after['seen'])-len(before['seen'])
   if not v['effects']['simulated_ledger_additions']:assert canonical(before)==canonical(after)
   detached=copy.deepcopy(v);v['state']['seen']['TEST_MUTATION']='x';assert canonical(s._state)==canonical(after);v=detached
   if canonical(v)!=canonical(e):fail.append(dict(id=x['id']+':'+str(i),actual=v,expected=e))
   rr.append(dict(command_sha256=dig(cmd),actual=v,observed=obs,match=canonical(v)==canonical(e)))
  seq.append(dict(id=x['id'],steps=rr))
 print('SEQUENCES',len(seq),'COMMANDS',sum(len(x['steps']) for x in seq),'TOTAL_FAIL',len(fail),flush=True)
 if fail:
  Path('/tmp/learn74-author-failures.json').write_text(json.dumps(fail,ensure_ascii=False,indent=2))
  for f in fail[:25]:
   a,b=f['actual'],f['expected'];print(f.get('group'),f['id'],[(k,a.get(k),b.get(k)) for k in set(a)|set(b) if k not in ('binding','state','result') and canonical(a.get(k))!=canonical(b.get(k))], 'BIND',a.get('binding')==b.get('binding'))
  raise SystemExit(1)
 (H/'results.json').write_text(json.dumps(dict(status='AUTHOR_SEALED_EXECUTION_PENDING_INDEPENDENT_EVALUATION',cases=out,sequences=seq,seal_sha256=sha(S/'SHA256SUMS'),release=False),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
finally:c.close();td.cleanup()
