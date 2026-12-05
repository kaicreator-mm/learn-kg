"""Actual candidate successor consumption, grade-ledger reconciliation, and fixture routing.
Usage: python verify-r4-l1-01-r3.py SNAPSHOT_ROOT MAP FIXTURES
Text task fixtures are authored by implementer, not independent assessment or automatic grading.
"""
import json,hashlib,pathlib,sys,tempfile,shutil,collections,sqlite3
root=pathlib.Path(sys.argv[1]).resolve();mpath=pathlib.Path(sys.argv[2]);fpath=pathlib.Path(sys.argv[3])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
m=read(mpath);fixtures=read(fpath)
p=root/'knowledge/v0.1.1/chinese-integrated-r4-l1-01'
mp=p/'chinese.manifest.json';assert sha(mp)==m['candidate_manifest_sha256']
manifest=read(mp);key=('chinese',manifest['version'])
levels=collections.defaultdict(set)
for line in (p/'coverage-ledger.jsonl').read_text().splitlines():
 r=json.loads(line)
 for id in r['linked_ids']:levels[id].add(r['level'])
sys.path.insert(0,str(root))
from tools.knowledge_import import importer as imp
cat={key:imp.ManifestPin(str(mp.relative_to(root)),sha(mp))}
for dep in manifest['dependencies']:
 for e in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  v=read(e)
  if (v['package_id'],v['version'])==(dep['package_id'],dep['version']):
   assert sha(e)==dep['manifest_sha256'];cat[(v['package_id'],v['version'])]=imp.ManifestPin(str(e.relative_to(root)),sha(e))
profile=root/'docs/implementation/v0.1.1/full-source/b21t-reuse'
for n,h in {'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}.items():assert sha(profile/n)==h
with tempfile.TemporaryDirectory(prefix='r4-grade-profile-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json');imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
try:
 run=im.run(key);c=im.connections[key];counts=collections.Counter();unique=collections.defaultdict(set);idx={};fixture_results=[]
 for n,t in enumerate(m['targets'],1):
  assert c.execute('select count(*) from record_sourcemembership where stable_id=?',(t['target_id'],)).fetchone()==(1,)
  for d in t['descriptors']:
   counts['descriptors']+=1;ids=set()
   for a in d['senses']:
    id=a['id'];assert id not in ids;ids.add(id)
    row=c.execute('select gloss,lexeme_ref from record_sense where stable_id=?',(id,)).fetchone();assert row
    assert c.execute('select lemma from record_lexeme where stable_id=?',(json.loads(row[1])['stable_id'],)).fetchone()==(a['label'],)
    assert sorted(levels[id])==a['ledger_levels'],(id,levels[id],a['ledger_levels'])
    role='L1_LINKED_SUPPORT_CANDIDATE' if '1' in levels[id] else 'CROSS_LEVEL_SUPPORT_ONLY'
    assert role==a['use_role'];counts[role]+=1;unique[role].add(id)
   g=set(d['constructions']);claims=set(d.get('pragmatic_claims',[]))
   for id in g:assert c.execute('select meaning from record_construction where stable_id=?',(id,)).fetchone()
   for id in claims:assert c.execute('select statement from record_claim where stable_id=?',(id,)).fetchone()
   idx[(n,d['ordinal'])]=(g|claims,ids)
 for f in fixtures['tasks']:
  k=(f['target'],f['descriptor']);available,_=idx[k]
  assert set(f['knowledge'])<=available,(k,set(f['knowledge'])-available)
  assert f['response']!=f['reject'] and f['fields'] and f['reason']
  fixture_results.append(dict(target=k[0],descriptor=k[1],knowledge=f['knowledge'],status='ROUTED_TO_EXISTING_KNOWLEDGE',assessment='NOT_SCORED'))
 assert counts['descriptors']==24 and sum(counts[k] for k in unique)==206
 assert not (unique['L1_LINKED_SUPPORT_CANDIDATE']&unique['CROSS_LEVEL_SUPPORT_ONLY'])
 assert len(fixture_results)==8 and len({r['target'] for r in fixture_results})==6
 for conn in im.connections.values():
  assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 conns=list(im.connections.values())
finally:im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
print(json.dumps(dict(status='ACTUAL_GRADE_LEDGER_AND_FIXTURE_ROUTING_VERIFIED',candidate_manifest_sha256=sha(mp),map_sha256=sha(mpath),fixture_sha256=sha(fpath),counts=dict(counts),unique={k:len(v) for k,v in unique.items()},fixtures=fixture_results,packages=run['packages'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),independent_application='NOT_PERFORMED',professional_acceptance='NOT_PERFORMED',textbook='UNACQUIRED'),ensure_ascii=False,sort_keys=True))
