"""R4-C4 bounded candidate projection against pinned 53,066-record recovery baseline.
Inputs: source JSON files in the project full-source directory, merged recovery ZIP.
Outputs: readable delta and route ledger; research-only SQLite in memory, no release.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tempfile,zipfile,shutil
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
archive=P(sys.argv[1]).resolve(); inp=P(sys.argv[2]).resolve(); out=P(sys.argv[3]).resolve();out.mkdir(exist_ok=True)
assert sha(archive)=='252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c'
prefix='docs/implementation/v0.1.1/full-source/'
base='knowledge/v0.1.1/chinese-integrated-r4-merged/'
oldver='0.1.1-hsk-integrated-r4-merged'; ver='0.1.1-hsk-integrated-r4-c4-candidate-pilot'
closure=read(inp/'r4-c4-vocabulary-context-coverage-closure.json')
reviewfile=inp/'r4-c4-sense-remediation-implementer-semantic-review.json'
review=read(reviewfile)
assert sha(reviewfile)=='428ba80b2e996c3aacc9f85b94b2aa095d0282fcb549a3f2d6405590998974ae'
assert sha(inp/'r4-c4-vocabulary-context-coverage-closure.json')=='de77de1123e6c54d0543d56490db227eb7ab7559d6ee8b5702ba8fe968818868'
with tempfile.TemporaryDirectory(prefix='r4-c4-import-') as td:
 root=P(td)
 with zipfile.ZipFile(archive) as z:
  z.extractall(root)
  m=read(root/base/'chinese.manifest.json')
  assert sha(root/base/'chinese.manifest.json')=='d0c51b47f98c007b98c3f369d953f90c5d1879fb6d5cf566e330991654fe7f87'
  for f in m['files']:assert sha(root/base/f['path'])==f['sha256']
 def bind(x):
  if isinstance(x,list):return [bind(v) for v in x]
  if isinstance(x,dict):
   y={k:bind(v) for k,v in x.items()}
   if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese':
    assert x['version']==oldver;y['version']=ver
   return y
  return x
 data={r['stable_id']:bind(r) for n in ['H02','H03','H04'] for r in map(json.loads,(root/base/(n+'.jsonl')).read_text().splitlines())};assert len(data)==53066
 baseline={k:js(v) for k,v in data.items()}
 def ref(k):
  v=data[k];return dict(kind=v['kind'],stable_id=k,owner=v['owner'],package_id='chinese',version=ver)
 def stage(name):
  p=inp/name; q=root/prefix/name;shutil.copyfile(p,q);return read(p),sha(p)
 selected={}
 for n in range(1,21):
  name=f'r4-c4-vocabulary-context-batch-{n:02}.json'; doc,h=stage(name)
  for j,r in enumerate(doc['records']):
   if str((r.get('syllabus') or {}).get('level'))=='4':
    selected.setdefault(r['syllabus']['ordinal'],(name,h,j,r,'TEXTBOOK'))
 name='r4-c4-post-lesson20-context-recovery-and-gap-ledger.json'; doc,h=stage(name)
 for j,r in enumerate(doc['records']):selected[r['syllabus']['ordinal']]=(name,h,j,r,'TEXTBOOK')
 for n in range(1,6):
  name=f'r4-c4-syllabus-gap-authored-context-batch-{n:02}.json';doc,h=stage(name)
  for j,r in enumerate(doc['records']):
   i=r['syllabus']['ordinal'];assert i not in selected
   source='TEXTBOOK' if r['textbook_evidence']['status']=='VERIFIED_BODY_CONTEXT' else 'AUTHORED'
   selected[i]=(name,h,j,r,source)
 assert len(selected)==1000
 assert {i for i,(_,_,_,_,s) in selected.items() if s=='TEXTBOOK'}==set(closure['verified_member_partition']['textbook_context_ordinals'])
 assert {i for i,(_,_,_,_,s) in selected.items() if s=='AUTHORED'}==set(closure['verified_member_partition']['authored_only_ordinals'])
 reviewdoc,rh=stage(reviewfile.name)
 held={r['ordinal'] for r in closure['sense_remediation_queue']};assert len(held)==50
 rows=[];routes=[]
 for i,(name,h,j,r,source) in sorted(selected.items()):
  member=r['syllabus']['membership_id']; assert data[member]['kind']=='SourceMembership' and data[member]['ordinal']==i
  sense=r.get('historical_sense_id') or r.get('historical_refs',{}).get('sense')
  assert sense and data[sense]['kind']=='Sense' and sense in [x['stable_id'] for x in data[member]['semantic_refs']],(i,sense)
  target=(r.get('task_candidate') or {}).get('target_member_id') or r.get('target_member_id')
  eligible=i not in held and (r.get('relation_status')=='CANDIDATE_NOT_IMPORTED' or 'task_candidate' in r)
  row=dict(ordinal=i,member_id=member,historical_sense_id=sense,source=source,source_path=prefix+name,source_sha256=h,json_pointer=f'/records/{j}',disposition='HOLD' if i in held else 'CANDIDATE',context_status=r['status'])
  rows.append(row)
  if eligible:
   assert target and data[target]['kind']=='SourceMembership'
   routes.append(dict(route_id=f'R4C4.V{i:05}.BASE',ordinal=i,member_id=member,knowledge_id=sense,knowledge_kind='Sense',task_member_id=target,source=source,source_path=prefix+name,source_sha256=h,json_pointer=f'/records/{j}',status='CANDIDATE_NOT_QUALIFIED'))
 assert len(routes)==950 and collections.Counter(x['source'] for x in routes)=={'TEXTBOOK':654,'AUTHORED':296}
 delta=[]
 for j,r in enumerate(reviewdoc['records']):
  i=r['ordinal'];sid=r['candidate_id'];assert i in held and sid not in data
  old=data[r['historical_sense_id']]; oldclaim=data[old['claim_refs'][0]['stable_id']]
  eff=r['effective_content'];cid=sid+'.CLAIM'; assert cid not in data
  prov=[dict(source_path=prefix+reviewfile.name,source_sha256=rh,json_pointer=f'/records/{j}',source_status='IMPLEMENTER_REVIEW_PENDING_INDEPENDENT_ACCEPTANCE')]
  common=dict(owner='H03',status='HOLD',conditions=['限定于所述补充义项或用法；独立核定前不得用于正式教学。','原创例句：'+eff['positive_example'],'旧义对照：'+eff['historical_control_example']],negative_boundary=eff['negative_boundary'],provenance=prov)
  c=dict(common,kind='Claim',stable_id=cid,claim_type='BOUNDED_CONTEXTUAL_SENSE_REMEDIATION',statement=r['form']+'：'+eff['proposed_gloss'],locator_refs=[],case_refs=[],refinement_of=None,supersedes_refs=[],validation_refs=[],requirement_id=oldclaim['requirement_id'],topic_id=oldclaim['topic_id'],source_status='IMPLEMENTER_REVIEW_PENDING_INDEPENDENT_ACCEPTANCE')
  data[cid]=c;delta.append(c);knowledge=cid
  if r['proposed_representation']=='SUPPLEMENTAL_SENSE_CANDIDATE':
   s=dict(common,kind='Sense',stable_id=sid,domain='HSK_CONTEXT_CANDIDATE',gloss=eff['proposed_gloss'],part_of_speech=eff['proposed_part_of_speech'],lexeme_ref=old['lexeme_ref'],claim_refs=[ref(cid)])
   data[sid]=s;delta.append(s);knowledge=sid
  target=r['task_mapping_candidate']['target_member_id'];assert data[target]['kind']=='SourceMembership'
  routes.append(dict(route_id=sid+'.ROUTE',ordinal=i,member_id=r['member_id'],knowledge_id=knowledge,knowledge_kind=data[knowledge]['kind'],task_member_id=target,source='REPAIR',source_path=prefix+reviewfile.name,source_sha256=rh,json_pointer=f'/records/{j}',status='HOLD_PENDING_INDEPENDENT_REVIEW'))
 assert len(delta)==83 and collections.Counter(x['kind'] for x in delta)=={'Claim':52,'Sense':31}
 assert all(js(data[k])==v for k,v in baseline.items()) and len(data)==53149
 assert len(routes)==len({r['route_id'] for r in routes})==1002
 assert len({r['ordinal'] for r in routes if r['source']=='REPAIR'})==50
 deltafile=out/'r4-c4-candidate-canonical-delta.jsonl';deltafile.write_text(''.join(js(r)+'\n' for r in delta))
 routefile=out/'r4-c4-candidate-route-index.json';dump(routefile,dict(status='RESEARCH_ONLY_NO_RELEASE',base_manifest_sha256=sha(root/base/'chinese.manifest.json'),members=rows,routes=routes,methodology='候选任务映射与正式Relation端点契约分离；旧义项保持，修复记录HOLD。'))
 dest=root/'knowledge/v0.1.1/chinese-integrated-r4-c4-candidate-pilot';dest.mkdir()
 m['version']=ver;m['files']=[]
 for owner in m['owners']:
  p=dest/(owner+'.jsonl'); rr=sorted((v for v in data.values() if v['owner']==owner),key=lambda v:v['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rr));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rr),sha256=sha(p)))
 mp=dest/'chinese.manifest.json';dump(mp,m)
 sys.path.insert(0,str(root));from tools.knowledge_import import importer as imp
 profile=root/prefix/'b21t-reuse'
 assert sha(profile/'mapping-contract.json')=='5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8'
 assert sha(profile/'interface-contract.json')=='bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'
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
  result=im.run(key);c=im.connections[key]
  assert c.execute('select count(*) from local_registry').fetchone()==(53149,)
  for v in delta:
   assert c.execute('select kind,status from local_registry where stable_id=?',(v['stable_id'],)).fetchone()==(v['kind'],'HOLD')
  assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
  # Separate query index, validated against imported canonical IDs. No canonical relation-type extension.
  db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
  try:
   db.executescript('CREATE TABLE registry(id TEXT PRIMARY KEY, kind TEXT NOT NULL); CREATE TABLE member(ordinal INTEGER PRIMARY KEY, member_id TEXT NOT NULL REFERENCES registry(id), sense_id TEXT NOT NULL REFERENCES registry(id), source TEXT NOT NULL, disposition TEXT NOT NULL); CREATE TABLE route(id TEXT PRIMARY KEY, ordinal INTEGER NOT NULL REFERENCES member(ordinal), knowledge_id TEXT NOT NULL REFERENCES registry(id), task_id TEXT NOT NULL REFERENCES registry(id), status TEXT NOT NULL);')
   db.executemany('insert into registry values(?,?)',c.execute('select stable_id,kind from local_registry'))
   def load():
    with db:
     db.executemany('insert or ignore into member values(?,?,?,?,?)',[(r['ordinal'],r['member_id'],r['historical_sense_id'],r['source'],r['disposition']) for r in rows])
     db.executemany('insert or ignore into route values(?,?,?,?,?)',[(r['route_id'],r['ordinal'],r['knowledge_id'],r['task_member_id'],r['status']) for r in routes])
   load();first=db.total_changes;load();assert db.total_changes==first
   assert db.execute('select count(*) from member').fetchone()==(1000,) and db.execute('select count(*) from route').fetchone()==(1002,)
   assert db.execute("select count(*) from route where status='HOLD_PENDING_INDEPENDENT_REVIEW'").fetchone()==(52,)
   assert db.execute("select count(*) from route r join member m on r.ordinal=m.ordinal where r.status='CANDIDATE_NOT_QUALIFIED' and m.disposition='HOLD'").fetchone()==(0,)
   assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
   assert db.execute("select count(*) from route r join registry k on k.id=r.task_id where k.kind!='SourceMembership'").fetchone()==(0,)
   assert db.execute("select count(*) from route r join registry k on k.id=r.knowledge_id where k.kind not in ('Sense','Claim')").fetchone()==(0,)
   index_counts={'members':1000,'routes':1002,'base_candidates':950,'repair_held_routes':52,'duplicate_replay_changes':0,'fk_violations':0,'integrity':'ok'}
  finally:db.close()
 finally:im.close()
 receipt=dict(status='ACTUAL_SCOPED_CANDIDATE_IMPORT_NOT_RELEASED',base_archive_sha256=sha(archive),base_records=53066,base_scope='historical merged recovery baseline; later 53667-record parent not reconstructed in this run',delta_records=83,delta_claims=52,delta_senses=31,unchanged_baseline_records=53066,imported_records=53149,delta_sha256=sha(deltafile),route_index_sha256=sha(routefile),manifest_sha256=sha(mp),importer_packages=result['packages'],index_test=index_counts,canonical_import_count=1,canonical_status='HOLD_FOR_NEW_RECORDS',formal_relations_added=0,independent_semantic_acceptance=0,limitations=['仅历史合并基线隔离验证，不更新最新53667记录主包。','950基础映射与52修复映射均为索引候选，不是正式Relation；50 HOLD保留。','独立验收、296教材位置、音视频及实际学习者评价待完成。'],methodology='M09.3: 复用冻结canonical schema和importer；映射单独保留，HOLD隔离，索引重复导入幂等；不伪造关系类型或正式资格。')
 dump(out/'r4-c4-candidate-import-receipt.json',receipt)
 print(js({k:v for k,v in receipt.items() if k!='importer_packages'}),flush=True)
