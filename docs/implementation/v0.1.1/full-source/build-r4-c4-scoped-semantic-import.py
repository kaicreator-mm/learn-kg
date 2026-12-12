"""Exact R4 owner L3SY01 parent + scoped semantic accepted candidate import. Research only; rights HOLD.
Usage: python build-r4-c4-scoped-semantic-import.py merged.zip reconstructed-parent parent-provenance c4-stage c4-output scoped-semantic-output semantic-delta.json
Recover parent with fetch-r4-parent-replay.py/reconstruct-r4-parent.py, and provenance from recorded paths/commits.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tempfile,zipfile,shutil
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
archive,parent,provenance,stage,pilot,out,semantic=map(lambda x:P(x).resolve(),sys.argv[1:]);out.mkdir(exist_ok=True)
assert sha(archive)=='252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c'
assert sha(parent/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
m=read(parent/'chinese.manifest.json'); oldver=m['version']; pv='0.1.1-hsk-integrated-r4-c4-candidate-pilot'; ver='0.1.1-hsk-integrated-r4-c4-scoped-semantic-candidate'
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
held={r['stable_id']:r for r in delta}
assert all(r['status']=='HOLD' for r in delta)
assert sha(semantic)=='6fef24708ea129f3303af4b19d26bf771bec627b86ad29463343291f0aa5f56c'
packet=read(semantic);assert packet['independent_review']['comment_id']==7650721183
accepted=[]; pending=[]; inactive_senses=[]
for j,row in enumerate(packet['all_dispositions']):
 sid=row['candidate_id'];claim=held[sid+'.CLAIM']; decision=row['independent_decision']['decision']
 hist=data[row['historical_sense_id']];member=data[row['member_id']]
 assert hist['kind']=='Sense' and member['kind']=='SourceMembership' and hist['stable_id'] in [r['stable_id'] for r in member['semantic_refs']]
 assert set(row['existing_held_record_ids'])==({sid+'.CLAIM',sid} if sid in held else {sid+'.CLAIM'})
 if decision=='REVISE':
  pending.append(sid);continue
 assert decision in ('ACCEPT_SENSE','ACCEPT_CONTEXT')
 # Inherit the scoped decision, not unreviewed proposed content; keep the nonblocking P2
 # clarification deferred until the focused delta review.
 c=row.get('prior_content',row['recommended_content']) if row['status']=='P2_NONBLOCKING_CLARIFICATION_PENDING_RECORD' else row['recommended_content']
 boundary=c['negative_boundary']
 if row['form']=='光' and sid.endswith('.S02'):
  boundary+=' 独立裁决仅接受耗尽状态构词及明确标识的原创迁移，光盘不证明吃光、用光为教材原句。'
 if row['form']=='紧张':
  assert decision=='ACCEPT_CONTEXT' and sid in held
  inactive_senses.append(sid)
 pr={'source_path':prefix+semantic.name,'source_sha256':sha(semantic),'json_pointer':f'/all_dispositions/{j}','source_status':'INDEPENDENT_SCOPED_SEMANTIC_ACCEPTANCE_RESEARCH_ONLY'}
 conditions=['独立语义限定通过，研究候选；来源权利、正式映射及发布未获资格。','原创例句：'+c['positive_example'],'旧义对照：'+c['historical_control_example'],'独立裁决范围：'+row['independent_decision']['reason']]
 claim.update(status='CANDIDATE',source_status=pr['source_status'],statement=row['form']+'：'+c['proposed_gloss'],conditions=conditions,negative_boundary=boundary,provenance=claim['provenance']+[pr])
 if decision=='ACCEPT_SENSE':
  sense=held[sid]
  assert sense['lexeme_ref']['stable_id']==hist['lexeme_ref']['stable_id']
  assert c['proposed_gloss']!=hist['gloss']
  assert not any(r['kind']=='Sense' and r['lexeme_ref']['stable_id']==sense['lexeme_ref']['stable_id'] and r['gloss']==c['proposed_gloss'] for r in data.values())
  sense.update(status='CANDIDATE',gloss=c['proposed_gloss'],part_of_speech=c['proposed_part_of_speech'],conditions=conditions,negative_boundary=boundary,provenance=sense['provenance']+[pr])
 accepted.append({'candidate_id':sid,'member_id':row['member_id'],'knowledge_id':sid if decision=='ACCEPT_SENSE' else sid+'.CLAIM','decision':decision,'scope':'RESEARCH_ONLY_NO_FORMAL_MAPPING','source_sha256':sha(semantic),'json_pointer':f'/all_dispositions/{j}'})
assert len(accepted)==48 and len(pending)==4 and len(inactive_senses)==1
assert collections.Counter((r['kind'],r['status']) for r in delta)=={('Claim','CANDIDATE'):48,('Sense','CANDIDATE'):26,('Claim','HOLD'):4,('Sense','HOLD'):5}
for r in delta:
 assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53750 and all(js(data[k])==v for k,v in baseline.items())
assert m['rights']=='HOLD' and m['status']=='CANDIDATE'
route=read(rp); rows=route['members'];routes=route['routes'];assert len(rows)==1000 and len(routes)==1002
# The original task index stays isolated. Accepted knowledge can be queried in a separate
# research-only projection; no change to the original 50 member holds or route status.
for r in routes:
 assert data[r['knowledge_id']]['kind']==r['knowledge_kind'] and data[r['task_member_id']]['kind']=='SourceMembership'
assert len({x['candidate_id'] for x in accepted})==48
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
 dest=root/prefix/semantic.name;shutil.copyfile(semantic,dest);assert sha(dest)==sha(semantic)
 required={}
 for r in data.values():
  for pr in r['provenance']:
   path=pr['source_path'];h=pr['source_sha256'];assert required.setdefault(path,h)==h
 for p,h in required.items():assert sha(root/p)==h,(p,h)
 for r in rows+routes:
  assert sha(root/r['source_path'])==r['source_sha256']
 # Canonical importer performs exact pointer, typed-ref, role, owner, schema and SQLite checks.
 dest=root/'knowledge/v0.1.1/chinese-integrated-r4-c4-scoped-semantic-candidate';dest.mkdir()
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
  for v in delta:assert c.execute('select kind,status from local_registry where stable_id=?',(v['stable_id'],)).fetchone()==(v['kind'],v['status'])
  assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
  active={r['stable_id'] for r in delta if r['status']=='CANDIDATE'}
  assert len(active)==74
  assert {r[0] for r in c.execute("select stable_id from local_registry where status='CANDIDATE'") if r[0] in held}==active
  db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
  try:
   db.executescript('CREATE TABLE registry(id TEXT PRIMARY KEY,kind TEXT NOT NULL,status TEXT NOT NULL); CREATE TABLE scoped_semantic(id TEXT PRIMARY KEY,member_id TEXT NOT NULL REFERENCES registry(id),knowledge_id TEXT NOT NULL REFERENCES registry(id),decision TEXT NOT NULL);')
   db.executemany('insert into registry values(?,?,?)',c.execute('select stable_id,kind,status from local_registry'))
   rr=[(r['candidate_id'],r['member_id'],r['knowledge_id'],r['decision']) for r in accepted]
   db.executemany('insert into scoped_semantic values(?,?,?,?)',rr)
   assert db.execute("select count(*) from scoped_semantic s join registry r on s.knowledge_id=r.id where r.status='CANDIDATE'").fetchone()==(48,)
   assert db.execute("select count(*) from scoped_semantic s join registry r on s.knowledge_id=r.id where r.status='HOLD'").fetchone()==(0,)
   assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
  finally:db.close()
  for conn in im.connections.values():assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
 deltafile=out/'r4-c4-scoped-semantic-canonical-delta.jsonl';deltafile.write_text(''.join(js(r)+'\n' for r in delta))
 dump(out/'r4-c4-scoped-semantic-query-index.json',{'status':'RESEARCH_ONLY','records':accepted,'pending_candidates':pending,'inactive_senses':inactive_senses,'formal_mapping_changes':0})
 receipt=dict(status='ACTUAL_SCOPED_SEMANTIC_RESEARCH_IMPORT_NOT_RELEASED',parent_manifest_sha256=sha(parent/'chinese.manifest.json'),parent_records=53667,imported_records=53750,unchanged_parent_records=53667,reference_version_rebound=True,delta_sha256=sha(deltafile),semantic_delta_sha256=sha(semantic),manifest_sha256=sha(mp),recovered_provenance_files=45,verified_unique_canonical_source_paths=len(required),importer_packages=result['packages'],accepted_proposals=48,queryable_accepted_claims=48,queryable_accepted_senses=26,retained_held_claims=4,retained_held_senses=5,pending_P1=4,unmodified_original_route_index_sha256=sha(rp),formal_relations_added=0,rights=m['rights'],formal_release=False,methodology='M09.3: 独立语义限定通过与来源权利/发布资格分轨，研究主包真实导入，保留旧HOLD与否定证据，不重审已通过项。',limitations=['仅独立语义通过的48项在新研究主包转为CANDIDATE，非QUALIFIED；50成员原任务映射HOLD仍保留。','4 P1及熟P2澄清待定向复核，原源权利HOLD；未发布。','290教材定位缺口、音频语义与实际学习者评价仍待。'])
 dump(out/'r4-c4-scoped-semantic-import-receipt.json',receipt)
 print(js({k:v for k,v in receipt.items() if k not in ('importer_packages',)}),flush=True)
