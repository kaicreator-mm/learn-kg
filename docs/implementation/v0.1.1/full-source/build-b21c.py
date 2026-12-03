"""Build B21C modern glyph structure learning candidates on B22A; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b22a'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21c'
OLD='0.1.1-hsk-integrated-b22a'; VER='0.1.1-hsk-integrated-b21c'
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
inp=HERE/'b21c-character-components.json'
doc=read(inp);items=doc['characters'];groups=doc['groups']
assert len(items)==34 and len({r['character'] for r in items})==34 and len(groups)==11
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b22a.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==10711
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==10711
def add(r):
 assert r['stable_id'] not in data,r['stable_id']
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
def existing(id):
 r=data[id]
 return ref(r['kind'],id,r['owner'])
def cp(c):return f'U{ord(c):04X}'
prefix='H02.B21C.'
topic=prefix+'TOPIC';req=prefix+'REQ'
boundary='项目原创现代字形学习候选；部首归部未核定完整规范，形义/声旁提示不是确定规则，助记不是字源；不证明认写资格或学习效果。'
p=prov(inp,'/scope','PROJECT_AUTHORED_MODERN_GLYPH_ANALYSIS')
tr=add(rec('Topic',topic,'H02',p,['HSK1–6优先；本批1–3认读字。'],boundary,label='汉字部件、结构、字族及形象化学习',depth=1,parent_ref=None))
add(rec('Requirement',req,'H02',p,['现代字形拆分与检字部首、历史字源分开；部件位置保留。'],boundary,topic_ref=tr,scope='HSK modern character component and structure candidates',source_leads=[doc['source_archive_sha256'],*[x['url'] for x in doc['source_leads']]],coverage_status='BOUNDED_ORIGINAL_CANDIDATE_DELTA'))
glyphs={r['character']:r['stable_id'] for r in old if r['kind']=='HanCharacter'}
assert all(r['character'] in glyphs for r in items)
research=existing(doc['research_claim'])
assert data[research['stable_id']]['status']=='CANDIDATE'
# Original character claims; no authority implied by research recommendation or source membership.
claims={}
for i,r in enumerate(items):
 c=r['character'];k=prefix+cp(c);p=prov(inp,f'/characters/{i}','PROJECT_AUTHORED_GLYPH_STRUCTURE_AND_MNEMONIC')
 claims[c]=add(rec('Claim',k+'.CLAIM','H02',p,['现代字形；有序部件'+','.join(r['parts']),'检字部首仅候选：'+r['radical_candidate'],'词例：'+r['word_example']+'；读音示例：'+r['pinyin_example'],'原创助记：'+r['mnemonic']],boundary,topic_id=topic,requirement_id=req,claim_type='MODERN_GLYPH_STRUCTURE_CANDIDATE',statement=r['hint'],source_status='PROJECT_AUTHORED_CANDIDATE_NOT_STANDARD_OR_ETYMOLOGY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
component_refs={}
for c in sorted({c for r in items for c in r['parts']}):
 relevant=[r for r in items if c in r['parts']]
 p=prov(inp,f'/characters/{items.index(relevant[0])}/parts','PROJECT_AUTHORED_COMPONENT_SHAPE')
 component_refs[c]=add(rec('Element',prefix+'COMP.'+cp(c),'H02',p,['仅表示现代字形中的可见部件形体。'],boundary,topic_id=topic,element_type='HAN_COMPONENT_FORM',label=c,definition='本批学习用部件形体：'+c+'。部件身份与独立汉字身份不自动等同。',claim_refs=[claims[r['character']] for r in relevant]))
group_refs={}
for i,g in enumerate(groups):
 p=prov(inp,f'/groups/{i}','PROJECT_AUTHORED_BOUNDED_GLYPH_FAMILY')
 group_refs[g['id']]=add(rec('Element',prefix+'GROUP.'+g['id'],'H02',p,[g['type']],g['boundary']+' '+boundary,topic_id=topic,element_type='HAN_LEARNING_FAMILY',label=g['label'],definition=g['definition'],claim_refs=[claims[r['character']] for r in items if g['id'] in r['groups']]))
layout_refs={}
for name,label in sorted(doc['layout_semantics'].items()):
 p=prov(inp,'/layout_semantics/'+name,'PROJECT_AUTHORED_VISUAL_LAYOUT')
 layout_refs[name]=add(rec('Element',prefix+'LAYOUT.'+name,'H02',p,['描述本批两个部件的相对位置。'],boundary,topic_id=topic,element_type='HAN_STRUCTURE_LAYOUT',label=name,definition=label,claim_refs=[claims[r['character']] for r in items if r['layout']==name]))
for i,r in enumerate(items):
 c=r['character'];k=prefix+cp(c);p=prov(inp,f'/characters/{i}','PROJECT_AUTHORED_VISUAL_STRUCTURE_CASE')
 parts=[component_refs[x] for x in r['parts']]
 targets=[existing(glyphs[c]),claims[c],layout_refs[r['layout']]]+list({x['stable_id']:x for x in parts}.values())+[group_refs[g] for g in r['groups']]
 visual={'layout':r['layout'],'parts':[{'position':i,'glyph':x,'element_id':component_refs[x]['stable_id']} for i,x in enumerate(r['parts'])],'radical_candidate':r['radical_candidate'],'radical_status':r['radical_status'],'families':r['groups'],'hint':r['hint'],'mnemonic':r['mnemonic'],'mnemonic_status':r['mnemonic_status'],'pinyin_example':r['pinyin_example'],'word_example':r['word_example'],'source_membership_rows':r['source_membership_rows']}
 add(rec('Case',k+'.VISUAL','H02',p,['只用于结构示意及原创建议，不是字源或标准归部。'],boundary,target_refs=targets,view='FORWARD',input_spec=js({'character':c}),expected_spec=js(visual),oracle_ref=None,actual_status='RECORDED_BUILDER_ONLY'))
for i,r in enumerate(doc['activities']):
 p=prov(inp,f'/activities/{i}','PROJECT_AUTHORED_COMPONENT_PRACTICE')
 targets=[research,existing(r['policy'])]+[existing(glyphs[c]) for c in r['characters']]+[claims[c] for c in r['characters']]
 add(rec('Case',prefix+'ACT.'+r['id'],'H02',p,['研究建议提供活动设计线索；实际练习为项目原创。'],r['boundary']+' '+boundary,target_refs=targets,view='INTERVENTION',input_spec=js({'characters':r['characters'],'prompt':r['prompt']}),expected_spec=js({'outcome':'REQUEST_LEARNER_OBSERVATION','no_mastery_inference':True}),oracle_ref=None,actual_status='RECORDED_BUILDER_ONLY'))
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='cceeac35e10ce3a3010d65f7dda665a9fa40a4f44f98e3a92f0d25da09b6fc09'
manifest['version']=VER;manifest['files']=[]

for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B21C candidate successor\n\nDerived on exact B22A using build-b21c.py. Modern glyph structure and visual learning candidates, not professional acceptance or redistribution authority.\n')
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
 # Read actual imported cases and typed reference index; duplicate parts keep positional order.
 for r in items:
  c=r['character'];k=prefix+cp(c)+'.VISUAL'
  input_spec,expected_spec,refs=conn.execute('select input_spec,expected_spec,target_refs from record_case where stable_id=?',(k,)).fetchone()
  assert json.loads(input_spec)=={'character':c}
  v=json.loads(expected_spec);t=json.loads(refs)
  assert v['layout']==r['layout'] and [x['glyph'] for x in v['parts']]==r['parts'] and [x['position'] for x in v['parts']]==list(range(len(r['parts'])))
  assert v['radical_status']=='PROJECT_CANDIDATE_NOT_STANDARD_VERIFIED' and v['mnemonic_status']=='MODERN_MNEMONIC_NOT_ETYMOLOGY'
  assert v['source_membership_rows']==r['source_membership_rows']
  assert {x['stable_id'] for x in t}=={glyphs[c],claims[c]['stable_id'],layout_refs[r['layout']]['stable_id'],*[component_refs[x]['stable_id'] for x in r['parts']],*[group_refs[g]['stable_id'] for g in r['groups']]}
  assert {x[0] for x in conn.execute('select target_id from typed_refs where origin_id=? and field_pointer like ?',(k,'/target_refs/%'))}=={x['stable_id'] for x in t}
 for g in groups:
  gid=group_refs[g['id']]['stable_id']
  actual={x[0] for x in conn.execute('select origin_id from typed_refs where target_id=? and origin_id like ?',(gid,prefix+'%.VISUAL'))}
  expected={prefix+cp(r['character'])+'.VISUAL' for r in items if g['id'] in r['groups']}
  assert actual==expected and actual
 for r in doc['activities']:
  k=prefix+'ACT.'+r['id']; t=json.loads(conn.execute('select target_refs from record_case where stable_id=?',(k,)).fetchone()[0])
  assert r['policy'] in {x['stable_id'] for x in t} and research['stable_id'] in {x['stable_id'] for x in t}
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt={'status':'ACTUAL_GLYPH_LEARNING_CANDIDATE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'character_visual_cases_verified':len(items),'component_forms':len(component_refs),'layout_types':len(layout_refs),'reverse_families_verified':len(group_refs),'learning_activity_refs_verified':len(doc['activities']),'manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED','limitations':'No native component edges; typed Case target refs and structured positional visual specifications; indexing radicals candidates only; no full standards verification or etymology, no actual image rendering or learner efficacy.'}
dump(HERE/'b21c-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
