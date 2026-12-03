#!/usr/bin/env python3
"""Extract source glyph evidence from pinned PDF and row grid, not Unicode equivalence."""
import argparse,hashlib,json,pathlib,sqlite3,fitz
from PIL import Image

def sha(b):return hashlib.sha256(b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','grid','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();source=sha(a.pdf.read_bytes());assert source=='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
 grid=json.loads(a.grid.read_bytes());assert [r[0] for r in grid]==list(range(10,24))
 a.out.mkdir(parents=True,exist_ok=True);assets=a.out/'glyph';assets.mkdir(exist_ok=True);doc=fitz.open(a.pdf);rows=[]
 for page,xs,ys in grid:
  pix=doc[page-1].get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY);im=Image.frombytes('L',(pix.width,pix.height),pix.samples)
  start=1 if page==10 else 0
  for i in range(start,len(ys)-1):
   s=len(rows)+1;box=[2*xs[0]+4,2*ys[i]+4,2*xs[1]-4,2*ys[i+1]-4];crop=im.crop(box);hist=crop.histogram();ink=sum(hist[:160]);visible=sum(hist[:220]);assert visible>0,(s,box)
   n=f'{s:03d}.png';crop.save(assets/n);b=(assets/n).read_bytes();rows.append(dict(serial=s,pdf_page=page,table_row=i-start+1,source_sha256=source,rect_px_at_4x=box,width=crop.width,height=crop.height,ink_pixels_lt160=ink,ink_pixels_lt220=visible,low_contrast=ink==0,asset='glyph/'+n,png_sha256=sha(b),pixels_sha256=sha(crop.tobytes()),qualification='EXACT_SOURCE_CELL_CROP_NOT_UNICODE_IDENTITY'))
 doc.close();assert len(rows)==514
 c=sqlite3.connect(':memory:');c.execute('CREATE TABLE glyph(serial INTEGER PRIMARY KEY,page INTEGER,row_no INTEGER,asset TEXT UNIQUE,sha TEXT,UNIQUE(page,row_no))');c.executemany('INSERT INTO glyph VALUES(?,?,?,?,?)',[(r['serial'],r['pdf_page'],r['table_row'],r['asset'],r['png_sha256']) for r in rows]);assert c.execute('SELECT count(*) FROM glyph').fetchone()==(514,);assert c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.close()
 b=''.join(js(r)+'\n' for r in rows).encode();(a.out/'glyph-index.jsonl').write_bytes(b)
 receipt=dict(status='ACTUAL_GLYPH_CELL_EVIDENCE',pdf_sha256=source,grid_sha256=sha(a.grid.read_bytes()),assets=len(rows),nonempty=len(rows),index_sha256=sha(b),renderer=fitz.VersionBind,low_contrast_serials=[r['serial'] for r in rows if r['low_contrast']],minimum_ink_pixels_lt220=min(r['ink_pixels_lt220'] for r in rows),limitations='Source cell crop, not standardized outline or Unicode mapping. Rebuild from pinned source; publication permission not established.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
