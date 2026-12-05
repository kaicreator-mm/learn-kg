"""Recover HSK grammar rows from vector borders and horizontal text.
Usage: python verify-r4-02-grammar.py FULL_PDF SHORT_PDF B17_ARCHIVE
Requires PyMuPDF. Does not establish source authority or grammar semantics.
"""
import pymupdf,zipfile,json,collections,hashlib,sys,pathlib
full,short,archive=map(pathlib.Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def serial(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
assert sha(full)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha(short)=='a4544ceb385349a0ea078cccecb9319c7338a0cbd8308fa08d47d6d4d3bba023'
with zipfile.ZipFile(archive) as z:
 historic=z.read('grammar-table-rows.jsonl')
 assert digest(historic)=='c3818d0f67248adaa7b6a9a049c461affc5ccf86e09c46db9f58339e8a177b06'
 old=list(map(json.loads,historic.splitlines()))
assert len(old)==592
def extract(p):
 ds=[d['rect'] for d in p.get_drawings()]
 h=[r for r in ds if r.width>10 and r.height<2];v=[r for r in ds if r.height>10 and r.width<2]
 xs=sorted(set(round(r.x0,2) for r in v));assert len(xs)==5
 hy={}
 for r in h:
  y=round(r.y0,2);x=round(r.x0,2)
  assert any(abs(x-c)<.1 for c in xs[:-1]) and abs(r.x1-(xs[-1]+.72))<1
  hy[y]=min(hy.get(y,10000),x)
 ys=sorted(hy);assert len(ys)>=3
 # A continued table can begin with a partial horizontal rule (e.g. p402).
 # Preserve continuation semantics; do not invent a full top border.
 ls=[(l['bbox'],''.join(s['text'] for s in l['spans']).strip()) for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) if l['dir']==(1.,0.)]
 actual=[]
 for ri,y in enumerate(ys[1:-1],1):
  cells=[]
  for ci,x in enumerate(xs[:-1]):
   if hy[y]>x+.1:cells.append(None);continue
   end=next((yy for yy in ys[ri+1:] if hy[yy]<=x+.1),ys[-1])
   hits=[(y0,x0,t) for (x0,y0,x1,y1),t in ls if x<=(x0+x1)/2<xs[ci+1] and y<=(y0+y1)/2<end]
   cells.append(' '.join(t for _,_,t in sorted(hits)))
  actual.append(cells)
 return actual,dict(columns=xs,rows=len(actual),grid_sha256=digest(serial([xs,[(y,hy[y]) for y in ys]])))
a=pymupdf.open(full);b=pymupdf.open(short);assert len(a)==406 and len(b)==330
pages=[];counts=collections.Counter();nulls=0;blanks=0
for n in range(386,407):
 expected=[x for x in old if x['pdf_page']==n]
 x,g=extract(a[n-1]);y,k=extract(b[n-77])
 assert x==y==[r['cells'] for r in expected],n
 assert g==k and len(x)==len(expected)
 assert [r['table_row'] for r in expected]==list(range(1,len(x)+1))
 for r in expected:
  counts[r['level']]+=1;nulls+=r['cells'].count(None);blanks+=r['cells'].count('')
 pages.append(dict(full_page=n,short_page=n-76,level=expected[0]['level'],rows=len(x),cell_content_sha256=digest(serial(x)),grid=g,exact_full_short_historic=True))
assert dict(counts)=={'1':70,'2':78,'3':96,'4':95,'5':70,'6':49,'7-9':134}
print(json.dumps(dict(status='ACTUAL_GRAMMAR_ROW_RECHECK_EQUAL_FULL_SHORT_HISTORIC',full_sha256=sha(full),short_sha256=sha(short),historic_rows_sha256=digest(historic),parser=pymupdf.__version__,method='vector filled-rectangle grid, right-edge horizontal boundaries, vertical merged cells, horizontal-text center assignment; preserve null vs blank',pages=pages,rows=sum(counts.values()),levels=dict(counts),merged_continuation_nulls=nulls,explicit_empty_cells=blanks,authority='HOLD',rights='HOLD',professional_semantics='NOT_REVIEWED'),ensure_ascii=False,sort_keys=True))
