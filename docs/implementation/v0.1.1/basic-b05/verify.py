"""B05 actual consumer checks, with exact ordinal identity and source diagnostics."""
import pathlib,sys,hashlib,json,sqlite3
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=root/'knowledge/v0.1.1/chinese-basic-b05/chinese.manifest.json';m=json.loads(p.read_text());k=(m['package_id'],m['version']);d=Importer(root,mode='research',catalog={k:ManifestPin(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())});r=d.run(k);c=d.connections[k]
assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
t=d.mapping['record_tables'];counts={kind:c.execute('select count(*) from '+t[kind]['table']).fetchone()[0] for kind in ('Lexeme','Sense','Reading','HanCharacter')};assert counts==dict(Lexeme=160,Sense=160,Reading=160,HanCharacter=203)
queries={}
for ordinal,form,reading,pos in [(506,'把','ba3','介词'),(519,'被','bei4','介词'),(527,'遍','bian4','量词'),(538,'不但','bu4 dan4','连词'),(551,'差','cha4','形容词'),(586,'的话','de5 hua4','助词'),(654,'关系','guan1 xi4','名词')]:
 id='H03.B05.L%04d'%ordinal
 lm=c.execute('select lemma from '+t['Lexeme']['table']+' where stable_id=?',(id,)).fetchone();rd=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(id+'.READ',)).fetchone();sn=c.execute('select part_of_speech,gloss from '+t['Sense']['table']+' where stable_id=?',(id+'.SENSE',)).fetchone();assert lm==(form,) and rd==(reading,) and sn[0]==pos;queries[id]=dict(form=form,reading=reading,pos=pos,gloss=sn[1])
assert c.execute('select count(distinct lemma) from '+t['Lexeme']['table']).fetchone()==(160,)
d.close()
try:c.execute('select 1');raise AssertionError('connection not closed')
except sqlite3.ProgrammingError:pass
r['sql_checks']=dict(counts=counts,distinct_forms=160,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True,representative_queries=queries);(pathlib.Path(__file__).parent/'import-results.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8');print(json.dumps(r['sql_checks'],ensure_ascii=False))
