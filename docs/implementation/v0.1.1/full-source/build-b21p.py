"""B21P: source-pinned HSK 1–3 constructions, no schema change."""
import argparse,collections,hashlib,json,pathlib,sqlite3,sys,zipfile,shutil
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21o'; DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21p'
OLD='0.1.1-hsk-integrated-b21o'; VER='0.1.1-hsk-integrated-b21p'
PINS={'manifest':'81edc1048385bea28fc1fe94951f0a4251c7911148ac74b1b6672354417072d7','ledger':'c823aea778af50207d297a16c8d66e29a0915806e01d84485bcd392e9db37a8a','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'}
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
 data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==23687
 def keys(r):return (int(next(f['value'] for f in r['raw_fields'] if f['name']=='pdf_page')),r['ordinal'])
 old_mem=[r for r in old if r['kind']=='SourceMembership' and r['section']=='HSK语法大纲']
 existing_keys={keys(r) for r in old_mem}
 patterns={r['pattern'] for r in old if r['kind']=='Construction'}
 inp=HERE/'b21p-grammar.tsv';entries=[];seen=set()
 for line in inp.read_text().splitlines():
  p,n,pattern,meaning,constraint,example,boundary=line.split('|');k=(int(p),int(n))
  assert k in src and k not in existing_keys and k not in seen and pattern not in patterns
  seen.add(k);patterns.add(pattern);entries.append(dict(source=src[k],pattern=pattern,meaning=meaning,constraint=constraint,example=example,boundary=boundary))
 assert len(entries)==111 and collections.Counter(e['source']['level'] for e in entries)=={'1':16,'2':36,'3':59}
 reuse=HERE/'b21p-reuse.tsv';mappings=[]
 for line in reuse.read_text().splitlines():
  pp,rr,ids=line.split('|');k=int(pp),int(rr)
  assert k in src and k not in seen and k not in existing_keys and src[k]['level'] in '123'
  seen.add(k);selected=[]
  for v in ids.split(','):
   rr=data['H04.'+v];assert rr['kind']=='Construction'
   selected.append(dict(id=rr['stable_id'],pattern=rr['pattern'],meaning=rr['meaning'],slot_constraints=rr['slot_constraints']))
  mappings.append(dict(source=src[k],selected=selected))
 assert len(mappings)==11 and len({v['id'] for e in mappings for v in e['selected']})==10
 assert seen=={k for k,r in src.items() if r['level'] in '123'}-existing_keys and len(seen)==122
 proj=HERE/'b21p-content-candidates.json';dump(proj,dict(reuse_sha256=sha(reuse),mappings=mappings,scope='111 new constructions and 11 bounded existing-construction source mappings for HSK1–3',source_archive_sha256=PINS['archive'],source_rows_sha256=hashlib.sha256(b).hexdigest(),input_sha256=sha(inp),entries=entries))
 ph=sha(proj)
 def prov(ptr,status):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=ptr,source_status=status)]
 boundary='大纲源行只支持所列形式与等级记载；构式义、条件及例句为项目原创限定候选，不等于全部用法、官方资格或独立专业核定。'
 def rec(k,id,p,c,b,**kw):return dict(kind=k,stable_id=id,owner='H04',status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'])
 t='H04.B21P.TOPIC';q='H04.B21P.REQ';p=prov('/scope','PROJECT_AUTHORED_SCOPE')
 tr=add(rec('Topic',t,p,['HSK1–3常用语法子构式'],boundary,label='HSK1–3句法和交际构式',depth=1,parent_ref=None))
 add(rec('Requirement',q,p,['限定122条此前未连接的来源语法行'],boundary,topic_ref=tr,scope='HSK1–3语法增量',source_leads=[PINS['archive']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 standard=ref('Standard','H04.B13.STANDARD.HSK');syllabus=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
 for i,e in enumerate(entries):
  s=e['source'];k=f'H04.B21P.P{s["pdf_page"]}R{s["table_row"]:02d}';p=prov(f'/entries/{i}','SUPPLIED_SYLLABUS_PATTERN_AND_PROJECT_AUTHORED_GRAMMAR')
  c=[e['constraint'],'项目原创例句：'+e['example']];bd=e['boundary']+' '+boundary
  cr=add(rec('Claim',k+'.CLAIM',p,c,bd,topic_id=t,requirement_id=q,claim_type='ORIGINAL_BOUNDED_GRAMMAR_CONTENT',statement=e['meaning'],source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  co=add(rec('Construction',k,p,c,bd,pattern=e['pattern'],meaning=e['meaning'],slot_constraints=[e['constraint']],condition_refs=[],claim_refs=[cr]))
  add(rec('SourceMembership',k+'.MEMBER',p,['大纲行中一个限定子构式；其他形式不自动纳入。'],boundary,standard_ref=standard,band_ref=ref('StandardBand',f'H04.B13.BAND.L{s["level"]}'),source_ref=syllabus,section='HSK语法大纲',ordinal=s['table_row'],printed_page=s['pdf_page']-3,raw_fields=[{'name':'level','value':s['level']},{'name':'source_pattern','value':s['cells'][3] or s['cells'][2] or s['cells'][1] or s['cells'][0]},{'name':'pdf_page','value':str(s['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[co]))
 for i,e in enumerate(mappings):
  s=e['source'];k=f'H04.B21P.P{s["pdf_page"]}R{s["table_row"]:02d}';p=prov(f'/mappings/{i}','SUPPLIED_SYLLABUS_ROW_AND_PROJECT_BOUNDED_REUSE')
  refs=[ref('Construction',v['id']) for v in e['selected']]
  add(rec('SourceMembership',k+'.MEMBER',p,['仅复用既有构式的限定用法与槽位；对广义句法类别行，仅证明该构式是此类的实例，不代表类或整行穷尽。'],boundary,standard_ref=standard,band_ref=ref('StandardBand',f'H04.B13.BAND.L{s["level"]}'),source_ref=syllabus,section='HSK语法大纲',ordinal=s['table_row'],printed_page=s['pdf_page']-3,raw_fields=[{'name':'level','value':s['level']},{'name':'source_pattern','value':s['cells'][3] or s['cells'][2] or s['cells'][1] or s['cells'][0]},{'name':'pdf_page','value':str(s['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=refs))
 assert all(data[r['stable_id']]==rebind(r) for r in old)
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21P grammar successor\n\n111 new constructions and 11 bounded existing-construction source mappings; no full row coverage assertion.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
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
   s=e['source'];k=f'H04.B21P.P{s["pdf_page"]}R{s["table_row"]:02d}'
   assert c.execute('select pattern,meaning from record_construction where stable_id=?',(k,)).fetchone()==(e['pattern'],e['meaning'])
   assert c.execute('select statement from record_claim where stable_id=?',(k+'.CLAIM',)).fetchone()==(e['meaning'],)
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(k+'.MEMBER',)).fetchone()==(s['table_row'],)
   assert c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(k+'.MEMBER',)).fetchall()==[(k,)]
  for e in mappings:
   s=e['source'];k=f'H04.B21P.P{s["pdf_page"]}R{s["table_row"]:02d}.MEMBER'
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(k,)).fetchone()==(s['table_row'],)
   assert {x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(k,))}=={v['id'] for v in e['selected']}
   for v in e['selected']:assert c.execute('select pattern,meaning from record_construction where stable_id=?',(v['id'],)).fetchone()==(v['pattern'],v['meaning'])
  assert c.execute("select count(*) from record_sourcemembership where section='HSK词汇大纲'").fetchone()==(5400,)
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 old_ids={r['stable_id'] for r in old};added=[r for id,r in data.items() if id not in old_ids]
 receipt=dict(status='ACTUAL_B21P_GRAMMAR_IMPORT',pins=PINS,prior_records=len(old),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),added_records=len(added),new_constructions=111,new_original_examples=111,reused_constructions=10,reuse_memberships=11,grammar_rows_linked_before=len(existing_keys),grammar_rows_linked_after=len(existing_keys|seen),grammar_primary_rows=458,grammar_rows_by_level={l:sum(src[k]['level']==l for k in existing_keys|seen) for l in '123456'},grammar_scope='at least one bounded construction per linked source row; not complete row coverage',total_chinese_records=len(data),construction_count=sum(r['kind']=='Construction' for r in data.values()),manifest_sha256=sha(mp),ledger_sha256=sha(DEST/'coverage-ledger.jsonl'),candidate_sha256=ph,packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21p-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()
