"""R4 owner textbook level 3 syllabus reverse 01: extend exact merged candidate, not formal baseline.
Usage: python build-r4-owner-l3sy01.py SNAPSHOT_ROOT SOURCE_DIR
"""
import collections,hashlib,json,pathlib,shutil,sqlite3,sys,tempfile,zipfile
root=pathlib.Path(sys.argv[1]).resolve();src=pathlib.Path(sys.argv[2]);here=root/'docs/implementation/v0.1.1/full-source'
base=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-l3c18';dest=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-l3sy01'
old='0.1.1-hsk-integrated-r4-owner-l3c18';ver='0.1.1-hsk-integrated-r4-owner-l3sy01'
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
inp=here/'r4-l3-syllabus-reverse-01.json';spec=read(inp);mp=base/'chinese.manifest.json';m=read(mp)
assert sha(mp)==spec['parent_manifest_sha256']=='7bb2da1e60f85a1e8fba258a6d6f4216d7cfd8dc4c8133669d73a682e45c69ab' and m['version']==old
assert sha(mp)==spec['parent_manifest_sha256']
with zipfile.ZipFile(root/'b17-source.zip') as z:
 b=z.read('grammar-table-rows.jsonl');assert hashlib.sha256(b).hexdigest()=='c3818d0f67248adaa7b6a9a049c461affc5ccf86e09c46db9f58339e8a177b06'
 sr={(r['pdf_page'],r['table_row']):r for r in map(json.loads,b.splitlines())}
 for p in spec['language_points']:
  cross={tuple(x['row']):str(x['level']) for x in p.get('cross_level_syllabus_rows',[])}
  for pg,r in p['syllabus_rows']:assert sr[(pg,r)]['level']==cross.get((pg,r),'3')
  assert set(cross)<=set(map(tuple,p['syllabus_rows']))
 for pg,r in spec['additional_syllabus_rows']:assert sr[(pg,r)]['level']=='3'
data={}
for f in m['files']:
 p=base/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=bind(json.loads(line));assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53634
# Textbook-only grammatical elaboration must be backed by an actual lexical row.
ledger_rows=[json.loads(l) for l in (base/'coverage-ledger.jsonl').open()]
for point in spec['language_points']:
 assert point['syllabus_rows'] or point.get('lexical_syllabus_rows')
 for v in point.get('lexical_syllabus_rows',[]):
  matches=[x for x in ledger_rows if x['level']==str(v['level']) and x['pdf_page']==v['pdf_page'] and x['row']==v['row'] and x['form']==v['form'] and x['membership_id']==v['membership'] and v['sense'] in x['linked_ids']]
  assert len(matches)==1 and data[v['membership']]['kind']=='SourceMembership' and data[v['sense']]['kind']=='Sense'

baseline={k:js(v) for k,v in data.items()};added=[];enriched=set();links=[]
for i,e in enumerate(spec['claims']):
 k='H04.R4SY.L3.'+e['id'];assert k not in data
 data[k]=dict(kind='Claim',stable_id=k,owner='H04',status='CANDIDATE',conditions=[e['condition'],'项目原创例：'+e['example']],negative_boundary=e['boundary'],provenance=[dict(source_path=str(inp.relative_to(root)),source_sha256=sha(inp),json_pointer='/claims/'+str(i),source_status='SUPPLIED_SYLLABUS_PATTERN_AND_PROJECT_AUTHORED_GRAMMAR')],claim_type='ORIGINAL_BOUNDED_GRAMMAR_CONTENT',statement=e['statement'],locator_refs=[],case_refs=[],refinement_of=ref(e['refines']) if 'refines' in e else None,supersedes_refs=[],validation_refs=[],requirement_id='H04.B13.REQ.L3',topic_id='H04.B13.TOPIC.L3.001',source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY')
 if 'refines' in e:assert data[e['refines']]['kind']=='Claim'
 added.append(k)
 for g in e['attach']:
  assert data[g]['kind']=='Construction' and ref(k) not in data[g]['claim_refs']
  data[g]['claim_refs'].append(ref(k));enriched.add(g);links.append((g,k))
for i,g in enumerate(spec['new_constructions']):
 e=next(e for e in spec['claims'] if 'H04.R4SY.L3.'+e['id']==g['claim']);k=g['id'];assert k not in data
 data[k]=dict(kind='Construction',stable_id=k,owner='H04',status='CANDIDATE',pattern=g['pattern'],meaning=e['statement'],conditions=[e['condition'],'项目原创例：'+e['example']],slot_constraints=[e['condition']],negative_boundary=e['boundary'],provenance=[dict(source_path=str(inp.relative_to(root)),source_sha256=sha(inp),json_pointer='/new_constructions/'+str(i),source_status='SUPPLIED_SYLLABUS_PATTERN_AND_PROJECT_AUTHORED_GRAMMAR')],claim_refs=[ref(g['claim'])],condition_refs=[])
 added.append(k)
# Recompute exact residual source rows from all 18 chapter specifications.
seen=set()
for n in range(1,19):
 chapter=read(here/f'r4-owner-l3c{n:02d}-claims.json')
 for pt in chapter['language_points']:
  seen.update(set(map(tuple,pt['syllabus_rows']))-{tuple(z['row']) for z in pt.get('cross_level_syllabus_rows',[])})
 seen.update(map(tuple,chapter.get('additional_syllabus_rows',[])))
all3={k for k,v in sr.items() if v['level']=='3'}
selected={tuple(pt['syllabus_rows'][0]) for pt in spec['language_points']}
assert len(all3)==96 and len(seen)==79 and selected==all3-seen and len(selected)==17
members={}
for pg,row in selected:
 suffix=f'P{pg}R{row:02d}.MEMBER'
 candidates=[v for k,v in data.items() if k.endswith(suffix) and v['kind']=='SourceMembership']
 assert len(candidates)==1
 v=candidates[0];fields={x['name']:x['value'] for x in v['raw_fields']}
 assert fields['level']=='3' and fields['pdf_page']==str(pg)
 expected=next(pt['reused'][0] for pt in spec['language_points'] if pt['syllabus_rows']==[[pg,row]])
 assert expected in {r['stable_id'] for r in v['semantic_refs']}
 members[(pg,row)]=v['stable_id']
member_changed=set()
for g in spec['new_constructions']:
 k=members[tuple(g['row'])];v=data[k];r=dict(kind='Construction',stable_id=g['id'],owner='H04',package_id='chinese',version=ver)
 assert r not in v['semantic_refs'];v['semantic_refs'].append(r);member_changed.add(k)
assert len(added)==33 and len(enriched)==16 and len(links)==17 and len(member_changed)==5 and len(data)==53667
assert all(js(data[k])==v for k,v in baseline.items() if k not in enriched|member_changed)
for k in enriched|member_changed:
 field='claim_refs' if k in enriched else 'semantic_refs';orig=json.loads(baseline[k]);assert {x:y for x,y in orig.items() if x!=field}=={x:y for x,y in data[k].items() if x!=field}
dest.mkdir(parents=True,exist_ok=False);m['version']=ver;m['files']=[]
for owner in m['owners']:
 p=dest/(owner+'.jsonl');rows=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rows));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rows),sha256=sha(p)))
