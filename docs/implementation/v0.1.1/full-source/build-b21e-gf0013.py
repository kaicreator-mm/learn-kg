#!/usr/bin/env python3
"""Build GF0013 source graph and exact GF0023 / HSK joins."""
import argparse,collections,hashlib,json,pathlib,sqlite3
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
PINS={'pdf':'3fe1a8ab10bcda4bd5f4be6b619b3afdd13d440cd3b1ee5d6a7cf9cd113fcc90','gf0023':'2b5555908090e7fde5ed90299258fe99d3b3612be85e3dd72ae88df513719936','memberships':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5'}
def main():
 p=argparse.ArgumentParser()
 for n in ('pdf','source','gf0023','memberships','out'):p.add_argument('--'+n,type=pathlib.Path,required=True)
 a=p.parse_args()
 for n,h in PINS.items():assert sha(getattr(a,n).read_bytes())==h,n
 d=json.loads(a.source.read_bytes());assert d['source']['sha256']==PINS['pdf'];rows=[];idx={}
 for r in d['appendix_A']:
  assert len(r['chars'])==r['count']
  for j,ch in enumerate(r['chars'],1):assert ch not in idx;idx[ch]=dict(initial=r['initial'],pdf_page=r['pdf_page'],row=r['row'],source_order=j)
 for r in d['main_groups']:
  for j,ch in enumerate(r['chars'],1):
   rows.append(dict(id='GF0013-2009:'+ch,character=ch,stroke_count=r['stroke_count'],first_stroke=r['first_stroke'],pdf_page=r['pdf_page'],row=r['group_row'],source_order=j,phonetic_index=idx[ch],qualification='SOURCE_VISUAL_TRANSCRIPTION_CANDIDATE'))
 assert len(rows)==len({x['character'] for x in rows})==len(idx)==256 and set(idx)=={x['character'] for x in rows}
 assert dict(collections.Counter(str(x['stroke_count']) for x in rows))==d['main_counts']
 gf=[json.loads(x) for x in a.gf0023.read_bytes().splitlines()];assert len(gf)==8105
 mem=[]
 for line in a.memberships.read_text().splitlines():
  k,chars=line.split('\t');m,l=k.split(':')
  mem.extend((f'{k}:{i}',g,m,l) for i,g in enumerate(chars,1))
 assert len(mem)==2640
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE independent(glyph TEXT PRIMARY KEY,id TEXT UNIQUE,n INTEGER,first_stroke TEXT,initial TEXT,payload TEXT);CREATE TABLE stroke(glyph TEXT PRIMARY KEY,serial INTEGER UNIQUE,n INTEGER,seq TEXT);CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);CREATE TABLE term(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE rule(id TEXT PRIMARY KEY,payload TEXT);')
 c.executemany('INSERT INTO independent VALUES(?,?,?,?,?,?)',[(x['character'],x['id'],x['stroke_count'],x['first_stroke'],x['phonetic_index']['initial'],js(x)) for x in rows]);c.executemany('INSERT INTO stroke VALUES(?,?,?,?)',[(x['glyph'],x['serial'],x['stroke_count'],x['sequence']) for x in gf]);c.executemany('INSERT INTO member VALUES(?,?,?,?)',mem);c.executemany('INSERT INTO term VALUES(?,?)',[(x['id'],js(x)) for x in d['terms']]);c.executemany('INSERT INTO rule VALUES(?,?)',[(x['clause'],js(x)) for x in d['rules']]);c.commit()
 assert not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM independent JOIN stroke USING(glyph) WHERE independent.n=stroke.n AND first_stroke=substr(seq,1,1)').fetchone()==(256,)
 stroke=[dict(independent_id=i,character=g,standard_serial=s,sequence=seq,relation='EXACT_CHARACTER_GF0023_STROKE_RECORD',qualification='SOURCE_ALIGNMENT_NOT_CANONICAL') for i,g,s,seq in c.execute('SELECT i.id,i.glyph,s.serial,s.seq FROM independent i JOIN stroke s USING(glyph) ORDER BY i.glyph')]
 links=[dict(independent_id=i,character=g,membership_id=m,mode=mode,level=l,relation='EXACT_HSK_SOURCE_MEMBERSHIP',qualification='SOURCE_ALIGNMENT_NOT_CANONICAL') for i,g,m,mode,l in c.execute('SELECT i.id,i.glyph,m.id,m.mode,m.level FROM independent i JOIN member m USING(glyph) ORDER BY m.mode,m.level,m.id')]
 counts=dict(c.execute('SELECT mode,count(*) FROM independent JOIN member USING(glyph) GROUP BY mode'));levels=[dict(mode=m,level=l,count=n) for m,l,n in c.execute('SELECT mode,level,count(*) FROM independent JOIN member USING(glyph) GROUP BY mode,level ORDER BY mode,level')]
 non_hsk=[x[0] for x in c.execute('SELECT glyph FROM independent WHERE glyph NOT IN (SELECT glyph FROM member WHERE mode="read") ORDER BY glyph')]
 witnesses={g:c.execute('SELECT i.n,i.first_stroke,i.initial,s.seq FROM independent i JOIN stroke s USING(glyph) WHERE glyph=?',(g,)).fetchone() for g in ('一','乙','永','我','事','鼠','明','A')}
 assert witnesses['一']==(1,'1','Y','1') and witnesses['乙']==(1,'5','Y','5') and witnesses['鼠'][0]==13 and witnesses['明'] is None and witnesses['A'] is None
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('independent-characters.jsonl',rows),('stroke-links.jsonl',stroke),('hsk-membership-links.jsonl',links),('terms.jsonl',d['terms']),('rules.jsonl',d['rules']),('references.jsonl',d['references'])]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_GF0013_SOURCE_GRAPH',pins=PINS,source_sha256=sha(a.source.read_bytes()),main_members=256,appendix_members=256,main_appendix_symmetric_difference=0,main_group_rows=len(d['main_groups']),appendix_index_rows=len(d['appendix_A']),terms=len(d['terms']),rules=len(d['rules']),references=len(d['references']),compound_structure_types=len(d['structure_categories']['compound']),gf0023_exact_count_and_first_stroke=256,gf0023_differences=0,hsk_matches=counts,hsk_levels=levels,non_hsk_read=non_hsk,witnesses=witnesses,files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Candidate source membership from two visual tables. First-letter index not full pinyin. Absence from table not proof of compound structure. No independent professional acceptance or publication qualification.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
