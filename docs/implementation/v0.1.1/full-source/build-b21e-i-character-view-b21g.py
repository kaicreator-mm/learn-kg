#!/usr/bin/env python3
"""B21E-I: source-scoped HSK character learning view, using exact source outputs
and the existing DB01 importer. No schema migration or canonical promotion.
"""
import argparse, collections, hashlib, json, pathlib, sqlite3, sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
PINS={
 'memberships':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5',
 'strokes':'2b5555908090e7fde5ed90299258fe99d3b3612be85e3dd72ae88df513719936',
 'independent':'c31db1d4f2fe1b2bc1b1be4c3561f23e96089ea76cf96060cf969977f5046f51',
 'components':'e8d8bb40560176946cc59b59783035bc263fa3afd990698872dc3c67c56147d5',
 'component_examples':'e9a88ab3fb3cf636a9faf380bdf7e9c487a3c07dfccfb17a50ea6fd83eed263f',
 'component_delta':'09a53cb2cb3d24f9b63890cc64828b1a337bedaf468b33980990b1776527f4fe',
 'fold_forms':'cdd2587ee426f2d6592e9184e921ef1e52f31e518f7ac207079f4263026e03f7',
 'fold_examples':'750ae12d82865a32dbd03a009d7de3474ff4b8b8145668996e013d01d7c0a0bb',
 'fold_cells':'77484ca693ab04f7c9fbdb3184f93a14b5d8d7f091b101144bbaf5e281221a9f',
 'manifest':'d66606c001bee13ca841f831d127d39ad75f0864861653afd2caab325abc87b7'}
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def rows(p):return [json.loads(x) for x in p.read_bytes().splitlines()]
def main():
 p=argparse.ArgumentParser()
 for k in PINS:p.add_argument('--'+k.replace('_','-'),type=pathlib.Path,required=True)
 p.add_argument('--out',type=pathlib.Path,required=True)
 p.add_argument('--character',action='append',default=[])
 a=p.parse_args()
 for k,h in PINS.items():assert sha(getattr(a,k).read_bytes())==h,k
 manifest=json.loads(a.manifest.read_bytes());ver=manifest['version'];assert ver=='0.1.1-hsk-integrated-b21g'
 cat={('chinese',ver):ManifestPin(str(a.manifest.resolve().relative_to(ROOT)),PINS['manifest'])}
 for d in manifest['dependencies']:
  for fp in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   m=json.loads(fp.read_bytes())
   if (m['package_id'],m['version'])==(d['package_id'],d['version']):
    assert sha(fp.read_bytes())==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(fp.relative_to(ROOT)),d['manifest_sha256'])
 im=Importer(ROOT,mode='research',catalog=cat)
 try:
  run=im.run(('chinese',ver));db=im.connections[('chinese',ver)]
  # The imported SQL registry and typed form records are the consumer truth.
  registered={id:(k,owner,status) for id,k,owner,status in db.execute('SELECT stable_id,kind,owner,status FROM local_registry')}
  assert len(registered)==16815
  chars={id:g for id,g in db.execute('SELECT stable_id,character FROM record_hancharacter')}
  lex={id:g for id,g in db.execute('SELECT stable_id,lemma FROM record_lexeme')}
  assert len(chars)==1940 and len(lex)==1348
  recs={}
  for f in manifest['files']:
   fp=a.manifest.parent/f['path'];assert sha(fp.read_bytes())==f['sha256']
   if f['format']=='JSONL_RECORDS':
    for r in rows(fp):assert r['stable_id'] not in recs;recs[r['stable_id']]=r
  assert set(recs)==set(registered)
  for id,r in recs.items():assert (r['kind'],r['owner'],r['status'])==registered[id]
  senses=collections.defaultdict(list)
  for id,r in recs.items():
   if r['kind']=='Sense':
    lid=r['lexeme_ref']['stable_id'];assert lid in lex;senses[lid].append(id)
  def linked(ids,kind):
   out=[]
   for ref in ids:
    id=ref['stable_id'];assert ref['package_id']=='chinese' and ref['version']==ver and registered[id][0]==kind
    out.append(id)
   return sorted(set(out))
  lexical=[]
  for id,g in sorted(lex.items()):
   r=recs[id];assert r['lemma']==g
   forms=linked(r['form_refs'],'HanCharacter');reads=linked(r['reading_refs'],'Reading')
   for cid in forms:assert chars[cid] in g,(id,cid,chars[cid],g)
   lexical.append(dict(id=id,lemma=g,status=r['status'],form_ids=forms,reading_ids=reads,sense_ids=sorted(senses[id])))
  for c in im.connections.values():
   assert c.execute('PRAGMA query_only').fetchone()==(1,)
   assert c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall()
 finally:im.close()
 # Source view is deliberately separate from the registered package.
 membership=[]
 for line in a.memberships.read_text().splitlines():
  k,cs=line.split('\t');mode,level=k.split(':')
  membership.extend(dict(id=f'{k}:{i}',character=g,mode=mode,level=level) for i,g in enumerate(cs,1))
 assert len(membership)==2640 and collections.Counter(r['mode'] for r in membership)=={'read':1940,'write':700}
 assert len({r['id'] for r in membership})==2640
 hs={r['character'] for r in membership if r['mode']=='read'}
 assert len(hs)==1940 and {r['character'] for r in membership if r['mode']=='write'}<=hs
 strokes=rows(a.strokes);ind=rows(a.independent);comps=rows(a.components);ex=rows(a.component_examples);delta=rows(a.component_delta);fold=rows(a.fold_forms);fex=rows(a.fold_examples);cells=rows(a.fold_cells)
 assert tuple(map(len,(strokes,ind,comps,ex,delta,fold,fex,cells)))==(8105,256,514,1487,6,25,102,25)
 assert len({r['glyph'] for r in strokes})==8105
 assert len({r['character'] for r in ind})==256
 assert len({r['serial'] for r in comps})==514
 assert {r['id'] for r in fold}=={r['id'] for r in cells}
 c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
 c.executescript("""
 CREATE TABLE glyph(character TEXT PRIMARY KEY);
 CREATE TABLE member(id TEXT PRIMARY KEY,character TEXT REFERENCES glyph,mode TEXT,level TEXT);
 CREATE TABLE stroke(character TEXT PRIMARY KEY REFERENCES glyph,payload TEXT);
 CREATE TABLE independent(character TEXT PRIMARY KEY REFERENCES glyph,payload TEXT);
 CREATE TABLE component(serial INTEGER PRIMARY KEY,payload TEXT);
 CREATE TABLE component_example(serial INTEGER REFERENCES component,character TEXT REFERENCES glyph,ord INTEGER,payload TEXT,PRIMARY KEY(serial,character),UNIQUE(serial,ord));
 CREATE TABLE component_held(serial INTEGER REFERENCES component,character TEXT,payload TEXT,PRIMARY KEY(serial,character));
 CREATE TABLE fold(id TEXT PRIMARY KEY,payload TEXT,cell TEXT);
 CREATE TABLE fold_example(form_id TEXT REFERENCES fold,form_index INTEGER,ord INTEGER,character TEXT REFERENCES glyph,payload TEXT,qualification TEXT,PRIMARY KEY(form_id,form_index,ord));
 CREATE TABLE character_registry(id TEXT PRIMARY KEY,character TEXT REFERENCES glyph,status TEXT);
 CREATE TABLE lexeme(id TEXT PRIMARY KEY,payload TEXT);
 CREATE TABLE lexeme_form(lexeme TEXT REFERENCES lexeme,character_id TEXT REFERENCES character_registry,PRIMARY KEY(lexeme,character_id));
 CREATE INDEX m_g ON member(character);
 CREATE INDEX ce_g ON component_example(character);
 CREATE INDEX fe_g ON fold_example(character);
 CREATE INDEX cr_g ON character_registry(character);
 CREATE INDEX lf_g ON lexeme_form(character_id);
 """)
 universe=hs|{r['glyph'] for r in strokes}|{r['character'] for r in ind+ex+fex}|set(chars.values())
 c.executemany('INSERT INTO glyph VALUES(?)',[(g,) for g in sorted(universe)])
 c.executemany('INSERT INTO member VALUES(?,?,?,?)',[(r['id'],r['character'],r['mode'],r['level']) for r in membership])
 c.executemany('INSERT INTO stroke VALUES(?,?)',[(r['glyph'],js(r)) for r in strokes])
 c.executemany('INSERT INTO independent VALUES(?,?)',[(r['character'],js(r)) for r in ind])
 c.executemany('INSERT INTO component VALUES(?,?)',[(r['serial'],js(r)) for r in comps])
 c.executemany('INSERT INTO component_example VALUES(?,?,?,?)',[(r['serial'],r['character'],r['source_order'],js(r)) for r in ex])
 c.executemany('INSERT INTO component_held VALUES(?,?,?)',[(r['serial'],r['held_glyph'],js(r)) for r in delta if r['held_glyph']])
 cm={r['id']:r for r in cells}
 c.executemany('INSERT INTO fold VALUES(?,?,?)',[(r['id'],js(r),js(cm[r['id']])) for r in fold])
 c.executemany('INSERT INTO fold_example VALUES(?,?,?,?,?,?)',[(r['form_id'],r['form_index'],r['source_order'],r['character'],js(r),r['qualification']) for r in fex])
 c.executemany('INSERT INTO character_registry VALUES(?,?,?)',[(id,g,registered[id][2]) for id,g in chars.items()])
 c.executemany('INSERT INTO lexeme VALUES(?,?)',[(r['id'],js(r)) for r in lexical])
 c.executemany('INSERT INTO lexeme_form VALUES(?,?)',[(r['id'],id) for r in lexical for id in r['form_ids']])
 c.commit()
 assert not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 c.execute('PRAGMA query_only=ON')
 def get(sql,args=()):return [dict(r) for r in c.execute(sql,args)]
 def view(g):
  mem=get('SELECT id,mode,level FROM member WHERE character=? ORDER BY mode,level,id',(g,))
  if not mem:return None
  st=c.execute('SELECT payload FROM stroke WHERE character=?',(g,)).fetchone()
  assert st is not None;st=json.loads(st[0])
  ir=c.execute('SELECT payload FROM independent WHERE character=?',(g,)).fetchone()
  ic=None if ir is None else json.loads(ir[0])
  if ic is not None:assert ic['stroke_count']==st['stroke_count'] and ic['first_stroke']==st['sequence'][0]
  ce=[dict(source=json.loads(r['payload']),component=json.loads(r['component']),qualification='HOLD_PENDING_GF0014_EXAMPLE_ACCEPTANCE',relation='SOURCE_EXAMPLE_ONLY_NOT_DECOMPOSITION') for r in get('SELECT e.payload,k.payload AS component FROM component_example e JOIN component k USING(serial) WHERE e.character=? ORDER BY e.serial,e.ord',(g,))]
  fe=[dict(source=json.loads(r['payload']),form=json.loads(r['form']),cell=json.loads(r['cell']),qualification='SOURCE_EXAMPLE_CANDIDATE_NOT_STROKE_POSITION',relation='SOURCE_EXAMPLE_ONLY') for r in get("SELECT e.payload,f.payload AS form,f.cell FROM fold_example e JOIN fold f ON e.form_id=f.id WHERE e.character=? AND e.qualification='SOURCE_EXAMPLE_CANDIDATE' ORDER BY f.id,e.form_index,e.ord",(g,))]
  held=get("SELECT form_id,form_index,ord,qualification FROM fold_example WHERE character=? AND qualification!='SOURCE_EXAMPLE_CANDIDATE' ORDER BY form_id,form_index,ord",(g,))
  held_component=[json.loads(r['payload']) for r in get('SELECT payload FROM component_held WHERE character=? ORDER BY serial',(g,))]
  cr=get('SELECT id,status FROM character_registry WHERE character=? ORDER BY id',(g,))
  lx=[json.loads(r['payload']) for r in get('SELECT DISTINCT l.payload FROM lexeme l JOIN lexeme_form f ON f.lexeme=l.id JOIN character_registry h ON h.id=f.character_id WHERE h.character=? ORDER BY l.id',(g,))]
  # Compact projection; no claim that lexical reading IDs are individual glyph readings.
  return dict(character=g,scope='HSK_PRIMARY_SOURCE_MEMBERSHIP',memberships=mem,stroke=dict(serial=st['serial'],sequence=st['sequence'],stroke_count=st['stroke_count'],pdf_page=st['pdf_page'],row=st['row'],column=st['column'],qualification='ACCEPT_SCOPED_GF0023_NUMERIC_ONLY'),independent=dict(observation=ic,qualification='SOURCE_CANDIDATE_MEMBERSHIP') if ic else None,component_examples_held=[dict(serial=r['source']['serial'],name=r['component']['name'],pdf_page=r['source']['pdf_page'],row=r['source']['table_row'],source_order=r['source']['source_order'],qualification=r['qualification'],relation=r['relation']) for r in ce],fold_examples_candidate=[dict(id=r['source']['form_id'],name=r['form']['name'],form_index=r['source']['form_index'],source_order=r['source']['source_order'],pdf_page=r['source']['pdf_page'],row=r['source']['row'],cell_sha256=r['cell']['sha256'],qualification=r['qualification'],relation=r['relation']) for r in fe],fold_examples_held=held,component_identity_held=held_component,registered_characters=cr,lexeme_form_links=[dict(id=r['id'],lemma=r['lemma'],status=r['status'],reading_ids=r['reading_ids'],sense_ids=r['sense_ids'],qualification='EXISTING_REGISTERED_FORM_REFERENCE_NOT_CHARACTER_READING') for r in lx])
 views=[view(g) for g in sorted(hs)]
 assert len(views)==1940 and all(v['stroke'] and len(v['registered_characters'])==1 for v in views)
 assert sum(len(v['memberships']) for v in views)==2640
 assert sum(v['independent'] is not None for v in views)==200
 assert sum(sum(1 for m in v['memberships'] if m['mode']=='write') for v in views if v['independent'])==133
 assert all(e['qualification'].startswith('HOLD') for v in views for e in v['component_examples_held'])
 assert all(e['qualification']=='SOURCE_EXAMPLE_CANDIDATE_NOT_STROKE_POSITION' for v in views for e in v['fold_examples_candidate'])
 assert view('A') is None
 witness={g:view(g) for g in ['一','乙','爱','口','国','明','矢','A']}
 assert witness['一']['stroke']['sequence']=='1' and witness['乙']['stroke']['sequence']=='5'
 assert any(x['serial']==514 for x in witness['爱']['component_examples_held'])
 assert any(x['qualification']=='HOLD_CROSS_SOURCE_CONFLICT' for x in witness['矢']['fold_examples_held']) if witness['矢'] else True
 assert witness['口']['fold_examples_candidate']
 counts=dict(primary_characters=len(views),read_memberships=1940,write_memberships=700,numeric_stroke_characters=len(views),independent_source_characters=sum(v['independent'] is not None for v in views),component_example_characters_held=sum(bool(v['component_examples_held']) for v in views),component_example_links_held=sum(len(v['component_examples_held']) for v in views),fold_candidate_characters=sum(bool(v['fold_examples_candidate']) for v in views),fold_candidate_links=sum(len(v['fold_examples_candidate']) for v in views),fold_held_links=sum(len(v['fold_examples_held']) for v in views),registered_character_matches=sum(bool(v['registered_characters']) for v in views),lexical_linked_characters=sum(bool(v['lexeme_form_links']) for v in views),lexeme_form_links=sum(len(v['lexeme_form_links']) for v in views),distinct_lexemes_linked=len({r['id'] for v in views for r in v['lexeme_form_links']}),registered_chinese_records=len(registered))
 write=[v for v in views if any(m['mode']=='write' for m in v['memberships'])]
 coverage=[]
 for mode in ['read','write']:
  for l in sorted({m['level'] for m in membership if m['mode']==mode}):
   vs=[v for v in views if any(m['mode']==mode and m['level']==l for m in v['memberships'])]
   coverage.append(dict(mode=mode,level=l,total=len(vs),numeric_strokes=len(vs),independent=sum(bool(v['independent']) for v in vs),registered=sum(bool(v['registered_characters']) for v in vs),with_lexical_links=sum(bool(v['lexeme_form_links']) for v in vs)))
 c.close();a.out.mkdir(parents=True,exist_ok=True)
 files={}
 for n,rs in [('character-learning-view.jsonl',views),('coverage.jsonl',coverage)]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 # Receipts include only compact witness facts, not full source table reproduction.
 ws={g:None if v is None else dict(sequence=v['stroke']['sequence'],memberships=v['memberships'],independent=bool(v['independent']),component_held_serials=[e['serial'] for e in v['component_examples_held']],fold_candidate_ids=[e['id'] for e in v['fold_examples_candidate']],fold_held=v['fold_examples_held'],registered_ids=[x['id'] for x in v['registered_characters']],lexeme_count=len(v['lexeme_form_links'])) for g,v in witness.items()}
 receipt=dict(status='ACTUAL_B21E_I_PRIMARY_CHARACTER_CONSUMER_VIEW',pins=PINS,counts=counts,coverage=coverage,witnesses=ws,files=files,importer=dict(version=ver,records=16815,package_count=len(run['packages']),closed=True),sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Source-scoped derived view, not a schema extension. GF0014 example rows remain HOLD even after local delta. GF2001 and GF0013 candidates are not professional acceptance. No current radical table, exact fold position, acoustic validation, or HSK7–9 consumer coverage; no reading of a word is asserted as reading of each constituent character.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(js(receipt))
 for g in a.character:print(js(next((v for v in views if v['character']==g),None)))
if __name__=='__main__':main()
