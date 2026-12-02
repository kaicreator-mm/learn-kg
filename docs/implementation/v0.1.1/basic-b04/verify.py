"""B04 actual consumer checks, particularly source-numbered homographs."""
import pathlib,sys,hashlib,json,sqlite3
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=root/'knowledge/v0.1.1/chinese-basic-b04/chinese.manifest.json';m=json.loads(p.read_text());k=(m['package_id'],m['version']);d=Importer(root,mode='research',catalog={k:ManifestPin(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())});r=d.run(k);c=d.connections[k]
assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
t=d.mapping['record_tables'];counts={kind:c.execute('select count(*) from '+t[kind]['table']).fetchone()[0] for kind in ('Lexeme','Sense','Reading','HanCharacter')};assert counts==dict(Lexeme=168,Sense=168,Reading=168,HanCharacter=172)
queries={}
for f,expected in [('过',{('H03.B04.L0347','guo4','动词'),('H03.B04.L0351','guo5','助词')}),('花',{('H03.B04.L0357','hua1','动词'),('H03.B04.L0358','hua1','名词')})]:
 rows=[]
 for id, in c.execute('select stable_id from '+t['Lexeme']['table']+' where lemma=? order by stable_id',(f,)):
  read=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(id+'.READ',)).fetchone()[0];pos,gloss=c.execute('select part_of_speech,gloss from '+t['Sense']['table']+' where stable_id=?',(id+'.SENSE',)).fetchone();rows.append(dict(id=id,reading=read,pos=pos,gloss=gloss))
 assert {(x['id'],x['reading'],x['pos']) for x in rows}==expected;queries[f]=rows
assert c.execute('select count(distinct lemma) from '+t['Lexeme']['table']).fetchone()==(166,)
d.close()
try:c.execute('select 1');raise AssertionError('connection not closed')
except sqlite3.ProgrammingError:pass
r['sql_checks']=dict(counts=counts,distinct_forms=166,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True,homograph_queries=queries);(pathlib.Path(__file__).parent/'import-results.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8');print(json.dumps(r['sql_checks'],ensure_ascii=False))
