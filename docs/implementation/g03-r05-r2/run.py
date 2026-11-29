"""Scoped R2 DTO isolation checks; preserve exact #59 baseline artifacts."""
import sys,json,copy,importlib.util,tempfile,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig,sha
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 p=D/'g03-scope-adjudication/adjudication-input.json';g=D/'g03-r01-r05-source-rebuild/results.json'
 s=importlib.util.spec_from_file_location('dur_r05r2',D/'v01-durable-cq/run.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d);im=d.imp()
 try:
  shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
  gate=RestrictedAdmission(im,p,g);mp=D/'g03-r05-admission/admission-manifest.json';pin=sha(mp)
  assert pin=='199edc5340bf9874cd6ae4d1c4d5463590b06702e97cabd3be9bab0bde2c2713'
  cases=[]
  def check(id,x,y):
   assert x==y,(id,x,y);cases.append(dict(id=id,actual=x,expected=y))
  def req(a,k):
   r=gate.records[k]
   return dict(mode='RESTRICTED_RESEARCH',operation='EXACT_COMPOSITION_REFERENCE',ref=ref(k),manifest_sha256=gate.manifests[k[:2]],record_sha256=dig(r),consumer=ref(a),conditions=copy.deepcopy(r['conditions']),negative_boundary=r['negative_boundary'])
  check('bind',gate.bind_manifest(mp,pin),'BOUND_RESTRICTED_RESEARCH_ONLY')
  a,k=next((a,k) for a,k in gate.pairs if a[4]=='A02.COMPOSITION' and k[4]=='H03.01.01.R1.C01')
  x=req(a,k);original=gate.lookup(x)
  assert original['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY' and original['conditions']
  for mode in ('clear','append','replace','all_fields'):
   y=gate.lookup(x)
   if mode=='clear':y['conditions'].clear();altered=[]
   elif mode=='append':y['conditions'].append('ATTACK');altered=copy.deepcopy(y['conditions'])
   elif mode=='replace':y['conditions'][0]='ATTACK';altered=copy.deepcopy(y['conditions'])
   else:
    y['ref']['version']='ATTACK';y['consumer']['owner']='ATTACK';y['conditions'].clear();y['negative_boundary']='ATTACK';y['statement']='ATTACK';altered=[]
   check(mode+'.altered',gate.lookup(dict(x,conditions=altered))['status'],'HOLD_SCOPE')
   check(mode+'.original',gate.lookup(x),original)
  for a2,k2 in sorted(gate.pairs):
   if k2!=k or a2==a:continue
   z=req(a2,k2);y=gate.lookup(z);assert y['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY'
   expected=copy.deepcopy(y);y['conditions'].clear()
   check('second_consumer:'+a2[4],gate.lookup(z),expected)
   check('first_consumer:'+a2[4],gate.lookup(x),original)
  # Sweep every actual admitted pair, including all nested mutable DTO fields.
  def mutate(v):
   if isinstance(v,dict):
    for z in list(v.values()):mutate(z)
    v.clear()
   elif isinstance(v,list):
    for z in v:mutate(z)
    v.clear()
  for a2,k2 in sorted(gate.pairs):
   z=req(a2,k2);expected=gate.lookup(z);assert expected['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY'
   mutated=gate.lookup(z);mutate(mutated)
   check('dto:'+a2[4]+':'+k2[4],gate.lookup(z),expected)
   mutate(z)
   check('request:'+a2[4]+':'+k2[4],gate.lookup(req(a2,k2)),expected)
  m=gate.manifest();mutate(m)
  check('manifest_return',hashlib.sha256((json.dumps(gate.manifest(),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()).hexdigest(),pin)
  for z in gate.guard_edges:
   k2=key(z['source']);rr=ref(k2);v=gate.lineage(rr);expected=copy.deepcopy(v);mutate(v)
   check('lineage:'+k2[4]+':'+z['target']['ref']['stable_id'],gate.lineage(rr),expected)
   assert rr==ref(k2)
  check('rebind',gate.bind_manifest(mp,pin),'BOUND_RESTRICTED_RESEARCH_ONLY')
  check('rebind.original',gate.lookup(x),original)
  check('rebind.altered',gate.lookup(dict(x,conditions=[]))['status'],'HOLD_SCOPE')
  check('manifest_bytes',sha(mp),pin)
  save(H/'results.json',dict(status='AUTHOR_SCOPED_MUTABILITY_REGRESSION',cases=cases,total=len(cases),baseline_manifest_sha256=pin,scope='Ordinary request/response DTOs, not arbitrary private state or trusted importer mutation.'))
  print('DTO_CHECKS',len(cases))
 finally:im.close()
if __name__=='__main__':main()
