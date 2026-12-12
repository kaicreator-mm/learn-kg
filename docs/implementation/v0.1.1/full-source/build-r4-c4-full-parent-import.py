"""Exact R4 owner L3SY01 parent + C4 held candidate projection. Research only.
Usage: python build-r4-c4-full-parent-import.py merged.zip reconstructed-parent parent-provenance c4-stage c4-output full-parent-output
Recover parent with fetch-r4-parent-replay.py/reconstruct-r4-parent.py, and provenance from recorded paths/commits.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tempfile,zipfile,shutil
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
archive,parent,provenance,stage,pilot,out=map(lambda x:P(x).resolve(),sys.argv[1:]);out.mkdir(exist_ok=True)
assert sha(archive)=='252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c'
assert sha(parent/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
m=read(parent/'chinese.manifest.json'); oldver=m['version']; pv='0.1.1-hsk-integrated-r4-c4-candidate-pilot'; ver='0.1.1-hsk-integrated-r4-c4-full-parent-candidate'
prefix='docs/implementation/v0.1.1/full-source/'
dp=pilot/'r4-c4-candidate-canonical-delta.jsonl'; rp=pilot/'r4-c4-candidate-route-index.json'
assert sha(dp)=='ed7db72707d16321279ac512d513ff1e16ae0c2a7dc05a70b7348c10079dc97f' and sha(rp)=='85f48926b1854a677650ec3bb380dfeec87f7ac090e78d1b0c6ae0643d4d02d4'
def bind(x,previous):
 if isinstance(x,list):return [bind(v,previous) for v in x]
 if isinstance(x,dict):
  y={k:bind(v,previous) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese':
   assert x['version']==previous;y['version']=ver
  return y
 return x
data={}
for f in m['files']:
 p=parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in p.open():
   r=bind(json.loads(l),oldver);assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53667
baseline={k:js(v) for k,v in data.items()}
delta=[bind(json.loads(l),pv) for l in dp.open()]
assert len(delta)==83 and collections.Counter(r['kind'] for r in delta)=={'Claim':52,'Sense':31}
for r in delta:
 assert r['stable_id'] not in data and r['status']=='HOLD';data[r['stable_id']]=r
assert len(data)==53750 and all(js(data[k])==v for k,v in baseline.items())
route=read(rp); rows=route['members'];routes=route['routes'];assert len(rows)==1000 and len(routes)==1002
members={r['ordinal']:r for r in rows};assert len(members)==1000
for r in rows:
 a=data[r['member_id']];b=data[r['historical_sense_id']]
 assert a['kind']=='SourceMembership' and a['ordinal']==r['ordinal'] and b['kind']=='Sense' and b['stable_id'] in [v['stable_id'] for v in a['semantic_refs']]
for r in routes:
 assert r['member_id']==members[r['ordinal']]['member_id']
 assert data[r['knowledge_id']]['kind']==r['knowledge_kind'] and data[r['task_member_id']]['kind']=='SourceMembership'
 assert (r['status']=='HOLD_PENDING_INDEPENDENT_REVIEW')==(members[r['ordinal']]['disposition']=='HOLD')
 assert (r['status']=='HOLD_PENDING_INDEPENDENT_REVIEW')==(data[r['knowledge_id']]['status']=='HOLD') if r['source']=='REPAIR' else True
with tempfile.TemporaryDirectory(prefix='r4-c4-full-') as td:
 root=P(td)
 with zipfile.ZipFile(archive) as z:z.extractall(root)
 # Recover only source paths needed by the exact parent; never overwrite different bytes.
 count=0
 for f in sorted(provenance.rglob('*.json')):
  dest=root/f.relative_to(provenance);assert not dest.exists() or sha(dest)==sha(f);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest);count+=1
 assert count==45
 for f in stage.glob('*.json'):
  dest=root/prefix/f.name;assert not dest.exists() or sha(dest)==sha(f);shutil.copyfile(f,dest)
 required={}
 for r in data.values():
  for pr in r['provenance']:
   path=pr['source_path'];h=pr['source_sha256'];assert required.setdefault(path,h)==h
 for p,h in required.items():assert sha(root/p)==h,(p,h)
 for r in rows+routes:
  assert sha(root/r['source_path'])==r['source_sha256']
 # Canonical importer performs exact pointer, typed-ref, role, owner, schema and SQLite checks.
 dest=root/'knowledge/v0.1.1/chinese-integrated-r4-c4-full-parent-candidate';dest.mkdir()
 m['version']=ver;m['files']=[]
 for owner in m['owners']:
  p=dest/(owner+'.jsonl');rr=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rr));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rr),sha256=sha(p)))
 mp=dest/'chinese.manifest.json';dump(mp,m)
 sys.path.insert(0,str(root));from tools.knowledge_import import importer as imp
 profile=root/prefix/'b21t-reuse';assert sha(profile/'mapping-contract.json')=='5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8' and sha(profile/'interface-contract.json')=='bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'
 schema=root/'schema-profile';schema.mkdir();shutil.copyfile(imp.DB01/'canonical.schema.json',schema/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',schema/'mapping-contract.json');imp.DB01=schema;imp.IF01=profile/'interface-contract.json'
 key=('chinese',ver);cat={key:imp.ManifestPin(str(mp.relative_to(root)),sha(mp))}
 for dep in m['dependencies']:
  k=(dep['package_id'],dep['version'])
  for f in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   v=read(f)
   if (v['package_id'],v['version'])==k:
    assert sha(f)==dep['manifest_sha256'];cat[k]=imp.ManifestPin(str(f.relative_to(root)),sha(f))
 assert len(cat)==1+len(m['dependencies'])
 im=imp.Importer(root,mode='research',catalog=cat)
 try:
  result=im.run(key);c=im.connections[key]; assert c.execute('select count(*) from local_registry').fetchone()==(53750,)
  for v in delta:assert c.execute('select kind,status from local_registry where stable_id=?',(v['stable_id'],)).fetchone()==(v['kind'],'HOLD')
  assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
  db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
  try:
   db.executescript('CREATE TABLE registry(id TEXT PRIMARY KEY,kind TEXT NOT NULL); CREATE TABLE member(ordinal INTEGER PRIMARY KEY,member_id TEXT NOT NULL REFERENCES registry(id),sense_id TEXT NOT NULL REFERENCES registry(id),source TEXT NOT NULL,disposition TEXT NOT NULL); CREATE TABLE route(id TEXT PRIMARY KEY,ordinal INTEGER NOT NULL REFERENCES member(ordinal),knowledge_id TEXT NOT NULL REFERENCES registry(id),task_id TEXT NOT NULL REFERENCES registry(id),status TEXT NOT NULL);')
   db.executemany('insert into registry values(?,?)',c.execute('select stable_id,kind from local_registry'))
   mr=[(r['ordinal'],r['member_id'],r['historical_sense_id'],r['source'],r['disposition']) for r in rows];rr=[(r['route_id'],r['ordinal'],r['knowledge_id'],r['task_member_id'],r['status']) for r in routes]
   def load():
    with db:
     db.executemany('insert or ignore into member values(?,?,?,?,?)',mr);db.executemany('insert or ignore into route values(?,?,?,?,?)',rr)
   load();first=db.total_changes;load();assert db.total_changes==first
   assert set(db.execute('select * from member'))==set(mr) and set(db.execute('select * from route'))==set(rr)
   assert db.execute("select count(*) from route where status='HOLD_PENDING_INDEPENDENT_REVIEW'").fetchone()==(52,)
   assert db.execute("select count(*) from route r join member m on r.ordinal=m.ordinal where r.status='CANDIDATE_NOT_QUALIFIED' and m.disposition='HOLD'").fetchone()==(0,)
   assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
   taskcounts=dict(db.execute("select task_id,count(*) from route where status='CANDIDATE_NOT_QUALIFIED' group by task_id"))
   assert sum(taskcounts.values())==950
  finally:db.close()
  for conn in im.connections.values():assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
 deltafile=out/'r4-c4-full-parent-canonical-delta.jsonl';deltafile.write_text(''.join(js(r)+'\n' for r in delta))
 receipt=dict(status='ACTUAL_EXACT_PARENT_CANDIDATE_IMPORT_NOT_RELEASED',parent_manifest_sha256=sha(parent/'chinese.manifest.json'),parent_records=53667,added_records=83,imported_records=53750,unchanged_parent_records=53667,reference_version_rebound=True,delta_sha256=sha(deltafile),pilot_delta_sha256=sha(dp),route_index_sha256=sha(rp),manifest_sha256=sha(mp),recovered_provenance_files=45,verified_unique_canonical_source_paths=len(required),importer_packages=result['packages'],index_test={'members':1000,'routes':1002,'base_candidates':950,'repair_held_routes':52,'duplicate_replay_changes':0,'fk_violations':0,'integrity':'ok','task_counts':taskcounts},formal_relations_added=0,independent_semantic_acceptance=0,hold_members_retained=50,methodology='M09.3: 恢复最新精确主包和原始来源文件，按哈希和指针进行完整校验；版本引用重绑不改变历史语义；候选任务映射隔离。',limitations=['无正式Relation新增或发布；独立验收未完成，50 HOLD保留。','296教材位置、音视频、学习者评价仍待完成。','任务映射契约未扩展。'])
 dump(out/'r4-c4-full-parent-import-receipt.json',receipt)
 print(js({k:v for k,v in receipt.items() if k not in ('importer_packages',)}),flush=True)
