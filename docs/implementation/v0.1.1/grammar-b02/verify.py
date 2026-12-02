"""Actual existing importer and representative source-selected construction queries."""
import pathlib,sys,hashlib,json,sqlite3
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=root/'knowledge/v0.1.1/chinese-grammar-b02/chinese.manifest.json';m=json.loads(p.read_text());k=(m['package_id'],m['version']);d=Importer(root,mode='research',catalog={k:ManifestPin(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())});r=d.run(k);c=d.connections[k]
assert c.execute('pragma integrity_check').fetchone()==('ok',);assert c.execute('pragma foreign_key_check').fetchall()==[];assert c.execute('pragma query_only').fetchone()==(1,)
t=d.mapping['record_tables']['Construction']['table'];assert c.execute('SELECT count(*) FROM '+t).fetchone()==(36,)
examples=[]
for id in ('G14','G18','G24','G30','G33','G36'):
 row=c.execute('SELECT pattern,meaning,negative_boundary FROM '+t+' WHERE stable_id=?',('H04.B02.'+id,)).fetchone();assert row and all(row);examples.append(dict(id=id,pattern=row[0],meaning=row[1],boundary=row[2]))
d.close()
try:c.execute('select 1');raise AssertionError('connection not closed')
except sqlite3.ProgrammingError:pass
r['sql_checks']=dict(construction_rows=36,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True,queries=examples);(pathlib.Path(__file__).parent/'import-results.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8');print(json.dumps(r['sql_checks'],ensure_ascii=False))
