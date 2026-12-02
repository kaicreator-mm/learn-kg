"""Actual B10 importer, SQL, exact-reference and source-evidence verification."""
import argparse,collections,hashlib,json,pathlib,sqlite3,sys
D=pathlib.Path(__file__).resolve().parent;ROOT=D.parents[3];sys.path.insert(0,str(ROOT));from tools.knowledge_import.importer import Importer,ManifestPin
V='0.1.1-hsk-integrated-b10';B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10';B08=ROOT/'knowledge/v0.1.1/chinese-integrated-b08'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def target(idx,r,kind=None):
 assert set(r)=={'package_id','version','kind','owner','stable_id'} and r['package_id']=='chinese' and r['version']==V
 if kind:assert r['kind']==kind
 x=idx[(r['kind'],r['stable_id'])];assert x['owner']==r['owner'];return x
def pointer(x,p):
 for k in p[1:].split('/'):
  if not k:continue
  k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
sources={}
def ev(e,phrase=None):
 p=e['source'];k=(p['source_path'],p['source_sha256'])
 if k not in sources:
  q=ROOT/p['source_path'];assert q.is_file() and sha(q)==p['source_sha256'];sources[k]=json.loads(q.read_text())
 x=pointer(sources[k],p['json_pointer']);assert isinstance(x,dict) and x.get('example')==e['text']
 if phrase:assert phrase in e['text'],(phrase,e['text'])
