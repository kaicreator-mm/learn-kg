#!/usr/bin/env python3
import argparse, hashlib, json, pathlib, sqlite3, zipfile

def sha(b): return hashlib.sha256(b).hexdigest()
def js(r): return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','r2','rows','out'): p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args(); d=json.loads(a.rows.read_bytes()); assert sha(a.pdf.read_bytes())==d['source_sha256']=='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
 assert sha(a.r2.read_bytes())=='2635d469357a3aba4c007525205a280cad51508cd5eb7c810b62bc7fb2f64e23'
 with zipfile.ZipFile(a.r2) as z: members=[json.loads(x) for x in z.read('graph/memberships.jsonl').splitlines()]
 assert len(members)==2640 and len({m['id'] for m in members})==2640
 old=d['prior_selected'].split();new=d['full_row_candidates'].split();assert len(old)==len(new)==111 and d['first_serial']==74 and d['last_serial']==184
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE comp(serial INTEGER PRIMARY KEY,page INTEGER,row_no INTEGER,UNIQUE(page,row_no));CREATE TABLE example(serial INTEGER REFERENCES comp(serial),glyph TEXT,ord INTEGER,PRIMARY KEY(serial,glyph),UNIQUE(serial,ord));CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);')
 edges=[];changes=[]
 for s,(o,n) in enumerate(zip(old,new),74):
  page=12+(s-74)//37;row=(s-74)%37+1
  assert n and len(n)==len(set(n)) and all(0x3400<=ord(x)<=0x9fff for x in n)
  c.execute('INSERT INTO comp VALUES(?,?,?)',(s,page,row))
  for i,ch in enumerate(n,1):
   c.execute('INSERT INTO example VALUES(?,?,?)',(s,ch,i));edges.append(dict(serial=s,character=ch,source_order=i,pdf_page=page,table_row=row,relation='SOURCE_FULL_CELL_EXAMPLE_CANDIDATE',qualification=d['qualification']))
  if n!=o: changes.append(dict(serial=s,pdf_page=page,table_row=row,prior=o,visual_candidate=n,added=[x for x in n if x not in o],prior_not_seen=[x for x in o if x not in n],qualification='REVIEW_DELTA_DO_NOT_SILENTLY_REPLACE'))
 c.executemany('INSERT INTO member VALUES(?,?,?,?)',[(m['id'],m['character'],m['mode'],str(m['level'])) for m in members]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 links=[dict(serial=s,character=g,membership_id=i,mode=m,level=l,relation='EXAMPLE_CHARACTER_HSK_MEMBERSHIP') for s,g,i,m,l in c.execute('SELECT e.serial,e.glyph,m.id,m.mode,m.level FROM example e JOIN member m ON e.glyph=m.glyph ORDER BY e.serial,e.ord,m.id')]
 counts=dict(c.execute('SELECT m.mode,count(*) FROM example e JOIN member m ON e.glyph=m.glyph GROUP BY m.mode'));distinct=dict(c.execute('SELECT m.mode,count(DISTINCT e.glyph) FROM example e JOIN member m ON e.glyph=m.glyph GROUP BY m.mode'))
 assert sum(counts.values())==len(links) and c.execute('SELECT count(*) FROM comp').fetchone()==(111,)
 assert c.execute('SELECT page,row_no FROM comp WHERE serial IN (74,110,111,147,148,184) ORDER BY serial').fetchall()==[(12,1),(12,37),(13,1),(13,37),(14,1),(14,37)]
 assert c.execute('SELECT glyph FROM example WHERE serial=124 ORDER BY ord').fetchall()==[(x,) for x in '欲俗豁蓉']
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('example-edges.jsonl',edges),('transcription-deltas.jsonl',changes),('hsk-membership-links.jsonl',links)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_S6B2_VISUAL_READING_AND_HSK_JOIN',source_sha256=d['source_sha256'],r2_sha256=sha(a.r2.read_bytes()),input_sha256=sha(a.rows.read_bytes()),full_cell_candidate_rows=111,cumulative_full_cell_candidate_rows=184,remaining_rows=330,prior_example_edges=sum(map(len,old)),new_example_edges=len(edges),distinct_example_chars=len({e['character'] for e in edges}),changed_rows=len(changes),additional_edge_candidates=sum(len(x['added']) for x in changes),prior_not_seen_candidates=sum(len(x['prior_not_seen']) for x in changes),hsk_links=counts,hsk_distinct_chars=distinct,files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Builder visual full-cell candidates only; priority serials need focused independent reread. HSK join is exact membership, not normative decomposition. No independent professional acceptance.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
