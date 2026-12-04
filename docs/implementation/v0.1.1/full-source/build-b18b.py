"""Build B18B research evidence delta on B21T; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21t'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b18b'
OLD='0.1.1-hsk-integrated-b21t'; VER='0.1.1-hsk-integrated-b18b'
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
inp=HERE/'b18b-source-claims.json'
docs=read(inp)
assert len(docs)==3 and [len(d['claims']) for d in docs]==[35,34,48]
assert sha(BASE/'chinese.manifest.json')=='387ca508a6169bf90ee0d06e08a7a7dd0c1c441d58d299f181241e3b9da11e36'
assert sha(BASE/'coverage-ledger.jsonl')=='8ca39a50d0064caed08d38fb4b63f85d2f20075c56b2da1cb3cca49ab4fa6286'
for f in read(BASE/'chinese.manifest.json')['files']:assert sha(BASE/f['path'])==f['sha256']
old=[json.loads(s) for f in read(BASE/'chinese.manifest.json')['files'] if f['format']=='JSONL_RECORDS' for s in (BASE/f['path']).read_text().splitlines()]
assert len(old)==25026
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==25026
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
EVID=ROOT/'knowledge/v0.1.1/hsk-b18b-evidence'
EV='0.1.1-hsk-b18b-evidence'
EVID.mkdir(parents=True,exist_ok=True)
sources=[]
boundary='仅限已读来源的有限内容，不证明官方HSK成员、教师资格、实际学习者成效或再发布权。'
for i,d in enumerate(docs):
 k='H04.B18B.'+d['key']; sk='E01.B18B.'+d['key']; p=prov(inp,f'/{i}','OWNER_DRIVE_PROVIDER_SHA256_AND_ACTUAL_CONNECTOR_TEXT_READ')
 sr=ref('Source',sk,'EVIDENCE','evidence',EV)
 source=rec('Source',sk,'EVIDENCE',p,['Owner Drive元数据报告SHA256；读取实际连接器提取文本，未独立核验原PDF字节。',d['sections']],boundary,access='OWNER_DRIVE_TEXT_READ_PROVIDER_HASH_RECORDED',bibliography=d['bibliography'],identifier='sha256:'+d['sha'],qualification='HOLD',recorded_locator='OWNER_DRIVE_FILE_ID:'+d['drive_id'],recorded_rights='NO_PUBLIC_REPRODUCTION_OR_DERIVATIVE_REDISTRIBUTION_RIGHTS_INFERRED',rights='HOLD',title=d['title'])
 source['status']='HOLD';sources.append(source)
 tr=add(rec('Topic',k+'.TOPIC','H04',p,['来源内容主题；不等于HSK官方分类。'],boundary,label=d['title'],depth=1,parent_ref=None))
 add(rec('Requirement',k+'.REQ','H04',p,[d['sections']],boundary,topic_ref=tr,scope=d['type'],source_leads=[d['sha']],coverage_status='SELECTED_SECTIONS_ACTUALLY_SCREENED'))
 for j,(pages,section,statement,condition,negative,axis) in enumerate(d['claims']):
  q=prov(inp,f'/{i}/claims/{j}','SOURCE_PARAPHRASE_WITH_BOUNDED_INTERPRETATION')
  id=k+f'.C{j+1:02d}'; loc=rec('Locator',id+'.LOC','H04',q,['定位到连接器文本的印刷页码和章节。'],boundary,source_ref=sr,location=f'印刷页{pages}；{section}',verification='Source file SHA256 '+d['sha']+' reported by Drive metadata; connector text read; raw bytes and page rendering not independently verified; authority and rights HOLD.',attribution='RECORDED_NOT_REVERIFIED')
  loc['status']='HOLD';lr=add(loc)
  c=rec('Claim',id,'H04',q,[condition,'项目语言学习模型归类：'+axis],negative+' '+boundary,topic_id=k+'.TOPIC',requirement_id=k+'.REQ',claim_type=d['type'],statement=statement,source_status='SUPPLIED_SOURCE_PARAPHRASE',locator_refs=[lr],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
  if negative.startswith(('HOLD:','HOLD：')):c['status']='HOLD'
  cr=add(c)
  rel=rec('Relation',id+'.EVID','H04',q,['仅表示来源定位支持此限定记录；不等于独立认证。'],boundary,relation_type='evidence_for',from_ref=lr,to_ref=cr,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr],condition_refs=[])
  if c['status']=='HOLD':rel['status']='HOLD'
  add(rel)
p=EVID/'records.jsonl';p.write_text(''.join(js(r)+'\n' for r in sources))
em=read(ROOT/'knowledge/v0.1.1/hsk-research-b15-evidence/evidence.manifest.json')
em['version']=EV;em['files']=[dict(format='JSONL_RECORDS',path=p.name,record_count=len(sources),sha256=sha(p))]
ep=EVID/'evidence.manifest.json';dump(ep,em)
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='387ca508a6169bf90ee0d06e08a7a7dd0c1c441d58d299f181241e3b9da11e36'
manifest['version']=VER;manifest['files']=[]
manifest['dependencies'].append(dict(package_id='evidence',version=EV,manifest_sha256=sha(ep)))
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B18B candidate successor\n\nDerived on exact B21T using build-b18b.py. Research evidence candidates, not professional acceptance or redistribution authority.\n')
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
# Reuse B21T's exact accepted IF01 v2 relation profile, without modifying global importer/schema.
from tools.knowledge_import import importer as imp
import tempfile
profile=HERE/'b21t-reuse'
profile_pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
for name,h in profile_pins.items():assert sha(profile/name)==h
with tempfile.TemporaryDirectory(prefix='learnkg-b18b-profile-') as td:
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
 for d in docs:
  for j,c in enumerate(d['claims']):
   id='H04.B18B.'+d['key']+f'.C{j+1:02d}'
   assert conn.execute('select statement from record_claim where stable_id=?',(id,)).fetchone()==(c[2],)
   assert conn.execute('select relation_type from record_relation where stable_id=?',(id+'.EVID',)).fetchone()==('evidence_for',)
   refs={x[0] for x in conn.execute('select target_id from typed_refs where origin_id=?',(id+'.EVID',))}
   assert refs=={id,id+'.LOC'}
   assert conn.execute('select target_id from typed_refs where origin_id=? and field_pointer=?',(id+'.LOC','/source_ref')).fetchone()==('E01.B18B.'+d['key'],)
   assert conn.execute('select target_id from typed_refs where origin_id=? and field_pointer=?',(id,'/locator_refs/0')).fetchone()==(id+'.LOC',)
   assert conn.execute('select count(*) from record_locator where stable_id=?',(id+'.LOC',)).fetchone()==(1,)
 assert im.connections[('evidence',EV)].execute('select count(*) from record_source').fetchone()==(3,)
 assert conn.execute("select count(*) from local_registry where kind='Claim' and stable_id like 'H04.B18B.%' and status='HOLD'").fetchone()==(0,)
 assert conn.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(70,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
delta=HERE/'b18b-canonical-delta.jsonl';delta.write_text(''.join(js(r)+'\n' for r in sorted(added,key=lambda r:r['stable_id'])))
receipt={'status':'ACTUAL_CANDIDATE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'source_records_added':len(sources),'claims_verified':117,'inherited_bounded_relations_verified':70,'profile_pins':profile_pins,'claims_by_source':{d['key']:len(d['claims']) for d in docs},'hold_claims':sum(r['kind']=='Claim' and r['status']=='HOLD' for r in added),'source_delta_sha256':sha(delta),'manifest_sha256':sha(mp),'evidence_manifest_sha256':sha(ep),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED','derived_package_policy':'build from pinned B21T; commit source input, builder, evidence package and manifest receipt; derived delta rebuilt on demand'}
receipt['source_identity']='Owner Drive connector actual extracted text read; provider SHA256 metadata recorded; raw PDF bytes and visual tables not independently verified';receipt['scope']='ICT marketing/general Chinese and preschool Chinese teaching guidance; no new discipline; source claims bounded, no official HSK equivalence or technical qualification; appendix 2183 lexical entries not individually mapped';dump(HERE/'b18b-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
