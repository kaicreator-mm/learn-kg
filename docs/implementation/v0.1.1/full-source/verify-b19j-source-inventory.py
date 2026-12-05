"""Reconcile pinned S01 inventory with active Source records; not a semantic coverage metric."""
import collections, hashlib, json, pathlib, sys
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readlines(p):return [json.loads(s) for s in p.read_text().splitlines()]
here=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
files=root/'files.jsonl';sources=root/'sources.jsonl'
assert sha(files)=='39223126c6e41fd595816da41dd3270717aee919059fed5ccc178f6a937ca9d2'
assert sha(sources)=='de94eabcb2065f22dde7d8e72e4d202dfb90f8e797addebd7ca4e46c8018259d'
f=readlines(files);s=readlines(sources)
reg=here/'b19j-source-registry.json'
a={x['sha256']:x['records'] for x in json.loads(reg.read_text())['groups']}
assert len(f)==1533 and len(s)==1444 and len(a)==62
assert len({x['sha256'] for x in s})==1444
assert {x['sha256'] for x in f}=={x['sha256'] for x in s}
assert set(a)<= {x['sha256'] for x in s}
totals=collections.defaultdict(collections.Counter)
root_missing=[]
priority=collections.defaultdict(collections.Counter)
for x in s:
 c,=x['category_hints']
 if c=='project':continue
 hit=x['sha256'] in a
 totals[c]['file_identities']+=1
 totals[c]['active_source_identity_matches']+=int(hit)
 if not hit:totals[c]['no_active_source_identity_match']+=1
 if c=='foundation' and not hit:
  root_missing.append(dict(sha256=x['sha256'],paths=x['paths'],file_id=x['preferred_file_id'],status='CHECK_PRIOR_PROVENANCE_AND_ACTUAL_CONTENT'))
bysha=collections.defaultdict(list)
for x in f:bysha[x['sha256']].append(x)
for x in s:
 c,=x['category_hints']
 if c=='project':continue
 pr=min(v['priority'] for v in bysha[x['sha256']])
 priority[c+':'+pr]['inventory_identities']+=1
 priority[c+':'+pr]['active_source_identity_matches']+=int(x['sha256'] in a)
assert sum(v['file_identities'] for v in totals.values())==1443
assert sum(v['active_source_identity_matches'] for v in totals.values())==62
assert len(root_missing)==4
out=dict(scope='S01 historical inventory provider SHA256 compared with B19J active Source identifiers; exact matches only; no current live-inventory or content completeness claim',inventory_folder='1hJBZIjRjMxTNDc1GN2VeKyF3hHhH2Vb9',files_sha256=sha(files),sources_sha256=sha(sources),registry_sha256=sha(reg),categories={k:dict(v) for k,v in totals.items()},priority_counts={k:dict(v) for k,v in priority.items()},root_missing=root_missing,limits=['Source identity match does not establish full content extraction, professional qualification or learning effect','No match does not prove unread: legacy provenance and direct canonical assets may represent the file without an active Source record','S01 is a historical inventory, not a fresh live listing','Priority derives from filenames/path, not research quality','File bytes differ from semantic identity; duplicate byte identities not independent evidence'])
(here/'b19j-inventory-reconciliation.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,sort_keys=True))
