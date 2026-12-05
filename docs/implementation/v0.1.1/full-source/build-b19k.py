"""Build B19K research evidence delta on B19J; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b19j'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b19k'
OLD='0.1.1-hsk-integrated-b19j'; VER='0.1.1-hsk-integrated-b19k'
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
assert sha(BASE/'chinese.manifest.json')=='9074388029fbe2bc011bc3f0b758c74b2c406d9827c8d9c9ca23c7ee484c2180'
assert sha(BASE/'coverage-ledger.jsonl')=='1399ad5c1862f5acdaf6af487ad72d0547ac554e61f11a6e521d247ec7bbe1f2'
for f in read(BASE/'chinese.manifest.json')['files']:assert sha(BASE/f['path'])==f['sha256']
old=[json.loads(s) for f in read(BASE/'chinese.manifest.json')['files'] if f['format']=='JSONL_RECORDS' for s in (BASE/f['path']).read_text().splitlines()]
assert len(old)==52646
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==52646
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
EVID=ROOT/'knowledge/v0.1.1/hsk-b19k-evidence'
EV='0.1.1-hsk-b19k-evidence'
EVID.mkdir(parents=True,exist_ok=True)
# Exact source and descriptor locators are reused; only new membership IDs added.
inp=HERE/'b19k-source-claims.json'
matrix=HERE/'b19k-task-matrix.json'
summary=read(inp)
tasks=read(matrix)
assert tasks['baseline_manifest_sha256']==sha(BASE/'chinese.manifest.json')
assert tasks['source_sha256']==summary['checked'][0]['sha256']
assert len(tasks['rows'])==136 and sum(len(v['items']) for v in tasks['rows'])==589
assert tasks['missing_titles']==73
boundary='仅限源标题及能力条目定位；非专业核定、官方考试题、TaskSpec、评分或学习者掌握；教材章节尚未映射。'
sr=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
std=ref('Standard','H04.B13.STANDARD.HSK','H04')
for n,r in enumerate(tasks['rows']):
 if r['prior_membership_id']:
  assert data[r['prior_membership_id']]['kind']=='SourceMembership'
  continue
 lv=r['level'];assert lv in ('4','5','6')
 q=prov(matrix,f'/rows/{n}','ACTUAL_PINNED_SYLLABUS_TASK_TITLE_AND_DESCRIPTOR_LOCATORS')
 band=ref('StandardBand',f'H04.B17A.L{lv}.BAND','H04')
 # Preserve source title registration separately from task-specific semantic mapping.
 add(rec('SourceMembership',r['planned_member_id'],'H04',q,['原大纲标题、级别、页码及能力描述条目定位；后续根据完整条目和教材建立任务专属能力关系。'],boundary,standard_ref=std,band_ref=band,source_ref=sr,section='HSK任务大纲',ordinal=r['ordinal'],printed_page=r['pdf_page']-3,raw_fields=[{'name':'level','value':lv},{'name':'task_title','value':r['heading']},{'name':'pdf_page','value':str(r['pdf_page'])},{'name':'descriptor_count','value':str(len(r['items']))}],mapping_status='UNMAPPED',semantic_refs=[]))
# Distinct byte identities, not distinct independent normative content.
sources=[]
for n,key,ident in [(1,'SHORT_SYLLABUS','SHORT'),(2,'GF0025','GF0025')]:
 d=summary['checked'][n];assert d['key']==key
 q=prov(inp,f'/checked/{n}','ACTUAL_DOWNLOADED_FILE_IDENTITY_VERIFIED')
 sid='E01.B19K.'+ident
 st=rec('Source',sid,'EVIDENCE',q,['实际文件SHA256匹配已知来源身份。'],d['limits'],access='OWNER_DRIVE_RAW_BYTES_VERIFIED' if n==1 else 'OFFICIAL_PUBLIC_DOWNLOAD_BYTES_VERIFIED',bibliography=d['title'],identifier='sha256:'+d['sha256'],qualification='HOLD',recorded_locator='OWNER_DRIVE_FILE_ID:'+d['drive_id'] if n==1 else d['official_download'],recorded_rights='NO_PUBLIC_REPRODUCTION_OR_DERIVATIVE_REDISTRIBUTION_RIGHTS_INFERRED',rights='HOLD',title=d['title'])
 st['status']='HOLD';sources.append(st)
tr=add(rec('Topic','H04.B19K.SOURCE.TOPIC','H04',prov(inp,'/checked','ACTUAL_SOURCE_IDENTITY_COMPARISON'),['两个新增活动来源身份及其适用边界。'],boundary,label='核心考纲与标准来源对账',depth=1,parent_ref=None))
add(rec('Requirement','H04.B19K.SOURCE.REQ','H04',prov(inp,'/checked','ACTUAL_SOURCE_IDENTITY_COMPARISON'),['不重复语义节点；保留不同标准与文件身份。'],boundary,topic_ref=tr,scope='CORE_SOURCE_IDENTITY',source_leads=[d['sha256'] for d in summary['checked']],coverage_status='PARTIAL_CONTENT_VERIFIED'))
claims=[
 ('SHORT','简版考纲330页，与完整版的11000词汇行及4288汉字行逐行一致，页码相差76；592语法行沿用B17历史证据，本轮解析未通过。','PDF 4–308；历史B17语法310–330',1),
 ('GF0025','教育部公开下载的GF0025—2021文件与Drive三份异名文件字节一致；260页扫描版尚未完成正文提取，不能将第三个文件名认定为独立阅读标准。','教育部发布页及实际下载文件身份',2)]
for key,statement,loc,n in claims:
 id='H04.B19K.SOURCE.'+key;q=prov(inp,f'/checked/{n}','ACTUAL_SOURCE_IDENTITY_COMPARISON')
 sref=ref('Source','E01.B19K.'+key,'EVIDENCE','evidence',EV)
 lr=add(rec('Locator',id+'.LOC','H04',q,['来源身份及实际核验范围。'],boundary,source_ref=sref,location=loc,verification='Actual downloaded file hash verified; content scope bounded.',attribution='RECORDED_NOT_REVERIFIED'))
 cr=add(rec('Claim',id,'H04',q,['仅限本轮实际观察。'],summary['checked'][n]['limits'],topic_id='H04.B19K.SOURCE.TOPIC',requirement_id='H04.B19K.SOURCE.REQ',claim_type='CORE_SOURCE_COMPARISON',statement=statement,source_status='PROJECT_DERIVED_SOURCE_COMPARISON',locator_refs=[lr],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 add(rec('Relation',id+'.EVID','H04',q,['来源证据支持限定主张。'],boundary,relation_type='evidence_for',from_ref=lr,to_ref=cr,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr],condition_refs=[]))
registry=read(HERE/'b19j-source-registry.json')
assert registry['source_records']==63 and registry['distinct_byte_identities']==62
for st in sources:
 h=st['identifier'][7:];assert all(g['sha256']!=h for g in registry['groups'])
 registry['groups'].append(dict(sha256=h,records=[dict(stable_id=st['stable_id'],version=EV,title=st['title'])]))
registry['groups'].sort(key=lambda v:v['sha256'])
registry.update(source_records=65,distinct_byte_identities=64)
regfile=HERE/'b19k-source-registry.json';dump(regfile,registry)
p=EVID/'records.jsonl';p.write_text(''.join(js(r)+'\n' for r in sources))
em=read(ROOT/'knowledge/v0.1.1/hsk-research-b15-evidence/evidence.manifest.json')
em['version']=EV;em['files']=[dict(format='JSONL_RECORDS',path=p.name,record_count=len(sources),sha256=sha(p))]
ep=EVID/'evidence.manifest.json';dump(ep,em)
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='9074388029fbe2bc011bc3f0b758c74b2c406d9827c8d9c9ca23c7ee484c2180'
manifest['version']=VER;manifest['files']=[]
manifest['dependencies'].append(dict(package_id='evidence',version=EV,manifest_sha256=sha(ep)))
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B19K candidate successor\n\nDerived on exact B19J using build-b19k.py. Research evidence candidates, not professional acceptance or redistribution authority.\n')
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
# Reuse B19J's exact accepted IF01 v2 relation profile, without modifying global importer/schema.
from tools.knowledge_import import importer as imp
import tempfile
profile=HERE/'b21t-reuse'
profile_pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
for name,profile_hash in profile_pins.items():assert sha(profile/name)==profile_hash
with tempfile.TemporaryDirectory(prefix='learnkg-b19k-profile-') as td:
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
 # SQL round trip confirms all 136 distinct titles and preserves previous associations.
 for r in tasks['rows']:
  m=conn.execute('select ordinal,raw_fields,mapping_status,semantic_refs from record_sourcemembership where stable_id=?',(r['planned_member_id'],)).fetchone()
  assert m and m[0]==r['ordinal']
  fields={x['name']:x['value'] for x in json.loads(m[1])}
  import re
  assert re.sub(r'^[一二三四五六七八九十]+、','',fields['task_title'])==r['heading'].split('、',1)[1]
  if not r['prior_membership_id']:
   assert m[2]=='UNMAPPED' and json.loads(m[3])==[]
   assert fields['descriptor_count']==str(len(r['items']))
 assert conn.execute("select count(*) from record_sourcemembership where section like 'HSK任务大纲%'").fetchone()==(136,)
 assert im.connections[('evidence',EV)].execute('select count(*) from record_source').fetchone()==(2,)
 assert conn.execute("select count(*) from record_sourcemembership where stable_id like 'H04.B19J.REF.V%'").fetchone()==(11094,)
 assert conn.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(408,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt=dict(status='ACTUAL_TASK_TITLE_REGISTRATION_VERIFIED',baseline_records_preserved_after_version_rebind=len(old),added_records=len(added),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),source_records_added=2,source_records=65,distinct_source_byte_identities=64,task_titles_sql_verified=136,new_title_members=73,new_title_semantic_mappings=0,descriptor_locator_count=589,task_matrix_sha256=sha(matrix),source_registry_sha256=sha(regfile),source_input_sha256=sha(inp),inherited_bounded_relations_verified=408,profile_pins=profile_pins,manifest_sha256=sha(mp),evidence_manifest_sha256=sha(ep),packages=run['packages'],total_records=sum(r['records'] for r in run['packages']),ledger_sha256=sha(DEST/'coverage-ledger.jsonl'),pins={'archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f'},sqlite=dict(closed=True,fk=0,integrity='ok',query_only=True),authority='UNKNOWN_HOLD',rights='HOLD',professional_acceptance='NOT_PERFORMED')
dump(HERE/'b19k-import-receipt.json',receipt)
print(json.dumps(receipt,ensure_ascii=False))