p=dest/'README.md';p.write_text('# R4 owner level 3 syllabus reverse 01 candidate\n\nExact L3C18 parent plus direct syllabus residual candidates. No release promotion.\n');m['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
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
with tempfile.TemporaryDirectory(prefix='r4-l3sy01-') as td:
 t=pathlib.Path(td);shutil.copyfile(imp.DB01/'canonical.schema.json',t/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',t/'mapping-contract.json');imp.DB01=t;imp.IF01=profile/'interface-contract.json';im=imp.Importer(root,mode='research',catalog=cat)
 try:
  run=im.run(key);c=im.connections[key];assert c.execute('select count(*) from local_registry').fetchone()==(53667,)
  for k in added:
   v=data[k];kind=v['kind'].lower();col={'claim':'statement','sense':'gloss','construction':'meaning','lexeme':'lemma','reading':'notation'}[kind]
   assert c.execute(f'select {col} from record_{kind} where stable_id=?',(k,)).fetchone()==(v[col],)
   assert c.execute('select status from local_registry where stable_id=?',(k,)).fetchone()==('CANDIDATE',)
  for g in spec['new_constructions']:assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(g['id'],g['claim'])).fetchone()==(1,)
  for g,k in links:assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(g,k)).fetchone()==(1,)
  for g in spec['new_constructions']:
   assert c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(members[tuple(g['row'])],g['id'])).fetchone()==(1,)
  for pg,row in selected:
   k=members[(pg,row)];assert c.execute('select count(*) from record_sourcemembership where stable_id=?',(k,)).fetchone()==(1,)
  assert c.execute('select count(*) from record_sense').fetchone()==(5557,)
  assert c.execute('select count(*) from record_construction').fetchone()==(492,)
  conns=list(im.connections.values())
  for conn in conns:assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
for conn in conns:
 try:conn.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
delta=here/'r4-owner-l3sy01-canonical-delta.jsonl';delta.write_text(''.join(js(data[k])+'\n' for k in added+sorted(enriched|member_changed)))
receipt=dict(status='ACTUAL_L3_SYLLABUS_RESIDUAL_CANDIDATE_IMPORT',parent_manifest_sha256=sha(mp),manifest_sha256=sha(out),delta_sha256=sha(delta),source_input_sha256=sha(inp),grammar_rows_sha256=spec['grammar_rows_sha256'],chapter_rows=len(seen),residual_rows=sorted(selected),combined_source_rows=len(seen|selected),total_syllabus_rows=len(all3),added_claims=25,added_constructions=8,enriched_constructions=16,typed_evidence_links=links,enriched_memberships=sorted(member_changed),row_memberships=[dict(row=list(k),membership=v) for k,v in sorted(members.items())],unchanged_parent_records=53613,packages=run['packages'],sqlite=dict(integrity='ok',fk=0,query_only=True,closed=True),professional_acceptance='NOT_PERFORMED',independent_application='NOT_PERFORMED',rights='HOLD',boundary=spec['boundary'])
dump(here/'r4-owner-l3sy01-import-receipt.json',receipt);print(js(receipt))
