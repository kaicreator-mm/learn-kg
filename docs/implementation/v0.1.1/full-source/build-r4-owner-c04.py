"""Scoped candidate from exact B19L; not cumulative R4 promotion."""
import collections, hashlib, json, pathlib, shutil, sqlite3, sys, tempfile
root=pathlib.Path(sys.argv[1]).resolve(); here=root/'docs/implementation/v0.1.1/full-source'
base=root/'knowledge/v0.1.1/chinese-integrated-b19l'; dest=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c04'
old='0.1.1-hsk-integrated-b19l'; ver='0.1.1-hsk-integrated-r4-owner-c04'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def js(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def bind(x):
 if isinstance(x,list): return [bind(v) for v in x]
 if isinstance(x,dict):
  y={k:bind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==old: y['version']=ver
  return y
 return x
def ref(kind,id): return dict(kind=kind,stable_id=id,owner='H04',package_id='chinese',version=ver)
inp=here/'r4-owner-c04-claims.json'; spec=read(inp); mp=base/'chinese.manifest.json'; m=read(mp)
assert sha(mp)==spec['base_manifest']=='a8796bd12b5a8c575e331a75042e17ff96e4050eb4d06e4b96df353f8c4e8028'
assert m['version']==old and len(spec['claims'])==7
for name,path in zip(('textbook','workbook'),sys.argv[2:4]): assert sha(pathlib.Path(path))==spec['sources'][name]['sha256']
data={}
for f in m['files']:
 assert sha(base/f['path'])==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in (base/f['path']).read_text().splitlines():
   r=bind(json.loads(line)); assert r['stable_id'] not in data; data[r['stable_id']]=r
assert len(data)==53019
baseline={k:js(v) for k,v in data.items()}; new=[]; enriched=[]
for i,e in enumerate(spec['claims']):
 id='H04.R4TB.C04.'+e['id']; assert id not in data
 if e.get('refines'): assert data[e['refines']]['kind']=='Claim'
 r=dict(kind='Claim',stable_id=id,owner='H04',status='CANDIDATE',conditions=[e['condition'],'项目原创例：'+e['example']],negative_boundary=e['boundary'],provenance=[dict(source_path=str(inp.relative_to(root)),source_sha256=sha(inp),json_pointer='/claims/'+str(i),source_status='OWNER_SOURCE_PAGE_OBSERVATION')],topic_id='H04.B13.TOPIC.L1.001',requirement_id='H04.B13.REQ.L1',claim_type='BOUNDED_TEXTBOOK_OBSERVATION',statement=e['statement'],source_status='OWNER_SOURCE_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=ref('Claim',e['refines']) if e.get('refines') else None)
 data[id]=r; new.append(r)
 for target in e['attach']:
  assert data[target]['kind']=='Construction' and target not in enriched
  data[target]['claim_refs'].append(ref('Claim',id)); enriched.append(target)
assert len(new)==7 and len(enriched)==3
assert all(js(data[k])==v for k,v in baseline.items() if k not in enriched)
for k in enriched:
 z=dict(data[k]); z['claim_refs']=z['claim_refs'][:-1]; assert js(z)==baseline[k]
dest.mkdir(parents=True,exist_ok=True); m['version']=ver; m['files']=[]
for owner in m['owners']:
 p=dest/(owner+'.jsonl'); rows=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']); p.write_text(''.join(js(r)+'\n' for r in rows)); m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rows),sha256=sha(p)))
p=dest/'README.md';p.write_text('# R4 owner chapter 4 scoped candidate\n\nB19L parallel candidate; not cumulative R4, not release qualification.\n');m['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
out=dest/'chinese.manifest.json';dump(out,m);shutil.copyfile(base/'coverage-ledger.jsonl',dest/'coverage-ledger.jsonl')
sys.path.insert(0,str(root)); from tools.knowledge_import import importer as imp
key=('chinese',ver);cat={key:imp.ManifestPin(str(out.relative_to(root)),sha(out))}
for dep in m['dependencies']:
 for p in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  v=read(p)
  if (v['package_id'],v['version'])==(dep['package_id'],dep['version']):
   assert sha(p)==dep['manifest_sha256'];cat[(v['package_id'],v['version'])]=imp.ManifestPin(str(p.relative_to(root)),sha(p))
profile=here/'b21t-reuse'
for n,h in {'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}.items(): assert sha(profile/n)==h
with tempfile.TemporaryDirectory(prefix='r4-c04-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json');imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
 try:
  run=im.run(key);c=im.connections[key];assert c.execute('select count(*) from local_registry').fetchone()==(53026,)
  for r in new:
   assert c.execute('select statement from record_claim where stable_id=?',(r['stable_id'],)).fetchone()==(r['statement'],)
  for k in enriched:
   assert c.execute('select count(*) from typed_refs where origin_id=? and target_id like ?', (k,'H04.R4TB.C04.%')).fetchone()==(1,)
  assert c.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
  conns=list(im.connections.values())
  for conn in conns: assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally: im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
delta=here/'r4-owner-c04-canonical-delta.jsonl';delta.write_text(''.join(js(r)+'\n' for r in new+[data[k] for k in enriched]))
rec=dict(status='ACTUAL_SCOPED_B19L_PARALLEL_CANDIDATE_IMPORT',base_manifest_sha256=sha(mp),manifest_sha256=sha(out),input_sha256=sha(inp),delta_sha256=sha(delta),added_claims=7,enriched_constructions=3,unchanged_records=53016,packages=run['packages'],source_hashes_verified=True,sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),prior_candidate_manifest=spec['prior_candidate_manifest'],cumulative_merge='PENDING',professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',rights='HOLD')
dump(here/'r4-owner-c04-import-receipt.json',rec);print(js(rec))
