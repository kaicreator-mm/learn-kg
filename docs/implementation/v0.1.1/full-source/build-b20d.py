"""Build B20D research evidence delta on B19C; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b19c'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b20d'
OLD='0.1.1-hsk-integrated-b19c'; VER='0.1.1-hsk-integrated-b20d'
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
inp=HERE/'b20d-source-claims.json'
docs=read(inp)
assert len(docs)==3 and sum(len(d['claims']) for d in docs)==129
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b19c.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==11555
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==11555
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
EVID=ROOT/'knowledge/v0.1.1/hsk-b20d-evidence'
EV='0.1.1-hsk-b20d-evidence'
EVID.mkdir(parents=True,exist_ok=True)
sources=[]
boundary='仅限已读来源的有限内容，不证明官方HSK成员、教师资格、实际学习者成效或再发布权。'
for i,d in enumerate(docs):
 k='H04.B20D.'+d['key']; sk='E01.B20D.'+d['key']; p=prov(inp,f'/{i}','OWNER_DRIVE_EXACT_PDF_BYTES_HASHED_LOCALLY; SELECTED_SECTIONS_SCREENED')
 sr=ref('Source',sk,'EVIDENCE','evidence',EV)
 source=rec('Source',sk,'EVIDENCE',p,[f'Owner Drive实际下载字节SHA256固定；PDF {d["pages"]}页。',d['sections']],boundary,access='OWNER_DRIVE_BYTES_HASH_VERIFIED_SELECTED_CONTENT_READ',bibliography=d['bibliography'],identifier='sha256:'+d['sha'],qualification='HOLD',recorded_locator='OWNER_DRIVE_FILE_ID:'+d['drive_id'],recorded_rights='NO_PUBLIC_REPRODUCTION_OR_DERIVATIVE_REDISTRIBUTION_RIGHTS_INFERRED',rights='HOLD',title=d['title'])
 source['status']='HOLD';sources.append(source)
 tr=add(rec('Topic',k+'.TOPIC','H04',p,['历史试卷或历史样卷的来源主题；不等于新版HSK官方分类。'],boundary,label=d['title'],depth=1,parent_ref=None))
 add(rec('Requirement',k+'.REQ','H04',p,[d['sections']],boundary,topic_ref=tr,scope=d['type'],source_leads=[d['sha']],coverage_status='SELECTED_SECTIONS_ACTUALLY_SCREENED'))
 for j,(pages,section,statement,condition,negative,axis) in enumerate(d['claims']):
  q=prov(inp,f'/{i}/claims/{j}','SOURCE_PARAPHRASE_WITH_BOUNDED_INTERPRETATION')
  id=k+f'.C{j+1:02d}'; loc=rec('Locator',id+'.LOC','H04',q,['定位到已下载PDF的页码和章节。'],boundary,source_ref=sr,location=f'PDF p{pages}；{section}',verification='Source file SHA256 '+d['sha']+' fixed on local acquisition; selected passage read; authority and rights HOLD.',attribution='RECORDED_NOT_REVERIFIED')
  loc['status']='HOLD';lr=add(loc)
  c=rec('Claim',id,'H04',q,[condition,'项目语言学习模型归类：'+axis],negative+' '+boundary,topic_id=k+'.TOPIC',requirement_id=k+'.REQ',claim_type=d['type'] if j<d['item_count'] else 'STANDARD_GUIDANCE',statement=statement,source_status='PROJECT_AUTHORED_CANDIDATE_FROM_SUPPLIED_SOURCE' if j<d['item_count'] else 'SUPPLIED_SOURCE_PARAPHRASE',locator_refs=[lr],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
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
assert sha(BASE/'chinese.manifest.json')=='9019fe2a512bc1527984b565b363dbde4eaa2e5b1b1e24ad3c78ff200d94cb55'
manifest['version']=VER;manifest['files']=[]
manifest['dependencies'].append(dict(package_id='evidence',version=EV,manifest_sha256=sha(ep)))
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B20D candidate successor\n\nDerived on exact B19C using build-b20d.py. Research evidence candidates, not professional acceptance or redistribution authority.\n')
manifest['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
mp=DEST/'chinese.manifest.json';dump(mp,manifest)
cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
for d in manifest['dependencies']:
 for p in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  m=read(p)
  if (m['package_id'],m['version'])==(d['package_id'],d['version']):
   assert sha(p)==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(p.relative_to(ROOT)),sha(p))
im=Importer(ROOT,mode='research',catalog=cat);conns=[]
try:
 run=im.run(('chinese',VER));conns=list(im.connections.values());conn=im.connections[('chinese',VER)]
 assert len(im.packages[('chinese',VER)][3])==len(data)
 for d in docs:
  for j,c in enumerate(d['claims']):
   id='H04.B20D.'+d['key']+f'.C{j+1:02d}'
   assert conn.execute('select statement from record_claim where stable_id=?',(id,)).fetchone()==(c[2],)
   assert conn.execute('select count(*) from record_relation where stable_id=?',(id+'.EVID',)).fetchone()==(1,)
   assert conn.execute('select count(*) from record_locator where stable_id=?',(id+'.LOC',)).fetchone()==(1,)
 assert im.connections[('evidence',EV)].execute('select count(*) from record_source').fetchone()==(3,)
 assert conn.execute("select count(*) from local_registry where kind='Claim' and stable_id like 'H04.B20D.%' and status='HOLD'").fetchone()==(0,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
delta=HERE/'b20d-canonical-delta.jsonl';delta.write_text(''.join(js(r)+'\n' for r in sorted(added,key=lambda r:r['stable_id'])))
receipt={'status':'ACTUAL_CANDIDATE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'source_records_added':len(sources),'claims_verified':129,'hold_claims':sum(r['kind']=='Claim' and r['status']=='HOLD' for r in added),'source_delta_sha256':sha(delta),'manifest_sha256':sha(mp),'evidence_manifest_sha256':sha(ep),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED','derived_package_policy':'build from pinned B19C; commit source input, builder, evidence package and manifest receipt; derived delta rebuilt on demand'}
receipt['new_item_coverage']=120;receipt['new_listening_text_items']=60;receipt['new_reading_items']=60;receipt['sample_language_functions']=9;receipt['prior_b20_item_coverage']=301;receipt['cumulative_b20_item_coverage']=421;receipt['audio_verification']='NOT_PERFORMED_NO_AUDIO';receipt['source_identity']='Owner Drive locally acquired exact bytes; SHA256 recorded; remote builder consumes source-derived claims, not original PDF';dump(HERE/'b20d-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
