"""Build B21D selected GF0013-2009 evidence on B21C; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21c'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21d'
OLD='0.1.1-hsk-integrated-b21c'; VER='0.1.1-hsk-integrated-b21d'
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
inp=HERE/'b21d-independent-characters.json'
doc=read(inp);items=doc['characters']
assert len(items)==55 and len({r['character'] for r in items})==55
assert len(doc['layouts'])==13
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b21c.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==10838
data={r['stable_id']:rebind(r) for r in old}
def add(r):
 assert r['stable_id'] not in data,r['stable_id']
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
def existing(id):
 r=data[id]
 return ref(r['kind'],id,r['owner'])
prefix='H02.B21D.'
topic=prefix+'TOPIC';req=prefix+'REQ'
boundary='GF0013-2009选定可视页面证据；仅独体字身份及字表笔画数，不判定检字部首、字源、笔顺或全部字表覆盖；PDF原始字节未核验，专业验收未完成。'
p=prov(inp,'/scope','PROJECT_AUTHORED_SELECTED_STANDARD_VISUAL_EVIDENCE')
tr=add(rec('Topic',topic,'H02',p,['独体字和合体结构按指定规范版本区分。'],boundary,label='独体字与汉字结构规范',depth=1,parent_ref=None))
add(rec('Requirement',req,'H02',p,['仅消费核对过的字表行及规范条款；2022部首表全文待取得。'],boundary,topic_ref=tr,scope='GF0013-2009 selected HSK1–6 independent characters',source_leads=[doc['source']['url'],doc['radical_revision']['url']],coverage_status='BOUNDED_SOURCE_VISUAL_CANDIDATE'))
def claim(k,p,ctx,statement,b=boundary):
 return add(rec('Claim',k,'H02',p,ctx,b,topic_id=topic,requirement_id=req,claim_type='SELECTED_STANDARD_VISUAL_OBSERVATION',statement=statement,source_status='SOURCE_VISUAL_CHECKED_BINARY_NOT_PINNED',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
defs=[]
for i,r in enumerate(doc['definitions']):
 p=prov(inp,f'/definitions/{i}','PROJECT_PARAPHRASE_OF_VISUALLY_INSPECTED_STANDARD')
 defs.append(claim(prefix+f'DEF{i+1:02d}',p,[doc['source']['id']+' PDF第'+str(r['page'])+'页 §'+r['section']],r['statement'],r['boundary']+' '+boundary))
layout_refs={}
for i,(k,label) in enumerate(doc['layouts']):
 p=prov(inp,f'/layouts/{i}','PROJECT_LAYOUT_KEY_FROM_STANDARD_SECTION_3_4')
 layout_refs[k]=add(rec('Element',prefix+'LAYOUT.'+k,'H02',p,['GF0013-2009 §3.4，项目编码与名称对应。'],boundary,topic_id=topic,element_type='HAN_STANDARD_STRUCTURE_CLASS',label=label,definition='该规范结构分类：'+label,claim_refs=[defs[1]]))
glyphs={r['character']:r['stable_id'] for r in old if r['kind']=='HanCharacter'}
for i,r in enumerate(items):
 c=r['character'];k=prefix+f'U{ord(c):04X}';p=prov(inp,f'/characters/{i}','PROJECT_SELECTED_TABLE_ROW_VISUAL_TRANSCRIPTION')
 cr=claim(k+'.CLAIM',p,['GF0013-2009 PDF第'+str(r['pdf_page'])+'页，§6，'+str(r['stroke_count'])+'画组','HSK来源认读成员另行核验。'],c+'在该版独体字表中列为'+str(r['stroke_count'])+'画独体字。')
 if c not in glyphs:
  glyphs[c]=k
  add(rec('HanCharacter',k,'H02',p,['Unicode字形身份；固定HSK认读来源成员。'],boundary,character=c,codepoint=f'U+{ord(c):04X}',script='HAN',claim_refs=[cr]))
 add(rec('Case',k+'.STRUCTURE','H02',p,['独体结构及选定表行；不是字源或部首。'],boundary,target_refs=[existing(glyphs[c]),cr,layout_refs['SINGLE']],view='FORWARD',input_spec=js({'character':c}),expected_spec=js({'layout':'SINGLE','stroke_count':r['stroke_count'],'standard':doc['source']['id'],'pdf_page':r['pdf_page'],'source_membership_rows':r['source_membership_rows']}),oracle_ref=None,actual_status='RECORDED_BUILDER_ONLY'))
for i,(oldkey,newkey) in enumerate(doc['layout_crosswalk'].items()):
 p=prov(inp,'/layout_crosswalk/'+oldkey,'PROJECT_AUTHORED_LAYOUT_CROSSWALK')
 add(rec('Case',prefix+'CROSSWALK.'+oldkey,'H02',p,['仅B21C有限样例映射；非任意包围结构等价。'],boundary,target_refs=[existing('H02.B21C.LAYOUT.'+oldkey),layout_refs[newkey],defs[1]],view='FORWARD',input_spec=js({'prior_layout':oldkey}),expected_spec=js({'standard_layout':newkey}),oracle_ref=None,actual_status='RECORDED_BUILDER_ONLY'))
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='eb4bb08bb822b1338d587d5d48b434e2cd09790f5272f2aa4458ed4408897342'
manifest['version']=VER;manifest['files']=[]

for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B21D candidate successor\n\nDerived on exact B21C using build-b21d.py. Selected standard visual evidence candidates, not professional acceptance or redistribution authority.\n')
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
  c=r['character'];k=prefix+f'U{ord(c):04X}'+'.STRUCTURE'
  v=json.loads(conn.execute('select expected_spec from record_case where stable_id=?',(k,)).fetchone()[0])
  assert v=={'layout':'SINGLE','stroke_count':r['stroke_count'],'standard':doc['source']['id'],'pdf_page':r['pdf_page'],'source_membership_rows':r['source_membership_rows']}
  assert conn.execute('select character from record_hancharacter where stable_id=?',(glyphs[c],)).fetchone()==(c,)
  assert {x[0] for x in conn.execute('select target_id from typed_refs where origin_id=? and field_pointer like ?',(k,'/target_refs/%'))}=={glyphs[c],k.replace('.STRUCTURE','.CLAIM'),layout_refs['SINGLE']['stable_id']}
 for k,label in doc['layouts']:
  assert conn.execute('select label from record_element where stable_id=?',(layout_refs[k]['stable_id'],)).fetchone()==(label,)
 for k,v in doc['layout_crosswalk'].items():
  assert json.loads(conn.execute('select expected_spec from record_case where stable_id=?',(prefix+'CROSSWALK.'+k,)).fetchone()[0])=={'standard_layout':v}
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old};added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt={'status':'ACTUAL_SELECTED_STANDARD_CHARACTER_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'independent_characters_verified':55,'structure_classes_verified':13,'layout_crosswalks_verified':4,'manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED','limitations':'Selected visual pages only; raw PDF download timed out, no binary hash. GF0011-2022 announcement only; GF0014-2009 full body not read. No normative radical assignment or etymology qualification.'}
dump(HERE/'b21d-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
