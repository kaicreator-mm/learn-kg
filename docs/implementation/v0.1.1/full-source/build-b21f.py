"""Build B21F bounded vocabulary and grammar on B21D; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21d'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21f'
OLD='0.1.1-hsk-integrated-b21d'; VER='0.1.1-hsk-integrated-b21f'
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
inp=HERE/'b21f-content-candidates.json'
content=read(inp);entries=content['entries']
v=[dict(row=x['row'],level=x['level'],level_label=x['level_label'],pdf_page=x['pdf_page'],form=x['lemma'],pinyin=x['source_pinyin'],pos=x['source_pos']) for x in entries]
g=[{k:x[k] for k in ('pdf_page','table_row','level','cells')} for x in content['grammar']]
assert len(g)==18 and collections.Counter(x['level'] for x in g)=={'4':6,'5':6,'6':6}
assert hashlib.sha256(js(dict(vocab=v,grammar=g)).encode()).hexdigest()==content['source_projection_sha256']
# Optional source archive validation (original Drive archive; not redistributed).
import argparse,zipfile
ap=argparse.ArgumentParser()
ap.add_argument('--source-archive',type=pathlib.Path)
args=ap.parse_args()
if args.source_archive:
 assert sha(args.source_archive)==content['source_archive_sha256']
 with zipfile.ZipFile(args.source_archive) as z:
  vr={x['row']:x for x in map(json.loads,z.read('vocab-memberships.jsonl').splitlines())}
  gr={(x['pdf_page'],x['table_row']):x for x in map(json.loads,z.read('grammar-table-rows.jsonl').splitlines())}
  for x in v:assert all(vr[x['row']][k]==val for k,val in x.items())
  for x in g:assert all(gr[x['pdf_page'],x['table_row']][k]==val for k,val in x.items())

assert len(entries)==45 and len({e['row'] for e in entries})==45
assert collections.Counter(e['level'] for e in entries)=={'4':15,'5':15,'6':15}
assert all(len(e['collocations'])==2 for e in entries)
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b21d.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==10981
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==10981
def add(r):
 assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'],r['owner'])
def record(kind,id,owner,p,conditions,boundary,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=conditions,negative_boundary=boundary,provenance=p,**fields)
def ids(owner):return owner+'.B21F.TOPIC',owner+'.B21F.REQ'
boundary='仅限来源文件或项目原创的限定候选内容；不声明官方HSK资格、全部义项或学习者表现。'
for owner,label in [('H02','HSK4–6增量字形身份'),('H03','HSK4–6增量词义与读音'),('H04','HSK4–6词汇成员、常用搭配与语法')]:
 p=prov(inp,'/scope','PROJECT_AUTHORED_BOUNDED_SCOPE');t,q=ids(owner)
 tr=add(record('Topic',t,owner,p,['本批限定范围'],boundary,label=label,depth=1,parent_ref=None))
 add(record('Requirement',q,owner,p,['本批限定范围'],boundary,topic_ref=tr,scope=label,source_leads=[read(inp)['source_pdf_sha256']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
def claim(id,owner,p,conditions,bnd,typ,statement,status):
 t,q=ids(owner)
 return add(record('Claim',id,owner,p,conditions,bnd,topic_id=t,requirement_id=q,claim_type=typ,statement=statement,source_status=status,locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
char={r['character']:ref('HanCharacter',r['stable_id'],'H02') for r in data.values() if r['kind']=='HanCharacter'}
lemmas={r['lemma'] for r in data.values() if r['kind']=='Lexeme'}
standard=ref('Standard','H04.B13.STANDARD.HSK','H04')
syllabus=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
ability_src=ref('Source','H04.B13.SOURCE.ABILITY','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
bands={lv:ref('StandardBand',f'H04.B17A.L{lv}.BAND','H04') for lv in (4,5,6)}
for i,e in enumerate(entries):
 w=e['lemma'];assert w not in lemmas;lemmas.add(w)
 p=prov(inp,f'/entries/{i}','SUPPLIED_SYLLABUS_ROW_AND_PROJECT_AUTHORED_BOUNDED_SENSE')
 bnd=e['boundary']+' '+boundary
 forms=[]
 for ch in dict.fromkeys(w):
  if ch not in char:
   assert '\u4e00'<=ch<='\u9fff',ch
   h=f'H02.B21F.U{ord(ch):04X}'
   cb='仅为字形身份，不推断独立认写、笔顺、部件或全部字义。 '+boundary
   cc=claim(h+'.CLAIM','H02',p,[f'在本批词形“{w}”中出现。'],cb,'HSK_GLYPH_IDENTITY_CANDIDATE',f'字形{ch}：Unicode U+{ord(ch):04X}。','SOURCE_FORM_IDENTITY_ONLY')
   char[ch]=add(record('HanCharacter',h,'H02',p,[f'词形“{w}”包含该字。'],cb,character=ch,codepoint=f'U+{ord(ch):04X}',script='HAN',claim_refs=[cc]))
  forms.append(char[ch])
 k=f'H03.B21F.V{e["row"]}'
 conditions=[f'项目原创例句：{e["example"]}', '项目原创候选搭配：'+'；'.join(e['collocations']),f'来源表第{e["row"]}行，词性标记：{e["source_pos"]}；本候选只处理所列语境。']
 cr=claim(k+'.CLAIM','H03',p,conditions,bnd,'ORIGINAL_BOUNDED_PROJECT_CONTENT',f'{w}：{e["gloss"]}','PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY')
 rd=add(record('Reading',k+'.READ','H03',p,['来源表所列拼音；不视为声学见证。'],boundary,notation=e['source_pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='SUPPLIED_SYLLABUS_PINYIN_NOT_ACOUSTIC_WITNESS',claim_refs=[cr]))
 le=add(record('Lexeme',k,'H03',p,conditions,bnd,lemma=w,form_refs=forms,reading_refs=[rd],claim_refs=[cr]))
 se=add(record('Sense',k+'.SENSE','H03',p,conditions,bnd,lexeme_ref=le,gloss=e['gloss'],part_of_speech=e['candidate_pos'],domain='HSK_CONTEXT_CANDIDATE',claim_refs=[cr]))
 add(record('SourceMembership',f'H04.B21F.V{e["row"]}.MEMBER','H04',p,['限定来源表行与词形/拼音对齐；不将单义项作为全词义覆盖。'],boundary,standard_ref=standard,band_ref=bands[int(e['level'])],source_ref=syllabus,section='HSK词汇大纲',ordinal=e['row'],printed_page=e['pdf_page']-3,raw_fields=[{'name':'level','value':e['level_label']},{'name':'form','value':w},{'name':'pinyin','value':e['source_pinyin']},{'name':'pos','value':e['source_pos']}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[le,rd,se]))
patterns={r['pattern'] for r in data.values() if r['kind']=='Construction'}
for i,e in enumerate(content['grammar']):
 k=f'H04.B21F.G{i+1:03d}'
 assert e['pattern'] not in patterns,e['pattern'];patterns.add(e['pattern'])
 p=prov(inp,f'/grammar/{i}','SUPPLIED_SYLLABUS_PATTERN_AND_PROJECT_AUTHORED_GRAMMAR')
 bnd=e['boundary']+' '+boundary
 conditions=[e['constraint'],'项目原创例句：'+e['example']]
 cr=claim(k+'.CLAIM','H04',p,conditions,bnd,'ORIGINAL_BOUNDED_GRAMMAR_CONTENT',e['meaning'],'PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY')
 co=add(record('Construction',k,'H04',p,conditions,bnd,pattern=e['pattern'],meaning=e['meaning'],slot_constraints=[e['constraint']],condition_refs=[],claim_refs=[cr]))
 add(record('SourceMembership',k+'.MEMBER','H04',p,['大纲行中的限定子构式；同一行其他形式未自动纳入。'],boundary,standard_ref=standard,band_ref=bands[int(e['level'])],source_ref=syllabus,section='HSK语法大纲',ordinal=e['table_row'],printed_page=e['pdf_page']-3,raw_fields=[{'name':'level','value':e['level']},{'name':'source_pattern','value':e['source_pattern']},{'name':'pdf_page','value':str(e['pdf_page'])}],mapping_status='CANDIDATE_MAPPED',semantic_refs=[co]))
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json');assert sha(BASE/'chinese.manifest.json')=='c1457cf3054f02d2e2e74a720b5445120a700e31466059bfa2b148f64921f064'
manifest['version']=VER;manifest['files']=[]
for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl');a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B21F bounded candidate successor\n\nB21D records retained; 45 contextual lexical and 18 grammatical candidates. Not official qualification or redistribution authorization. Build using docs/implementation/v0.1.1/full-source/build-b21f.py.\n')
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
 for e in entries:
  k=f'H03.B21F.V{e["row"]}'
  a=conn.execute('select lemma from record_lexeme where stable_id=?',(k,)).fetchone()
  b=conn.execute('select gloss,part_of_speech from record_sense where stable_id=?',(k+'.SENSE',)).fetchone()
  c=conn.execute('select notation from record_reading where stable_id=?',(k+'.READ',)).fetchone()
  assert a==(e['lemma'],) and b==(e['gloss'],e['candidate_pos']) and c==(e['source_pinyin'],)
 for e in entries:
  k=f'H03.B21F.V{e["row"]}'
  assert conn.execute('select count(*) from record_sourcemembership where stable_id=?',('H04.B21F.V'+str(e['row'])+'.MEMBER',)).fetchone()==(1,)
  assert conn.execute('select count(*) from record_claim where stable_id=?',(k+'.CLAIM',)).fetchone()==(1,)
 for i,e in enumerate(content['grammar']):
  k=f'H04.B21F.G{i+1:03d}'
  assert conn.execute('select pattern,meaning from record_construction where stable_id=?',(k,)).fetchone()==(e['pattern'],e['meaning'])
  assert conn.execute('select count(*) from record_sourcemembership where stable_id=?',(k+'.MEMBER',)).fetchone()==(1,)
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={x['stable_id'] for x in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt={'status':'ACTUAL_CANDIDATE_IMPORT_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'lexical_candidates_verified':45,'construction_candidates_verified':18,'collocation_examples':90,'collocation_status':'ORIGINAL_CONTEXT_EXAMPLES_NOT_TYPED_RELATIONS','manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED'}
receipt['source_projection_sha256']=content['source_projection_sha256'];receipt['source_archive_sha256']=content['source_archive_sha256'];dump(HERE/'b21f-import-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
