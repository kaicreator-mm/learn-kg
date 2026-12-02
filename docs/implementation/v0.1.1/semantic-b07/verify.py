"""Verify the standalone supplemental package and resolve reading variant targets against pinned earlier shards."""
import argparse,json,pathlib,sqlite3,sys,hashlib
import diagnose as dg
root=pathlib.Path(__file__).resolve().parents[4];sys.path.insert(0,str(root))
from tools.knowledge_import.importer import Importer,ManifestPin
p=argparse.ArgumentParser();p.add_argument('--local',type=pathlib.Path,required=True);a=p.parse_args()
m=root/'knowledge/v0.1.1/chinese-semantic-b07/chinese.manifest.json';meta=json.loads(m.read_text());key=(meta['package_id'],meta['version']);d=Importer(root,mode='research',catalog={key:ManifestPin(str(m.relative_to(root)),dg.sha(m))});result=d.run(key);c=d.connections[key];t=d.mapping['record_tables'];assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
counts={k:c.execute('select count(*) from '+t[k]['table']).fetchone()[0] for k in ('Lexeme','Sense','Reading','HanCharacter')};assert counts==dict(Lexeme=83,Sense=83,Reading=87,HanCharacter=101)
rs=json.loads((a.local/'source-links.json').read_text());summary=json.loads((pathlib.Path(__file__).parent/'build-results.json').read_text());assert dg.sha(a.local/'source-links.json')==summary['source_links_sha256'];assert dg.sha(a.local/'remaining-pos-review.json')==summary['remaining_review_sha256'];cat=dg.load();checks=[]
for x in rs:
 if x['status']=='SUPPLEMENTAL_SENSE_CANDIDATE':
  id=x['candidate_id'];row=c.execute('select lemma from '+t['Lexeme']['table']+' where stable_id=?',(id,)).fetchone();sense=c.execute('select part_of_speech,gloss from '+t['Sense']['table']+' where stable_id=?',(id+'.SENSE',)).fetchone();reading=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(id+'.READ',)).fetchone();assert row and sense and reading;checks.append(dict(id=id,ordinal=x['ordinal'],form=row[0],pos=sense[0],reading=reading[0]))
assert len(checks)==83
variants=[]
for x in rs:
 if x['status']=='READING_VARIANT_CANDIDATE':
  rr=x['target'];prior=cat[(rr['version'],rr['stable_id'])];assert x['old_reading'] in prior['readings'];new=c.execute('select notation from '+t['Reading']['table']+' where stable_id=?',(x['reading_id'],)).fetchone();assert new and new[0] not in prior['readings'];variants.append(dict(form=prior['lexeme']['lemma'],old_reading=x['old_reading'],new_reading=new[0],target_id=rr['stable_id'],link_scope='RESEARCH_SIDECAR_NOT_INTEGRATED_CANONICAL_REF'))
assert len(variants)==4
expected={583:('得','de2'),587:('得','dei3'),678:('还','huan2'),968:('长','zhang3'),975:('只','zhi3')}
for n,(form,reading) in expected.items():assert any(x['ordinal']==n and x['form']==form and x['reading']==reading for x in checks)
assert len(json.loads((a.local/'remaining-pos-review.json').read_text()))==21
d.close()
try:c.execute('select 1');raise AssertionError('not closed')
except sqlite3.ProgrammingError:pass
result['sql_checks']=dict(counts=counts,exact_supplemental_queries=len(checks),selected_queries=[x for x in checks if x['ordinal'] in expected],variant_target_resolutions=variants,remaining_pos_review_rows=21,integrity='ok',foreign_keys='ok',query_only=1,connection_closed=True);dg.dump(pathlib.Path(__file__).parent/'import-results.json',result);print(json.dumps(result['sql_checks'],ensure_ascii=False))
