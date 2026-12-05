"""Build the HSK3 publisher sample-informed candidate increment on exact prior successor.
Usage: python build-r4-new-hsk-sample.py SNAPSHOT_ROOT
Publisher public images visually read; raw byte acquisition and independent acceptance remain HOLD.
"""
import hashlib,json,pathlib,sys,tempfile,shutil,sqlite3,collections,zipfile
root=pathlib.Path(sys.argv[1]).resolve()
here=root/'docs/implementation/v0.1.1/full-source'
base=root/'knowledge/v0.1.1/chinese-integrated-r4-textbook-delta'
dest=root/'knowledge/v0.1.1/chinese-integrated-r4-new-hsk-sample'
old='0.1.1-hsk-integrated-r4-textbook-delta';ver='0.1.1-hsk-integrated-r4-new-hsk-sample'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def rebind(x):
 if isinstance(x,list):return [rebind(v) for v in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==old:y['version']=ver
  return y
 return x
def ref(kind,id):return dict(kind=kind,stable_id=id,owner='H04',package_id='chinese',version=ver)
inp=here/'r4-03-new-hsk-course1-l2-sample.json'
spec=read(inp);mp=base/'chinese.manifest.json'
assert sha(mp)==spec['parent_manifest_sha256']=='0b059beab06d9bcd3959d66ed413a75ad6a3f7db18faaed9c168714c1f47f467'
assert len(spec['lesson_catalog'])==15 and sum(len(x['language_point_labels']) for x in spec['lesson_catalog'])==40
lesson=spec['lesson2']
m=read(mp);assert m['version']==old
data={}
for f in m['files']:
 assert sha(base/f['path'])==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in (base/f['path']).read_text().splitlines():
   r=json.loads(line);assert r['stable_id'] not in data;data[r['stable_id']]=rebind(r)
assert len(data)==53041
baseline=data.copy();new=[]
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r;new.append(r)
for i,e in enumerate(lesson['candidate_entries']):
 id='H04.R4L101.'+e['id'];cid=id+'.CLAIM'
 provenance=[dict(source_path=str(inp.relative_to(root)),source_sha256=sha(inp),json_pointer='/lesson2/candidate_entries/'+str(i),source_status='PROJECT_AUTHORED_BOUNDED_CANDIDATE')]
 common=dict(owner='H04',status='CANDIDATE',conditions=[e['condition'],'原创示例：'+e['example']],negative_boundary=e['negative']+' 非官方等级、独立专业核定或实际学习效果。',provenance=provenance)
 add(dict(common,kind='Claim',stable_id=cid,claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=(e['pattern']+'：' if e['pattern'] else '')+e['meaning'],locator_refs=[],case_refs=[],refinement_of=None,supersedes_refs=[],validation_refs=[],requirement_id='H04.CORE.REQ' if e['pattern'] else 'H04.B13.REQ.L1',topic_id='H04.CORE.TOPIC' if e['pattern'] else 'H04.B13.TOPIC.L1.001',source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW'))
 if e['pattern']:
  assert not any(r.get('pattern')==e['pattern'] for r in baseline.values())
  add(dict(common,kind='Construction',stable_id=id,pattern=e['pattern'],meaning=e['meaning'],slot_constraints=[e['condition']],condition_refs=[],claim_refs=[ref('Claim',cid)]))
assert len(new)==5 and all(data[k]==v for k,v in baseline.items())
dest.mkdir(parents=True,exist_ok=True);m['version']=ver;m['files']=[]
for owner in m['owners']:
 p=dest/(owner+'.jsonl');a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id'])
 p.write_text(''.join(js(r)+'\n' for r in a))
 m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=dest/'README.md';p.write_text('# R4-L1-01 bounded candidate successor\n\nR4 textbook delta preserved after version rebind. New HSK publisher sample visually read; no full-text or independent acceptance. Project-authored grammar and pragmatics; no official qualification.\n')
m['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
out=dest/'chinese.manifest.json';dump(out,m)
shutil.copyfile(base/'coverage-ledger.jsonl',dest/'coverage-ledger.jsonl')
ledger=list(map(json.loads,(base/'coverage-ledger.jsonl').read_text().splitlines()))
by_id=collections.defaultdict(set)
for x in ledger:
 for i in x['linked_ids']:by_id[i].add(x['level'])
sys.path.insert(0,str(root))
from tools.knowledge_import import importer as imp
key=('chinese',ver);cat={key:imp.ManifestPin(str(out.relative_to(root)),sha(out))}
for dep in m['dependencies']:
 for p in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  v=read(p)
  if (v['package_id'],v['version'])==(dep['package_id'],dep['version']):
   assert sha(p)==dep['manifest_sha256'];cat[(v['package_id'],v['version'])]=imp.ManifestPin(str(p.relative_to(root)),sha(p))
profile=here/'b21t-reuse'
for n,h in {'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}.items():assert sha(profile/n)==h
with tempfile.TemporaryDirectory(prefix='r4-profile-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json')
 imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
try:
 run=im.run(key);c=im.connections[key]
 assert c.execute('select count(*) from local_registry').fetchone()==(53046,)
 for r in new:
  table='record_'+r['kind'].lower();col='meaning' if r['kind']=='Construction' else 'statement'
  assert c.execute(f'select {col} from {table} where stable_id=?',(r['stable_id'],)).fetchone()==(r[col],)
  assert c.execute('select status from local_registry where stable_id=?',(r['stable_id'],)).fetchone()==('CANDIDATE',)
 counts=collections.Counter()
 for x in lesson['reuse']:
  k='claim' if x['id'].endswith('.CLAIM') else 'construction';col='statement' if k=='claim' else 'meaning'
  assert c.execute(f'select {col} from record_{k} where stable_id=?',(x['id'],)).fetchone()
  counts['reused_knowledge']+=1
 for x in lesson['lexical_support']:
  row=c.execute('select lexeme_ref from record_sense where stable_id=?',(x['id'],)).fetchone();assert row
  assert c.execute('select lemma from record_lexeme where stable_id=?',(json.loads(row[0])['stable_id'],)).fetchone()==(x['word'],)
  assert '1' in by_id[x['id']]
  counts['lexical_support']+=1
 for e in lesson['candidate_entries']:
  id='H04.R4L101.'+e['id'];kind='construction' if e['pattern'] else 'claim';id=id if e['pattern'] else id+'.CLAIM'
  assert c.execute(f"select count(*) from record_{kind} where stable_id=?",(id,)).fetchone()==(1,)
  assert c.execute('select count(*) from record_sourcemembership where stable_id=?',('H04.B13.MEMBERSHIP.TASK.L1.%02d'%e['target'],)).fetchone()==(1,)
  counts['candidate_descriptor_links']+=len(e['descriptors'])
 for x in lesson['practice']:
  for id in x['knowledge']:
   table='record_claim' if id.endswith('.CLAIM') else 'record_construction'
   assert c.execute(f'select count(*) from {table} where stable_id=?',(id,)).fetchone()==(1,)
  counts['practice_route']+=1
 assert counts==dict(reused_knowledge=9,lexical_support=15,candidate_descriptor_links=7,practice_route=3)
 assert c.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
 conns=list(im.connections.values())
 for conn in conns:
  assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall()
  assert conn.execute('pragma query_only').fetchone()==(1,)
finally:im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
# Persist exact candidate delta and actual import receipt.
delta=here/'r4-03-new-hsk-sample-canonical-delta.jsonl';delta.write_text(''.join(js(r)+'\n' for r in new))
receipt=dict(status='ACTUAL_NEW_EDITION_SAMPLE_INFORMED_CANDIDATE_IMPORTED',base_manifest_sha256=sha(mp),manifest_sha256=sha(out),delta_sha256=sha(delta),candidate_input_sha256=sha(inp),added_records=len(new),added_by_kind=dict(collections.Counter(r['kind'] for r in new)),baseline_records_preserved_after_version_rebind=len(baseline),counts=dict(counts),packages=run['packages'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',textbook='NEW_EDITION_PUBLISHER_PUBLIC_IMAGES_VISUALLY_READ_L2_PP5_9_RAW_UNVERIFIED',rights='HOLD')
dump(here/'r4-03-new-hsk-sample-import-receipt.json',receipt)
print(json.dumps(receipt,ensure_ascii=False,sort_keys=True))
