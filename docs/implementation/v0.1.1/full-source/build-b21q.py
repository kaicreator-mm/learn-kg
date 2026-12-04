"""B21Q: source-pinned HSK 4–6 constructions, no schema change."""
import argparse,collections,hashlib,json,pathlib,sqlite3,sys,zipfile,shutil
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21p'; DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21q'
OLD='0.1.1-hsk-integrated-b21p'; VER='0.1.1-hsk-integrated-b21q'
PINS={'manifest':'0941ab3e5bf9249b5d3abb546a15c03328e958b095b5ab84769f9ff89f1983c5','ledger':'c823aea778af50207d297a16c8d66e29a0915806e01d84485bcd392e9db37a8a','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ref(k,id,o='H04',package='chinese',version=VER):return dict(kind=k,stable_id=id,owner=o,package_id=package,version=version)
def rebind(x):
 if isinstance(x,list):return [rebind(y) for y in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source-archive',type=pathlib.Path,required=True);a=ap.parse_args()
 assert sha(a.source_archive)==PINS['archive'] and sha(BASE/'chinese.manifest.json')==PINS['manifest'] and sha(BASE/'coverage-ledger.jsonl')==PINS['ledger']
 with zipfile.ZipFile(a.source_archive) as z:b=z.read('grammar-table-rows.jsonl')
 src={(x['pdf_page'],x['table_row']):x for x in map(json.loads,b.splitlines())}
 assert len(src)==592 and sum(x['level'] in '123456' for x in src.values())==458
 m=read(BASE/'chinese.manifest.json');old=[]
 for f in m['files']:
  assert sha(BASE/f['path'])==f['sha256']
  if f['format']=='JSONL_RECORDS':old+=list(map(json.loads,(BASE/f['path']).read_text().splitlines()))
 data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==24033
 def keys(r):return (int(next(f['value'] for f in r['raw_fields'] if f['name']=='pdf_page')),r['ordinal'])
 old_mem=[r for r in old if r['kind']=='SourceMembership' and r['section']=='HSK语法大纲']
 existing_keys={keys(r) for r in old_mem}
 patterns={r['pattern'] for r in old if r['kind']=='Construction'}
 inp=HERE/'b21q-grammar.tsv';entries=[];seen=set()
 for line in inp.read_text().splitlines():
  p,n,pattern,meaning,constraint,example,boundary=line.split('|');k=(int(p),int(n))
  assert k in src and k not in existing_keys and k not in seen and pattern not in patterns
  seen.add(k);patterns.add(pattern);entries.append(dict(source=src[k],pattern=pattern,meaning=meaning,constraint=constraint,example=example,boundary=boundary))
 assert len(entries)==65 and collections.Counter(e['source']['level'] for e in entries)=={'4':31,'5':24,'6':10}
 reuse=HERE/'b21q-reuse.tsv';mappings=[]
 for line in reuse.read_text().splitlines():
  pp,rr,ids=line.split('|');k=int(pp),int(rr)
  assert k in src and k not in seen and k not in existing_keys and src[k]['level'] in '456'
  seen.add(k);selected=[]
  for v in ids.split(','):
   rr=data['H04.'+v];assert rr['kind']=='Construction'
   selected.append(dict(id=rr['stable_id'],pattern=rr['pattern'],meaning=rr['meaning'],slot_constraints=rr['slot_constraints']))
  mappings.append(dict(source=src[k],selected=selected))
 assert len(mappings)==7 and len({v['id'] for e in mappings for v in e['selected']})==14
 hold_keys={(399,1)};assert seen|hold_keys=={k for k,r in src.items() if r['level'] in '123456'}-existing_keys and len(seen)==72 and not seen&hold_keys
 holds=[dict(source=src[k],reason='来源仅列X是它，Y也是它；缺少完整实例及规范语义解释，暂不推断用法或生成构式。') for k in sorted(hold_keys)]
 proj=HERE/'b21q-content-candidates.json';dump(proj,dict(reuse_sha256=sha(reuse),mappings=mappings,holds=holds,scope='65 new constructions, 7 bounded existing-construction source mappings and one explicit HOLD for HSK4–6',source_archive_sha256=PINS['archive'],source_rows_sha256=hashlib.sha256(b).hexdigest(),input_sha256=sha(inp),entries=entries))
 ph=sha(proj)
 def prov(ptr,status):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=ptr,source_status=status)]
 boundary='大纲源行只支持所列形式与等级记载；构式义、条件及例句为项目原创限定候选，不等于全部用法、官方资格或独立专业核定。'
 def rec(k,id,p,c,b,**kw):return dict(kind=k,stable_id=id,owner='H04',status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'])
 t='H04.B21Q.TOPIC';q='H04.B21Q.REQ';p=prov('/scope','PROJECT_AUTHORED_SCOPE')
 tr=add(rec('Topic',t,p,['HSK4–6常用语法子构式'],boundary,label='HSK4–6句法和交际构式',depth=1,parent_ref=None))
 add(rec('Requirement',q,p,['限定73条此前未登记的高阶来源语法行，其中1条语义待核'],boundary,topic_ref=tr,scope='HSK4–6语法增量',source_leads=[PINS['archive']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 standard=ref('Standard','H04.B13.STANDARD.HSK');syllabus=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
 for i,e in enumerate(entries):
  s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}';p=prov(f'/entries/{i}','SUPPLIED_SYLLABUS_PATTERN_AND_PROJECT_AUTHORED_GRAMMAR')
  c=[e['constraint'],'项目原创例句：'+e['example']];bd=e['boundary']+' '+boundary
  cr=add(rec('Claim',k+'.CLAIM',p,c,bd,topic_id=t,requirement_id=q,claim_type='ORIGINAL_BOUNDED_GRAMMAR_CONTENT',statement=e['meaning'],source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  co=add(rec('Construction',k,p,c,bd,pattern=e['pattern'],meaning=e['meaning'],slot_constraints=[e['constraint']],condition_refs=[],claim_refs=[cr]))
  add(rec('SourceMembership',k+'.MEMBER',p,['大纲行中一个限定子构式；其他形式不自动纳入。'],boundary,standard_ref=standard,band_ref=ref('StandardBand',f'H04.B17A.L{s["level"]}.BAND'),source_ref=syllabus,section='HSK语法大纲',ordinal=s['table_row'],printed_page=s['pdf_page']-3,raw_fields=[{'name':'level','value':s['level']},{'name':'source_pattern','value':s['cells'][3] or s['cells'][2] or s['cells'][1] or s['cells'][0]},{'name':'pdf_page','value':str(s['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[co]))
 for i,e in enumerate(mappings):
  s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}';p=prov(f'/mappings/{i}','SUPPLIED_SYLLABUS_ROW_AND_PROJECT_BOUNDED_REUSE')
  refs=[ref('Construction',v['id']) for v in e['selected']]
  add(rec('SourceMembership',k+'.MEMBER',p,['仅复用既有构式的限定用法与槽位；对广义句法类别行，仅证明该构式是此类的实例，不代表类或整行穷尽。'],boundary,standard_ref=standard,band_ref=ref('StandardBand',f'H04.B17A.L{s["level"]}.BAND'),source_ref=syllabus,section='HSK语法大纲',ordinal=s['table_row'],printed_page=s['pdf_page']-3,raw_fields=[{'name':'level','value':s['level']},{'name':'source_pattern','value':s['cells'][3] or s['cells'][2] or s['cells'][1] or s['cells'][0]},{'name':'pdf_page','value':str(s['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=refs))
 for i,e in enumerate(holds):
  s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}';p=prov(f'/holds/{i}','SUPPLIED_SYLLABUS_ROW_UNRESOLVED_USAGE')
  rr=rec('SourceMembership',k+'.MEMBER',p,[e['reason']],boundary,standard_ref=standard,band_ref=ref('StandardBand',f'H04.B17A.L{s["level"]}.BAND'),source_ref=syllabus,section='HSK语法大纲',ordinal=s['table_row'],printed_page=s['pdf_page']-3,raw_fields=[{'name':'level','value':s['level']},{'name':'source_pattern','value':s['cells'][3]},{'name':'pdf_page','value':str(s['pdf_page'])}],mapping_status='HOLD',semantic_refs=[])
  rr['status']='HOLD';add(rr)
 assert all(data[r['stable_id']]==rebind(r) for r in old)
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21Q grammar successor\n\n65 new constructions, 7 bounded existing-construction source mappings and one explicit HOLD; no full row coverage assertion.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
 mp=DEST/'chinese.manifest.json';dump(mp,m);shutil.copyfile(BASE/'coverage-ledger.jsonl',DEST/'coverage-ledger.jsonl')
 cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in m['dependencies']:
  for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   mm=read(f)
   if (mm['package_id'],mm['version'])==(d['package_id'],d['version']):
    assert sha(f)==d['manifest_sha256'];cat[(mm['package_id'],mm['version'])]=ManifestPin(str(f.relative_to(ROOT)),sha(f))
 im=Importer(ROOT,mode='research',catalog=cat);conns=[]
 try:
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert len(im.packages[('chinese',VER)][3])==len(data)
  for e in entries:
   s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}'
   assert c.execute('select pattern,meaning from record_construction where stable_id=?',(k,)).fetchone()==(e['pattern'],e['meaning'])
   assert c.execute('select statement from record_claim where stable_id=?',(k+'.CLAIM',)).fetchone()==(e['meaning'],)
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(k+'.MEMBER',)).fetchone()==(s['table_row'],)
   assert c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(k+'.MEMBER',)).fetchall()==[(k,)]
  for e in mappings:
   s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}.MEMBER'
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(k,)).fetchone()==(s['table_row'],)
   assert {x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(k,))}=={v['id'] for v in e['selected']}
   for v in e['selected']:assert c.execute('select pattern,meaning from record_construction where stable_id=?',(v['id'],)).fetchone()==(v['pattern'],v['meaning'])
  for e in holds:
   s=e['source'];k=f'H04.B21Q.P{s["pdf_page"]}R{s["table_row"]:02d}.MEMBER'
   assert c.execute('select mapping_status from record_sourcemembership where stable_id=?',(k,)).fetchone()==('HOLD',)
   assert c.execute("select count(*) from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(k,)).fetchone()==(0,)
  assert c.execute("select count(*) from record_sourcemembership where section='HSK语法大纲' and mapping_status='HOLD'").fetchone()==(1,)
  assert c.execute("select count(*) from record_sourcemembership where section='HSK词汇大纲'").fetchone()==(5400,)
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 old_ids={r['stable_id'] for r in old};added=[r for id,r in data.items() if id not in old_ids]
 receipt=dict(status='ACTUAL_B21Q_GRAMMAR_IMPORT',pins=PINS,prior_records=len(old),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),added_records=len(added),new_constructions=65,new_original_examples=65,reused_constructions=14,reuse_memberships=7,hold_rows=1,grammar_rows_registered=len(existing_keys|seen|hold_keys),grammar_rows_linked_before=len(existing_keys),grammar_rows_linked_after=len(existing_keys|seen),grammar_primary_rows=458,grammar_rows_by_level={l:sum(src[k]['level']==l for k in existing_keys|seen) for l in '123456'},grammar_scope='at least one bounded construction per linked source row; not complete row coverage',total_chinese_records=len(data),construction_count=sum(r['kind']=='Construction' for r in data.values()),manifest_sha256=sha(mp),ledger_sha256=sha(DEST/'coverage-ledger.jsonl'),candidate_sha256=ph,packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21q-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()
