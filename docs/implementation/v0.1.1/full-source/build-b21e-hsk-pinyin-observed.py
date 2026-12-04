#!/usr/bin/env python3
"""Source-observed HSK pinyin index, not an exhaustive syllable grammar."""
import argparse,collections,functools,hashlib,json,pathlib,re,sqlite3,unicodedata,zipfile
ARCHIVE='336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'
VOCAB='0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a'
INITIALS='zh ch sh b p m f d t n l g k h j q x r z c s'.split()
FINALS=set('i u ü a ia ua o uo e ie üe ai uai ei uei ao iao ou iou an ian uan üan en in uen ün ang iang uang eng ing ueng ong iong er ê'.split())
ZERO=dict(zip('yi ya ye yao you yan yin yang ying yong wu wa wo wai wei wan wen wang weng yu yue yuan yun'.split(),'i ia ie iao iou ian in iang ing iong u ua uo uai uei uan uen uang ueng ü üe üan ün'.split()))
MARKS={'\u0304':1,'\u0301':2,'\u030c':3,'\u0300':4}
SCHEME_PIN='ff91d052b9f6192f24612aaa67276b8958b614093298e0b15462ffce3485ad7e'
ORTHOGRAPHY_PIN='d333a4cf37978400bc09545dd2befde9259aeb9ad27413c9c33fad45a535baf5'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def split_clusters(s):
 a=[]
 for ch in unicodedata.normalize('NFD',s.casefold()):
  if unicodedata.combining(ch) and a:a[-1]+=ch
  else:a.append(ch)
 return tuple(a)
def parse_token(cs):
 marks=[MARKS[ch] for c in cs for ch in c if ch in MARKS]
 if len(marks)>1:return None
 base=unicodedata.normalize('NFC',''.join(ch for c in cs for ch in c if ch not in MARKS))
 if not re.fullmatch('[a-züê]+',base):return None
 # GB/T16159 tone placement: main vowel, iu/ui on last letter.
 if marks:
  if 'a' in base:target=base.index('a')
  elif 'e' in base:target=base.index('e')
  elif 'ê' in base:target=base.index('ê')
  elif 'ou' in base:target=base.index('o')
  else:
   v=[i for i,ch in enumerate(base) if ch in 'aeiouüê'];target=v[-1] if v else -1
  if next(i for i,c in enumerate(cs) if any(ch in MARKS for ch in c))!=target:return None
 return base,marks[0] if marks else None,unicodedata.normalize('NFC',''.join(cs))
