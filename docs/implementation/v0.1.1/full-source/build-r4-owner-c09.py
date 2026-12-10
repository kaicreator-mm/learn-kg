"""R4 owner textbook lesson 9: extend exact merged candidate, not formal baseline.
Usage: python build-r4-owner-c09.py SNAPSHOT_ROOT SOURCE_DIR
"""
import collections,hashlib,json,pathlib,shutil,sqlite3,sys,tempfile,zipfile
root=pathlib.Path(sys.argv[1]).resolve();src=pathlib.Path(sys.argv[2]);here=root/'docs/implementation/v0.1.1/full-source'
base=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c08';dest=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c09'
old='0.1.1-hsk-integrated-r4-owner-c08';ver='0.1.1-hsk-integrated-r4-owner-c09'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def bind(x):
 if isinstance(x,list):return [bind(v) for v in x]
 if isinstance(x,dict):
  y={k:bind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==old:y['version']=ver
  return y
 return x
def ref(k):return dict(kind='Claim',stable_id=k,owner='H04',package_id='chinese',version=ver)
inp=here/'r4-owner-c09-claims.json';spec=read(inp);mp=base/'chinese.manifest.json';m=read(mp)
assert sha(mp)==spec['parent_manifest_sha256']=='1026fed192c4a35bb5270f5a00332680db1ff1aa5f29b527e0b107790a433a81' and m['version']==old
for k,s in spec['source_pins'].items():assert sha(src/(k+'.pdf'))==s['sha256']
with zipfile.ZipFile(root/'b17-source.zip') as z:
 b=z.read('grammar-table-rows.jsonl');assert hashlib.sha256(b).hexdigest()=='c3818d0f67248adaa7b6a9a049c461affc5ccf86e09c46db9f58339e8a177b06'
 sr={(r['pdf_page'],r['table_row']):r for r in map(json.loads,b.splitlines())}
 for p in spec['language_points']:
  for pg,r in p['syllabus_rows']:assert sr[(pg,r)]['level']=='1'
data={}
for f in m['files']:
 p=base/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=bind(json.loads(line));assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53103
baseline={k:js(v) for k,v in data.items()};added=[];enriched=set();links=[]
for i,e in enumerate(spec['claims']):
 k='H04.R4TB.C09.'+e['id'];assert k not in data
 data[k]=dict(kind='Claim',stable_id=k,owner='H04',status='CANDIDATE',conditions=[e['condition'],'项目原创例：'+e['example']],negative_boundary=e['boundary'],provenance=[dict(source_path=str(inp.relative_to(root)),source_sha256=sha(inp),json_pointer='/claims/'+str(i),source_status='OWNER_SOURCE_PAGE_OBSERVATION')],claim_type='BOUNDED_TEXTBOOK_OBSERVATION',statement=e['statement'],locator_refs=[],case_refs=[],refinement_of=ref(e['refines']) if 'refines' in e else None,supersedes_refs=[],validation_refs=[],requirement_id='H04.B13.REQ.L1',topic_id='H04.B13.TOPIC.L1.001',source_status='OWNER_SOURCE_PENDING_INDEPENDENT_REVIEW')
 if 'refines' in e:assert data[e['refines']]['kind']=='Claim'
 added.append(k)
 for g in e['attach']:
  assert data[g]['kind']=='Construction' and ref(k) not in data[g]['claim_refs']
  data[g]['claim_refs'].append(ref(k));enriched.add(g);links.append((g,k))
assert len(added)==9 and len(enriched)==6 and len(links)==6 and len(data)==53112
assert all(js(data[k])==v for k,v in baseline.items() if k not in enriched)
for k in enriched:
 orig=json.loads(baseline[k]);assert {x:y for x,y in orig.items() if x!='claim_refs'}=={x:y for x,y in data[k].items() if x!='claim_refs'}
dest.mkdir(parents=True,exist_ok=False);m['version']=ver;m['files']=[]
for owner in m['owners']:
 p=dest/(owner+'.jsonl');rows=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rows));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rows),sha256=sha(p)))
