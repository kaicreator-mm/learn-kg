"""Re-extract short syllabus tables and full task descriptions; no official qualification."""
import ast,collections,hashlib,json,pathlib,re,zipfile
import pymupdf as fitz
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
archive=ROOT/'b17-source.zip';assert sha(archive)=='336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'
raw=ROOT/'b19k-input'
short=raw/'syllabus.pdf';full=raw/'full-syllabus.pdf'
assert sha(short)=='a4544ceb385349a0ea078cccecb9319c7338a0cbd8308fa08d47d6d4d3bba023'
assert sha(full)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
with zipfile.ZipFile(archive) as z:
 tree=ast.parse(z.read('extract.py'))
 defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('lines','vocab','chars')]
 assert len(defs)==3
 exec(compile(ast.Module(body=defs,type_ignores=[]),'b17-extract-functions','exec'))
 d=fitz.open(short);assert len(d)==330
 tables={}
 for name,actual in [('vocab-memberships',vocab(d,76)),('character-memberships',chars(d,76))]:
  old=list(map(json.loads,z.read(name+'.jsonl').splitlines()))
  assert len(old)==len(actual)
  assert all(all(a[k]==x for k,x in b.items() if k!='pdf_page') and a['pdf_page']==b['pdf_page']+76 for a,b in zip(old,actual))
  tables[name]=dict(rows=len(actual),old_archive_member_sha256=hashlib.sha256(z.read(name+'.jsonl')).hexdigest(),current_extraction_sha256=hashlib.sha256(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in actual).encode()).hexdigest(),status='EXACT_ROW_EQUAL_EXCEPT_PDF_PAGE')
 expected=[x for x in map(json.loads,z.read('task-headings.jsonl').splitlines()) if x['level'] in ['4','5','6']]
 coverage=json.loads(z.read('coverage.json'));assert coverage['grammar_table_rows']=={'1':70,'2':78,'3':96,'4':95,'5':70,'6':49,'7-9':134}
d=fitz.open(full);assert len(d)==406
rows=[]
for lv,start,end in [('4',21,31),('5',32,39),('6',40,47)]:
 cur=None;bullet=None
 for pg in range(start,end+1):
  ls=[(l['bbox'],''.join(s['text'] for s in l['spans']).strip()) for b in d[pg-1].get_text('dict')['blocks'] for l in b.get('lines',[]) if l['dir']==(1.,0.)]
  for (x,y,xx,yy),t in ls:
   if re.match(r'^[一二三四五六七八九十]+、',t) and 85<x<95:
    cur=dict(level=lv,heading=t,pdf_page=pg,ordinal=1+sum(v['level']==lv for v in rows),bullets=[])
    rows.append(cur);bullet=None
   elif t=='\uf0d8' and cur:
    bullet=dict(page=pg,end_page=pg,text='');cur['bullets'].append(bullet)
   elif cur and bullet and 105<x<130 and 70<y<785 and t:
    bullet['text']+=t;bullet['end_page']=pg
 for v in rows:
  if v['level']==lv:
   assert v['bullets'] and all(x['text'].startswith('能') for x in v['bullets'])
assert [{k:v[k] for k in ('level','heading','pdf_page','ordinal')} for v in rows]==expected
assert len(rows)==82 and sum(len(v['bullets']) for v in rows)==345
# Classification of the actual bullet sequence, verified against observed prefixes.
# The first is listening; writing exists only in the listed source rows; reading precedes it.
no_write={('4',20),('4',26),('4',30),('5',25),('5',26),('5',27),('5',28)}
for v in rows:
 b=v.pop('bullets');key=(v['level'],v['ordinal']);w=key not in no_write
 assert '听懂' in b[0]['text'][:35]
 assert ('写' in b[-1]['text'][:35])==w,(key,b[-1]['text'][:50])
 ri=len(b)-(2 if w else 1)
 assert any(s in b[ri]['text'][:45] for s in ('看懂','读懂')),(key,b[ri]['text'][:50])
 v['dimensions']=['听力理解','口头表达与交流','阅读理解']+(['书面表达'] if w else [])
 v['descriptor_count']=len(b)
 v['end_page']=max(x['end_page'] for x in b)
 v['descriptor_text_sha256']=hashlib.sha256(json.dumps(b,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 v['descriptor_modality_counts']={'listen':1,'speak':ri-1,'read':1,'write':int(w)}
 assert ri>=2
# B19K retains only headings, scoped modalities and text digests, not entire descriptor text.
out=dict(short_source=dict(title='新版HSK考试大纲（词汇、汉字、语法）',sha256=sha(short),drive_id='142KOHZCNTWzOF-l_GkxrEvbLm56rYjET',pages=330),full_source=dict(sha256=sha(full),pages=406),archive_sha256=sha(archive),tables=tables,page_delta=76,grammar=dict(historical_rows=592,historical_equal=True,fresh_validation='HOLD_PARSER_TABLE_COLUMN_MISMATCH',boundary='Historical B17 equality retained; no new per-row grammar assertion.'),task_rows=rows,task_count=82,descriptor_count=345,source_status='Owner supplied; authority/rights remain HOLD; no actual learner evidence.')
dump(HERE/'b19l-source-claims.json',out)
print('SOURCE_PROJECTION_VERIFIED',len(rows),sum(v['descriptor_count'] for v in rows),tables,flush=True)
