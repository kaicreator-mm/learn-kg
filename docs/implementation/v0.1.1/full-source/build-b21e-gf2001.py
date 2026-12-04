#!/usr/bin/env python3
"""Build source-scoped turning stroke forms, source image locators, and HSK joins."""
import argparse,collections,hashlib,json,pathlib,sqlite3
import pymupdf
PINS={'pdf':'7451cb5bcfad7ee8cafc10cd9165e57eb7e6614b3335684990074c9a472b2bb7','gf0023':'2b5555908090e7fde5ed90299258fe99d3b3612be85e3dd72ae88df513719936','memberships':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5'}
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for n in ('pdf','source','gf0023','memberships','out'):p.add_argument('--'+n,type=pathlib.Path,required=True)
 a=p.parse_args()
 for n,h in PINS.items():assert sha(getattr(a,n).read_bytes())==h,n
 d=json.loads(a.source.read_bytes());assert d['source']['sha256']==PINS['pdf']
 f=d['forms'];assert [r['id'] for r in f]==['5.'+str(i) for i in range(1,26)]
 assert collections.Counter(r['turn_count'] for r in f)=={1:11,2:8,3:5,4:1}
 assert len({r['name'] for r in f})==25 and d['extra_kaiti']['name']=='卧钩'
 a.out.mkdir(parents=True,exist_ok=True);(a.out/'glyph-cells').mkdir(exist_ok=True)
 doc=pymupdf.open(a.pdf);assert len(doc)==11
 # Rotated reference image measurements at 2.5x: x'=2.5*(page_height-y), y'=2.5*x.
 grids={9:(887,1173,[389,459,529,600,669,738,808,877,947,1016,1086,1158]),10:(888,1175,[182,251,320,390,461,531,601,671,740,809,879,948,1018,1088,1159])}
 shapes=[];examples=[]
 for r in f:
  q=doc[r['pdf_page']-1];x0,x1,ys=grids[r['pdf_page']];i=r['table_row']-1
  clip=pymupdf.Rect((ys[i]+7)/2.5,q.rect.height-(x1-7)/2.5,(ys[i+1]-7)/2.5,q.rect.height-(x0+7)/2.5)
  pix=q.get_pixmap(matrix=pymupdf.Matrix(4,4).prerotate(90),clip=clip,colorspace=pymupdf.csGRAY,alpha=False)
  b=pix.tobytes('png');dark=sum(v<160 for v in pix.samples);assert dark>40,(r['id'],dark)
  n=r['id']+'.png';(a.out/'glyph-cells'/n).write_bytes(b)
  shapes.append(dict(id=r['id'],pdf_page=r['pdf_page'],row=r['table_row'],pdf_rect=list(clip),render_rotation=90,render_scale=4,sha256=sha(b),dark_pixels=dark,visual_forms=r['representative_and_subordinate_visual_count'],qualification='SOURCE_CELL_IMAGE_NOT_UNICODE_IDENTITY'))
  assert len(r['example_groups'])==r['representative_and_subordinate_visual_count']
  for g in r['example_groups']:
   for ch in g['characters']:examples.append(dict(form_id=r['id'],form_index=g['form_index'],form_kind=g['kind'],**ch,pdf_page=r['pdf_page'],row=r['table_row']))
 doc.close()
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE form(id TEXT PRIMARY KEY,n INTEGER,name TEXT,payload TEXT);CREATE TABLE glyph(id TEXT PRIMARY KEY REFERENCES form(id),payload TEXT);CREATE TABLE example(form_id TEXT REFERENCES form(id),form_index INTEGER,ord INTEGER,character TEXT,qualification TEXT,PRIMARY KEY(form_id,form_index,ord));CREATE TABLE stroke(character TEXT PRIMARY KEY,seq TEXT);CREATE TABLE member(id TEXT PRIMARY KEY,character TEXT,mode TEXT,level TEXT);')
 c.executemany('INSERT INTO form VALUES(?,?,?,?)',[(r['id'],r['turn_count'],r['name'],js(r)) for r in f]);c.executemany('INSERT INTO glyph VALUES(?,?)',[(r['id'],js(r)) for r in shapes])
 c.executemany('INSERT INTO example VALUES(?,?,?,?,?)',[(x['form_id'],x['form_index'],x['source_order'],x['character'],x['qualification']) for x in examples])
 c.executemany('INSERT INTO stroke VALUES(?,?)',[(x['glyph'],x['sequence']) for x in map(json.loads,a.gf0023.read_bytes().splitlines())])
 mem=[]
 for line in a.memberships.read_text().splitlines():
  k,chars=line.split('\t');m,l=k.split(':');mem.extend((f'{k}:{i}',g,m,l) for i,g in enumerate(chars,1))
 assert len(mem)==2640;c.executemany('INSERT INTO member VALUES(?,?,?,?)',mem);c.commit()
 cmp=[]
 for i,j,k,g,s in c.execute('SELECT e.form_id,e.form_index,e.ord,e.character,s.seq FROM example e LEFT JOIN stroke s USING(character) WHERE e.qualification="SOURCE_EXAMPLE_CANDIDATE" ORDER BY e.form_id,e.form_index,e.ord'):
  cmp.append(dict(form_id=i,form_index=j,source_order=k,character=g,sequence=s,state='OUTSIDE_GF0023' if s is None else 'FIVE_CLASS_FOLD_PRESENT' if '5' in s else 'NO_FIVE_CLASS_FOLD',qualification='NECESSARY_CONDITION_ONLY_NOT_SUBTYPE_OR_POSITION'))
 # Any actual negative is explicitly held, not erased.
 bad={(x['form_id'],x['form_index'],x['source_order']) for x in cmp if x['state']=='NO_FIVE_CLASS_FOLD'}
 for i,j,k in bad:c.execute('UPDATE example SET qualification="HOLD_CROSS_SOURCE_CONFLICT" WHERE form_id=? AND form_index=? AND ord=?',(i,j,k))
 for x in examples:
  if (x['form_id'],x['form_index'],x['source_order']) in bad:x['qualification']='HOLD_CROSS_SOURCE_CONFLICT'
 c.commit();links=[dict(form_id=i,form_index=j,source_order=k,character=g,membership_id=m,mode=mode,level=l,qualification='SOURCE_EXAMPLE_MEMBERSHIP_ONLY') for i,j,k,g,m,mode,l in c.execute('SELECT e.form_id,e.form_index,e.ord,e.character,m.id,m.mode,m.level FROM example e JOIN member m USING(character) WHERE e.qualification="SOURCE_EXAMPLE_CANDIDATE" ORDER BY e.form_id,e.form_index,e.ord,m.id')]
 assert c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall();c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT name FROM form WHERE id="5.15"').fetchone()==('横折竖钩',) and c.execute('SELECT count(*) FROM form WHERE name="卧钩"').fetchone()==(0,)
 assert c.execute('SELECT count(*) FROM example WHERE form_id="5.1" AND character="口"').fetchone()==(1,)
 c.close();files={}
 for n,rs in [('forms',f),('glyph-cell-index',shapes),('examples',examples),('gf0023-comparisons',cmp),('hsk-links',links),('terms',d['terms']),('rules',d['rules']),('references',d['references'])]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/(n+'.jsonl')).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_GF2001_SOURCE_GRAPH',pins=PINS,source_sha256=sha(a.source.read_bytes()),forms=25,turn_groups=dict(collections.Counter(r['turn_count'] for r in f)),extra_kaiti=1,source_glyph_cells=len(shapes),source_visual_forms=sum(r['visual_forms'] for r in shapes),terms=len(d['terms']),rules=len(d['rules']),references=len(d['references']),example_count=len(examples),example_qualification=dict(collections.Counter(x['qualification'] for x in examples)),held=[x for x in examples if x['qualification']!='SOURCE_EXAMPLE_CANDIDATE'],comparison=dict(collections.Counter(x['state'] for x in cmp)),conflicts=[x for x in cmp if x['state']=='NO_FIVE_CLASS_FOLD'],hsk_links=dict(collections.Counter(x['mode'] for x in links)),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Source image cells not Unicode identities; fold-code presence does not verify exact subtype, position or trajectory; source examples remain candidates. No full 20902 character stroke typing or independent qualification.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
