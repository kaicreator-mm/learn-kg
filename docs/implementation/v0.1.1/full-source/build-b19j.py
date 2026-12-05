"""Build B19J research evidence delta on B19I; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b19i'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b19j'
OLD='0.1.1-hsk-integrated-b19i'; VER='0.1.1-hsk-integrated-b19j'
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
assert sha(BASE/'chinese.manifest.json')=='373b23d947b16882b4102010bc0ac5bbe9df966a5359676c188ecff22bf09fe8'
assert sha(BASE/'coverage-ledger.jsonl')=='1399ad5c1862f5acdaf6af487ad72d0547ac554e61f11a6e521d247ec7bbe1f2'
for f in read(BASE/'chinese.manifest.json')['files']:assert sha(BASE/f['path'])==f['sha256']
old=[json.loads(s) for f in read(BASE/'chinese.manifest.json')['files'] if f['format']=='JSONL_RECORDS' for s in (BASE/f['path']).read_text().splitlines()]
assert len(old)==41530
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==41530
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
EVID=ROOT/'knowledge/v0.1.1/hsk-b19j-evidence'
EV='0.1.1-hsk-b19j-evidence'
EVID.mkdir(parents=True,exist_ok=True)
# An auxiliary source, not an assertion of official standard identity.
import unicodedata
raw=ROOT/'b19j-input/word.json'
h=sha(raw)
assert h=='d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d'
rows=read(raw)
assert len(rows)==11094 and all(set(x)=={'序号','拼音','等级','级别','词性','词语'} for x in rows)
assert len({(x['级别'],x['序号']) for x in rows})==11094
levels=collections.Counter(str(x['级别']) for x in rows)
assert dict(levels)=={'1':500,'2':772,'3':973,'4':1000,'5':1073,'6':1140,'7':5636}
pos=collections.Counter(x['词性'] for x in rows)
assert pos['undefined']==10953 and pos[' ']==1
def norm(s):return ''.join(unicodedata.normalize('NFC',s).split())
by_form=collections.defaultdict(list)
for i,x in enumerate(rows,1):by_form[x['词语']].append((i,x))
cross=[];counts=collections.Counter();per_level=collections.defaultdict(collections.Counter)
for x in map(json.loads,(BASE/'coverage-ledger.jsonl').read_text().splitlines()):
 found=by_form[x['form']]
 hits=[(i,v) for i,v in found if norm(v['拼音'])==norm(x['pinyin'])]
 k='EXACT_FORM_READING' if hits else 'EXACT_FORM_ONLY' if found else 'NO_EXACT_FORM'
 counts[k]+=1;per_level[x['level']][k]+=1
 level_match=None
 if hits:
  level_match=any(str(v['级别'])==x['level'] for i,v in hits)
  counts['AT_LEAST_ONE_SAME_LEVEL' if level_match else 'ONLY_DIFFERENT_LEVEL']+=1
 cross.append(dict(primary_member_id=x['membership_id'],primary_row=x['row'],primary_level=x['level'],status=k,reference_form_rows=[i for i,v in found],reference_form_reading_rows=[i for i,v in hits],has_same_level_label=level_match))
assert len(cross)==5400 and dict(counts)=={'EXACT_FORM_READING':4709,'AT_LEAST_ONE_SAME_LEVEL':1354,'EXACT_FORM_ONLY':403,'ONLY_DIFFERENT_LEVEL':3355,'NO_EXACT_FORM':288}
crossfile=HERE/'b19j-reference-crosswalk.json'
dump(crossfile,dict(source_sha256=h,primary_ledger_sha256=sha(BASE/'coverage-ledger.jsonl'),comparison='exact raw form; NFC and whitespace-only normalization of pinyin; level label comparison is not semantic equivalence',summary=dict(counts),by_primary_level={k:dict(v) for k,v in per_level.items()},rows=cross))
# Reconcile all existing source records before adding new file; keep historical IDs and references unchanged.
registry=collections.defaultdict(list)
for dep in read(BASE/'chinese.manifest.json')['dependencies']:
 candidates=[q for q in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json') if read(q)['version']==dep['version']]
 assert len(candidates)==1 and sha(candidates[0])==dep['manifest_sha256']
 for v in map(json.loads,(candidates[0].parent/'records.jsonl').read_text().splitlines()):
  if v['kind']=='Source':
   assert v['identifier'].startswith('sha256:') and len(v['identifier'])==71
   registry[v['identifier'][7:]].append(dict(stable_id=v['stable_id'],version=dep['version'],title=v['title']))
assert len(registry)==61 and sum(map(len,registry.values()))==62 and h not in registry
assert [g for g in registry.values() if len(g)>1]==[[{'stable_id':'E01.B15.SOURCE.P4','version':'0.1.1-hsk-research-b15','title':'国际中文辅助性语法教材中语法点编排与讲解模式研究'},{'stable_id':'E01.B19I.GRAMTEACH','version':'0.1.1-hsk-b19i-evidence','title':'国际中文辅助性语法教材中语法点编排与讲解模式研究'}]]
registry[h].append(dict(stable_id='E01.B19J.WORDJSON',version=EV,title='word.json（用户提供参考词表）'))
regfile=HERE/'b19j-source-registry.json'
dump(regfile,dict(policy='same file SHA256 is one byte identity; preserve all historical source IDs; do not multiply independent evidence weight; distinct byte identities do not prove independent research',source_records=63,distinct_byte_identities=62,groups=[dict(sha256=k,records=v) for k,v in sorted(registry.items())]))
inp=HERE/'b19j-source-claims.json'
summary=dict(title='word.json（用户提供参考词表）',sha256=h,drive_file_id='1airaI3OX5vpxOb0nwszqMpTCDuztDmUp',rows=len(rows),levels=dict(levels),distinct_raw_forms=len(by_form),pos_undefined=pos['undefined'],pos_blank=pos[' '],crosswalk_sha256=sha(crossfile),source_registry_sha256=sha(regfile),crosswalk_summary=dict(counts),scope='Auxiliary file-defined labels; authority and edition unknown; no definitions; no official HSK membership inference')
dump(inp,summary)
boundary='仅登记用户提供参考词表原始身份、字段及可对照的形式读音证据；不认定官方等级、词义身份或学习者掌握。'
p=prov(inp,'/sha256','OWNER_DRIVE_JSON_BYTE_SHA256_VERIFIED')
sr=ref('Source','E01.B19J.WORDJSON','EVIDENCE','evidence',EV)
source=rec('Source','E01.B19J.WORDJSON','EVIDENCE',p,['下载字节SHA256与Drive元数据一致；实际解析全部11094条。','文件没有可验证的官方版本说明或词义字段。'],boundary,access='OWNER_DRIVE_RAW_BYTES_AND_JSON_READ',bibliography='word.json; user-supplied reference list; edition/authority unverified',identifier='sha256:'+h,qualification='HOLD',recorded_locator='OWNER_DRIVE_FILE_ID:1airaI3OX5vpxOb0nwszqMpTCDuztDmUp',recorded_rights='NO_PUBLIC_REPRODUCTION_OR_DERIVATIVE_REDISTRIBUTION_RIGHTS_INFERRED',rights='HOLD',title=summary['title'])
source['status']='HOLD';sources=[source]
std=add(rec('Standard','H04.B19J.REFERENCE','H04',p,['借用既有Standard结构表示独立来源标签体系。'],boundary,edition='Unknown edition; file-defined reference vocabulary labels only',standard_name=summary['title'],effective_date=None,source_refs=[sr]))
bands={}
for lv in sorted(levels):
 bands[lv]=add(rec('StandardBand','H04.B19J.REFERENCE.L'+lv,'H04',prov(inp,'/levels/'+lv,'SOURCE_FILE_LABEL_COUNT'),['仅反映原表级别字段。'],boundary,standard_ref=std,raw_band='级别'+lv,band_scope='Reference file label only; level 7 is not assigned to new HSK7–9.'))
rawpath=str(raw.relative_to(ROOT))
for i,x in enumerate(rows,1):
 # Raw JSON preserves integer type and the one whitespace-only POS; no source facts lost.
 rawfields=[{'name':'row_json','value':js(x)},{'name':'form','value':x['词语']},{'name':'pinyin','value':x['拼音']},{'name':'source_level','value':str(x['级别'])},{'name':'source_pos','value':x['词性'] if x['词性'].strip() else None}]
 add(rec('SourceMembership',f'H04.B19J.REF.V{i:05d}','H04',[dict(source_path=rawpath,source_sha256=h,json_pointer='/'+str(i-1),source_status='EXACT_AUXILIARY_REFERENCE_ROW')],['原数组位置作为稳定成员序号；原序号及字段值在row_json保留。','语义未核定，不自动关联任何词义节点。'],boundary,standard_ref=std,band_ref=bands[str(x['级别'])],source_ref=sr,section='word.json/level'+str(x['级别']),ordinal=i,printed_page=None,raw_fields=rawfields,mapping_status='UNMAPPED',semantic_refs=[]))
# Four aggregate claims derived from actual data, not new lexical meanings.
tr=add(rec('Topic','H04.B19J.REFERENCE.TOPIC','H04',p,['参考词表的来源、覆盖及对照边界。'],boundary,label='参考词表对照',depth=1,parent_ref=None))
add(rec('Requirement','H04.B19J.REFERENCE.REQ','H04',p,['全量原始字段登记并对照主词表。'],boundary,topic_ref=tr,scope='AUXILIARY_SOURCE_REFERENCE',source_leads=[h],coverage_status='ALL_ROWS_PARSED'))
claims=[
 ('C01','原表11094条成员，10942种不同原始词形；其中级别7为5636条。','/rows','原表级别不是新版HSK等级。',inp),
 ('C02','10953条词性字段为undefined，另1条仅含空格；未提供词义字段。','/pos_undefined','不能从缺失标记推断具体词性或释义。',inp),
 ('C03','主词表5400成员中4709条形式及规范化拼音匹配、403仅形式匹配、288无精确形式匹配。','/summary','仅NFC及去空白归一；保留原始值，不宣称同义。',crossfile),
 ('C04','4709条形式读音匹配中，1354条至少一条同等级标签，3355条仅不同等级标签。','/summary','不迁移官方分级或直接建立语义等价关系。',crossfile)]
for code,statement,ptr,negative,file in claims:
 id='H04.B19J.REFERENCE.'+code;q=prov(file,ptr,'PROJECT_DERIVED_EXACT_SOURCE_COMPARISON')
 lr=add(rec('Locator',id+'.LOC','H04',q,['源JSON全表及派生对照汇总。'],boundary,source_ref=sr,location='word.json；'+ptr,verification='Raw file hash verified; derived row comparison exact, not professional acceptance.',attribution='RECORDED_NOT_REVERIFIED'))
 cr=add(rec('Claim',id,'H04',q,['限定于本次固定来源及主词表账本。'],negative+' '+boundary,topic_id='H04.B19J.REFERENCE.TOPIC',requirement_id='H04.B19J.REFERENCE.REQ',claim_type='AUXILIARY_SOURCE_REFERENCE_OBSERVATION',statement=statement,source_status='PROJECT_DERIVED_SOURCE_COMPARISON',locator_refs=[lr],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 add(rec('Relation',id+'.EVID','H04',q,['仅支持所述来源观察。'],boundary,relation_type='evidence_for',from_ref=lr,to_ref=cr,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr],condition_refs=[]))
p=EVID/'records.jsonl';p.write_text(''.join(js(r)+'\n' for r in sources))
em=read(ROOT/'knowledge/v0.1.1/hsk-research-b15-evidence/evidence.manifest.json')
em['version']=EV;em['files']=[dict(format='JSONL_RECORDS',path=p.name,record_count=len(sources),sha256=sha(p))]
ep=EVID/'evidence.manifest.json';dump(ep,em)
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='373b23d947b16882b4102010bc0ac5bbe9df966a5359676c188ecff22bf09fe8'
manifest['version']=VER;manifest['files']=[]
manifest['dependencies'].append(dict(package_id='evidence',version=EV,manifest_sha256=sha(ep)))
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B19J candidate successor\n\nDerived on exact B19I using build-b19j.py. Research evidence candidates, not professional acceptance or redistribution authority.\n')
manifest['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
mp=DEST/'chinese.manifest.json';dump(mp,manifest)
import shutil
shutil.copyfile(BASE/'coverage-ledger.jsonl',DEST/'coverage-ledger.jsonl')
cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
for d in manifest['dependencies']:
 for p in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  m=read(p)
  if (m['package_id'],m['version'])==(d['package_id'],d['version']):
   assert sha(p)==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(p.relative_to(ROOT)),sha(p))
# Reuse B19I's exact accepted IF01 v2 relation profile, without modifying global importer/schema.
from tools.knowledge_import import importer as imp
import tempfile
profile=HERE/'b21t-reuse'
profile_pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
for name,profile_hash in profile_pins.items():assert sha(profile/name)==profile_hash
with tempfile.TemporaryDirectory(prefix='learnkg-b19j-profile-') as td:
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
 # Actual SQL round trip of every reference row, exact raw fields and source isolation.
 actual=conn.execute("select ordinal,raw_fields,mapping_status,semantic_refs from record_sourcemembership where stable_id like 'H04.B19J.REF.V%' order by ordinal").fetchall()
 assert len(actual)==len(rows)
 assert sha(raw)==h
 for i,(ordinal,fields,status,refs) in enumerate(actual,1):
  assert ordinal==i and status=='UNMAPPED' and json.loads(refs)==[]
  assert json.loads(next(v['value'] for v in json.loads(fields) if v['name']=='row_json'))==rows[i-1]
 assert conn.execute("select count(*) from typed_refs where origin_id like 'H04.B19J.REF.V%' and field_pointer='/source_ref' and target_id='E01.B19J.WORDJSON'").fetchone()==(11094,)
 assert conn.execute("select count(*) from typed_refs where origin_id like 'H04.B19J.REF.V%' and field_pointer='/standard_ref' and target_id='H04.B19J.REFERENCE'").fetchone()==(11094,)
 for code,statement,ptr,negative,file in claims:
  id='H04.B19J.REFERENCE.'+code
  assert conn.execute('select statement from record_claim where stable_id=?',(id,)).fetchone()==(statement,)
  assert conn.execute('select target_id from typed_refs where origin_id=? and field_pointer=?',(id+'.LOC','/source_ref')).fetchone()==('E01.B19J.WORDJSON',)
 assert im.connections[('evidence',EV)].execute('select count(*) from record_source').fetchone()==(1,)
 assert conn.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt={'status':'ACTUAL_AUXILIARY_SOURCE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'source_records_added':1,'auxiliary_members_readback_verified':len(rows),'auxiliary_members_semantically_mapped':0,'claims_verified':4,'inherited_bounded_relations_verified':408,'profile_pins':profile_pins,'manifest_sha256':sha(mp),'evidence_manifest_sha256':sha(ep),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'source_registry_sha256':sha(regfile),'reference_crosswalk_sha256':sha(crossfile),'crosswalk_summary':dict(counts),'source_records':63,'distinct_source_byte_identities':62,'source_raw_sha256':h,'ledger_sha256':sha(DEST/'coverage-ledger.jsonl'),'pins':{'archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'},'sqlite':dict(closed=True,fk=0,integrity='ok',query_only=True),'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED'}
dump(HERE/'b19j-import-receipt.json',receipt)
print(json.dumps(receipt,ensure_ascii=False))
