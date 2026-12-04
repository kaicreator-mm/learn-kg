#!/usr/bin/env python3
"""Integrated GF0014 source-candidate consumer; no canonical promotion."""
import argparse, pathlib, sqlite3, hashlib, json, collections
PINS={
 's1-source.json':'a7f071dfa5a06ea16ccaa3032ab302dae7c715f2',
 's2-source.json':'2f3945e7aa4119d09eab47b61f68da097fe5fb13',
 's3-source.json':'b69a17386aaee034d3e99a4c08ea798e17e0005a',
 's4-source.json':'b4360df5fa85999dfd8dac80ae055fff4e5884d0',
 's5-semantics.json':'7e181e8fd997b8f725f648d419210597d6f2f996',
 's6b3-first.txt':'f4272838d1690afaaf5c1fabb9ffdb96d668d9ae',
 's6b3-tail.txt':'8a0d9ed45398319f6d50a510392a330290a90405',
 's7-verification.json':'16965167a4dde6615e64cd5c4a9be9ee59d936b4',
 's7-glyph-verification.json':'f6ec18c600025fab9e892588de08be2a7d199523'
}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-dir',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 inputs={}
 for n,h in PINS.items():
  b=(a.source_dir/('b21e-r4b-gf0014-'+n)).read_bytes();assert blob(b)==h,n;inputs[n]=b
 ds=[json.loads(inputs[f's{i}-source.json']) for i in range(1,5)]
 sem=json.loads(inputs['s5-semantics.json']);gl=json.loads(inputs['s7-glyph-verification.json']);sv=json.loads(inputs['s7-verification.json'])
 example=(inputs['s6b3-first.txt']+inputs['s6b3-tail.txt']).decode().split()
 assert len(example)==514 and gl['assets']==514
 def merge(k):
  v=[r for d in ds for r in d.get(k,[])];assert len(v)==len({r['serial'] for r in v}),k;return {r['serial']:r for r in v}
 comp=merge('components');freq=merge('appendixA');strokes=merge('appendixB');common=merge('common_character_components')
 assert set(comp)==set(freq)==set(strokes)==set(range(1,515)) and len(common)==311
 groups=collections.defaultdict(list)
 for s,r in sorted(comp.items()):groups[r['group']].append(s)
 assert set(groups)==set(range(1,442))
 priority={37,93,102,121,124,133,141,156,161,167,171,182,209,218,229,238,243,259,273,278,281,294,296,325,329,334,339,346,347,357,362,364,366,375,376,382,398,406,409,412,414,430,431,443,451,454,466,473,481,485,487,489,505,512,514}
 rows=[];edges=[]
 for s,r in sorted(comp.items()):
  page,row=(10,s) if s<=36 else (11+(s-37)//37,1+(s-37)%37)
  assert page==r.get('pdf_page',page)
  g=r['group'];primary=groups[g][0]
  rows.append(dict(serial=s,group=g,name=r['name'],primary_serial=primary,role='PRIMARY' if s==primary else 'VARIANT',common_character_member=s in common,pdf_page=page,table_row=row,glyph_asset=f'glyph/{s:03d}.png',glyph_low_contrast=s in gl['low_contrast_serials'],frequency=freq[s],stroke_index=strokes[s],qualification='SOURCE_CANDIDATE_NOT_CANONICAL',review_priority=s in priority))
  txt=example[s-1];assert len(txt)==len(set(txt))
  for i,ch in enumerate(txt,1):edges.append(dict(serial=s,character=ch,source_order=i,pdf_page=page,table_row=row,qualification='SOURCE_CANDIDATE_NOT_DECOMPOSITION',review_priority=s in priority))
 assert len(edges)==1488
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('''
 CREATE TABLE grp(id INTEGER PRIMARY KEY);
 CREATE TABLE comp(serial INTEGER PRIMARY KEY,group_id INTEGER REFERENCES grp(id),primary_serial INTEGER REFERENCES comp(serial) DEFERRABLE INITIALLY DEFERRED,name TEXT,page INTEGER,row_no INTEGER,stroke_count INTEGER,character_count INTEGER,occurrence_count INTEGER,common_member INTEGER,payload TEXT,UNIQUE(page,row_no));
 CREATE TABLE example(serial INTEGER REFERENCES comp(serial),glyph TEXT,ord INTEGER,PRIMARY KEY(serial,glyph),UNIQUE(serial,ord));
 CREATE TABLE rule(id TEXT PRIMARY KEY,payload TEXT);
 CREATE TABLE reference(id TEXT PRIMARY KEY,payload TEXT);
 CREATE TABLE term(id TEXT PRIMARY KEY,reference_id TEXT REFERENCES reference(id),payload TEXT);
 CREATE TABLE note(id INTEGER PRIMARY KEY,serial INTEGER REFERENCES comp(serial),primary_serial INTEGER REFERENCES comp(serial),payload TEXT);
 ''')
 c.executemany('INSERT INTO grp VALUES(?)',[(i,) for i in sorted(groups)])
 c.executemany('INSERT INTO comp VALUES(?,?,?,?,?,?,?,?,?,?,?)',[(r['serial'],r['group'],r['primary_serial'],r['name'],r['pdf_page'],r['table_row'],r['stroke_index']['stroke_count'],r['frequency']['character_count'],r['frequency']['occurrence_count'],int(r['common_character_member']),js(r)) for r in rows])
 c.executemany('INSERT INTO example VALUES(?,?,?)',[(r['serial'],r['character'],r['source_order']) for r in edges])
 c.executemany('INSERT INTO rule VALUES(?,?)',[(r['id'],js(r)) for r in sem['rules']])
 c.executemany('INSERT INTO reference VALUES(?,?)',[(r['id'],js(r)) for r in sem['references']])
 c.executemany('INSERT INTO term VALUES(?,?,?)',[(r['id'],r['reference'],js(r)) for r in sem['terms']])
 notes=ds[-1]['common_table_notes'];c.executemany('INSERT INTO note VALUES(?,?,?,?)',[(r['note'],r['serial'],r['primary_serial'],js(r)) for r in notes]);c.commit()
 assert not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM comp WHERE serial=primary_serial').fetchone()==(441,)
 assert c.execute('SELECT count(*) FROM comp WHERE common_member=1').fetchone()==(311,)
 assert c.execute('SELECT count(*) FROM note n JOIN comp a ON n.serial=a.serial JOIN comp b ON n.primary_serial=b.serial WHERE a.group_id=b.group_id').fetchone()==(6,)
 assert c.execute('SELECT character_count,occurrence_count FROM comp WHERE serial=200').fetchone()==(516,581)
 assert c.execute('SELECT serial FROM comp WHERE primary_serial=69 ORDER BY serial').fetchall()==[(69,),(70,),(71,),(72,)]
 assert c.execute('SELECT count(*) FROM rule').fetchone()==(42,)
 witnesses={}
 for ch in ('国','明','睛','请','A'):
  witnesses[ch]=[dict(serial=s,name=n,stroke_count=k,primary_serial=m) for s,n,k,m in c.execute('SELECT comp.serial,name,stroke_count,primary_serial FROM example JOIN comp USING(serial) WHERE glyph=? ORDER BY comp.serial',(ch,))]
  assert {r['serial'] for r in witnesses[ch]}=={r['serial'] for r in edges if r['character']==ch}
 assert witnesses['明'] and witnesses['睛'] and not witnesses['A']
 c.close()
 a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('component-view.jsonl',rows),('example-view.jsonl',edges),('rule-view.jsonl',sem['rules']),('term-view.jsonl',sem['terms']),('reference-view.jsonl',sem['references']),('variant-note-view.jsonl',notes)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_S8_INTEGRATED_SOURCE_CANDIDATE_CONSUMER',inputs=PINS,components=514,groups=441,common_members=311,example_edges=len(edges),rules=42,terms=10,references=5,notes=6,glyph_assets=gl['assets'],hsk_observation_receipt={'whole_hsk_token_matches':sv['whole_hsk_token_matches'],'qualification':'INHERITED_SEPARATE_S7_WITNESS_NOT_REIMPORTED'},priority_review_rows=len(priority),witnesses=witnesses,files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Source candidate view only. S7 HSK observations and glyph PNGs are linked by inherited receipts, not loaded in this consumer. Independent visual and semantic qualification pending; no canonical claims.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
