"""Build B20B item-level competency analysis on B20A; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b20a'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b20b'
OLD='0.1.1-hsk-integrated-b20a'; VER='0.1.1-hsk-integrated-b20b'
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
inp=HERE/'b20b-item-analysis.json'
items=read(inp)
assert len(items)==88 and len({(r['group'],r['item']) for r in items})==88
assert collections.Counter(r['group'] for r in items)=={'L4':35,'L5':23,'L6':30}
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b20a.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==7876
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==7876
def add(r):
 assert r['stable_id'] not in data
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
EV='0.1.1-hsk-b20a-evidence'
boundary='历史卷题目语言能力的项目候选分析；非新版HSK资格、官方判分规则、学习者达成证据或再发布授权。'
for i,r in enumerate(items):
 g=r['group'];n=r['item'];k=f'H04.B20B.{g}.Q{n:03d}'
 parent='H04.B20A.'+g+'P.'+r['parent']
 assert data[parent]['kind']=='Claim'
 p=prov(inp,f'/{i}','PROJECT_AUTHORED_ITEM_ANALYSIS_FROM_REVIEWED_QUESTION_AND_ANSWER')
 cond=[f'历史卷{g}，题号{n}；能力维度：'+r['axis'],'分析焦点：'+r['focus']]
 if r['construction_id']:
  assert data[r['construction_id']]['kind']=='Construction'
  cond.append('已有构式候选导航（仅近邻，不主张等价或正式类型关系）：'+r['construction_id'])
 b=(r['hold']+' ' if r['hold'] else '')+boundary
 locs=[]
 for suffix,src,pg in [('QUESTION',g+'P',r['pdf_pages']),('ANSWER',g+'A',str(r['answer_pdf_page']))]:
  id=k+'.'+suffix
  sr=ref('Source','E01.B20A.'+src,'EVIDENCE','evidence',EV)
  loc=rec('Locator',id,'H04',p,['复用B20A已核对来源文件；以历史卷题号为定位，页范围为所在部分。'],boundary,source_ref=sr,location=f'PDF p{pg}；题号{n}',verification='B20A source bytes matched S01; question and answer inspected for bounded analysis; official authority and rights HOLD.',attribution='RECORDED_NOT_REVERIFIED')
  loc['status']='HOLD';locs.append(add(loc))
 cr=rec('Claim',k,'H04',p,cond,b,topic_id=data[parent]['topic_id'],requirement_id=data[parent]['requirement_id'],claim_type='LEGACY_ITEM_COMPETENCY_ANALYSIS',statement=r['analysis'],source_status='PROJECT_AUTHORED_CANDIDATE_FROM_SUPPLIED_SOURCE',locator_refs=locs,case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=ref('Claim',parent,'H04'))
 if r['hold']:cr['status']='HOLD'
 cref=add(cr)
 for lr in locs:
  rel=rec('Relation',lr['stable_id']+'.EVID','H04',p,['支持有限题目能力分析，不等于正式判分或独立专业认证。'],b,relation_type='evidence_for',from_ref=lr,to_ref=cref,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cref],condition_refs=[])
  if r['hold']:rel['status']='HOLD'
  add(rel)
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='26ad1f0e81a01cbe91858519c852be015db1baf46b8989e4cacd3adfb80f492b'
manifest['version']=VER;manifest['files']=[]

for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B20B candidate successor\n\nDerived on exact B20A using build-b20b.py. Item-level candidate competency analysis, not professional acceptance or redistribution authority.\n')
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
 for r in items:
  id=f'H04.B20B.{r["group"]}.Q{r["item"]:03d}'
  assert conn.execute('select statement from record_claim where stable_id=?',(id,)).fetchone()==(r['analysis'],)
  for suffix in ('.QUESTION','.ANSWER'):
   assert conn.execute('select count(*) from record_locator where stable_id=?',(id+suffix,)).fetchone()==(1,)
   assert conn.execute('select count(*) from record_relation where stable_id=?',(id+suffix+'.EVID',)).fetchone()==(1,)
  if r['construction_id']:
   assert conn.execute('select count(*) from record_construction where stable_id=?',(r['construction_id'],)).fetchone()==(1,)
 assert conn.execute("select count(*) from local_registry where kind='Claim' and stable_id like 'H04.B20B.%' and status='HOLD'").fetchone()==(3,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
delta=HERE/'b20b-canonical-delta.jsonl';delta.write_text(''.join(js(r)+'\n' for r in sorted(added,key=lambda r:r['stable_id'])))
receipt={'status':'ACTUAL_CANDIDATE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'source_records_added':0,'claims_verified':88,'construction_navigation_targets_verified':sum(bool(r['construction_id']) for r in items),'hold_claims':sum(r['kind']=='Claim' and r['status']=='HOLD' for r in added),'source_delta_sha256':sha(delta),'manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED','derived_package_policy':'build from pinned B20A; commit source input, delta, builder and manifest receipt, not repeat full snapshot'}
dump(HERE/'b20b-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
