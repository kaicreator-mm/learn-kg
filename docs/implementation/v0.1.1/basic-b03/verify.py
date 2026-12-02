"""Verify B03 using the existing research importer; no professional or official qualification."""
import pathlib,sys,hashlib,json,sqlite3
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=root/'knowledge/v0.1.1/chinese-basic-b03/chinese.manifest.json';m=json.loads(p.read_text());k=(m['package_id'],m['version']);d=Importer(root,mode='research',catalog={k:ManifestPin(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())});r=d.run(k);c=d.connections[k]
assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
t=d.mapping['record_tables'];counts={kind:c.execute('select count(*) from '+t[kind]['table']).fetchone()[0] for kind in ('Lexeme','Sense','Reading','HanCharacter')};assert counts==dict(Lexeme=207,Sense=207,Reading=207,HanCharacter=182)
examples=[]
for n in (4,108,111,124,218,261,265,287):
 id='H03.B03.L%04d'%n;lemma=c.execute('select lemma from '+t['Lexeme']['table']+' where stable_id=?',(id,)).fetchone();reading=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(id+'.READ',)).fetchone();sense=c.execute('select part_of_speech,gloss,negative_boundary from '+t['Sense']['table']+' where stable_id=?',(id+'.SENSE',)).fetchone();assert lemma and reading and sense;examples.append(dict(id=id,form=lemma[0],reading=reading[0],pos=sense[0],gloss=sense[1],boundary=sense[2]))
d.close()
try:c.execute('select 1');raise AssertionError('connection not closed')
except sqlite3.ProgrammingError:pass
r['sql_checks']=dict(counts=counts,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True,queries=examples);(pathlib.Path(__file__).parent/'import-results.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8');print(json.dumps(r['sql_checks'],ensure_ascii=False))
