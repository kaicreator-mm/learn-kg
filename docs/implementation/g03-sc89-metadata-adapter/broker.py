"""Actual pinned importer + narrow parameterized SQL projection broker.
Same-owner cooperative testability; no normative fields exposed through port."""
import copy,json,hashlib,sys
from pathlib import Path
from adapter import BINDING,dig,eq
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
class Broker:
 def __init__(self,path):
  assert sha(Path(path))=='7f78e867f84d254240aaee4adf5098cdf535bd3fad8235811a18da97cba1447a'
  b=load(Path(path));assert dig(b)==BINDING
  pins={}
  def verify(x):
   if type(x)is dict:
    if 'path'in x and 'sha256'in x:
     p=x['path'];assert pins.setdefault(p,sha(R/p))==x['sha256']
    for v in x.values():verify(v)
   elif type(x)is list:
    for v in x:verify(v)
  verify(b)
  for id,z in b['records'].items():
   row=json.loads((R/z['shard']['path']).read_text().splitlines()[z['line_index']])
   assert row['stable_id']==id and dig(row)==z['raw_sha256']
  for id,z in b['receipts'].items():
   r=load(R/z['file']['path']);assert all(r[k]==z[k] for k in ('receipt_id','content_digest','version'))
   assert eq(r['input'],[i['tuple'] for i in z['inputs']])
  selection=load(D/'g03-hsk-contract-migration/selection.json')
  cat={(z['package'][0],z['package'][1]):ManifestPin(z['manifest']['path'],z['manifest']['sha256']) for z in selection['catalog']}
  ep=selection['extension'];im=Importer(R,mode='research',catalog=cat,extension=ManifestPin(ep['path'],ep['sha256']))
  self.im=im
  try:
   root=('learning-process','0.1.0-process-candidate-4');im.run(root)
   for id,z in b['edges'].items():
    a=load_record(im,z['origin']);t=load_record(im,z['target']);assert dig(a)==z['origin_sql_sha256'] and dig(t)==z['target_sql_sha256']
    key,index=z['pointer'].strip('/').split('/');assert eq(a[key][int(index)],z['target'])
   self.projections=copy.deepcopy(b['projections'])
   for id,z in self.projections.items():assert eq(self.project(id),z['value'])
   assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(r[2] for r in c.execute('PRAGMA database_list')) for c in im.connections.values())
  except Exception:im.close();raise
  self.binding=copy.deepcopy(b);self.observed=BINDING;self.log=[];self.sql=[];self.verified_file_count=len(pins)
  for k,c in im.connections.items():c.set_trace_callback(lambda q,k=k:self.sql.append((k,q)))
 def binding_digest(self):return self.observed
 def call(self,op):
  t=dict(event='CALL',operation=op);self.log.append(t);return copy.deepcopy(t)
 def project(self,id):
  z=self.projections[id];r=z['ref'];k=(r['package_id'],r['version']);m=self.im.mapping['record_tables'][r['kind']]
  cols=z['fields'];assert all(c=='status' or c in m['fields'] for c in cols)
  if 'status' in cols:
   q='SELECT '+','.join('r.status' if c=='status' else 't."'+c+'"' for c in cols)+' FROM local_registry r JOIN "'+m['table']+'" t USING(package_id,version,stable_id,kind,owner) WHERE r.package_id=? AND r.version=? AND r.stable_id=? AND r.kind=? AND r.owner=?'
  else:q='SELECT '+','.join('"'+c+'"' for c in cols)+' FROM "'+m['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?'
  row=self.im.connections[k].execute(q,(*k,r['stable_id'],r['kind'],r['owner'])).fetchone();assert row is not None
  value={c:json.loads(v) if c!='status' and m['fields'][c]['encoding']=='CANONICAL_JSON' else v for c,v in zip(cols,row)};assert dig(value)==z['sha256']
  return value
 def read(self,id):
  z=self.projections[id];value=self.project(id);t=dict(event='READ',ref=copy.deepcopy(z['ref']),role=z['role'],fields=copy.deepcopy(z['fields']),projection_sha256=dig(value));self.log.append(t);return value,copy.deepcopy(t)
 def close(self):self.im.close()