def main():
 m=B10/'chinese.manifest.json';key=('chinese',V);d=Importer(ROOT,mode='research',catalog={key:ManifestPin(str(m.relative_to(ROOT)),sha(m))});result=d.run(key);c=d.connections[key];t=d.mapping['record_tables'];assert c.execute('pragma integrity_check').fetchone()==('ok',) and c.execute('pragma foreign_key_check').fetchall()==[] and c.execute('pragma query_only').fetchone()==(1,)
 counts={k:c.execute('select count(*) from '+t[k]['table']).fetchone()[0] for k in ('Requirement','Topic','Claim','HanCharacter','Lexeme','Reading','Sense','Construction')};assert counts=={'Requirement':16,'Topic':16,'Claim':2121,'HanCharacter':656,'Lexeme':1082,'Reading':1086,'Sense':1086,'Construction':72}
 rows=[]
 for f in json.loads(m.read_text())['files']:
  if f['format']=='JSONL_RECORDS':rows+=list(map(json.loads,(B10/f['path']).read_text().splitlines()))
 idx={(x['kind'],x['stable_id']):x for x in rows};assert len(idx)==6135
 z=idx[('Sense','H03.B10.SENSE.ZUO.TRANSPORT')];k=idx[('Sense','H03.B10.SENSE.KAN.VIEWING')];assert z['lexeme_ref']['stable_id']=='H03.B03.L0298' and k['lexeme_ref']['stable_id']=='H03.CORE.L006'
 assert idx[('Sense','H03.B03.L0298.SENSE')]['gloss']=='使身体处于坐姿' and idx[('Sense','H03.CORE.L006.SENSE')]['gloss']=='阅读文字材料'
 address=idx[('Lexeme','H03.B10.L.ADDRESS')];assert address['status']=='HOLD' and not any(x['kind']=='Sense' and x['lexeme_ref']['stable_id']==address['stable_id'] for x in rows)
 assert idx[('Reading','H03.B10.L.ADDRESS.READ')]['notation']=='di4 zhi3' and idx[('Reading','H03.B10.L.ADDRESS.READ')]['status']=='HOLD'
 assert idx[('HanCharacter','H02.B10.U5740')]['character']=='址' and idx[('HanCharacter','H02.B10.U5740')]['codepoint']=='U+5740'
 # Confirm the new candidates through the actual imported SQL tables, not only source JSON.
 st=t['Sense']['table'];lt=t['Lexeme']['table'];rt=t['Reading']['table'];ht=t['HanCharacter']['table']
 for sid,gloss in [('H03.B10.SENSE.ZUO.TRANSPORT','乘坐交通工具出行'),('H03.B10.SENSE.KAN.VIEWING','用视觉观看电视节目或影片等内容'),('H03.B03.L0298.SENSE','使身体处于坐姿'),('H03.CORE.L006.SENSE','阅读文字材料')]:
  assert c.execute('select gloss from '+st+' where stable_id=?',(sid,)).fetchone()==(gloss,)
 assert c.execute('select lemma from '+lt+' where stable_id=?',('H03.B10.L.ADDRESS',)).fetchone()==('地址',)
 assert c.execute('select notation from '+rt+' where stable_id=?',('H03.B10.L.ADDRESS.READ',)).fetchone()==('di4 zhi3',)
 assert c.execute('select character,codepoint from '+ht+' where stable_id=?',('H02.B10.U5740',)).fetchone()==('址','U+5740')
 assert c.execute('select count(*) from '+st+' where stable_id like ?',( 'H03.B10.L.ADDRESS%',)).fetchone()==(0,)
 sem=json.loads((D/'semantic-relations.json').read_text());col=json.loads((D/'collocations.json').read_text());lex=json.loads((D/'lexicalized-expressions.json').read_text());pending=json.loads((D/'pending-collocations.json').read_text())
 assert len(sem['relations'])==25 and sem['version']==V and sem['manifest_sha256']==sha(m)
 for x in sem['relations']:
  target(idx,x['left_ref'],'Sense');target(idx,x['right_ref'],'Sense')
  for e in x['source_examples']:ev(e)
 assert len(col['collocations'])==26 and col['counts']['project_example_attestations']==86
 for x in col['collocations']:
  assert len(x['components'])==2
  for comp in x['components']:
   target(idx,comp['lexeme_ref'],'Lexeme');target(idx,comp['sense_ref'],'Sense')
  for e in x['examples']:ev(e,x['phrase'])
 byphrase={x['phrase']:x for x in col['collocations']}
 for phrase,sid in [('坐车','H03.B10.SENSE.ZUO.TRANSPORT'),('坐地铁','H03.B10.SENSE.ZUO.TRANSPORT'),('看电视','H03.B10.SENSE.KAN.VIEWING'),('看电影','H03.B10.SENSE.KAN.VIEWING')]:assert byphrase[phrase]['components'][0]['sense_ref']['stable_id']==sid
 assert len(lex['expressions'])==4
 for x in lex['expressions']:
  target(idx,x['lexeme_ref'],'Lexeme');target(idx,x['sense_ref'],'Sense');assert x['decomposition_allowed'] is False
  for e in x['examples']:ev(e,x['form'])
 assert {x['form'] for x in lex['expressions']}=={'打电话','睡觉','上班','开车'}
 assert pending['pending'][0]['phrase']=='告诉我地址' and pending['pending'][0]['status']=='HOLD_PENDING_POS_AND_SENSE'
 for r in pending['pending'][0]['components']:target(idx,r['lexeme_ref'],'Lexeme')
 for e in pending['pending'][0]['evidence']:ev(e,'告诉我地址')
 d.close()
 try:c.execute('select 1');raise AssertionError('connection not closed')
 except sqlite3.ProgrammingError:pass
 evidence=[e for x in sem['relations'] for e in x['source_examples']]+[e for x in col['collocations'] for e in x['examples']]+[e for x in lex['expressions'] for e in x['examples']]+pending['pending'][0]['evidence']
 out={'status':'B10_ACTUAL_IMPORT_AND_SOURCE_VERIFIED_CANDIDATE','package_records':len(rows),'counts':counts,'typed_refs':result['packages'][0]['typed_refs'],'new_senses':2,'new_lexeme':1,'new_reading':1,'new_han_character':1,'address_sense_created':False,'address_hold':'source POS undefined','semantic_relation_candidates':len(sem['relations']),'collocation_candidates':len(col['collocations']),'new_collocations':4,'collocation_example_attestations':col['counts']['project_example_attestations'],'lexicalized_whole_expressions':len(lex['expressions']),'pending_collocations':1,'typed_sidecar_refs_resolved':25*2+26*4+4*2+2,'source_evidence_records_verified':len(evidence),'distinct_source_files_verified':len(sources),'distinct_source_pointers':len({(e['source']['source_path'],e['source']['json_pointer']) for e in evidence}),'distinct_example_texts':len({e['text'] for e in evidence}),'actual_sql_queries':7,'sqlite_integrity':'ok','foreign_keys':'ok','query_only':1,'connection_closed':True,'rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD'}
 (D/'verify-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
