"""Actual selected HSK importer, existing model/learning composition reuse.
Trusted broker owns filesystem/SQLite; evaluator only dispatches through capability methods."""
import copy,hashlib,json,sys,importlib.util
from pathlib import Path
from contextlib import contextmanager
from adapter import canon,eq
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(v):return hashlib.sha256(canon(v).encode()).hexdigest()
def load(p):return json.loads(p.read_text())
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=mod('hsk_model',D/'v01-cq-model-evidence/run.py')
S=mod('hsk_structural',D/'g03-structural-and-text-composition/run.py')
BINDINGS_SHA='0c4463b0230d4f828551a8a1470cf4207ba0015613eb6c5891a68039d4890ac3'
class Broker:
 def __init__(self,binding_path,root=R,selection_path=None,hook=None):
  self.root=Path(root);self.hook=hook or (lambda phase,im:None);self.events=[];self.closed=0
  if sha(Path(binding_path))!=BINDINGS_SHA:raise ValueError('BINDING')
  self.b=load(Path(binding_path));p=selection_path or self.root/self.b['selection']['path']
  if sha(Path(p))!=self.b['selection']['sha256']:raise ValueError('SELECTION')
  self.sel=load(Path(p));self.witnesses={}
  for domain,n in [('CONFIRM','g03-structural-transfer'),('SHOP','g03-structural-and-text-composition')]:
   path=D/n/'fixtures.json';assert sha(path)==self.b['source_pins'][path.relative_to(R).as_posix()]
   rows=load(path)['cases'];self.witnesses[domain]=[z['input'] for z in rows if z['id'] in (domain+'.positive',domain+'.wrong_response')]
   assert len(self.witnesses[domain])==2
  # Receipt metadata only, not a subject package read.
  for o,z in self.b['owners'].items():
   if sha(self.root/z['receipt_path'])!=z['receipt_sha256']:raise ValueError('RECEIPT')
 def identify(self,t):
  return next((d for d,v in self.b['tasks'].items() if eq(t,v)),None)
 def allowed_witness(self,d,x):
  return any(eq(x,z) for z in self.witnesses[d])
 def roots(self,d):return copy.deepcopy(self.b['routes'][d]['roots'])
 @contextmanager
 def session(self,d):
  # Selection already exact; no enumeration of other-subject or historical roots.
  c={tuple(z['package']):ManifestPin(z['manifest']['path'],z['manifest']['sha256']) for z in self.sel['catalog']}
  ep=self.sel['extension'];im=Importer(self.root,mode='research',catalog=c,extension=ManifestPin(ep['path'],ep['sha256']))
  try:
   for k in self.roots(d):im._load(tuple(k),set())
   links={k:im._validate_refs(k) for k in im.packages}
   for k,refs in links.items():im._materialize(k,refs);self.hook('MATERIALIZE',im)
   packs=sorted([list(k) for k in im.connections]);assert eq(packs,self.b['routes'][d]['packages'])
   assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
   self.events.append(dict(call='IMPORT_EXACT_CLOSURE',roots=self.roots(d),packages=packs))
   self.hook('SQL',im)
   yield Session(self,im,d,packs)
  finally:im.close();self.closed+=1
class Session:
 def __init__(self,p,im,d,packs):self.p=p;self.im=im;self.d=d;self.packs=packs;self.sql=[]
 def read(self,r):
  z=load_record(self.im,r);self.p.events.append(dict(call='READ',ref=r,sql_sha256=dig(z)));return z
 def task(self,t):
  z=self.read(t['task']);assert eq(z['construct_ref'],t['construct']) and eq(z['object_refs'],t['objects']) and t['observation'] in z['observation_refs'] and z['scoring_spec']==t['rubric']
  for r in [t['construct'],t['observation'],*t['objects']]:self.read(r)
 def measurement_claims(self):
  for id in ('K09.01.01.ME.01','K09.02.03.ME.01','K09.02.04.ME.01','K16.05.02.TG.01','K19.01.03.TG.01'):M.claim(self.im,id,{})
  # A08 current policy/composition identity; do not infer validity/fairness.
  self.read(S.dur.ref('A08','CompositionSpec','A08.COMPOSITION'))
 def model(self,id,v):
  out=M.model(self.im,id,v,{},{});self.p.events.append(dict(call=id,actual=out));return out
 def structural(self,d,t,w):
  a=S.shopping(self.im,w) if d=='SHOP' else S.st.evaluate(self.im,w)
  if not isinstance(a,dict):raise ValueError('STRUCTURAL_EXECUTION')
  assert eq(a.get('task',a['A05']['task']),t['task']) or a['A05']['task']==t['task']['stable_id']
  flow=self.p.b['common_strategy']['flow'];self.read(flow);self.read(self.p.b['common_strategy']['composition'])
  f=a['F08']['observations'];assert eq(f,a['A05']['observations'])
  p9={k:a['P09'][k] for k in ('status','criteria','computed_delay_seconds')}
  score=a['scores'];call='SHOP_RUBRIC' if d=='SHOP' else 'P06'
  tr=[dict(call=call,event_sha256=x['event_sha256'],expected_projection={k:x[k] for k in ('criterion_met','key','score','slots')}) for x in score]
  prefix='SUPPLEMENTARY_SHOPPING_' if d=='SHOP' else ''
  tr += [dict(call='P09',expected_projection=p9),dict(call=prefix+'F08',expected_projection=f),dict(call=prefix+'A05',expected_projection=dict(goal=t['goal'],task=t['task'],observations=f))]
  r=dict(task=t,strategy_flow=flow,strategy_type=self.p.b['common_strategy']['type'],actual_transfer='UNKNOWN',construct_equivalence='NOT_ESTABLISHED',cross_subject_portability='DEFERRED',companion='SUPPLEMENTARY_FIXED_SHOPPING_F08_A05' if d=='SHOP' else 'REGISTERED_CONFIRMATION_F08_A05',observations=f,p09=p9,scores=score,prerequisite=a.get('prerequisite'))
  self.p.events.extend(copy.deepcopy(tr));return r,tr
 def routing(self,d,t):
  f=S.dur.ref('P06','FlowSpec','P06.FLOW');self.read(f)
  tr=[dict(call='IMPORT_EXACT_CLOSURE',roots=self.p.roots(d),packages=self.packs),dict(call='RESOLVE_TASK_AND_P06',flow=f,task=t['task'])]
  r=dict(task=t,roots=self.p.roots(d),packages=self.packs,strategy_flow=f,query_only=True,foreign_key_errors=0,persistent_sqlite=False,other_subject_opens=0,cross_subject_positive='DEFERRED',physical_cross_db='HOLD')
  return r,tr
 def before_return(self):self.p.hook('BEFORE_RETURN',self.im)