p=dest/'README.md';p.write_text('# R4 owner lesson 9 candidate\n\nExact C08 parent plus nine bounded source claims. No release promotion.\n');m['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
out=dest/'chinese.manifest.json';dump(out,m)
assert sha(base/'coverage-ledger.jsonl')=='1399ad5c1862f5acdaf6af487ad72d0547ac554e61f11a6e521d247ec7bbe1f2'
shutil.copyfile(base/'coverage-ledger.jsonl',dest/'coverage-ledger.jsonl')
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
counts=collections.Counter();conns=[]
with tempfile.TemporaryDirectory(prefix='r4-c09-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json');imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
 try:
  run=im.run(key);c=im.connections[key];assert c.execute('select count(*) from local_registry').fetchone()==(53112,)
  for k in added:
   assert c.execute('select statement from record_claim where stable_id=?',(k,)).fetchone()==(data[k]['statement'],)
   assert c.execute('select status from local_registry where stable_id=?',(k,)).fetchone()==('CANDIDATE',)
  for g,k in links:assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(g,k)).fetchone()==(1,)
  for x in spec['lexical_support']+spec['compositional_support']['components']:
   r=c.execute('select lexeme_ref from record_sense where stable_id=?',(x['id'],)).fetchone();assert r
   assert c.execute('select lemma from record_lexeme where stable_id=?',(json.loads(r[0])['stable_id'],)).fetchone()==(x['word'],)
   assert sorted(ledger[x['id']])==x['levels'];counts['lexical_support']+=1
   assert x['levels']==['1'];counts['level1_sense_refs']+=1
  assert not any(x['kind']=='Lexeme' and x['lemma']==spec['compositional_support']['word'] for x in data.values())
  assert not any(x.get('form')==spec['compositional_support']['word'] for x in map(json.loads,(dest/'coverage-ledger.jsonl').read_text().splitlines()))
  assert c.execute('select count(*) from record_construction where stable_id=?',(spec['compositional_support']['construction'],)).fetchone()==(1,)
  counts['compositional_word']=1
  for p in spec['language_points']:
   for k in p['reused']:assert c.execute('select count(*) from record_construction where stable_id=?',(k,)).fetchone()==(1,)
   for k in p['targets']:assert c.execute('select count(*) from record_sourcemembership where stable_id=?',(k,)).fetchone()==(1,)
   counts['language_points']+=1
  for p in spec['practice']:
   for k in p['knowledge']:
    kind=data[k]['kind'].lower();assert kind in ('construction','claim')
    assert c.execute(f'select count(*) from record_{kind} where stable_id=?',(k,)).fetchone()==(1,)
   counts['original_practice_routes']+=1
  assert dict(counts)==dict(lexical_support=24,level1_sense_refs=24,compositional_word=1,language_points=3,original_practice_routes=5)
  assert c.execute('select count(*) from record_sense').fetchone()==(5491,)
  assert c.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
  conns=list(im.connections.values())
  for conn in conns:assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
delta=here/'r4-owner-c09-canonical-delta.jsonl';delta.write_text(''.join(js(data[k])+'\n' for k in added+sorted(enriched)))
receipt=dict(status='ACTUAL_OWNER_TEXTBOOK_C09_CANDIDATE_IMPORT',parent_manifest_sha256=sha(mp),manifest_sha256=sha(out),delta_sha256=sha(delta),source_input_sha256=sha(inp),sources=spec['source_pins'],added_claims=9,enriched_constructions=6,typed_evidence_links=links,unchanged_parent_records=53097,counts=dict(counts),packages=run['packages'],reading_source_check=dict(collections.Counter(x['status'] for x in spec['reading_check'])),listening=spec['listening_check'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',rights='HOLD')
dump(here/'r4-owner-c09-import-receipt.json',receipt);print(js(receipt))
