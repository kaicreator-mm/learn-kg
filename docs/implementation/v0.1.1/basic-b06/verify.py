"""B06 actual consumer checks, exact source ordinals and selected contrasts."""
import pathlib,sys,hashlib,json,sqlite3
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=root/'knowledge/v0.1.1/chinese-basic-b06/chinese.manifest.json';m=json.loads(p.read_text());k=(m['package_id'],m['version']);d=Importer(root,mode='research',catalog={k:ManifestPin(str(p.relative_to(root)),hashlib.sha256(p.read_bytes()).hexdigest())});r=d.run(k);c=d.connections[k]
assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
t=d.mapping['record_tables'];counts={kind:c.execute('select count(*) from '+t[kind]['table']).fetchone()[0] for kind in ('Lexeme','Sense','Reading','HanCharacter')};assert counts==dict(Lexeme=305,Sense=305,Reading=305,HanCharacter=332)
queries={}
for ordinal,form,reading,pos in [(715,'借','jie4','动词'),(875,'为','wei4','介词'),(922,'一定','yi1 ding4','副词'),(930,'以为','yi3 wei2','动词'),(979,'只要','zhi3 yao4','连词'),(980,'只有','zhi3 you3','连词'),(992,'子','zi5','后缀')]:
 id='H03.B06.L%04d'%ordinal
 lm=c.execute('select lemma from '+t['Lexeme']['table']+' where stable_id=?',(id,)).fetchone();rd=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(id+'.READ',)).fetchone();sn=c.execute('select part_of_speech,gloss from '+t['Sense']['table']+' where stable_id=?',(id+'.SENSE',)).fetchone();assert lm==(form,) and rd==(reading,) and sn[0]==pos;queries[id]=dict(form=form,reading=reading,pos=pos,gloss=sn[1])
assert c.execute('select count(distinct lemma) from '+t['Lexeme']['table']).fetchone()==(305,)
d.close()
try:c.execute('select 1');raise AssertionError('connection not closed')
except sqlite3.ProgrammingError:pass
r['sql_checks']=dict(counts=counts,distinct_forms=305,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True,representative_queries=queries);(pathlib.Path(__file__).parent/'import-results.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8');print(json.dumps(r['sql_checks'],ensure_ascii=False))
