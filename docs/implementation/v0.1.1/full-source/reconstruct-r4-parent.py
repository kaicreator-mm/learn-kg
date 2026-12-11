import pathlib,json,hashlib,zipfile,collections
p=pathlib.Path('.'); sha=lambda b:hashlib.sha256(b).hexdigest()
js=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
z=zipfile.ZipFile('parent-recovery.zip');assert sha((p/'parent-recovery.zip').read_bytes())=='252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c'
base='knowledge/v0.1.1/chinese-integrated-r4-merged/'; mb=z.read(base+'chinese.manifest.json');assert sha(mb)=='d0c51b47f98c007b98c3f369d953f90c5d1879fb6d5cf566e330991654fe7f87';m=json.loads(mb)
data={}
for f in m['files']:
 b=z.read(base+f['path']);assert sha(b)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for r in map(json.loads,b.splitlines()):assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53066
receipts=json.loads((p/'replay-fetch-receipt.json').read_text());assert len(receipts)==45 and all(x['status']=='PASS' for x in receipts)
steps=[]
for x in receipts:
 b=(p/'replay-deltas'/f"{x['level']}-{x['n']:02}.jsonl").read_bytes();assert sha(b)==x['actual_sha256']
 rows=list(map(json.loads,b.splitlines()));assert len(set(r['stable_id'] for r in rows))==len(rows)
 new=0
 for r in rows:
  k=r['stable_id'];new+=k not in data
  if k in data:assert (data[k]['kind'],data[k]['owner'])==(r['kind'],r['owner'])
  data[k]=r
 steps.append(dict(level=x['level'],chapter=x['n'],commit=x['commit'],blob_sha=x['blob_sha'],delta_sha256=sha(b),delta_rows=len(rows),added=new,total=len(data)))
assert len(data)==53667
versions=collections.Counter()
def bind(x):
 if isinstance(x,list):return [bind(v) for v in x]
 if isinstance(x,dict):
  y={k:bind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version'].startswith('0.1.1-hsk-integrated-r4-'):
   versions[x['version']]+=1;y['version']='0.1.1-hsk-integrated-r4-owner-l3sy01'
  return y
 return x
data={k:bind(v) for k,v in data.items()}
dest=p/'reconstructed-parent';dest.mkdir(exist_ok=True);m['version']='0.1.1-hsk-integrated-r4-owner-l3sy01';m['files']=[]
for owner in m['owners']:
 b=''.join(js(r)+'\n' for r in sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id'])).encode()
 (dest/(owner+'.jsonl')).write_bytes(b);m['files'].append(dict(format='JSONL_RECORDS',path=owner+'.jsonl',record_count=sum(r['owner']==owner for r in data.values()),sha256=sha(b)))
b=b'# R4 owner level 3 syllabus reverse 01 candidate\n\nExact L3C18 parent plus direct syllabus residual candidates. No release promotion.\n';(dest/'README.md').write_bytes(b);m['files'].append(dict(format='MARKDOWN',path='README.md',record_count=0,sha256=sha(b)))
b=(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();(dest/'chinese.manifest.json').write_bytes(b)
h=sha(b);expected='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
print(json.dumps(dict(manifest=h,expected=expected,exact=h==expected,counts=collections.Counter(r['kind'] for r in data.values()),versions=versions,files=m['files']),ensure_ascii=False))
receipt=dict(status='EXACT_PARENT_MANIFEST_RECONSTRUCTED' if h==expected else 'HOLD_MANIFEST_MISMATCH',source_archive_sha256=sha((p/'parent-recovery.zip').read_bytes()),base_manifest_sha256=sha(mb),manifest_sha256=h,expected_manifest_sha256=expected,record_count=len(data),files=m['files'],steps=steps,version_rebind_counts=versions)
(p/'parent-replay-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
assert h==expected
