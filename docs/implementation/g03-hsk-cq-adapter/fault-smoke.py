"""Representative real trust/IO/late failures; no new exhaustive fault matrix."""
import json,sys,hashlib,copy,shutil,tempfile,sqlite3
from pathlib import Path
from adapter import evaluate,canon
from broker import Broker,R
H=Path(__file__).resolve().parent;S=Path(sys.argv[1]);b=json.loads((S/'bindings.json').read_text())
fs={z['id']:z for z in json.loads((S/'fixtures.json').read_text())}
ex={z['id']:z['output'] for z in json.loads((S/'expected.json').read_text())}
rows=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(id,factory,obs=None):
 ps=[]
 def make():
  p=factory();ps.append(p);return p
 q=copy.deepcopy(fs[id]['request']);a=evaluate(q,make);assert a==ex[id] and a['result'] is None and not a['effects']
 assert q==fs[id]['request'];r=dict(id=id,actual_status=a['status'],reason=a['reason'],closed=sum(p.closed for p in ps),observed=obs if obs is not None else [])
 rows.append(r);print('ACTUAL FAULT',id,a['reason'],flush=True);return ps
with tempfile.TemporaryDirectory(prefix='learn102-fault-') as name:
 T=Path(name)
 run('CQ09.common.missing_selection',lambda:Broker(S/'bindings.json',selection_path=T/'missing.json'))
 bad=T/'changed.json';bad.write_bytes((R/b['selection']['path']).read_bytes()+b' ')
 run('CQ09.common.tampered_selection',lambda:Broker(S/'bindings.json',selection_path=bad))
 # Copy the bound source snapshot only, never modify original files.
 root=T/'copy';paths=set(b['source_pins'])|{b['selection']['path']}|{z['receipt_path'] for z in b['owners'].values()}
 for name in sorted(paths):
  src=R/name;dst=root/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
 receipt=next(iter(b['owners'].values()))['receipt_path'];p=root/receipt;old=p.read_bytes();p.write_bytes(old+b' ')
 run('CQ09.common.stale_receipt',lambda:Broker(S/'bindings.json',root=root));p.write_bytes(old)
 path='knowledge/v0.1.0/learning-process-cumulative-r4/learning-process.manifest.json';p=root/path;old=p.read_bytes();p.unlink()
 a=run('25.CONFIRM.fault_MISSING_MANIFEST',lambda:Broker(S/'bindings.json',root=root));assert a[0].closed==1
 p.write_bytes(old+b' ')
 a=run('25.CONFIRM.fault_WRONG_MANIFEST_DIGEST',lambda:Broker(S/'bindings.json',root=root));assert a[0].closed==1
 p.write_bytes(old)
 # Actual first SQL denial after full import; actual completed task+flow reads before last failure.
 for name,phase in [('LATE_SQL','SQL'),('LATE_BEFORE_COMMIT','BEFORE_RETURN')]:
  conns=[];observed=[]
  def hook(stage,im):
   if stage!=phase:return
   conns.extend(im.connections.values());observed.append(dict(phase=stage,connections=len(conns)))
   if stage=='SQL':
    def deny(action,*args):
     if action==sqlite3.SQLITE_SELECT:observed.append(dict(actual_sql_authorizer='DENY_SELECT'));return sqlite3.SQLITE_DENY
     return sqlite3.SQLITE_OK
    for c in conns:c.set_authorizer(deny)
   else:raise OSError('injected before result publication')
  a=run('25.CONFIRM.fault_'+name,lambda:Broker(S/'bindings.json',hook=hook),observed)
  assert len(conns)==18 and a[0].closed==1
  for c in conns:
   try:c.execute('SELECT 1');raise AssertionError('not closed')
   except sqlite3.ProgrammingError:pass
  if phase=='SQL':assert any('actual_sql_authorizer'in z for z in observed)
  else:assert any(z['call']=='READ' and z['ref']['stable_id']=='P06.FLOW' for z in a[0].events)
  observed.append(dict(closed_connections=len(conns)))
 # All original source bytes still match the bound source snapshot.
 assert all(sha(R/p)==h for p,h in b['source_pins'].items())
out=dict(status='AUTHOR_REPRESENTATIVE_FAULT_SMOKE_NOT_INDEPENDENT',cases=rows,matched=len(rows),full_cq_lc='NOT_GRANTED')
(H/'fault-smoke-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('FAULT SMOKE',len(rows),flush=True)
