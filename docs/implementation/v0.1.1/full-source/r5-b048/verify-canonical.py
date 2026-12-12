"""Fresh-directory actual importer verification using preserved exact catalog and schema."""
import pathlib,sys,hashlib,json
P=pathlib.Path;root=P(sys.argv[1]).resolve()
d=json.loads((root/'import-catalog.json').read_text());sys.path.insert(0,str(root))
from tools.knowledge_import import importer as imp
imp.DB01=root/d['schema_dir'];imp.IF01=root/d['interface']
catalog={(r['package_id'],r['version']):imp.ManifestPin(r['path'],r['sha256']) for r in d['catalog']}
key=tuple(d['target']);assert len(catalog)==19 and d['expected_records']==53808
im=imp.Importer(root,mode='research',catalog=catalog)
try:
 im.run(key);db=im.connections[key];assert db.execute('select count(*) from local_registry').fetchone()==(53808,)
 for c in im.connections.values():
  assert c.execute('pragma integrity_check').fetchone()==('ok',)
  assert not c.execute('pragma foreign_key_check').fetchall()
  assert c.execute('pragma query_only').fetchone()==(1,)
 # Canonical package itself is still research-only.
 m=json.loads((root/catalog[key].path).read_text());assert m['rights']=='HOLD' and m['status']=='CANDIDATE'
 counts=dict(db.execute('select status,count(*) from local_registry group by status'))
 print(json.dumps({'status':'PASS_FRESH_CANONICAL_IMPORT','records':53808,'record_status_counts':counts,'packages':len(catalog),'source_paths':d['source_paths'],'sqlite_integrity':'ok','foreign_keys':'PASS','query_only':True,'rights':'HOLD','qualification':'RESEARCH_ONLY'},ensure_ascii=False,indent=2))
finally:im.close()
