"""Reconcile existing grammar source memberships with reverified rows.
Usage: python verify-r4-02-grammar-memberships.py SNAPSHOT_ROOT B17_ARCHIVE
Scope: exact source identity and pattern locator, not full grammar semantics.
"""
import json,pathlib,collections,zipfile,re,hashlib,sys
root=pathlib.Path(sys.argv[1]);archive=pathlib.Path(sys.argv[2])
p=root/'knowledge/v0.1.1/chinese-integrated-r4-l1-01'
def sha(b):return hashlib.sha256(b).hexdigest()
mp=p/'chinese.manifest.json'
assert sha(mp.read_bytes())=='077c33bf1bf4eca1ac9ae4b62fca1a15b165b208981a815105966d2ca3940a12'
manifest=json.loads(mp.read_bytes())
rs={}
for f in manifest['files']:
 b=(p/f['path']).read_bytes();assert sha(b)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for s in b.splitlines():
   r=json.loads(s);assert r['stable_id'] not in rs;rs[r['stable_id']]=r
assert len(rs)==53035
m=[r for r in rs.values() if r['kind']=='SourceMembership' and r['section']=='HSK语法大纲']
assert len(m)==462
with zipfile.ZipFile(archive) as z:
 b=z.read('grammar-table-rows.jsonl');assert sha(b)=='c3818d0f67248adaa7b6a9a049c461affc5ccf86e09c46db9f58339e8a177b06'
 rows=list(map(json.loads,b.splitlines()))
idx=collections.defaultdict(list)
for x in rows:idx[(x['level'],str(x['pdf_page']))].append(x)
counts=collections.Counter();cover=collections.defaultdict(list);issues=[];empty_content=[]
for r in m:
 f={x['name']:x['value'] for x in r['raw_fields']};pool=idx[(f['level'],f['pdf_page'])];pat=f['source_pattern'];loc=re.search(r'\.P(\d+)R(\d+)\.MEMBER$',r['stable_id'])
 if loc:
  cand=[x for x in pool if x['table_row']==int(loc[2]) and x['pdf_page']==int(loc[1])]
  if len(cand)==1 and pat==cand[0]['cells'][3]:status='ID_EXACT_CONTENT'
  elif len(cand)==1 and cand[0]['cells'][3]=='' and pat==cand[0]['cells'][2]:
   status='ID_EXACT_SUBCATEGORY_EMPTY_CONTENT';empty_content.append(r['stable_id'])
  else:status='ID_MISMATCH'
 else:
  cand=[x for x in pool if pat==x['cells'][3] and pat]
  status='UNIQUE_EXACT_CONTENT' if len(cand)==1 else 'AMBIGUOUS' if cand else 'UNMATCHED'
 counts[status]+=1
 if status in ('ID_EXACT_CONTENT','ID_EXACT_SUBCATEGORY_EMPTY_CONTENT','UNIQUE_EXACT_CONTENT'):
  x=cand[0];cover[(x['pdf_page'],x['table_row'])].append(r['stable_id'])
  for ref in r['semantic_refs']:
   assert ref['kind']=='Construction' and rs[ref['stable_id']]['kind']=='Construction'
 else:issues.append(dict(member=r['stable_id'],status=status))
missing=[dict(level=x['level'],page=x['pdf_page'],row=x['table_row']) for x in rows if (x['pdf_page'],x['table_row']) not in cover]
print(json.dumps(dict(status='ACTUAL_EXISTING_GRAMMAR_MEMBER_SOURCE_RECONCILIATION',manifest_sha256=sha(mp.read_bytes()),historical_rows_sha256=sha(b),source_rows=len(rows),member_records=len(m),counts=dict(counts),distinct_rows=len(cover),covered_by_level=dict(collections.Counter(x['level'] for x in rows if (x['pdf_page'],x['table_row']) in cover)),empty_content_subcategory_members=empty_content,duplicate_source_row_members=[dict(page=k[0],row=k[1],members=v) for k,v in sorted(cover.items()) if len(v)>1],missing_rows=missing,missing_by_level=dict(collections.Counter(x['level'] for x in missing)),issues=issues,boundary='Exact row or subcategory label and typed Construction identity only; not comprehensive coverage of every subpattern, grammar meaning, official qualification or learning achievement.'),ensure_ascii=False,sort_keys=True))
