#!/usr/bin/env python3
"""Full printed example-cell candidate graph, not canonical decompositions."""
import argparse, hashlib, json, pathlib, sqlite3, zipfile

def sha(b): return hashlib.sha256(b).hexdigest()
def js(r): return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','r2','first','tail','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args()
 assert sha(a.pdf.read_bytes())=='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
 assert sha(a.r2.read_bytes())=='2635d469357a3aba4c007525205a280cad51508cd5eb7c810b62bc7fb2f64e23'
 with zipfile.ZipFile(a.r2) as z:members=[json.loads(x) for x in z.read('graph/memberships.jsonl').splitlines()]
 assert len(members)==2640 and len({m['id'] for m in members})==2640
 first=a.first.read_text().split();tail=a.tail.read_text().split();assert len(first)==184 and len(tail)==330
 assert [len(x.split()) for x in a.tail.read_text().splitlines()]==[37]*8+[34]
 priority={37,93,102,121,124,133,141,156,161,167,171,182,209,218,229,238,243,259,273,278,281,294,296,325,329,334,339,346,347,357,362,364,366,375,376,382,398,406,409,412,414,430,431,443,451,454,466,473,481,485,487,489,505,512,514}
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE cell(serial INTEGER PRIMARY KEY,page INTEGER,row_no INTEGER,priority INTEGER,UNIQUE(page,row_no));CREATE TABLE example(serial INTEGER REFERENCES cell(serial),glyph TEXT,ord INTEGER,PRIMARY KEY(serial,glyph),UNIQUE(serial,ord));CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);')
 edges=[];cells=[]
 for s,txt in enumerate(first+tail,1):
  assert txt and len(txt)==len(set(txt)) and all(0x3400<=ord(x)<=0x9fff for x in txt),(s,txt)
  page,row=(10,s) if s<=36 else (11+(s-37)//37,1+(s-37)%37)
  rec=dict(serial=s,pdf_page=page,table_row=row,visual_candidate=txt,priority_review=s in priority,qualification='BUILDER_VISUAL_CANDIDATE')
  cells.append(rec);c.execute('INSERT INTO cell VALUES(?,?,?,?)',(s,page,row,int(s in priority)))
  for i,ch in enumerate(txt,1):
   c.execute('INSERT INTO example VALUES(?,?,?)',(s,ch,i));edges.append(dict(serial=s,character=ch,source_order=i,pdf_page=page,table_row=row,relation='SOURCE_FULL_CELL_EXAMPLE_CANDIDATE',priority_review=s in priority))
 c.executemany('INSERT INTO member VALUES(?,?,?,?)',[(m['id'],m['character'],m['mode'],str(m['level'])) for m in members]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT page,count(*) FROM cell GROUP BY page ORDER BY page').fetchall()==[(10,36)]+[(i,37) for i in range(11,23)]+[(23,34)]
 links=[dict(serial=s,character=g,membership_id=i,mode=m,level=l,relation='EXAMPLE_CHARACTER_HSK_MEMBERSHIP',priority_review=bool(q)) for s,g,i,m,l,q in c.execute('SELECT e.serial,e.glyph,m.id,m.mode,m.level,c.priority FROM example e JOIN member m ON e.glyph=m.glyph JOIN cell c USING(serial) ORDER BY e.serial,e.ord,m.id')]
 def stats(min_s):
  return dict(cells=c.execute('SELECT count(*) FROM cell WHERE serial>=?',(min_s,)).fetchone()[0],edges=c.execute('SELECT count(*) FROM example WHERE serial>=?',(min_s,)).fetchone()[0],distinct_chars=c.execute('SELECT count(DISTINCT glyph) FROM example WHERE serial>=?',(min_s,)).fetchone()[0],hsk_links=dict(c.execute('SELECT m.mode,count(*) FROM example e JOIN member m ON e.glyph=m.glyph WHERE e.serial>=? GROUP BY m.mode',(min_s,))),hsk_distinct_chars=dict(c.execute('SELECT m.mode,count(DISTINCT e.glyph) FROM example e JOIN member m ON e.glyph=m.glyph WHERE e.serial>=? GROUP BY m.mode',(min_s,))))
 total=stats(1);batch=stats(185);assert sum(total['hsk_links'].values())==len(links)
 assert c.execute('SELECT count(*) FROM example WHERE serial=471 AND glyph=?',('明',)).fetchone()==(1,)
 assert c.execute('SELECT count(*) FROM example WHERE serial=468 AND glyph=?',('国',)).fetchone()==(1,)
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('cells.jsonl',cells),('example-edges.jsonl',edges),('hsk-membership-links.jsonl',links)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_S6B3_FULL_CANDIDATE_COVERAGE',first_sha256=sha(a.first.read_bytes()),tail_sha256=sha(a.tail.read_bytes()),total=total,batch=batch,priority_review_serials=sorted(priority),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='First-pass visual candidates across all printed cells; not independently verified, especially priority rows. Exact HSK member joins only. Neither complete character inventory nor normative decomposition or glyph identity.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
