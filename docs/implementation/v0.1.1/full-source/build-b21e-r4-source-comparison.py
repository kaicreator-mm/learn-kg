#!/usr/bin/env python3
"""R4 bounded source comparisons; no claim of GF normative row verification."""
import argparse,collections,hashlib,json,pathlib,sqlite3,zipfile
PINS={'syllabus':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','projection':'af8629d72ae89272ee7517187622472c69a756a1','source_blob':'41c07f0d46e08d554ff389275f833c1b9db87645','license_blob':'0e259d42c996742e9e3cba14c677129b2c1b6311'}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text().splitlines() if s]
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('syllabus','projection','graph','assets','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();assert sha(a.syllabus.read_bytes())==PINS['syllabus'];assert blob(a.projection.read_bytes())==PINS['projection']
 with zipfile.ZipFile(a.syllabus) as z:m=[json.loads(s) for s in z.read('character-memberships.jsonl').decode().splitlines()]
 targets={r['form']:r for r in m if r['mode']=='read' and r['level']!='7-9'}
 writes={r['form']:r for r in m if r['mode']=='write' and r['level']!='7-9'}
 assert len(targets)==1940 and len(writes)==700
 gr=json.loads((a.graph/'receipt.json').read_text());assert gr['projection_git_blob']=='958596181920de27d118aab233caeba9b5e01a97'
 for n in ('observations.jsonl','occurrences.jsonl','comparisons.jsonl'):assert sha((a.graph/n).read_bytes())==gr['files'][n]['sha256']
 ar=json.loads((a.assets/'receipt.json').read_text());assert ar['package']['sha256']=='72baf3d82b114e60d6e40ea05f24d2262a05cd39d544e2f322ba2fceb7beff15'
 assert sha((a.assets/'assets.jsonl').read_bytes())==ar['file_manifest']['assets.jsonl']['sha256']
 assets={r['character']:r for r in rows(a.assets/'assets.jsonl')};assert set(assets)==set(writes)
 seq=[];count=[];seen=set()
 for n,c,cp,k,s,gb,gbidx in rows(a.projection):
  assert c in targets and c not in seen and int(cp[2:],16)==ord(c) and len(s)==int(k) and set(s)<=set('12345');seen.add(c)
  assert not gb or set(gb)<=set('12345')
  seq.append(dict(character=c,level=targets[c]['level'],source_sort_index=int(n),codepoint=cp,stroke_count=int(k),sequence=s,alternate_gb_sequence=gb or None,alternate_gb_sort_index=gbidx or None,authority='THIRD_PARTY_COMPILED_NOT_GF_ROW_VERIFIED'))
  if c in writes:
   asset=assets[c];assert sha((a.assets/asset['asset_path']).read_bytes())==asset['sha256']
   count.append(dict(character=c,write_level=writes[c]['level'],reference_sequence=s,reference_count=int(k),writer_count=asset['stroke_count'],status='COUNT_AGREE' if int(k)==asset['stroke_count'] else 'COUNT_DIFFERENT',order_equivalence='NOT_EVALUATED',alternate_gb_count=len(gb) if gb else None))
 assert seen==set(targets) and len(count)==700
 observations={r['id']:r for r in rows(a.graph/'observations.jsonl')}
 by=collections.defaultdict(list);occ=collections.defaultdict(list)
 for o in observations.values():by[o['character'],o['source']].append(o)
 for r in rows(a.graph/'occurrences.jsonl'):occ[r['observation']].append(r)
 def signature(id):
  rs=occ[id];assert rs
  leaves=[r for r in rs if r['kind']=='GLYPH'];layout=[(r['path'],r['token']) for r in rs if r['kind']=='LAYOUT']
  return dict(root=next(r['token'] for r in rs if r['path']=='/'),layout=layout,leaf_count=len(leaves),leaf_multiset=sorted(r['token'] for r in leaves))
 def category(x,y):
  if x['layout']==y['layout']:return 'SAME_LAYOUT_DIFFERENT_LEAF_GLYPHS'
  if x['leaf_multiset']==y['leaf_multiset']:return 'SAME_LEAF_MULTISET_DIFFERENT_GROUPING_OR_ORDER'
  if x['root']==y['root'] and x['leaf_count']==y['leaf_count']:return 'SAME_ROOT_AND_LEAF_COUNT_DIFFERENT_TREE'
  if x['root']==y['root']:return 'SAME_ROOT_DIFFERENT_GRANULARITY'
  return 'DIFFERENT_ROOT_LAYOUT'
 queue=[];cc=collections.Counter()
 for r in rows(a.graph/'comparisons.jsonl'):
  if r['status']!='EXACT_DIFFERENT':continue
  c=r['character'];source=r['pair'].split(':')[1];mm=by[c,'mmh'][0];sig=signature(mm['id']);alt=[]
  for o in by[c,source]:
   if o['status']!='PARSED_COMPOUND':continue
   other=signature(o['id']);alt.append(dict(observation=o['id'],category=category(sig,other)))
  assert alt
  categories=sorted(set(o['category'] for o in alt))
  for cat in categories:cc[source+':'+cat]+=1
  queue.append(dict(character=c,level=targets[c]['level'],write_priority=c in writes,pair=r['pair'],mmh_observation=mm['id'],alternatives=alt,categories=categories,status='HOLD_SOURCE_DIFFERENCE_NOT_ERROR'))
 assert len(queue)==384
 queue.sort(key=lambda r:(not r['write_priority'],int(r['level']),r['character'],r['pair']))
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE sequence(c TEXT PRIMARY KEY,level TEXT,seq TEXT,n INTEGER);CREATE TABLE writing(c TEXT PRIMARY KEY REFERENCES sequence(c),status TEXT);CREATE TABLE diff(c TEXT REFERENCES sequence(c),pair TEXT,priority INTEGER,categories TEXT,PRIMARY KEY(c,pair));')
 c.executemany('INSERT INTO sequence VALUES(?,?,?,?)',[(r['character'],r['level'],r['sequence'],r['stroke_count']) for r in seq])
 c.executemany('INSERT INTO writing VALUES(?,?)',[(r['character'],r['status']) for r in count])
 c.executemany('INSERT INTO diff VALUES(?,?,?,?)',[(r['character'],r['pair'],r['write_priority'],js(r['categories'])) for r in queue]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',)
 c.execute('PRAGMA query_only=ON')
 assert c.execute('SELECT count(*) FROM sequence WHERE length(seq)=n').fetchone()==(1940,)
 assert c.execute('SELECT count(*) FROM writing').fetchone()==(700,)
 assert c.execute('SELECT count(*) FROM diff').fetchone()==(384,)
 assert c.execute("SELECT seq FROM sequence WHERE c='青'").fetchone()==('11212511',)
 counts=dict(c.execute('SELECT status,count(*) FROM writing GROUP BY status'))
 unique=c.execute('SELECT count(DISTINCT c) FROM diff').fetchone()[0];priority=c.execute('SELECT count(*) FROM diff WHERE priority=1').fetchone()[0];pu=c.execute('SELECT count(DISTINCT c) FROM diff WHERE priority=1').fetchone()[0]
 c.close()
 a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('sequences.jsonl',seq),('writing-count-comparison.jsonl',count),('decomposition-review-queue.jsonl',queue)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]={'rows':len(rs),'sha256':sha(b)}
 r=dict(status='ACTUAL_SOURCE_COMPARISON_AND_TRIAGE',source=dict(repository='takushun-wu/han-ideographs-stroke-order',commit='9fda75e04642ea9aec17afa0434c91b2fd6a90df',path='order.tsv',full_rows=29167,blob=PINS['source_blob'],license='CC0-1.0',license_blob=PINS['license_blob']),source_projection_blob=PINS['projection'],projection_sha256=sha(a.projection.read_bytes()),read_count=1940,writing_count=700,writing_comparison=counts,writing_count_differences=[r for r in count if r['status']=='COUNT_DIFFERENT'],different_pair_count=len(queue),different_character_count=unique,writing_priority_pairs=priority,writing_priority_chars=pu,category_counts=dict(cc),category_note='Multiple alternatives may produce multiple categories for one pair; no correctness adjudication.',alternate_gb_sequences=sum(bool(r['alternate_gb_sequence']) for r in seq),files=files,query_witness={'fk':0,'integrity':'ok','query_only':True,'connections_closed':True},limitations='Third-party compiled five-category codes only, not GF0023 per-row verification; counts agreement does not establish order; raw glyph differences retained, not normalized, not errors; no official GF0011/GF0014 qualification or canonical promotion.')
 (a.out/'receipt.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':main()
