"""Reconcile exact R4 candidate deltas with restored B19L; no release promotion."""
import collections,hashlib,json,pathlib,shutil,sqlite3,sys,tempfile
root=pathlib.Path(sys.argv[1]).resolve(); here=root/'docs/implementation/v0.1.1/full-source'
base=root/'knowledge/v0.1.1/chinese-integrated-b19l'; dest=root/'knowledge/v0.1.1/chinese-integrated-r4-merged'
ver='0.1.1-hsk-integrated-r4-merged'
pins=[
 ('r4-l1-01-canonical-delta.jsonl','bf4fb1687b1bb185e60e4f41c26f3edf209582be996959b6e661a17d64a2c789',16,'0.1.1-hsk-integrated-r4-l1-01'),
 ('r4-03-textbook-canonical-delta.jsonl','5812b6a8a2b1963bb6ba6cd15070c4b44b22ff5bc672d99cddd3500894332359',6,'0.1.1-hsk-integrated-r4-textbook-delta'),
 ('r4-03-new-hsk-sample-canonical-delta.jsonl','3197353faa9a7be596f4e6fd79ee985c761f88caedbaf5bd4a1815bbce2b6aa9',5,'0.1.1-hsk-integrated-r4-new-hsk-sample'),
 ('r4-03-course1-crosswalk-canonical-delta.jsonl','489fb790c0c14d7b4657b08424efa34e7586e82ce77de44a3497cd11c070861e',13,'0.1.1-hsk-integrated-r4-course1-crosswalk'),
 ('r4-owner-c04-canonical-delta.jsonl','3e2d9dff4cf0b0cd09c25ad671ca49617e5f8ca64c16df022c17319e6a01d988',10,'0.1.1-hsk-integrated-r4-owner-c04')]
versions={p[3] for p in pins}|{'0.1.1-hsk-integrated-b19l'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def bind(x):
 if isinstance(x,list):return [bind(v) for v in x]
 if isinstance(x,dict):
  y={k:bind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version'] in versions:y['version']=ver
  return y
 return x
def ref(id):return dict(kind='Claim',stable_id=id,owner='H04',package_id='chinese',version=ver)
mp=base/'chinese.manifest.json';m=read(mp)
assert sha(mp)=='a8796bd12b5a8c575e331a75042e17ff96e4050eb4d06e4b96df353f8c4e8028'
data={}
for f in m['files']:
 p=base/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for raw in p.read_text().splitlines():
   r=bind(json.loads(raw));assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53019
baseline={k:js(v) for k,v in data.items()}; added=[];enriched=[];source_hashes={}
expected_updates={'H04.CORE.G02':'H04.R4TB.C04.C01','H04.B21P.P386R11':'H04.R4TB.C04.C02','H04.CORE.G11':'H04.R4TB.C04.C04'}
for filename,h,n,v in pins:
 p=here/filename;assert sha(p)==h
 rows=list(map(json.loads,p.read_text().splitlines()));assert len(rows)==n
 for raw in rows:
  for q in raw['provenance']:
   path=root/q['source_path'];assert sha(path)==q['source_sha256'];source_hashes[q['source_path']]=q['source_sha256']
  r=bind(raw);k=r['stable_id']
  if k in data:
   assert filename==pins[-1][0] and k in expected_updates and k not in enriched
   old=data[k];assert r['claim_refs']==old['claim_refs']+[ref(expected_updates[k])]
   assert {x:y for x,y in old.items() if x!='claim_refs'}=={x:y for x,y in r.items() if x!='claim_refs'}
   enriched.append(k)
  else:added.append(k)
  data[k]=r
assert len(added)==47 and len(data)==53066 and set(enriched)==set(expected_updates)
g10='H04.R4L101.G10';g15='H04.B02.G15';c03='H04.R4TB.C04.C03'
assert '承前' in data[g10]['pattern'] and '进行' in data[g10]['negative_boundary']
assert data[c03]['kind']=='Claim' and '承接上文' in data[c03]['statement']
assert ref(c03) not in data[g10]['claim_refs'] and ref(c03) not in data[g15]['claim_refs']
data[g10]['claim_refs'].append(ref(c03))
assert all(js(data[k])==v for k,v in baseline.items() if k not in enriched)
dest.mkdir(parents=True,exist_ok=True);m['version']=ver;m['files']=[]
for owner in m['owners']:
 p=dest/(owner+'.jsonl');rows=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rows));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rows),sha256=sha(p)))
