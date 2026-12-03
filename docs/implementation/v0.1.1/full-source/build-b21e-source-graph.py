#!/usr/bin/env python3
"""B21E-R2: deterministic source graph, not canonical HanCharacter claims.
Usage: python build-b21e-source-graph.py --syllabus source.zip --projection projection.jsonl --out output
Optional --raw-dir containing dictionary.txt,cjk-decomp.txt,ids.txt regenerates projection from pinned full files.
"""
import argparse, pathlib, json, hashlib, zipfile, collections, re, sqlite3
PINS={'dictionary.txt':'55c9492d36590079e1e851f98b3c46bc8733f91e','cjk-decomp.txt':'11d97ff2ade1c33489581073fecf4ababd12e132','ids.txt':'de48f8bc6300fcc41f1888424383139ea0935e55'}
PROJ='958596181920de27d118aab233caeba9b5e01a97'
SYL='336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'
SOURCES={'mmh':('skishore/makemeahanzi','bddc96d41bef78427ed0e034e9f7e31d71fd1b92','dictionary.txt','LGPL-3.0-or-later'),'decomp':('amake/cjk-decomp','c29b391fd6267e7a3541387e03a3dd60b1cd34d1','cjk-decomp.txt','multi-license per README; MIT option candidate'),'ids':('cjkvi/cjkvi-ids','86b4d16159f0079437870408f0ca186e529015db','ids.txt','CHISE terms; redistribution qualification HOLD')}
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def js(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def readrows(b):return [json.loads(x) for x in b.decode().splitlines() if x]
def extract(raw_dir,chars):
 raw={}
 for n,pin in PINS.items():
  b=(raw_dir/n).read_bytes();assert blob(b)==pin,n;raw[n]=b.decode().split('\n')
 target=set(chars);m={};d={};v=collections.defaultdict(list)
 for i,s in enumerate(raw['dictionary.txt'],1):
  if not s:continue
  r=json.loads(s);c=r['character']
  if c not in target:continue
  assert c not in m
  e=r.get('etymology') or {}
  m[c]=[i,r['decomposition'],r['radical'],r['pinyin'],r.get('matches'),e.get('type'),e.get('semantic'),e.get('phonetic')]
 for i,s in enumerate(raw['cjk-decomp.txt'],1):
  c,sep,r=s.partition(':')
  if sep and c in target:assert c not in d;d[c]=[i,r]
 for i,s in enumerate(raw['ids.txt'],1):
  a=s.split('\t')
  if not s.startswith('#') and len(a)>=3 and a[1] in target:v[a[1]].append([i,a[0],*a[2:]])
 assert set(m)==set(d)==set(v)==target
 return ''.join(js([c,m[c],d[c],v[c]])+'\n' for c in chars).encode()
OPS='⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻'
def parse(s):
 if not s or any(c in s for c in '?？&[]') or any(c.isspace() for c in s):return None
 a=list(s);i=0
 def walk():
  nonlocal i
  if i>=len(a):raise ValueError()
  c=a[i];i+=1
  if c in OPS:return (c,[walk() for _ in range(3 if c in '⿲⿳' else 2)])
  cp=ord(c)
  if cp<0x2e80 or 0x2ff0<=cp<=0x2fff or 0x3000<=cp<0x31c0 or 0x3200<=cp<0x3400:raise ValueError()
  return(c,[])
 try:
  r=walk();return r if i==len(a) else None
 except ValueError:return None
def simple(s):
 m=re.fullmatch(r'([ad])\(([^,()]+),([^,()]+)\)',s)
 if m and len(m[2])==len(m[3])==1:return ('⿰' if m[1]=='a' else '⿱')+m[2]+m[3]
def walk(t,path=()):
 yield path,t[0],bool(t[1])
 for i,x in enumerate(t[1]):yield from walk(x,path+(i,))
def pathstr(p):return '/'+ '/'.join(map(str,p)) if p else '/'
def main():
 p=argparse.ArgumentParser();p.add_argument('--syllabus',type=pathlib.Path,required=True);p.add_argument('--projection',type=pathlib.Path,required=True);p.add_argument('--raw-dir',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 assert sha(a.syllabus.read_bytes())==SYL
 with zipfile.ZipFile(a.syllabus) as z:members=readrows(z.read('character-memberships.jsonl'))
 members=[r for r in members if r['level']!='7-9']
 chars=[r['form'] for r in members if r['mode']=='read']
 assert len(chars)==len(set(chars))==1940 and len(members)==2640
 if a.raw_dir:
  b=extract(a.raw_dir,chars);assert blob(b)==PROJ;a.projection.write_bytes(b)
 b=a.projection.read_bytes();assert blob(b)==PROJ
 rows=readrows(b);assert [r[0] for r in rows]==chars
 out=a.out;out.mkdir(parents=True,exist_ok=True)
 t=collections.defaultdict(list)
 for k,(repo,commit,file,license) in SOURCES.items():t['sources'].append(dict(id=k,repository=repo,commit=commit,file=file,git_blob=PINS[file],license=license,qualification='SOURCE_OBSERVATION_ONLY'))
 for c in chars:t['characters'].append(dict(id=f'U+{ord(c):04X}',glyph=c))
 for r in members:
  assert r['form'] in chars
  t['memberships'].append(dict(id=f"{r['mode']}:{r['level']}:{r['row']}",character=r['form'],level=r['level'],mode=r['mode'],pdf_page=r['pdf_page'],source_row=r['row']))
 # row numbers are source locators. Each source variant is distinct.
 comparisons=collections.Counter()
 for c,m,d,variants in rows:
  mid=c+':mmh:0';did=c+':decomp:0'
  def obs(id,source,line,raw,parsed,**meta):
   tree=parse(parsed) if parsed else None
   status='PARSED_COMPOUND' if tree and tree[1] else 'TERMINAL_ONLY' if tree else 'RAW_UNPARSED'
   t['observations'].append(dict(id=id,character=c,source=source,line=line,raw=raw,parsed_ids=parsed if tree else None,status=status,**meta))
   paths={}
   if tree:
    for path,g,operator in walk(tree):
     q=pathstr(path);paths[q]=not operator
     t['occurrences'].append(dict(id=id+q,observation=id,path=q,parent=id+pathstr(path[:-1]) if path else None,token=g,kind='LAYOUT' if operator else 'GLYPH'))
   return tree,paths
  mt,mp=obs(mid,'mmh',m[0],m[1],m[1],radical_raw=m[2],pinyin_raw=m[3],etymology_type=m[5],semantic_raw=m[6],phonetic_raw=m[7])
  dt,dp=obs(did,'decomp',d[0],d[1],simple(d[1]),conversion='SIMPLE_BINARY_ONLY')
  vv=[]
  for j,r in enumerate(variants):
   assert int(r[1][2:],16)==ord(c)
   for k,s in enumerate(r[2:]):
    it,ip=obs(f'{c}:ids:{j}:{k}','ids',r[0],s,s,source_field=k+3)
    if it and it[1]:vv.append(s)
  for idx,path in enumerate(m[4] or []):
   q=pathstr(path) if isinstance(path,list) and all(type(x)==int and x>=0 for x in path) else None
   ok=q is not None and mp.get(q)==True
   t['stroke_maps'].append(dict(id=mid+':'+str(idx),observation=mid,stroke_index=idx,path=path,occurrence=mid+q if ok else None,status='LEAF_PATH' if ok else 'UNRESOLVED'))
  if mt and mt[1]:
   comparisons['mmh_compound']+=1
   if m[4] and all(isinstance(q,list) and all(type(x)==int and x>=0 for x in q) and mp.get(pathstr(q))==True for q in m[4]):comparisons['mmh_complete_leaf_stroke_paths']+=1
  for src,vals in [('ids',vv),('decomp',[simple(d[1])] if dt and dt[1] else [])]:
   state='NOT_COMPARABLE'
   if mt and mt[1] and vals:state='EXACT_AGREE' if m[1] in vals else 'EXACT_DIFFERENT'
   t['comparisons'].append(dict(character=c,pair='mmh:'+src,status=state))
   comparisons[src+':'+state]+=1
 # Store ordered occurrences and original observations separately, not semantic component_of edges.
 conn=sqlite3.connect(':memory:');conn.execute('PRAGMA foreign_keys=ON')
 conn.executescript("""
 CREATE TABLE sources(id TEXT PRIMARY KEY);
 CREATE TABLE chars(glyph TEXT PRIMARY KEY);
 CREATE TABLE memberships(id TEXT PRIMARY KEY,character TEXT REFERENCES chars(glyph),level TEXT,mode TEXT);
 CREATE TABLE observations(id TEXT PRIMARY KEY,character TEXT REFERENCES chars(glyph),source TEXT REFERENCES sources(id),status TEXT,raw TEXT);
 CREATE TABLE occurrences(id TEXT PRIMARY KEY,observation TEXT REFERENCES observations(id),path TEXT,parent TEXT REFERENCES occurrences(id),token TEXT,kind TEXT,UNIQUE(observation,path));
 CREATE TABLE strokes(id TEXT PRIMARY KEY,observation TEXT REFERENCES observations(id),stroke_index INTEGER,occurrence TEXT REFERENCES occurrences(id),status TEXT,UNIQUE(observation,stroke_index));
 CREATE TABLE comparisons(character TEXT REFERENCES chars(glyph),pair TEXT,status TEXT,PRIMARY KEY(character,pair));
 """)
 conn.executemany('INSERT INTO sources VALUES(?)',[(r['id'],) for r in t['sources']])
 conn.executemany('INSERT INTO chars VALUES(?)',[(r['glyph'],) for r in t['characters']])
 conn.executemany('INSERT INTO memberships VALUES(?,?,?,?)',[(r['id'],r['character'],r['level'],r['mode']) for r in t['memberships']])
 conn.executemany('INSERT INTO observations VALUES(?,?,?,?,?)',[(r['id'],r['character'],r['source'],r['status'],r['raw']) for r in t['observations']])
 conn.executemany('INSERT INTO occurrences VALUES(?,?,?,?,?,?)',[(r['id'],r['observation'],r['path'],r['parent'],r['token'],r['kind']) for r in t['occurrences']])
 conn.executemany('INSERT INTO strokes VALUES(?,?,?,?,?)',[(r['id'],r['observation'],r['stroke_index'],r['occurrence'],r['status']) for r in t['stroke_maps']])
 conn.executemany('INSERT INTO comparisons VALUES(?,?,?)',[(r['character'],r['pair'],r['status']) for r in t['comparisons']])
 conn.commit()
 assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
 assert conn.execute('PRAGMA integrity_check').fetchone()==('ok',)
 conn.execute('PRAGMA query_only=ON')
 assert conn.execute('SELECT count(*) FROM (SELECT character FROM observations GROUP BY character HAVING count(DISTINCT source)=3)').fetchone()==(1940,)
 assert conn.execute("SELECT count(*) FROM memberships WHERE mode='write'").fetchone()==(700,)
 q=conn.execute("SELECT DISTINCT o.character FROM observations o JOIN occurrences x ON x.observation=o.id WHERE o.source='mmh' AND x.kind='GLYPH' AND x.token='青' AND x.path!='/' ORDER BY o.character").fetchall()
 assert set('清请晴情睛')<=set(r[0] for r in q)
 assert conn.execute("SELECT token FROM occurrences WHERE observation='清:mmh:0' AND path IN('/0','/1') ORDER BY path").fetchall()==[('氵',),('青',)]
 assert conn.execute("SELECT count(*) FROM strokes WHERE observation='清:mmh:0' AND status='LEAF_PATH'").fetchone()==(11,)
 assert conn.execute("SELECT count(*) FROM occurrences WHERE observation='朋:mmh:0' AND kind='GLYPH' AND token='月'").fetchone()==(2,)
 assert conn.execute("SELECT count(*) FROM strokes s JOIN occurrences x ON s.occurrence=x.id WHERE s.observation!=x.observation").fetchone()==(0,)
 assert comparisons['mmh_compound']==1779 and comparisons['mmh_complete_leaf_stroke_paths']==1770
 assert comparisons['ids:EXACT_AGREE']==1343 and comparisons['ids:EXACT_DIFFERENT']==207
 assert comparisons['decomp:EXACT_AGREE']==1158 and comparisons['decomp:EXACT_DIFFERENT']==177
 family=conn.execute("SELECT x.token,count(DISTINCT o.character) FROM occurrences x JOIN observations o ON o.id=x.observation WHERE x.kind='GLYPH' AND x.path!='/' AND o.source='mmh' GROUP BY x.token ORDER BY count(DISTINCT o.character) DESC,x.token").fetchall()
 t['component_productivity']=[dict(source='mmh',glyph=g,distinct_target_characters=n,scope='HSK1-6_SOURCE_GRAPH_ONLY') for g,n in family]
 conn.close()
 files={}
 for k,rs in sorted(t.items()):
  payload=''.join(js(r)+'\n' for r in rs).encode();(out/(k+'.jsonl')).write_bytes(payload);files[k+'.jsonl']={'rows':len(rs),'sha256':sha(payload)}
 receipt={'status':'ACTUAL_SOURCE_GRAPH_AND_SQLITE_QUERY_VERIFIED','scope':'HSK1-6 read 1940/write 700; auxiliary excluded','projection_git_blob':PROJ,'projection_sha256':sha(b),'syllabus_sha256':SYL,'files':files,'comparisons':dict(comparisons),'query_witness':{'all_three_source_identity':1940,'write_members':700,'qing_family_count':len(q),'qing_family_expected_five_present':True,'qing_ordered_parts_and_11_stroke_paths':True,'peng_repeated_components':True,'cross_observation_stroke_links':0,'fk_violations':0,'integrity':'ok','query_only':True,'connections_closed':True},'limits':'Source-local structure only; unparsed data retained; no source equivalence, normative radical/stroke/etymology, visual asset coverage, canonical import, learner outcomes or independent professional review. Component productivity is graph frequency, not pedagogical or phonetic productivity.'}
 (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':main()
