"""Build B19L research evidence delta on B19K; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b19k'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b19l'
OLD='0.1.1-hsk-integrated-b19k'; VER='0.1.1-hsk-integrated-b19l'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ref(kind,stable_id,owner,package='chinese',version=VER):return dict(kind=kind,stable_id=stable_id,owner=owner,package_id=package,version=version)
def rebind(x):
 if isinstance(x,list):return [rebind(z) for z in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
def prov(p,ptr,status):return [dict(source_path=str(p.relative_to(ROOT)),source_sha256=sha(p),json_pointer=ptr,source_status=status)]
assert sha(BASE/'chinese.manifest.json')=='a6fdc4ff2dd536348292e8287970d0acfa589fbb4d6516cbad366db5135a241a'
assert sha(BASE/'coverage-ledger.jsonl')=='1399ad5c1862f5acdaf6af487ad72d0547ac554e61f11a6e521d247ec7bbe1f2'
for f in read(BASE/'chinese.manifest.json')['files']:assert sha(BASE/f['path'])==f['sha256']
old=[json.loads(s) for f in read(BASE/'chinese.manifest.json')['files'] if f['format']=='JSONL_RECORDS' for s in (BASE/f['path']).read_text().splitlines()]
assert len(old)==52727
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==52727
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
import zipfile,re,shutil
inp=HERE/'b19l-source-claims.json';summary=read(inp)
assert summary['task_count']==82 and summary['descriptor_count']==345
assert summary['tables']['vocab-memberships']['rows']==11000 and summary['tables']['character-memberships']['rows']==4288
assert summary['grammar']['fresh_validation']=='HOLD_PARSER_TABLE_COLUMN_MISMATCH'
fsr=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
sr=ref('Source','E01.B19K.SHORT','EVIDENCE','evidence','0.1.1-hsk-b19k-evidence')
stdid='H04.B13.STANDARD.HSK';assert sr not in data[stdid]['source_refs'];data[stdid]['source_refs'].append(sr)
changed={stdid}
# Existing source records retained; exact table content crosswalk, no duplicated lexical members.
archive=ROOT/'b17-source.zip';assert sha(archive)==summary['archive_sha256']
with zipfile.ZipFile(archive) as z:
 vocab=list(map(json.loads,z.read('vocab-memberships.jsonl').splitlines()))
 chars=list(map(json.loads,z.read('character-memberships.jsonl').splitlines()))
 task_all=list(map(json.loads,z.read('task-headings.jsonl').splitlines()))
ledger=list(map(json.loads,(BASE/'coverage-ledger.jsonl').read_text().splitlines()))
cross=[]
for x,y in zip(vocab[:5400],ledger):
 assert all(x[k]==y[k] for k in ('row','level','form','pinyin','pos','pdf_page'))
 v=data[y['membership_id']];assert v['source_ref']==fsr and v['ordinal']==x['row']
 cross.append(dict(kind='vocab',member_id=v['stable_id'],row=x['row'],level=x['level'],full_page=x['pdf_page'],short_page=x['pdf_page']-76))
chindex={}
for v in data.values():
 if v['kind']=='SourceMembership' and v['section'].startswith('HSK汉字大纲'):
  f={x['name']:x['value'] for x in v['raw_fields']}
  chindex[(f['mode'],f['level'],v['ordinal'])]=(v,f)
assert len(chindex)==2640
for x in chars:
 if x['level']=='7-9':continue
 v,f=chindex[(x['mode'],x['level'],x['row'])]
 assert f['form']==x['form'] and int(f['pdf_page'])==x['pdf_page'] and v['source_ref']==fsr
 cross.append(dict(kind='character',member_id=v['stable_id'],row=x['row'],mode=x['mode'],level=x['level'],full_page=x['pdf_page'],short_page=x['pdf_page']-76))
assert len(cross)==8040 and len({x['member_id'] for x in cross})==8040
crossfile=HERE/'b19l-source-page-crosswalk.json'
dump(crossfile,dict(short_sha256=summary['short_source']['sha256'],full_sha256=summary['full_source']['sha256'],archive_sha256=sha(archive),scope='Exact existing primary member locations; no new membership or sense; no grammar fresh mapping',rows=cross))
shortclaim='H04.B19K.SOURCE.SHORT';data[shortclaim]['provenance']+=prov(crossfile,'/rows','EXACT_EXISTING_MEMBER_PAGE_CROSSWALK')
data[shortclaim]['conditions'].append('8040主范围成员按既有ID和PDF页偏移精确对照；不重复登记成员。')
changed.add(shortclaim)
existing={}
for v in data.values():
 if v['kind']=='SourceMembership' and v['section'].startswith('HSK任务大纲'):
  f={x['name']:x['value'] for x in v['raw_fields']}
  existing[(f['level'],v['ordinal'])]=v
assert len(existing)==136
def bare(t):return re.sub(r'^[一二三四五六七八九十]+、','',t)
for x in task_all:
 if x['level']=='7-9':continue
 v=existing[(x['level'],x['ordinal'])];f={y['name']:y['value'] for y in v['raw_fields']}
 assert bare(f['task_title'])==bare(x['heading'])
tasks=[]
for i,x in enumerate(summary['task_rows']):
 lv=x['level'];no=x['ordinal'];v=existing[(lv,no)]
 if no<=3:continue
 assert v['mapping_status']=='UNMAPPED' and v['semantic_refs']==[]
 assert v['stable_id']==f'H04.B19K.T{lv}.{no:02d}.MEMBER'
 fields={a['name']:a['value'] for a in v['raw_fields']}
 assert fields['descriptor_count']==str(x['descriptor_count']) and fields['pdf_page']==str(x['pdf_page'])
 id=f'H04.B19L.T{lv}.{no:02d}'
 q=prov(inp,'/task_rows/'+str(i),'FULL_SYLLABUS_TASK_DESCRIPTOR_MODALITY_PROJECTION')
 label=bare(x['heading']);dims=x['dimensions'];pages=f"{x['pdf_page']}–{x['end_page']}"
 b='原任务标题及能力描述的限定项目候选；不等同正式考试题、完整任务细则、评分标准、唯一先修或实际达成证据。'
 lr=add(rec('Locator',id+'.LOC','H04',q,['完整版原PDF任务描述，跨页延续保留。'],b,source_ref=fsr,location=f'PDF页{pages}；HSK{lv}任务{no}',verification='Source bytes verified; heading and descriptor modality projection; not professional acceptance.',attribution='RECORDED_NOT_REVERIFIED'))
 statement=f'围绕“{label}”，该来源任务明确包含'+ '、'.join(dims)+'；按实际交际情境评价，不把标题登记视为掌握。'
 cr=add(rec('Claim',id+'.CLAIM','H04',q,['源内能力描述按实际听说读写类别归纳；具体情境、质量要求和评分仍需回到源描述。',f"源描述条数{x['descriptor_count']}，PDF页{pages}。"],b,topic_id='H04.B17B.TOPIC',requirement_id='H04.B17B.REQ',claim_type='HSK_TASK_DESCRIPTOR_MODALITY_CANDIDATE',statement=statement,source_status='SUPPLIED_SYLLABUS_TASK_DESCRIPTOR_MODALITY_PROJECTION',locator_refs=[lr],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 cp=add(rec('Competency',id+'.COMPETENCY','H04',q,['限定该级该任务的交际目的和源内技能类别；不建立固定学习顺序。'],b,dimensions=dims,claim_refs=[cr],evidence_refs=[cr]))
 v['mapping_status']='CANDIDATE_MAPPED';v['semantic_refs']=[cp];v['provenance']+=q
 v['conditions'].append('新增专项能力候选，仅表示实际源描述技能类别；细则和教材映射仍待补充。')
 changed.add(v['stable_id'])
 add(rec('Relation',id+'.EVID','H04',q,['来源定位支持此任务的限定主张。'],b,relation_type='evidence_for',from_ref=lr,to_ref=cr,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr],condition_refs=[]))
 tasks.append((id,x,statement,v['stable_id']))
assert len(tasks)==73 and len(changed)==75
assert all(data[r['stable_id']]==rebind(r) for r in old if r['stable_id'] not in changed)
assert all(data[r['stable_id']]['raw_fields']==r['raw_fields'] for r in old if r['kind']=='SourceMembership')
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json');manifest['version']=VER;manifest['files']=[]
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B19L candidate successor\n\nExact B19K task member identities reused; bounded competency and page crosswalk enrichment.\n')
manifest['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
mp=DEST/'chinese.manifest.json';dump(mp,manifest)
shutil.copyfile(BASE/'coverage-ledger.jsonl',DEST/'coverage-ledger.jsonl')
cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
for d in manifest['dependencies']:
 for p in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  m=read(p)
  if (m['package_id'],m['version'])==(d['package_id'],d['version']):
   assert sha(p)==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(p.relative_to(ROOT)),sha(p))
# Reuse B19K's exact accepted IF01 v2 relation profile, without modifying global importer/schema.
from tools.knowledge_import import importer as imp
import tempfile
profile=HERE/'b21t-reuse'
profile_pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
for name,profile_hash in profile_pins.items():assert sha(profile/name)==profile_hash
with tempfile.TemporaryDirectory(prefix='learnkg-b19l-profile-') as td:
 tmp=pathlib.Path(td)
 shutil.copyfile(imp.DB01/'canonical.schema.json',tmp/'canonical.schema.json')
 shutil.copyfile(profile/'mapping-contract.json',tmp/'mapping-contract.json')
 olddb,oldif=imp.DB01,imp.IF01
 try:
  imp.DB01,imp.IF01=tmp,profile/'interface-contract.json'
  im=Importer(ROOT,mode='research',catalog=cat)
 finally:imp.DB01,imp.IF01=olddb,oldif
conns=[]
try:
 run=im.run(('chinese',VER));conns=list(im.connections.values());conn=im.connections[('chinese',VER)]
 assert len(im.packages[('chinese',VER)][3])==len(data)
 actual=conn.execute("select stable_id,ordinal,raw_fields,semantic_refs,mapping_status from record_sourcemembership where section like 'HSK任务大纲%'").fetchall()
 assert len(actual)==136
 actual_by_key={}
 for kid,ordinal,raw,refs,status in actual:
  f={v['name']:v['value'] for v in json.loads(raw)}
  key=(f['level'],ordinal);assert key not in actual_by_key
  actual_by_key[key]=(kid,f,json.loads(refs),status)
 for x in task_all:
  if x['level']=='7-9':continue
  kid,f,refs,status=actual_by_key[(x['level'],x['ordinal'])]
  assert bare(f['task_title'])==bare(x['heading']) and status=='CANDIDATE_MAPPED' and refs
 for id,x,statement,member in tasks:
  kid,f,refs,status=actual_by_key[(x['level'],x['ordinal'])]
  assert kid==member and refs==[ref('Competency',id+'.COMPETENCY','H04')]
  assert conn.execute('select statement from record_claim where stable_id=?',(id+'.CLAIM',)).fetchone()==(statement,)
  assert json.loads(conn.execute('select dimensions from record_competency where stable_id=?',(id+'.COMPETENCY',)).fetchone()[0])==x['dimensions']
  assert conn.execute('select target_id from typed_refs where origin_id=? and field_pointer=?',(id+'.LOC','/source_ref')).fetchone()==(fsr['stable_id'],)
  assert conn.execute('select count(*) from record_relation where stable_id=? and relation_type=?',(id+'.EVID','evidence_for')).fetchone()==(1,)
 assert conn.execute("select count(*) from typed_refs where origin_id=? and target_id=?",(stdid,sr['stable_id'])).fetchone()==(1,)
 active_members={v[0] for v in conn.execute("select stable_id from record_sourcemembership")}
 assert all(x['member_id'] in active_members for x in cross)
 assert conn.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
regfile=HERE/'b19l-source-registry.json';shutil.copyfile(HERE/'b19k-source-registry.json',regfile)
receipt={'status':'ACTUAL_TASK_MODALITY_ENRICHMENT_VERIFIED','base_manifest_sha256':sha(BASE/'chinese.manifest.json'),'baseline_records_preserved_after_version_rebind':len(old)-len(changed),'baseline_records_enriched':len(changed),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'task_members_verified':136,'task_members_enriched':73,'task_competencies_verified':73,'task_source_descriptors_projected':345,'secondary_source_existing_member_locations_verified':8040,'short_vocab_rows_reverified':11000,'short_character_rows_reverified':4288,'grammar_fresh_recheck':'HOLD','inherited_bounded_relations_verified':408,'profile_pins':profile_pins,'manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'source_registry_sha256':sha(regfile),'source_page_crosswalk_sha256':sha(crossfile),'ledger_sha256':sha(DEST/'coverage-ledger.jsonl'),'pins':{'archive':sha(archive)},'sqlite':dict(closed=True,fk=0,integrity='ok',query_only=True),'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED'}
dump(HERE/'b19l-import-receipt.json',receipt)
print(json.dumps({k:v for k,v in receipt.items() if k!='packages'},ensure_ascii=False));print(next(x for x in receipt['packages'] if x['package'][0]=='chinese'))