p=dest/'README.md';p.write_text('# R4 merged candidate\n\nExact five historical deltas replayed against B19L. Candidate only; no independent professional, application or release acceptance.\n');m['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
out=dest/'chinese.manifest.json';dump(out,m);shutil.copyfile(base/'coverage-ledger.jsonl',dest/'coverage-ledger.jsonl')
ledger=collections.defaultdict(set)
for x in map(json.loads,(dest/'coverage-ledger.jsonl').read_text().splitlines()):
 for i in x['linked_ids']:ledger[i].add(x['level'])
sys.path.insert(0,str(root));from tools.knowledge_import import importer as imp
key=('chinese',ver);cat={key:imp.ManifestPin(str(out.relative_to(root)),sha(out))}
for dep in m['dependencies']:
 for p in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  v=read(p)
  if (v['package_id'],v['version'])==(dep['package_id'],dep['version']):
   assert sha(p)==dep['manifest_sha256'];cat[(v['package_id'],v['version'])]=imp.ManifestPin(str(p.relative_to(root)),sha(p))
profile=here/'b21t-reuse'
for n,h in {'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}.items():assert sha(profile/n)==h
counts=collections.Counter()
with tempfile.TemporaryDirectory(prefix='r4-merge-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json');imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
 try:
  run=im.run(key);c=im.connections[key];assert c.execute('select count(*) from local_registry').fetchone()==(53066,)
  for k in added:
   r=data[k];col='meaning' if r['kind']=='Construction' else 'statement';table='record_'+r['kind'].lower()
   assert c.execute(f'select {col} from {table} where stable_id=?',(k,)).fetchone()==(r[col],)
   assert c.execute('select status from local_registry where stable_id=?',(k,)).fetchone()==('CANDIDATE',)
  for k,v in {**expected_updates,g10:c03}.items():
   assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(k,v)).fetchone()==(1,)
  assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(g15,c03)).fetchone()==(0,)
  for target in read(here/'r4-l1-01-knowledge-map-r5.json')['targets']:
   assert c.execute('select count(*) from record_sourcemembership where stable_id=?',(target['target_id'],)).fetchone()==(1,)
   counts['targets']+=1
   for d in target['descriptors']:
    counts['descriptors']+=1
    for s in d['senses']:
     assert c.execute('select count(*) from record_sense where stable_id=?',(s['id'],)).fetchone()==(1,)
     assert ledger[s['id']]==set(s['ledger_levels']),s
     counts['senses']+=1
    for kind,table in [('constructions','record_construction'),('pragmatic_claims','record_claim')]:
     for k in d.get(kind,[]):
      assert c.execute(f'select count(*) from {table} where stable_id=?',(k,)).fetchone()==(1,)
      counts[kind]+=1
  assert dict(counts)==dict(targets=6,descriptors=24,senses=206,constructions=102,pragmatic_claims=13),counts
  assert c.execute('select count(*) from record_sense').fetchone()==(5489,)
  assert c.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
  conns=list(im.connections.values())
  for conn in conns:assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
delta=here/'r4-merged-canonical-delta.jsonl';delta.write_text(''.join(js(data[k])+'\n' for k in added+enriched))
rec=dict(status='ACTUAL_R4_MERGED_CANDIDATE_IMPORT',base_manifest_sha256=sha(mp),historical_candidate_manifests=['1a4ee1af5638b949a95bcd6b83ee9d72751f2029a2843b57810a47a79de4ab26','7abd2e44bd6e47cfc208989b143a7c8f80dd76940f87f88de5f8a98f92105a08'],replayed_delta_pins=[dict(path=p,sha256=h,rows=n) for p,h,n,v in pins],provenance_hashes=source_hashes,manifest_sha256=sha(out),delta_sha256=sha(delta),added_records=47,enriched_baseline_records=3,unchanged_baseline_records=53016,new_candidate_evidence_links={g10:c03},excluded_evidence_links={g15:c03},counts=dict(counts),packages=run['packages'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',rights='HOLD',boundary='Exact historical deltas replayed; historical manifests not rebuilt byte-for-byte; B19L remains formal baseline.')
dump(here/'r4-merged-import-receipt.json',rec);print(js(rec))
