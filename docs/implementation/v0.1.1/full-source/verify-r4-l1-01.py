"""Verify R4-L1-01 exact source and candidate support through the existing importer.
Usage: python verify-r4-l1-01.py SNAPSHOT_ROOT KNOWLEDGE_MAP SEMANTIC_RECONCILIATION
No official membership, independent assessment, or canonical relation claims.
"""
import hashlib,json,pathlib,sys,tempfile,shutil,sqlite3
root=pathlib.Path(sys.argv[1]).resolve()
mpath=pathlib.Path(sys.argv[2]); spath=pathlib.Path(sys.argv[3])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
m=read(mpath);s=read(spath)
base=root/'knowledge/v0.1.1/chinese-integrated-b19l/chinese.manifest.json'
assert sha(base)==m['parent_manifest_sha256']==s['baseline_manifest_sha256']
manifest=read(base);ver=manifest['version'];key=('chinese',ver)
sys.path.insert(0,str(root))
from tools.knowledge_import import importer as imp
profile=root/'docs/implementation/v0.1.1/full-source/b21t-reuse'
pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
for n,h in pins.items():assert sha(profile/n)==h
cat={key:imp.ManifestPin(str(base.relative_to(root)),sha(base))}
for dep in manifest['dependencies']:
 for p in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  x=read(p)
  if (x['package_id'],x['version'])==(dep['package_id'],dep['version']):
   assert sha(p)==dep['manifest_sha256']
   cat[(x['package_id'],x['version'])]=imp.ManifestPin(str(p.relative_to(root)),sha(p))
with tempfile.TemporaryDirectory(prefix='r4-profile-') as td:
 t=pathlib.Path(td)
 shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json')
 shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json')
 imp.DB01=t;imp.IF01=profile/'interface-contract.json'
 im=imp.Importer(root,mode='research',catalog=cat)
 result=im.run(key)
c=im.connections[key]
counts={'targets':0,'descriptors':0,'sense_refs':0,'construction_refs':0}
unique_s=set();unique_g=set();support={}
try:
 assert len(m['targets'])==len(s['targets'])==6
 for t,u in zip(m['targets'],s['targets']):
  assert t['target_id']==u['target_id']
  assert c.execute('select count(*) from record_sourcemembership where stable_id=?',(t['target_id'],)).fetchone()==(1,)
  counts['targets']+=1
  assert len(t['descriptors'])==len(u['descriptors'])==4
  for d,v in zip(t['descriptors'],u['descriptors']):
   assert d['ordinal']==v['ordinal'] and d['source_hash']==v['text_sha256'] and d['modalities']==v['semantic_modalities']
   counts['descriptors']+=1
   seen=set()
   for a in d['senses']:
    sid=a['id'];assert sid not in seen;seen.add(sid)
    row=c.execute('select s.gloss,s.lexeme_ref,r.status from record_sense s join local_registry r using(package_id,version,stable_id) where s.stable_id=?',(sid,)).fetchone()
    assert row and row[0] and row[2]=='CANDIDATE',(sid,row)
    lid=json.loads(row[1])['stable_id']
    assert c.execute('select lemma from record_lexeme where stable_id=?',(lid,)).fetchone()==(a['label'],),(a,row)
    unique_s.add(sid);counts['sense_refs']+=1
   for gid in d['constructions']:
    row=c.execute('select s.pattern,s.meaning,r.status from record_construction s join local_registry r using(package_id,version,stable_id) where s.stable_id=?',(gid,)).fetchone()
    assert row and row[0] and row[1] and row[2]=='CANDIDATE',(gid,row)
    unique_g.add(gid);counts['construction_refs']+=1
   support[(t['target_id'],d['ordinal'])]=seen
 # Project-authored consumption checks: task+descriptor must retrieve specific senses.
 # These test routing/lookup, not independent assessment or linguistic scoring.
 def get(target,ordinal):return support[(f'H04.B13.MEMBERSHIP.TASK.L1.{target:02d}',ordinal)]
 probes=[(1,2,'H03.B03.L0199.SENSE','H03.B01.L8557fdb270481271.SENSE'),(2,2,'H03.B01.Lee0b189f4900c306.SENSE','H03.B03.L0241.SENSE'),(3,2,'H03.B01.L8557fdb270481271.SENSE','H03.B03.L0199.SENSE'),(4,3,'H03.B03.L0227.SENSE','H03.B04.L0413.SENSE'),(5,2,'H03.B04.L0413.SENSE','H03.B03.L0227.SENSE'),(6,1,'H03.B03.L0014.SENSE','H03.B03.L0109.SENSE')]
 for t,o,yes,no in probes:assert yes in get(t,o) and no not in get(t,o)
 assert len(support)==24 and counts=={'targets':6,'descriptors':24,'sense_refs':152,'construction_refs':48}
 for conn in im.connections.values():
  assert conn.execute('pragma integrity_check').fetchone()==('ok',)
  assert not conn.execute('pragma foreign_key_check').fetchall()
  assert conn.execute('pragma query_only').fetchone()==(1,)
 cons=list(im.connections.values())
finally:im.close()
for conn in cons:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
print(json.dumps(dict(status='ACTUAL_EXISTING_IMPORTER_AND_SUPPORT_LOOKUP_VERIFIED',parent_manifest_sha256=sha(base),knowledge_map_sha256=sha(mpath),reconciliation_sha256=sha(spath),counts=counts,unique_senses=len(unique_s),unique_constructions=len(unique_g),lookup_positive=6,lookup_negative=6,packages=result['packages'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),canonical_delta=0,professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',textbook='UNACQUIRED'),ensure_ascii=False,sort_keys=True))