def structure(base):
 if base in ZERO:return None,ZERO[base],False
 if base in ('a','o','e','ê','ai','ei','ao','ou','an','en','ang','eng','er'):return None,base,False
 for i in INITIALS:
  if base.startswith(i):
   f=base[len(i):];f={'iu':'iou','ui':'uei','un':'uen'}.get(f,f)
   if i in 'jqx' and f in ('u','ue','uan','uen'):f={'u':'ü','ue':'üe','uan':'üan','uen':'ün'}[f]
   if f in FINALS:return i,f,i in ('zh','ch','sh','r','z','c','s') and f=='i'
 return None

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 assert sha(a.archive.read_bytes())==ARCHIVE
 with zipfile.ZipFile(a.archive) as z:
  b=z.read('vocab-memberships.jsonl');assert sha(b)==VOCAB;rows=[json.loads(x) for x in b.splitlines()]
  m=z.read('character-memberships.jsonl');assert sha(m)=='b6c9bcf0a14f3aac5e6195b6ac18d3589e0f6244c1e5f14fe2680aac032721c8';members=[json.loads(x) for x in m.splitlines()]
 assert len(rows)==11000 and len({x['row'] for x in rows})==11000
 assert len(members)==4288
 seed=collections.defaultdict(set);glyph_seed=collections.defaultdict(set);seed_rows=[];seed_unparsed=[]
 for x in rows:
  g=re.sub(r'\d+$','',x['form'])
  if len(g)!=1:continue
  for v in x['pinyin'].split('/'):
   t=parse_token(split_clusters(v.strip()))
   if t and structure(t[0]):
    seed[t[0]].add(x['row']);glyph_seed[g].add(t[0]);seed_rows.append((x['row'],g,t[0]))
   else:seed_unparsed.append(x['row'])
 # Curated source-observed witnesses for frequent syllables absent from single-character rows.
 # Every split must reconstruct the exact marked source spelling and glyph count.
 manual={'什么':['shén','me'],'怎么':['zěn','me'],'白色':['bái','sè'],'宾馆':['bīn','guǎn'],'努力':['nǔ','lì'],'否则':['fǒu','zé'],'民族':['mín','zú'],'偶尔':['ǒu','ěr'],'森林':['sēn','lín'],'孙女':['sūn','nǚ'],'尊重':['zūn','zhòng'],'昂贵':['áng','guì'],'嗓子':['sǎng','zi'],'丧失':['sàng','shī'],'蛋糕':['dàn','gāo']}
 manual_rows={};manual_seed=collections.defaultdict(set);manual_glyph=collections.defaultdict(set)
 for x in rows:
  if x['form'] not in manual:continue
  parts=manual[x['form']];assert len(parts)==len(x['form'])
  assert ''.join(parts)==re.sub(r"[\s'’\-]+",'',x['pinyin']).casefold(),x
  tokens=[parse_token(split_clusters(v)) for v in parts];assert all(t and structure(t[0]) for t in tokens)
  manual_rows[x['row']]=[t[0] for t in tokens]
  for g,t in zip(x['form'],tokens):manual_seed[t[0]].add(x['row']);manual_glyph[g].add(t[0])
 observed=set(seed)|set(manual_seed)
 def analyze(x,v):
  g=re.sub(r'\d+$','',x['form']);parts=re.split(r"[\s'’\-]+",v.strip());cs=[];boundaries=set()
  for part in parts:
   if not part:continue
   cs.extend(split_clusters(part));boundaries.add(len(cs))
  cs=tuple(cs);n=len(g)
  # Exact source boundaries preserved; each glyph maps to one syllable unless final 儿 is an explicit r suffix.
  @functools.lru_cache(None)
  def rec(pos,k):
   if pos==len(cs):return ((),) if k==n else ()
   if k>=n:return ()
   stop=min(t for t in boundaries if t>pos);out=[]
   for end in range(pos+1,min(stop,pos+7)+1):
    raw=cs[pos:end];erhua=False;tok=parse_token(raw);advance=1
    if k==n-2 and g[-1]=='儿' and end==len(cs) and raw[-1]=='r':
     t=parse_token(raw[:-1]);
     if t and t[0]!='e' and t[0] in observed:tok=t;advance=2;erhua=True
    if not tok or tok[0] not in observed:continue
    base,tone,spelled=tok
    for tail in rec(end,k+advance):
     out.append(((k,advance,base,tone,spelled,erhua),)+tail)
     if len(out)>64:return tuple(out[:65])
   return tuple(out)
  candidates=rec(0,0)
  if not candidates:return 'UNRESOLVED_NO_OBSERVED_SEGMENTATION',[],0
  if len(candidates)>64:return 'HOLD_TOO_MANY_CANDIDATES',[],len(candidates)
  # Glyph-specific evidence can disambiguate if competing segmentations have different observed support.
  # Never override marked spelling; candidate count records unresolved alternatives.
  def score(c):return sum(base in glyph_seed[g[k]] or base in manual_glyph[g[k]] for k,_,base,*_ in c)
  original_count=len(candidates)
  if x['row'] in manual_rows:
   exact=[c for c in candidates if [t[2] for t in c]==manual_rows[x['row']]];assert len(exact)==1;candidates=tuple(exact)
  best=max(map(score,candidates));top=[c for c in candidates if score(c)==best]
  if len(top)!=1:return 'HOLD_AMBIGUOUS_SEGMENTATION',[],len(candidates)
  c=top[0];status='CURATED_SOURCE_SEGMENTATION' if x['row'] in manual_rows else 'UNIQUE_OBSERVED_SEGMENTATION' if len(candidates)==1 else 'GLYPH_SUPPORTED_CANDIDATE'
  return status,[dict(glyph_index=k+1,character=g[k:k+adv],syllable=base,tone_mark=tone,source_spelling=spelling+('r' if erhua else ''),erhua=erhua,initial=structure(base)[0],final=structure(base)[1],special_i=structure(base)[2],single_glyph_support=base in glyph_seed[g[k]],curated_word_support=base in manual_glyph[g[k]]) for k,adv,base,tone,spelling,erhua in c],original_count
 result=[];edges=[]
 for x in rows:
  for vi,v in enumerate(x['pinyin'].split('/'),1):
   s,segments,n=analyze(x,v);result.append(dict(row=x['row'],level=x['level'],pdf_page=x['pdf_page'],variant=vi,source_spelling=v,status=s,candidate_count=n,segments=segments))
   for si,y in enumerate(segments,1):edges.append(dict(row=x['row'],level=x['level'],variant=vi,position=si,**y))
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE source(row INTEGER PRIMARY KEY,level TEXT,pdf_page INTEGER);CREATE TABLE variant(row INTEGER REFERENCES source(row),variant INTEGER,status TEXT,payload TEXT,PRIMARY KEY(row,variant));CREATE TABLE syllable(form TEXT PRIMARY KEY,payload TEXT);CREATE TABLE segment(row INTEGER,variant INTEGER,pos INTEGER,syllable TEXT REFERENCES syllable(form),payload TEXT,PRIMARY KEY(row,variant,pos),FOREIGN KEY(row,variant) REFERENCES variant(row,variant));CREATE TABLE member(mode TEXT,level TEXT,row INTEGER,character TEXT,PRIMARY KEY(mode,level,row));')
 c.executemany('INSERT INTO source VALUES(?,?,?)',[(x['row'],x['level'],x['pdf_page']) for x in rows]);c.executemany('INSERT INTO variant VALUES(?,?,?,?)',[(x['row'],x['variant'],x['status'],js(x)) for x in result]);syllables=[dict(form=b,initial=structure(b)[0],final=structure(b)[1],special_i=structure(b)[2],observed_single_char_rows=sorted(seed[b]),curated_word_rows=sorted(manual_seed[b]),qualification='OBSERVED_SOURCE_SYLLABLE_NOT_EXHAUSTIVE_STANDARD') for b in sorted(observed)];c.executemany('INSERT INTO syllable VALUES(?,?)',[(x['form'],js(x)) for x in syllables]);c.executemany('INSERT INTO segment VALUES(?,?,?,?,?)',[(x['row'],x['variant'],x['position'],x['syllable'],js(x)) for x in edges]);c.executemany('INSERT INTO member VALUES(?,?,?,?)',[(x['mode'],x['level'],x['row'],x['form']) for x in members]);c.commit()
 assert c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall();c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM source').fetchone()==(11000,)
 assert c.execute('SELECT count(*) FROM segment WHERE syllable="notasyllable"').fetchone()==(0,)
 assert c.execute('SELECT count(*) FROM segment JOIN variant USING(row,variant) WHERE status LIKE "HOLD%" OR status LIKE "UNRESOLVED%"').fetchone()==(0,)
 # Group by full reading variant, not word/meaning or character independent pronunciation.
 counts=[dict(level=l,status=s,n=n) for l,s,n in c.execute('SELECT level,status,count(*) FROM source JOIN variant USING(row) GROUP BY level,status ORDER BY level,status')]
 hsk_counts={};chars=collections.defaultdict(set)
 for e in edges:
  if e['single_glyph_support'] and not e['erhua'] and len(e['character'])==1:chars[e['character']].add(e['syllable'])
 for m in members:
  if m['form'] in chars:k=(m['mode'],m['level']);hsk_counts[k]=hsk_counts.get(k,0)+1
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for name,rs in [('syllable-index',syllables),('reading-variants',result),('reading-segments',edges)]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/(name+'.jsonl')).write_bytes(b);files[name]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_SOURCE_OBSERVED_HSK_PINYIN_INDEX',archive_sha256=ARCHIVE,vocab_sha256=VOCAB,scheme_source_graph_sha256=SCHEME_PIN,orthography_source_graph_sha256=ORTHOGRAPHY_PIN,source_rows=len(rows),source_variants=len(result),observed_syllables=len(syllables),single_char_seed_rows=len({i for i,_,_ in seed_rows}),unparsed_seed_rows=len(set(seed_unparsed)),curated_word_seed_count=len(manual_rows),segment_edges=len(edges),status_by_level=counts,member_with_single_glyph_supported_observation=[dict(mode=m,level=l,n=n) for (m,l),n in sorted(hsk_counts.items())],erhua_segments=sum(x['erhua'] for x in edges),unmarked_segments=sum(x['tone_mark'] is None for x in edges),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Observed segmentation candidate only; absence of tone mark is not automatically neutral-tone certification. Source row and variant preserved; glyph matching not independent reading or sense assertion. Candidate inventory from single-character source entries and 15 curated original word witnesses, not exhaustive legal syllables. No HSK wordlist republished. Structural projection of prior 1958 and 2012 source graphs embedded in builder.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
