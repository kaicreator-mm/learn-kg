"""R5 actual canonical research integration. Historical records unchanged except version rebinding.
Usage: python build-r5-batch006-import.py merged.zip reconstructed-parent parent-provenance c4-stage scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl . r5-batch006-output
Recover parent with fetch-r4-parent-replay.py/reconstruct-r4-parent.py, and provenance from recorded paths/commits.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tempfile,zipfile,shutil
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
archive,parent,provenance,stage,old_delta,source,out=map(lambda x:P(x).resolve(),sys.argv[1:]);out.mkdir(exist_ok=True)
assert sha(archive)=='252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c'
assert sha(parent/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
assert sha(old_delta)=='b6354f163888eae0f8effec923ccb25139ac09e348d6e45a7a947c0b659b5b5c'
m=read(parent/'chinese.manifest.json'); oldver=m['version']; prev='0.1.1-hsk-integrated-r4-c4-scoped-semantic-candidate';ver='0.1.1-hsk-integrated-r5-batch006-candidate'
prefix='docs/implementation/v0.1.1/full-source/'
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
for l in old_delta.open():
 r=bind(json.loads(l),prev);assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53750
baseline={k:js(v) for k,v in data.items()}
pins={'r5-l5-01-candidate-knowledge.json':'34cb5ca00ccf1034a39fc490c71c7a926727229460cc18ca22d408cc91f51a78','r5-l5-02-candidate-knowledge.json':'6f65cb4ec80fcae222ad8ab9555bd0e310d8477dab934a21a4b6fa1063280490','r5-l6-01-candidate-knowledge.json':'96aa7a67b9ec0685b543b2b98be7bed27607e08c94448ca5a94ce2cd23ebc5bd','r5-l6-02-candidate-knowledge.json':'58ea2b08000e585a0e8b1388a1850e328aa15d5f32366e24532a4847acf9e81e','r5-l5-03-candidate-knowledge.json':'7a8c0d6fa09c3b05016cd523fe6b808759153657d96f0cdc96144e07cdd5b7ca','r5-l6-03-candidate-knowledge.json':'1d09799865d6d440e834ab7669fc44c128e07fb0a7f970d2caa2813f3b1a23d6','r5-l5-04-candidate-knowledge.json':'780db8b1685d958db56a2e5c8e9835a05c67891c5bc75578a02ce8eb53ea7950','r5-l5-05-candidate-knowledge.json':'98a8aee9ecff16a0c037e6d60df365c6732440789b55ad4896705d9a04d31ed4','r5-l6-04-candidate-knowledge.json':'43f1dcaf69683946440da0759ee5c8de4ed42ca3a60ba80235586d957a0177be','r5-l1-gap-supplement.json':'72b7454dd9ea5dc939d284c4993e21f96a121c48ecd60cb68a200c5c8648d175','r5-l2-grammar-gap-supplement.json':'fa97f6f79c5ed8bfc3ee8ad1ada88d89b02f7583834f7ced7981ae6c4a1de7a7'}
delta=[];routes=[];fixtures=[];tasks=set()
def ref(id):
 r=data[id];return dict(kind=r['kind'],stable_id=id,owner=r['owner'],package_id='chinese',version=ver)
def makeclaim(id,topic,req,statement,conditions,boundary,pr):
 assert data[topic]['kind']=='Topic' and data[req]['topic_ref']['stable_id']==topic
 return dict(kind='Claim',stable_id=id,owner='H04',status='CANDIDATE',conditions=conditions,negative_boundary=boundary,provenance=[pr],topic_id=topic,requirement_id=req,claim_type='ORIGINAL_BOUNDED_SYLLABUS_KNOWLEDGE_SUPPORT',statement=statement,source_status=pr['source_status'],locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
for name,h in pins.items():
 p=source/name;assert sha(p)==h
 doc=read(p)
 for j,r in enumerate(doc['records']):
  pr=dict(source_path=prefix+name,source_sha256=h,json_pointer=f'/records/{j}',source_status='PROJECT_AUTHORED_CANDIDATE_WITH_PINNED_SYLLABUS_SCOPE')
  if 'level' in r:
   tid=r['task_member_id'];assert tid not in tasks and data[tid]['kind']=='SourceMembership';tasks.add(tid)
   cid=f'H04.R5.L{r["level"]}.T{r["task_ordinal"]:02}.USAGE.CLAIM'
   # The claim is a bounded communicative distinction, not a new official ability.
   delta.append(makeclaim(cid,'H04.B17B.TOPIC','H04.B17B.REQ',r['topic']+'：'+r['boundary'],['限定原创任务语境，按该任务考纲定位复用现有词义','听说读写练习为候选，未独立专业核定'],r['boundary']+' 不推断实际学习者成绩、全部义项或正式等级资格。',pr))
   for link in r['knowledge_links']:
    mem=data[link['member_id']];sense=data[link['sense_id']]
    assert mem['kind']=='SourceMembership' and sense['kind']=='Sense' and mem['status']!='HOLD' and sense['status']!='HOLD'
    assert any(v['stable_id']==link['sense_id'] for v in mem['semantic_refs']) and sense['gloss']==link['gloss']
    routes.append(dict(task_member_id=tid,claim_id=cid,**link))
   for f in r['fixtures']:
    fixtures.append(dict(task_member_id=tid,claim_id=cid,id=f['id'],descriptor=f['descriptor'],modality=f['modality'],source_path=pr['source_path'],source_sha256=h,json_pointer=f'/records/{j}/fixtures/{len([x for x in fixtures if x["task_member_id"]==tid])}',status=f['status']))
  elif 'point' in r:
   cid=f'H04.R5.L1.C03.P{r["point"]}.CLAIM'
   conid=r['id'];assert data[conid]['kind']=='Construction' and data[conid]['status']=='CANDIDATE'
   delta.append(makeclaim(cid,'H04.B21P.TOPIC','H04.B21P.REQ',r['meaning'],r['conditions']+['原创例句：'+r['examples'][0]],r['boundary']+' 教材详解缺页，原部分证据不变。',pr))
   for mid in r['members']:
    assert data[mid]['kind']=='SourceMembership' and any(a['stable_id']==conid for a in data[mid]['semantic_refs'])
    routes.append(dict(task_member_id=mid,claim_id=cid,construction_id=conid,status='CANDIDATE_PARTIAL_TEXTBOOK_WITNESS_UNCHANGED'))
  else:
   cid=f'H04.R5.L2.G389R{r["row"]}.CLAIM'
   assert data[r['member_id']]['kind']=='SourceMembership' and data[r['construction_id']]['kind']=='Construction'
   delta.append(makeclaim(cid,'H04.B21P.TOPIC','H04.B21P.REQ',r['meaning'],r['conditions']+['原创例句：'+r['positive_examples'][0]],r['negative_boundary']+' 教材定位仍为'+r['prior_textbook']+'。',pr))
   if r['row']==10:
    conid='H04.R5.L2.G389R10.HAODUO'
    # Create only the missing subconstruction; no duplicate of 数词+万.
    delta.append(dict(kind='Construction',stable_id=conid,owner='H04',status='CANDIDATE',conditions=r['conditions'],negative_boundary=r['negative_boundary'],provenance=[pr],pattern=r['pattern'],slot_constraints=r['conditions'],meaning=r['meaning'],claim_refs=[dict(kind='Claim',stable_id=cid,owner='H04',package_id='chinese',version=ver)],condition_refs=[]))
   else:conid=r['construction_id']
   routes.append(dict(task_member_id=r['member_id'],claim_id=cid,construction_id=conid,status='CANDIDATE_NO_NEW_TEXTBOOK_WITNESS'))
assert len(delta)==58 and len(tasks)==52 and len(routes)==267 and len(fixtures)==206
prior=source/"r5-batch005-output/r5-batch005-canonical-delta.jsonl";assert sha(prior)=="8460dbdd3fbfd13316b6b32a6e988c2848d2644431968ced7a5fb591cd9e7eb3"
prior_by={r["stable_id"]:js(r) for r in (bind(json.loads(l),"0.1.1-hsk-integrated-r5-batch005-candidate") for l in prior.open())}
assert len(prior_by)==55 and all(js(r)==prior_by[r["stable_id"]] for r in delta if r["stable_id"] in prior_by) and set(prior_by)<={r["stable_id"] for r in delta}
for r in delta:assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53808 and all(js(data[k])==v for k,v in baseline.items())
assert m['rights']=='HOLD' and m['status']=='CANDIDATE'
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
 for n,h in pins.items():
  dest=root/prefix/n;shutil.copyfile(source/n,dest);assert sha(dest)==h
 sem=source/'r4-c4-semantic-disposition-four-p1-delta.json';dest=root/prefix/sem.name;shutil.copyfile(sem,dest);assert sha(dest)==sha(sem)
 required={}
 for r in data.values():
  for pr in r['provenance']:
   path=pr['source_path'];h=pr['source_sha256'];assert required.setdefault(path,h)==h
 for p,h in required.items():assert sha(root/p)==h,(p,h)
 # Canonical importer performs exact pointer, typed-ref, role, owner, schema and SQLite checks.
 dest=root/'knowledge/v0.1.1/chinese-integrated-r5-batch006-candidate';dest.mkdir()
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
  result=im.run(key);c=im.connections[key];assert c.execute('select count(*) from local_registry').fetchone()==(53808,)
  for v in delta:assert c.execute('select kind,status from local_registry where stable_id=?',(v['stable_id'],)).fetchone()==(v['kind'],'CANDIDATE')
  db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
  try:
   db.executescript('CREATE TABLE registry(id TEXT PRIMARY KEY,kind TEXT NOT NULL,status TEXT NOT NULL); CREATE TABLE route(member TEXT REFERENCES registry(id),claim TEXT REFERENCES registry(id),support TEXT REFERENCES registry(id),PRIMARY KEY(member,claim,support)); CREATE TABLE fixture(id TEXT PRIMARY KEY,member TEXT REFERENCES registry(id),claim TEXT REFERENCES registry(id),ordinal INTEGER NOT NULL,descriptor TEXT NOT NULL,UNIQUE(member,ordinal));')
   db.executemany('insert into registry values(?,?,?)',c.execute('select stable_id,kind,status from local_registry'))
   db.executemany('insert into route values(?,?,?)',[(r['task_member_id'],r['claim_id'],r.get('sense_id',r.get('construction_id'))) for r in routes])
   db.executemany('insert into fixture values(?,?,?,?,?)',[(f['id'],f['task_member_id'],f['claim_id'],f['descriptor']['ordinal'],f['descriptor']['text_sha256']) for f in fixtures])
   assert db.execute('select count(*) from route').fetchone()==(267,)
   assert db.execute('select count(*) from fixture').fetchone()==(206,)
   assert db.execute('select count(distinct descriptor) from fixture').fetchone()==(205,)
   assert db.execute('select member,ordinal from fixture where descriptor=? order by member',('f6fba9f2de8b7f3abec6298a2047ffc9f35a6f88c7589ab821b70c3c5a8f6f69',)).fetchall()==[('H04.B19K.T5.22.MEMBER',3),('H04.B19K.T6.18.MEMBER',3)]
   assert db.execute("select count(*) from route r join registry a on r.member=a.id join registry b on r.claim=b.id join registry c on r.support=c.id where a.status='HOLD' or b.status='HOLD' or c.status='HOLD'").fetchone()==(0,)
   assert db.execute('select count(distinct member) from fixture').fetchone()==(52,)
   assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
  finally:db.close()
  for conn in im.connections.values():assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
 deltafile=out/'r5-batch006-canonical-delta.jsonl';deltafile.write_text(''.join(js(r)+'\n' for r in delta))
 dump(out/'r5-batch006-query-index.json',{'status':'RESEARCH_CANDIDATE','routes':routes,'fixtures':fixtures,'formal_relations_added':0})
 receipt=dict(status='ACTUAL_RESEARCH_IMPORT_NOT_RELEASED',previous_manifest_sha256='b6d516944ab2a815be7a030bf26af8547b9351f0cca248aa2a24f5ceb593c2a6',previous_delta_sha256=sha(old_delta),unchanged_prior_records=53750,imported_records=53808,new_records=58,new_claims=57,new_constructions=1,incremental_records=3,unchanged_batch005_records=53805,batch005_manifest_sha256='5872c1e718fde9e5f1c1ecf22699a54dfec0591000c88f298d4e51cff499a002',delta_sha256=sha(deltafile),manifest_sha256=sha(mp),verified_unique_canonical_source_paths=len(required),importer_packages=result['packages'],task_count=52,task_sense_routes=260,grammar_routes=7,fixture_index=206,distinct_descriptor_text_hashes=205,descriptor_identity='task_member_id+ordinal',formal_relations_added=0,rights=m['rights'],formal_release=False,methodology='M09.5: 候选侧车实质语义进入规范研究主包，原任务/词义精确查询索引分离；保留全部既有记录和HOLD。',limitations=['新增Claim及构式未获独立专业资格；不授予QUALIFIED，不新造正式关系。','206练习仅索引原原创材料，无真实学习者及音频资格。'])
 dump(out/'r5-batch006-import-receipt.json',receipt)
 print(js({k:v for k,v in receipt.items() if k!='importer_packages'}),flush=True)
