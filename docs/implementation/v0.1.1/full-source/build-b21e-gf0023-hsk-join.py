#!/usr/bin/env python3
"""Join exact GF0023 numeric rows with the prior HSK source memberships.
Input projection is deterministically regenerated from R2 source archive, not another HSK standard.
"""
import argparse, collections, hashlib, json, pathlib, sqlite3, zipfile
PINS={'stroke-sequences.jsonl':'2b5555908090e7fde5ed90299258fe99d3b3612be85e3dd72ae88df513719936','memberships.tsv':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5','r2.zip':'2635d469357a3aba4c007525205a280cad51508cd5eb7c810b62bc7fb2f64e23'}
def sha(b):return hashlib.sha256(b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('rows','memberships','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 p.add_argument('--r2',type=pathlib.Path)
 a=p.parse_args()
 b=a.rows.read_bytes();assert sha(b)==PINS['stroke-sequences.jsonl'];rows=[json.loads(x) for x in b.splitlines()]
 if a.r2:
  b=a.r2.read_bytes();assert sha(b)==PINS['r2.zip']
  with zipfile.ZipFile(a.r2) as z:members=[json.loads(x) for x in z.read('graph/memberships.jsonl').splitlines()]
  g=collections.defaultdict(list)
  for x in members:g[x['mode'],str(x['level'])].append(x)
  projection=[]
  for (m,l),rs in g.items():
   assert [x['id'] for x in rs]==[f'{m}:{l}:{i}' for i in range(1,len(rs)+1)]
   projection.append(m+':'+l+'\t'+''.join(x['character'] for x in rs))
  assert sha(('\n'.join(projection)+'\n').encode())==PINS['memberships.tsv']
  a.memberships.write_text('\n'.join(projection)+'\n')
 b=a.memberships.read_bytes();assert sha(b)==PINS['memberships.tsv']
 mem=[]
 for line in b.decode().splitlines():
  key,chars=line.split('\t');m,l=key.split(':')
  mem.extend((f'{key}:{i}',ch,m,l) for i,ch in enumerate(chars,1))
 assert len(mem)==2640 and len({m[0] for m in mem})==2640
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE stroke(serial INTEGER PRIMARY KEY,glyph TEXT UNIQUE,ucs TEXT UNIQUE,n INTEGER,sequence TEXT,page INTEGER,col INTEGER,row_no INTEGER,UNIQUE(page,col,row_no),CHECK(length(sequence)=n));CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);')
 c.executemany('INSERT INTO stroke VALUES(?,?,?,?,?,?,?,?)',[(r['serial'],r['glyph'],r['ucs'],r['stroke_count'],r['sequence'],r['pdf_page'],r['column'],r['row']) for r in rows]);c.executemany('INSERT INTO member VALUES(?,?,?,?)',mem);c.commit()
 assert not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 missing=c.execute('SELECT id,glyph FROM member LEFT JOIN stroke USING(glyph) WHERE serial IS NULL ORDER BY id').fetchall()
 records=[dict(membership_id=i,character=g,mode=m,level=l,standard_serial=s,ucs=u,stroke_count=n,sequence=seq,pdf_page=p,column=col,row=r,relation='EXACT_CHARACTER_MEMBERSHIP_TO_SOURCE_STROKE_SEQUENCE') for i,g,m,l,s,u,n,seq,p,col,r in c.execute('SELECT id,glyph,mode,level,serial,ucs,n,sequence,page,col,row_no FROM member JOIN stroke USING(glyph) ORDER BY mode,level,id')]
 counts=dict(c.execute('SELECT mode,count(*) FROM member JOIN stroke USING(glyph) GROUP BY mode'))
 levels=[dict(mode=m,level=l,matched=n) for m,l,n in c.execute('SELECT mode,level,count(*) FROM member JOIN stroke USING(glyph) GROUP BY mode,level ORDER BY mode,level')]
 assert sum(counts.values())+len(missing)==2640
 assert c.execute('SELECT count(DISTINCT glyph) FROM member WHERE mode="read"').fetchone()==(1940,)
 assert c.execute('SELECT count(DISTINCT glyph) FROM member WHERE mode="write"').fetchone()==(700,)
 c.close()
 a.out.mkdir(parents=True,exist_ok=True);b=''.join(js(r)+'\n' for r in records).encode();(a.out/'hsk-stroke-membership-links.jsonl').write_bytes(b)
 receipt=dict(status='ACTUAL_GF0023_HSK_MEMBERSHIP_JOIN',pins=PINS,member_total=2640,matched=counts,per_level=levels,missing=missing,link_rows=len(records),link_sha256=sha(b),sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),qualification='EXACT_CHARACTER_JOIN_SOURCE_CANDIDATE',canonical_promotion=False)
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
