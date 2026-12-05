import pathlib,json,hashlib,collections,sys
p=pathlib.Path(sys.argv[1]);m=json.load(sys.stdin);sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(p/'chinese.manifest.json').read_bytes();assert sha(raw)==m['manifest'];rs={}
for f in json.loads(raw)['files']:
 b=(p/f['path']).read_bytes();assert sha(b)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for s in b.splitlines():
   r=json.loads(s);assert r['stable_id'] not in rs;rs[r['stable_id']]=r
assert len(rs)==53046
lv=collections.defaultdict(set)
for line in (p/'coverage-ledger.jsonl').read_text().splitlines():
 x=json.loads(line)
 for i in x['linked_ids']:lv[i].add(x['level'])
c=collections.Counter()
for t in m['targets']:
 assert rs[t['id']]['kind']=='SourceMembership'
 for d in t['descriptors']:
  c['descriptors']+=1
  for s in d['senses']:
   r=rs[s['id']];assert r['kind']=='Sense' and rs[r['lexeme_ref']['stable_id']]['lemma']==s['label']
   assert sorted(lv[s['id']])==s['levels'];c['sense_refs']+=1
  for k,kind in [('constructions','Construction'),('claims','Claim')]:
   assert len(d[k])==len(set(d[k]))
   for i in d[k]:assert rs[i]['kind']==kind;c[k]+=1
print(json.dumps(dict(status='ACTUAL_MANIFEST_MAP_REFERENCE_CHECK',manifest_sha256=sha(raw),counts=dict(c),scope='full 24-descriptor sidecar identity and level check, not independent semantics or repeated SQLite import'),ensure_ascii=False))
