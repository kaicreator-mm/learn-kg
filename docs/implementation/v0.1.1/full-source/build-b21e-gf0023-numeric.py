#!/usr/bin/env python3
"""GF0023 2020 source table parser using text coordinates and printed UCS.
PDF: Hainan Normal University mirror, pinned SHA256. Output factual sequence data.
"""
import argparse, collections, hashlib, json, pathlib, re, sqlite3, pymupdf
SOURCE='0ff0890afc34c5e486edeebafb05350dec69a7bf0d1d75044d7d3f7b722ec3d0'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def extract(path):
 assert sha(path.read_bytes())==SOURCE
 p=pymupdf.open(path);assert len(p)==581
 rows=[];exceptions=[]
 for pi in range(8,len(p)):
  w=p[pi].get_text('words')
  for col,off in enumerate((0,215.45),1):
   w2=[(x-off,y,z-off,t,s) for x,y,z,t,s,*_ in w if 145<y<739]
   ids=sorted((y,s,x) for x,y,z,t,s in w2 if 225<x<251 and re.fullmatch(r'\d{4}',s))
   ucs=sorted((y,s,x) for x,y,z,t,s in w2 if 255<x<286 and re.fullmatch(r'[0-9A-F]{5}',s))
   han=[(y,s,x) for x,y,z,t,s in w2 if 86<x<100 and len(s)==1 and 0x3400<=ord(s)<=0x323af]
   strokes=sorted((y,int(s),x) for x,y,z,t,s in w2 if 86<x<115 and re.fullmatch(r'[1-9]\d?',s) and 1<=int(s)<=36)
   digits=[(y,x,s) for x,y,z,t,s in w2 if 118<x<221 and len(s)==1 and s in '12345']
   lines=[]
   for y,x,s in sorted(digits):
    if not lines or abs(y-lines[-1][0][0])>1:lines.append([])
    lines[-1].append((y,x,s))
   ds=[t for l in lines for t in sorted(l,key=lambda a:a[1])]
   assert len(ids)==len(ucs)==len(strokes) and sum(n for _,n,_ in strokes)==len(ds),(pi+1,col,len(ids),len(ucs),len(strokes),len(ds))
   index=0
   for j,((iy,s,_),(uy,u,_),(ny,n,_)) in enumerate(zip(ids,ucs,strokes)):
    assert abs(iy-uy)<1 and 0<=ny-iy<35,(pi+1,col,s)
    part=ds[index:index+n];index+=n;g=chr(int(u,16))
    low=(ids[j-1][0]+iy)/2 if j else 145
    high=(ids[j+1][0]+iy)/2 if j+1<len(ids) else 739
    assert all(low-2<y<high+2 for y,x,d in part),(pi+1,col,s,low,high,part)
    candidates=[h for hy,h,x in han if 0<=iy-hy<40 and hy>=low-2]
    assert len(candidates)<=1,(pi+1,col,s,candidates)
    raw=candidates[0] if candidates else None
    state='TEXT_UCS_AGREE' if raw==g else 'PRINTED_UCS_IDENTITY_ONLY'
    if state!='TEXT_UCS_AGREE':
     exceptions.append(dict(serial=int(s),pdf_page=pi+1,column=col,row=j+1,printed_ucs=u,pdf_text_glyph=raw,decoded_ucs=g,status=state))
    rows.append(dict(serial=int(s),glyph=g,ucs=u,stroke_count=n,sequence=''.join(d for y,x,d in part),pdf_page=pi+1,column=col,row=j+1,pdf_text_glyph=raw,glyph_identity_status=state,digit_bbox_y=[round(min(t[0] for t in part),3),round(max(t[0] for t in part),3)]))
 p.close()
 assert len(rows)==8105 and {r['serial'] for r in rows}==set(range(1,8106)) and len({r['glyph'] for r in rows})==8105
 return rows,exceptions
def main():
 p=argparse.ArgumentParser();p.add_argument('--pdf',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 rows,exceptions=extract(a.pdf)
 c=sqlite3.connect(':memory:');c.execute('CREATE TABLE stroke(serial INTEGER PRIMARY KEY,glyph TEXT UNIQUE,ucs TEXT UNIQUE,n INTEGER,sequence TEXT,page INTEGER,col INTEGER,row_no INTEGER,UNIQUE(page,col,row_no),CHECK(length(sequence)=n))')
 c.executemany('INSERT INTO stroke VALUES(?,?,?,?,?,?,?,?)',[(r['serial'],r['glyph'],r['ucs'],r['stroke_count'],r['sequence'],r['pdf_page'],r['column'],r['row']) for r in rows]);c.commit();assert c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM stroke').fetchone()==(8105,)
 witnesses={g:c.execute('SELECT serial,n,sequence,page FROM stroke WHERE glyph=?',(g,)).fetchone() for g in ('一','乙','画','永','我','国','清','齉','A')}
 assert witnesses['一'][:3]==(1,1,'1') and witnesses['乙'][:3]==(2,1,'5') and witnesses['齉'][1]==36 and witnesses['A'] is None
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('stroke-sequences.jsonl',rows),('glyph-text-exceptions.jsonl',exceptions)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]={'rows':len(rs),'sha256':sha(b)}
 receipt=dict(status='ACTUAL_GF0023_FULL_NUMERIC_TABLE_EXTRACTION',pdf_sha256=SOURCE,pdf_pages=581,table_pages=573,rows=len(rows),unique_serials=len({r['serial'] for r in rows}),unique_ucs=len({r['ucs'] for r in rows}),text_glyph_exceptions=exceptions,stroke_count_distribution=dict(sorted(collections.Counter(r['stroke_count'] for r in rows).items())),witnesses=witnesses,files=files,sqlite=dict(integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Printed UCS and numeric stroke sequence from source PDF text coordinates; PDF font mismatch or missing text flagged. No independent visual verification, no full following-style image extraction, no HSK alignment or current version certification.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
