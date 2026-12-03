#!/usr/bin/env python3
"""Cumulative GF0014 S2 source package; preserve S1, join on standard serial.
This is a source-transcription witness, not canonical normative qualification.
"""
import argparse, collections, hashlib, json, pathlib, sqlite3
PARENT='a7f071dfa5a06ea16ccaa3032ab302dae7c715f2'
SOURCE='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text().splitlines() if s]
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','s1','s2','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args()
 assert sha(a.pdf.read_bytes())==SOURCE
 assert blob(a.s1.read_bytes())==PARENT
 s1=json.loads(a.s1.read_bytes());s2=json.loads(a.s2.read_bytes())
 assert s2['parent_source_blob']==PARENT and s2['source_sha256']==SOURCE
 records=[];serial=0
 for page,xs,ys in s1['page_grid']['pages']:
  start=1 if page==10 else 0
  for i in range(start,len(ys)-1):
   serial+=1
   records.append(dict(id=f'GF0014-2009:C{serial:03d}',serial=serial,pdf_page=page,table_row=i-start+1,rect_pt=[xs[0]/2,ys[i]/2,xs[-1]/2,ys[i+1]/2],glyph_rect_pt=[xs[0]/2,ys[i]/2,xs[1]/2,ys[i+1]/2],status='ROW_ORDER_LOCATOR_NOT_TRANSCRIBED'))
 assert serial==514
 def merge(k):
  rs=s1[k]+s2.get(k,[])
  assert len(rs)==len({r['serial'] for r in rs}),k
  assert all(1<=r['serial']<=514 for r in rs)
  return rs
 components=merge('components');common=merge('common_character_components');freq=merge('appendixA');stroke=merge('appendixB')
 facts={r['serial']:r for r in components};assert set(facts)==set(range(1,185))
 assert len(common)==108 and len(freq)==103 and len(stroke)==514
 assert set(r['serial'] for r in stroke)==set(range(1,515))
 assert [r['stroke_count'] for r in stroke]==sorted(r['stroke_count'] for r in stroke)
 assert all(0<r['character_count']<=r['occurrence_count'] for r in freq)
 groups=collections.defaultdict(list)
 for r in components:groups[r['group']].append(r['serial'])
 assert set(groups)==set(range(1,157))
 assert [r['group'] for r in components]==sorted(r['group'] for r in components)
 for r in records:
  if r['serial'] in facts:
   f=facts[r['serial']]
   assert f.get('pdf_page',r['pdf_page'])==r['pdf_page']
   r.update(f);r['status']='VISUAL_NAME_GROUP_SELECTED_EXAMPLES_CANDIDATE'
 # Keep membership to locator even when the name row has not yet been transcribed.
 # No inferred name from the common table to bypass source identity.
 common=[dict(r,main_name_status='TRANSCRIBED' if r['serial'] in facts else 'PENDING_MAIN_NAME') for r in common]
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('''
 CREATE TABLE locator(serial INTEGER PRIMARY KEY,page INTEGER,row INTEGER,status TEXT,UNIQUE(page,row));
 CREATE TABLE component(serial INTEGER PRIMARY KEY REFERENCES locator(serial),group_id INTEGER,name TEXT,examples TEXT);
 CREATE TABLE common(serial INTEGER PRIMARY KEY REFERENCES locator(serial),page INTEGER,row INTEGER,UNIQUE(page,row));
 CREATE TABLE freq(serial INTEGER PRIMARY KEY REFERENCES locator(serial),chars INTEGER,occ INTEGER);
 CREATE TABLE stroke(serial INTEGER PRIMARY KEY REFERENCES locator(serial),n INTEGER,page INTEGER,col INTEGER,row INTEGER,UNIQUE(page,col,row));
 ''')
 c.executemany('INSERT INTO locator VALUES(?,?,?,?)',[(r['serial'],r['pdf_page'],r['table_row'],r['status']) for r in records])
 c.executemany('INSERT INTO component VALUES(?,?,?,?)',[(r['serial'],r['group'],r['name'],r['examples_selected']) for r in components])
 c.executemany('INSERT INTO common VALUES(?,?,?)',[(r['serial'],r['pdf_page'],r['row']) for r in common])
 c.executemany('INSERT INTO freq VALUES(?,?,?)',[(r['serial'],r['character_count'],r['occurrence_count']) for r in freq])
 c.executemany('INSERT INTO stroke VALUES(?,?,?,?,?)',[(r['serial'],r['stroke_count'],r['pdf_page'],r['column'],r['row']) for r in stroke]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',)
 c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM locator JOIN stroke USING(serial)').fetchone()==(514,)
 assert c.execute('SELECT count(*) FROM component JOIN stroke USING(serial)').fetchone()==(184,)
 assert c.execute('SELECT count(*) FROM freq JOIN stroke USING(serial)').fetchone()==(103,)
 assert c.execute('SELECT count(*) FROM common JOIN component USING(serial)').fetchone()==(106,)
 assert c.execute('SELECT common.serial FROM common LEFT JOIN component USING(serial) WHERE component.serial IS NULL ORDER BY common.serial').fetchall()==[(185,),(294,)]
 assert c.execute('SELECT serial FROM component WHERE group_id=123 ORDER BY serial').fetchall()==[(139,),(140,),(141,),(142,)]
 assert c.execute('SELECT serial FROM component WHERE group_id=138 ORDER BY serial').fetchall()==[(158,),(159,),(160,),(161,)]
 assert c.execute('SELECT serial FROM component WHERE group_id=154 ORDER BY serial').fetchall()==[(181,),(182,)]
 assert c.execute('SELECT n FROM stroke WHERE serial=138').fetchone()==(1,)
 assert c.execute('SELECT n FROM stroke WHERE serial=182').fetchone()==(5,)
 assert c.execute('SELECT n FROM stroke WHERE serial=418').fetchone()==(14,)
 assert c.execute('SELECT chars,occ FROM freq WHERE serial=200').fetchone()==(516,581)
 c.close()
 a.out.mkdir(parents=True,exist_ok=True)
 def write(n,rs):
  b=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rs).encode();(a.out/n).write_bytes(b);return {'rows':len(rs),'sha256':sha(b)}
 files={n:write(n,rs) for n,rs in [('component-locators.jsonl',records),('groups-partial.jsonl',[dict(group=k,serials=v,status='SOURCE_TRANSCRIPTION_PARTIAL') for k,v in sorted(groups.items())]),('common-memberships-partial.jsonl',common),('frequency-partial.jsonl',freq),('stroke-index.jsonl',stroke)]}
 receipt=dict(status='ACTUAL_CUMULATIVE_SOURCE_TRANSCRIPTION_AND_SQLITE_WITNESS',source_sha256=SOURCE,s1_blob=PARENT,s2_sha256=sha(a.s2.read_bytes()),main_rows_located=514,names_groups_transcribed=184,groups_touched=156,common_memberships=108,common_joined_to_names=106,common_pending_main_names=[185,294],appendixA_rows=103,appendixB_rows=514,appendixB_unique_serials=514,appendixB_missing_serials=0,appendixB_duplicate_serials=0,appendixB_page_counts=dict(collections.Counter(r['pdf_page'] for r in stroke)),stroke_count_distribution=dict(sorted(collections.Counter(r['stroke_count'] for r in stroke).items())),appendixA_B_join=103,main_B_join=184,files=files,sqlite={'fk_violations':0,'integrity':'ok','query_only':True,'connections_closed':True,'group_variant_checks':[123,138,154],'forward_common_locator_refs':2},canonical_promotion=False,limitations='Builder visual source transcription, not independently verified normative data. Main names and selected examples only. Appendix B serial/count/location coverage complete, glyph cells stay in source PDF; sequence order is printed column order, not stroke order of each component. Appendix A partial. No full rule conversion, HSK mapping, semantic component functions or professional acceptance.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':main()
