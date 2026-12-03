#!/usr/bin/env python3
"""Build versioned GF0014 source records from visually transcribed batches. SQLite is only a derived witness."""
import argparse, pathlib, hashlib, json, sqlite3, collections
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','input','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();d=json.loads(a.input.read_text());assert sha(a.pdf.read_bytes())==d['source']['sha256'];assert a.pdf.stat().st_size==d['source']['bytes']
 rs=[];serial=0
 for page,xs,ys in d['page_grid']['pages']:
  assert len(xs)==6 and sorted(xs)==xs and sorted(ys)==ys
  start=1 if page==10 else 0
  for i in range(start,len(ys)-1):
   serial+=1
   rs.append(dict(id=f"GF0014-2009:C{serial:03d}",serial=serial,pdf_page=page,table_row=i-start+1,rect_pt=[xs[0]/2,ys[i]/2,xs[-1]/2,ys[i+1]/2],glyph_rect_pt=[xs[0]/2,ys[i]/2,xs[1]/2,ys[i+1]/2],status="ROW_ORDER_LOCATOR_NOT_TRANSCRIBED"))
 assert serial==514
 facts={x['serial']:x for x in d['components']};assert set(facts)==set(range(1,74))
 for r in rs:
  if r['serial'] in facts:r.update(facts[r['serial']]);r['status']='VISUAL_NAME_GROUP_SELECTED_EXAMPLES_CANDIDATE'
 groups=collections.defaultdict(list)
 for v in facts.values():groups[v['group']].append(v['serial'])
 assert set(groups)==set(range(1,62))
 assert len(d['common_character_components'])==len({r['serial'] for r in d['common_character_components']})
 assert all(r['serial'] in facts for r in d['common_character_components'])
 for k in ('appendixA','appendixB'):
  assert len(d[k])==len({r['serial'] for r in d[k]});assert all(1<=r['serial']<=514 for r in d[k])
 assert all(0<r['character_count']<=r['occurrence_count'] for r in d['appendixA'])
 assert all(1<=r['stroke_count']<=3 for r in d['appendixB'])
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE locator(serial INTEGER PRIMARY KEY,page INTEGER,row INTEGER,status TEXT);CREATE TABLE component(serial INTEGER PRIMARY KEY REFERENCES locator(serial),group_id INTEGER,name TEXT);CREATE TABLE common(serial INTEGER PRIMARY KEY REFERENCES component(serial),page INTEGER,row INTEGER);CREATE TABLE freq(serial INTEGER PRIMARY KEY REFERENCES locator(serial),chars INTEGER,occ INTEGER);CREATE TABLE stroke(serial INTEGER PRIMARY KEY REFERENCES locator(serial),n INTEGER);')
 c.executemany('INSERT INTO locator VALUES(?,?,?,?)',[(r['serial'],r['pdf_page'],r['table_row'],r['status']) for r in rs])
 c.executemany('INSERT INTO component VALUES(?,?,?)',[(r['serial'],r['group'],r['name']) for r in facts.values()])
 c.executemany('INSERT INTO common VALUES(?,?,?)',[(r['serial'],r['pdf_page'],r['row']) for r in d['common_character_components']])
 c.executemany('INSERT INTO freq VALUES(?,?,?)',[(r['serial'],r['character_count'],r['occurrence_count']) for r in d['appendixA']])
 c.executemany('INSERT INTO stroke VALUES(?,?)',[(r['serial'],r['stroke_count']) for r in d['appendixB']]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT serial FROM component WHERE group_id=60 ORDER BY serial').fetchall()==[(69,),(70,),(71,),(72,)]
 assert c.execute('SELECT chars,occ FROM freq WHERE serial=200').fetchone()==(516,581)
 assert c.execute('SELECT n FROM stroke WHERE serial=69').fetchone()==(2,)
 assert c.execute('SELECT count(*) FROM locator WHERE status=?',('ROW_ORDER_LOCATOR_NOT_TRANSCRIBED',)).fetchone()==(441,)
 assert c.execute('SELECT count(*) FROM common JOIN component USING(serial)').fetchone()==(len(d['common_character_components']),)
 cross=c.execute('SELECT count(*) FROM freq JOIN stroke USING(serial)').fetchone()[0]
 c.close()
 a.out.mkdir(parents=True,exist_ok=True)
 def write(name,records):
  b=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in records).encode();(a.out/name).write_bytes(b);return {'rows':len(records),'sha256':sha(b)}
 manifest={name:write(name,records) for name,records in [('component-locators.jsonl',rs),('groups-partial.jsonl',[dict(group=k,serials=v,status='PARTIAL_SOURCE_TRANSCRIPTION') for k,v in sorted(groups.items())]),('common-memberships-partial.jsonl',d['common_character_components']),('frequency-partial.jsonl',d['appendixA']),('stroke-index-partial.jsonl',d['appendixB'])]}
 receipt={'status':'ACTUAL_PARTIAL_SOURCE_KNOWLEDGE_AND_SQLITE_WITNESS','source_sha256':d['source']['sha256'],'source_pages_indexed':d['source']['pages'],'main_rows_located':len(rs),'names_groups_transcribed':len(facts),'groups_touched':len(groups),'common_memberships':len(d['common_character_components']),'appendixA_rows':len(d['appendixA']),'appendixB_rows':len(d['appendixB']),'appendixA_B_join':cross,'manifest':manifest,'sqlite':{'fk_violations':0,'integrity':'ok','query_only':True,'connections_closed':True,'group_60_lookup':'PASS','frequency_lookup':'PASS','stroke_lookup':'PASS','common_join':'PASS'},'canonical_promotion':False,'limitations':d['limitations']}
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':main()
