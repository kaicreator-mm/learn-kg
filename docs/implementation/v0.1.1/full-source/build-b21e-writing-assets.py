#!/usr/bin/env python3
"""B21E-R3: HSK writing glyph assets; source observations, no normative stroke claims."""
import argparse,base64,collections,gzip,hashlib,html,io,json,math,pathlib,re,sqlite3,tarfile,zipfile,xml.etree.ElementTree as ET
SYL='336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'
SRI='nbQwM+MaryGoq7pBMIZLCd3lFq03nXuJuwku1+6UbjL58uU+9OULVcMkoNvNuJSoIV7f1bbPRfD4D/LQa5S7qg=='
TARSHA1='09ce12eb1c47d86aeb33313e622f17ba5cbac1ad'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def rows(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def write(p,rs):p.write_text(''.join(js(x)+'\n' for x in rs))
def main():
 p=argparse.ArgumentParser();p.add_argument('--syllabus',type=pathlib.Path,required=True);p.add_argument('--graph',type=pathlib.Path,required=True);p.add_argument('--package',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 assert sha(a.syllabus.read_bytes())==SYL
 with zipfile.ZipFile(a.syllabus) as z:members=[json.loads(s) for s in z.read('character-memberships.jsonl').decode().splitlines()]
 targets=[r for r in members if r['mode']=='write' and r['level']!='7-9'];assert len(targets)==len({r['form'] for r in targets})==700
 rec=json.loads((a.graph/'receipt.json').read_text())
 assert rec['projection_git_blob']=='958596181920de27d118aab233caeba9b5e01a97'
 for name in ('observations.jsonl','occurrences.jsonl','stroke_maps.jsonl'):
  assert sha((a.graph/name).read_bytes())==rec['files'][name]['sha256']
 obs={r['character']:r for r in rows(a.graph/'observations.jsonl') if r['source']=='mmh'}
 strokes=collections.defaultdict(list)
 for r in rows(a.graph/'stroke_maps.jsonl'):strokes[r['observation']].append(r)
 b=a.package.read_bytes();assert hashlib.sha1(b).hexdigest()==TARSHA1 and base64.b64encode(hashlib.sha512(b).digest()).decode()==SRI
 out=a.out;out.mkdir(parents=True,exist_ok=True);assets=out/'assets';assets.mkdir(exist_ok=True);samples=out/'samples';samples.mkdir(exist_ok=True)
 assets_rows=[];stroke_rows=[];alignment=[];missing=[];sample_chars=set('爱永国我青水木明问')
 with tarfile.open(fileobj=io.BytesIO(gzip.decompress(b)),mode='r:') as t:
  files={m.name:m for m in t.getmembers() if m.isfile()}
  lic=[name for name in files if name=='package/ARPHICPL.TXT'];assert len(lic)==1
  (out/'ARPHICPL.TXT').write_bytes(t.extractfile(files[lic[0]]).read())
  metadata=json.loads(t.extractfile(files['package/package.json']).read());assert metadata['name']=='hanzi-writer-data' and metadata['version']=='2.0.1'
  # Locate exactly one JSON by basename, prefer package root/data paths; never extract arbitrary tar paths.
  for r in targets:
   c=r['form'];names=[n for n in files if n.rsplit('/',1)[-1]==c+'.json']
   if not names:missing.append(c);continue
   assert len(names)==1,(c,names);name=names[0];raw=t.extractfile(files[name]).read();d=json.loads(raw)
   path=d['strokes'];med=d['medians'];rad=d.get('radStrokes',[])
   assert isinstance(path,list) and 0<len(path)==len(med)
   assert all(isinstance(s,str) and s.startswith('M ') and re.fullmatch(r'[MmLlHhVvCcSsQqTtAaZz0-9+., eE-]+',s) for s in path),(c,'path syntax')
   assert all(isinstance(m,list) and len(m)>=2 and all(isinstance(pt,list) and len(pt)==2 and all(type(v) in (int,float) and math.isfinite(v) for v in pt) for pt in m) for m in med),(c,'median')
   assert isinstance(rad,list) and len(set(rad))==len(rad) and all(type(i)==int and 0<=i<len(path) for i in rad),(c,'radical index')
   (assets/(c+'.json')).write_bytes(raw)
   assets_rows.append(dict(character=c,level=r['level'],source_row=r['row'],pdf_page=r['pdf_page'],asset_path='assets/'+c+'.json',package_path=name,sha256=sha(raw),git_blob=blob(raw),stroke_count=len(path),median_count=len(med),radical_stroke_indices=rad))
   mm=obs[c];ss=sorted(strokes[mm['id']],key=lambda q:q['stroke_index'])
   assert [s['stroke_index'] for s in ss]==list(range(len(ss)))
   count_match=len(ss)==len(path);all_leaf=bool(ss) and all(q['status']=='LEAF_PATH' for q in ss)
   state='COUNT_MATCH_COMPLETE_PATH_CANDIDATE' if count_match and all_leaf else 'COUNT_MATCH_INCOMPLETE_PATH' if count_match else 'COUNT_MISMATCH'
   alignment.append(dict(character=c,writer_stroke_count=len(path),mmh_path_count=len(ss),status=state,mmh_observation=mm['id'],source_ordinal_only=True,semantic_equivalence=False))
   for i,(s,m) in enumerate(zip(path,med)):
    stroke_rows.append(dict(character=c,stroke_index=i,radical_index=i in rad,median_points=len(m),mmh_candidate_occurrence=ss[i]['occurrence'] if count_match and ss[i]['status']=='LEAF_PATH' else None,alignment_status=state))
   if c in sample_chars:
    # Static ordered stroke sheets, asset coordinate system, not normative evidence.
    n=len(path);w=124*min(n,6);h=145*((n+5)//6)
    svg=['<!-- Derived from hanzi-writer-data 2.0.1 / Make Me a Hanzi / Arphic font data. 2026-12-04: arranged unmodified stroke outlines into ordered colored learning frames; see ARPHICPL.TXT in archive. -->',f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">']
    for i in range(n):
     x=(i%6)*124;y=(i//6)*145
     svg.append(f'<rect x="{x+3}" y="{y+3}" width="118" height="118" fill="white" stroke="#ddd"/><g transform="translate({x+5} {y+105}) scale(.11 -.11)">')
     for j,s in enumerate(path):svg.append(f'<path fill="{("#17756b" if j==i else "#333" if j<i else "#ddd")}" d="{html.escape(s,quote=True)}"/>')
     svg.append(f'</g><text x="{x+62}" y="{y+139}" text-anchor="middle" font-size="12">{i+1}/{n}</text>')
    svg.append('</svg>');s=''.join(svg);ET.fromstring(s);(samples/(c+'.svg')).write_text(s)
 assert not missing,missing
 write(out/'assets.jsonl',assets_rows);write(out/'stroke-index.jsonl',stroke_rows);write(out/'alignment.jsonl',alignment)
 conn=sqlite3.connect(':memory:');conn.execute('PRAGMA foreign_keys=ON')
 conn.executescript('CREATE TABLE asset(c TEXT PRIMARY KEY,level TEXT,n INTEGER);CREATE TABLE stroke(c TEXT REFERENCES asset(c),i INTEGER,radical INTEGER,points INTEGER,candidate TEXT,status TEXT,PRIMARY KEY(c,i));CREATE TABLE alignment(c TEXT PRIMARY KEY REFERENCES asset(c),state TEXT);')
 conn.executemany('INSERT INTO asset VALUES(?,?,?)',[(r['character'],r['level'],r['stroke_count']) for r in assets_rows])
 conn.executemany('INSERT INTO stroke VALUES(?,?,?,?,?,?)',[(r['character'],r['stroke_index'],int(r['radical_index']),r['median_points'],r['mmh_candidate_occurrence'],r['alignment_status']) for r in stroke_rows])
 conn.executemany('INSERT INTO alignment VALUES(?,?)',[(r['character'],r['status']) for r in alignment]);conn.commit()
 assert conn.execute('PRAGMA foreign_key_check').fetchall()==[] and conn.execute('PRAGMA integrity_check').fetchone()==('ok',)
 conn.execute('PRAGMA query_only=ON')
 assert conn.execute('SELECT count(*) FROM asset').fetchone()==(700,)
 assert conn.execute('SELECT count(*) FROM (SELECT a.c FROM asset a LEFT JOIN stroke s ON a.c=s.c GROUP BY a.c HAVING count(s.i)!=a.n)').fetchone()==(0,)
 assert conn.execute('SELECT count(*) FROM stroke WHERE candidate IS NOT NULL AND status=\'COUNT_MISMATCH\'').fetchone()==(0,)
 assert conn.execute("SELECT n FROM asset WHERE c='青'").fetchone()==(8,)
 counts=dict(conn.execute('SELECT state,count(*) FROM alignment GROUP BY state'));conn.close()
 files={str(f.relative_to(out)):{'bytes':f.stat().st_size,'sha256':sha(f.read_bytes())} for f in sorted(out.rglob('*')) if f.is_file() and f.name!='receipt.json'}
 receipt=dict(status='ACTUAL_700_WRITING_ASSET_PACK_VERIFIED',package=dict(name='hanzi-writer-data',version='2.0.1',registry_sha1=TARSHA1,integrity='sha512-'+SRI,sha256=sha(b),declared_git_head='ad1a9905cada18d07630acc27d438b070d753ec0',license='Arphic Public License; original notice included'),syllabus_sha256=SYL,source_graph_projection=rec['projection_git_blob'],targets=700,assets=len(assets_rows),stroke_records=len(stroke_rows),radical_index_count=sum(len(r['radical_stroke_indices']) for r in assets_rows),radical_nonempty=sum(bool(r['radical_stroke_indices']) for r in assets_rows),alignment=counts,sample_svg_count=len(list(samples.glob('*.svg'))),by_level=dict(collections.Counter(r['level'] for r in assets_rows)),query_witness={'fk':0,'integrity':'ok','query_only':True,'connections_closed':True,'asset_stroke_counts_match':700,'mismatch_no_cross_source_candidate':True},file_manifest=files,limitations='Source graphics and ordinal alignment candidates, not verified normative stroke order or geometric segmentation equality. Path syntax and median validity checks do not establish correct stroke order. Static sample SVG XML parsed, not visually or learner validated. Different package pin from R1 Git commit. No canonical promotion, public redistribution or professional qualification.')
 (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='file_manifest'},ensure_ascii=False))
if __name__=='__main__':main()
