#!/usr/bin/env python3
"""S6A: source-qualified identity candidates and selected-example edges.
Run with --source-dir containing s1.json ... s4.json exact Git blobs.
No PDF reread, no automatic normative Unicode equivalence or HSK promotion.
"""
import argparse, collections, hashlib, json, pathlib, re, sqlite3
PINS=['a7f071dfa5a06ea16ccaa3032ab302dae7c715f2','2f3945e7aa4119d09eab47b61f68da097fe5fb13','b69a17386aaee034d3e99a4c08ea798e17e0005a','b4360df5fa85999dfd8dac80ae055fff4e5884d0']
PDF='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def han(s): return len(s)==1 and 0x3400<=ord(s)<=0x9fff
def build(src,out):
 ds=[]
 for i,pin in enumerate(PINS,1):
  b=(src/f's{i}.json').read_bytes(); assert blob(b)==pin
  ds.append(json.loads(b))
 byserial={}; membership={}; locations={}
 for page,xs,ys in ds[0]['page_grid']['pages']:
  start=1 if page==10 else 0
  for i in range(start,len(ys)-1):
   locations[len(locations)+1]=(page,i-start+1,[xs[0]/2,ys[i]/2,xs[1]/2,ys[i+1]/2])
 for i,d in enumerate(ds):
  for r in d['components']:
   s=r['serial']; assert s not in byserial
   byserial[s]=(r,PINS[i])
  for r in d['common_character_components']:
   s=r['serial']; assert s not in membership
   membership[s]=(r,PINS[i])
 assert set(byserial)==set(locations)==set(range(1,515)) and len(membership)==311
 ids=[]; edges=[]; chars=set(); review=[]
 for s,(r,pin) in sorted(byserial.items()):
  page,row,rect=locations[s]
  assert r.get('pdf_page',page)==page
  m=re.fullmatch(r'([\u3400-\u9fff])（[^）]+）',r['name'])
  common=s in membership
  candidate=m[1] if m and common else None
  status='COMMON_SINGLE_CHARACTER_NAME_CANDIDATE' if candidate else 'SOURCE_GLYPH_LOCATOR_ONLY'
  rec=dict(serial=s,group=r['group'],name=r['name'],pdf_sha256=PDF,pdf_page=page,table_row=row,glyph_rect_pt=rect,source_blob=pin,common_membership=common,unicode_candidate=candidate,status=status)
  if common:
   cm,cp=membership[s]
   rec['common_evidence']=dict(pdf_page=cm['pdf_page'],row=cm['row'],source_blob=cp)
  if candidate:
   rec['codepoint_candidate']=f'U+{ord(candidate):04X}'
  else:
   review.append(dict(serial=s,reason='COMMON_NAME_ALIAS_OR_MULTIPLE_LABELS' if common else 'NONCOMMON_OR_UNQUALIFIED_GLYPH_IDENTITY',pdf_page=page,table_row=row))
  ids.append(rec)
  ex=r['examples_selected']
  assert ex and all(han(c) for c in ex) and len(ex)==len(set(ex))
  for j,c in enumerate(ex,1):
   chars.add(c)
   edges.append(dict(serial=s,character=c,selected_order=j,relation='SOURCE_SELECTED_EXAMPLE',pdf_page=page,table_row=row,source_blob=pin,coverage='SELECTED_NOT_FULL_ROW',qualification='INHERITED_VISUAL_TRANSCRIPTION_CANDIDATE'))
 conn=sqlite3.connect(':memory:');conn.execute('PRAGMA foreign_keys=ON')
 conn.executescript('''
 CREATE TABLE comp(serial INTEGER PRIMARY KEY,group_id INTEGER NOT NULL,name TEXT NOT NULL,unicode_candidate TEXT,common_member INTEGER NOT NULL,page INTEGER NOT NULL,row_no INTEGER NOT NULL,UNIQUE(page,row_no));
 CREATE TABLE example_char(glyph TEXT PRIMARY KEY);
 CREATE TABLE example_edge(serial INTEGER REFERENCES comp(serial),glyph TEXT REFERENCES example_char(glyph),selected_order INTEGER NOT NULL,PRIMARY KEY(serial,glyph),UNIQUE(serial,selected_order));
 CREATE TABLE unresolved(serial INTEGER PRIMARY KEY REFERENCES comp(serial),reason TEXT NOT NULL);
 ''')
 conn.executemany('INSERT INTO comp VALUES(?,?,?,?,?,?,?)',[(r['serial'],r['group'],r['name'],r['unicode_candidate'],int(r['common_membership']),r['pdf_page'],r['table_row']) for r in ids])
 conn.executemany('INSERT INTO example_char VALUES(?)',[(c,) for c in sorted(chars)])
 conn.executemany('INSERT INTO example_edge VALUES(?,?,?)',[(r['serial'],r['character'],r['selected_order']) for r in edges])
 conn.executemany('INSERT INTO unresolved VALUES(?,?)',[(r['serial'],r['reason']) for r in review])
 conn.commit();assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
 assert conn.execute('PRAGMA integrity_check').fetchone()==('ok',)
 conn.execute('PRAGMA query_only=ON')
 assert conn.execute('SELECT count(*) FROM comp WHERE unicode_candidate IS NOT NULL AND common_member=0').fetchone()==(0,)
 assert conn.execute('SELECT count(*) FROM comp WHERE unicode_candidate IS NOT NULL').fetchone()==(308,)
 assert conn.execute('SELECT count(*) FROM unresolved').fetchone()==(206,)
 assert conn.execute('SELECT serial FROM comp WHERE common_member=1 AND unicode_candidate IS NULL ORDER BY serial').fetchall()==[(138,),(139,),(471,)]
 assert conn.execute('SELECT count(DISTINCT serial) FROM example_edge').fetchone()==(514,)
 assert conn.execute('SELECT count(*) FROM example_edge').fetchone()==(1126,)
 assert conn.execute('SELECT count(*) FROM comp WHERE unicode_candidate IS NULL AND serial NOT IN(SELECT serial FROM unresolved)').fetchone()==(0,)
 witnesses={}
 for ch in ('清','请','晴','睛','国','明','朋'):
  witnesses[ch]=[dict(serial=s,name=n) for s,n in conn.execute('SELECT c.serial,c.name FROM comp c JOIN example_edge e USING(serial) WHERE e.glyph=? ORDER BY c.serial',(ch,))]
 for ch,rs in witnesses.items():
  assert rs==[dict(serial=i,name=r['name']) for i,(r,_) in sorted(byserial.items()) if ch in r['examples_selected']]
 assert any(witnesses.values())
 assert conn.execute('SELECT count(*) FROM example_edge WHERE glyph=?',('A',)).fetchone()==(0,)
 conn.close()
 out.mkdir(parents=True,exist_ok=True)
 files={}
 for name,rs in [('component-identities.jsonl',ids),('example-characters.jsonl',[dict(character=c) for c in sorted(chars)]),('selected-example-edges.jsonl',edges),('glyph-identity-review.jsonl',review)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(out/name).write_bytes(b);files[name]={'rows':len(rs),'sha256':sha(b)}
 receipt=dict(status='ACTUAL_S6A_SOURCE_SELECTED_EXAMPLES_AND_IDENTITY_CANDIDATES',pdf_sha256=PDF,source_git_blobs=PINS,components=len(ids),common_members=len(membership),single_character_name_candidates=sum(r['unicode_candidate'] is not None for r in ids),locator_only=len(review),unresolved_common_serials=[138,139,471],distinct_example_characters=len(chars),selected_example_edges=len(edges),rows_with_selected_examples=514,witnesses=witnesses,files=files,sqlite=dict(foreign_key_violations=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Inherited selected-example transcription only; selected order is not original complete row order. No new PDF reread, no full examples, no glyph-cell visual comparison, no normative Unicode or component-of claims, no HSK membership alignment. Candidate codepoints are name-based and common-table-qualified only. Noncommon and ambiguous labels stay locator-only. No independent professional acceptance.')
 (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 return receipt
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-dir',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 print(js(build(a.source_dir,a.out)))
if __name__=='__main__':main()
