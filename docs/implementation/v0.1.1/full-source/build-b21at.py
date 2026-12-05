#!/usr/bin/env python3
"""B21AT: add bounded original lexical knowledge to existing B21AS source memberships."""
import argparse,collections,hashlib,json,pathlib,re,sqlite3,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21as'; DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21at'
OLD='0.1.1-hsk-integrated-b21as'; VER='0.1.1-hsk-integrated-b21at'
PINS={'manifest':'c3ecb93c76b7bed712b0841d136d369d7171e80561cdc84358fc71fa968050c5','ledger':'752748ca4db3d0c365bcd251d7cf1bf7d74c79cd884304199ed77418ce8b92ea','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','rows':'0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ref(k,id,o):return dict(kind=k,stable_id=id,owner=o,package_id='chinese',version=VER)
def rebind(x):
 if isinstance(x,list):return [rebind(y) for y in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source-archive',type=pathlib.Path,required=True);a=ap.parse_args()
 assert sha(a.source_archive)==PINS['archive'] and sha(BASE/'chinese.manifest.json')==PINS['manifest'] and sha(BASE/'coverage-ledger.jsonl')==PINS['ledger']
 with zipfile.ZipFile(a.source_archive) as z:b=z.read('vocab-memberships.jsonl')
 assert hashlib.sha256(b).hexdigest()==PINS['rows']
 src={x['row']:x for x in map(json.loads,b.splitlines())}
 ledger=list(map(json.loads,(BASE/'coverage-ledger.jsonl').read_text().splitlines())); byrow={r['row']:r for r in ledger}
 m=json.loads((BASE/'chinese.manifest.json').read_text()); old=[]
 for f in m['files']:
  assert sha(BASE/f['path'])==f['sha256']
  if f['format']=='JSONL_RECORDS':old+=list(map(json.loads,(BASE/f['path']).read_text().splitlines()))
 old_ids={r['stable_id'] for r in old};data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==39416
 inp=HERE/'b21at-lexical-content.tsv'; entries=[]
 for line in inp.read_text().splitlines():
  no,w,pos,gloss,c1,c2,example,limit=line.split('|');no=int(no);s=src[no];l=byrow[no]
  assert s['form']==l['form'] and re.sub(r'[0-9]+$','',s['form'])==w and s['pinyin']==l['pinyin'] and s['pos']==l['pos'] and l['mapping_status']=='UNMAPPED' and (not l['exact_form_candidate_ids'] or no in {2998: ('H03.B21AO.V01650', 'shěng', 'shěng', '名词', '动词'), 4007: ('H03.B21AR.V02369', 'fù', 'fù', '量词', '形容词'), 4769: ('H03.B21AR.V02989', 'shēng', 'shēng', '动词', '量词'), 4854: ('H03.B21AR.V03098', 'suǒ', 'suǒ', '量词', '助词'), 4354: ('H03.B21AS.V04353', 'juǎn', 'juàn', '动词', '名词')})
  assert (s['pos'] is None and no in [5014]) or (s['pos'] is not None and pos[0] in s['pos']) or {2586: ('动', '名词'), 2761: ('动', '名词'), 3496: ('动', '连词')}.get(no)==(s['pos'],pos),(w,pos,s['pos'])
  assert w in example and all(w in c for c in (c1,c2)),w
  entries.append(dict(row=no,form=w,pos=pos,gloss=gloss,classification_basis=('SOURCE_POS_DIFFERENCE_PROJECT_CANDIDATE' if no in {2586: ('动', '名词'), 2761: ('动', '名词'), 3496: ('动', '连词')} else 'SOURCE_POS_MISSING_PROJECT_CANDIDATE' if s['pos'] is None else 'SOURCE_POS_COMPATIBLE_PROJECT_CANDIDATE'),fragment_kind='USAGE_FRAME' if pos in ('量词','连词','介词','副词','代词','数词','助词','叹词','后缀','短语','数量短语') else 'LEXICAL_CONTEXT',collocations=[c1,c2],example=example,boundary=limit,source=s,membership_id=l['membership_id'],prior_mapping=l['mapping_status']))
 assert len(entries)==131 and len({e['row'] for e in entries})==131
 assert collections.Counter(e['source']['level'] for e in entries)=={'5': 24, '6': 107}
 relinp=HERE/'b21at-relations.tsv'
 relation_entries=[]
 for line in relinp.read_text().splitlines():
  typ,value,aid,af,bid,bf,statement=line.split('|')
  relation_entries.append(dict(type=typ,context_value=value,from_id=aid,from_form=af,to_id=bid,to_form=bf,statement=statement))
 assert len(relation_entries)==10
 proj=HERE/'b21at-content-candidates.json';dump(proj,dict(relations=relation_entries,relation_input_sha256=sha(relinp),scope='B21AT original bounded candidate senses and examples',source_archive_sha256=PINS['archive'],input_sha256=sha(inp),entries=entries))
 ph=sha(proj)
 def prov(ptr):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=ptr,source_status='EXACT_SOURCE_ROW_AND_ORIGINAL_BOUNDED_CANDIDATE')]
 boundary='来源行仅支持词形、读音记法及原词性标签；义项、例句与搭配为项目原创限定候选，不证明官方资格、专业核定或全部义项。'
 def record(k,id,o,p,c,b,**kw):return dict(kind=k,stable_id=id,owner=o,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'],r['owner'])
 for o,label in [('H02','词形所需字形身份'),('H03','HSK4–6词义及使用')]:
  t=o+'.B21AT.TOPIC';q=o+'.B21AT.REQ'
  tr=add(record('Topic',t,o,prov('/scope'),['本批限定范围'],boundary,label=label,depth=1,parent_ref=None))
  add(record('Requirement',q,o,prov('/scope'),['本批限定范围'],boundary,topic_ref=tr,scope=label,source_leads=[PINS['archive']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 def claim(k,o,p,c,b,statement,typ='ORIGINAL_BOUNDED_PROJECT_CONTENT'):
  return add(record('Claim',k,o,p,c,b,topic_id=o+'.B21AT.TOPIC',requirement_id=o+'.B21AT.REQ',claim_type=typ,statement=statement,source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 chars={r['character']:ref('HanCharacter',r['stable_id'],'H02') for r in data.values() if r['kind']=='HanCharacter'}
 lemmas={r['lemma'] for r in data.values() if r['kind']=='Lexeme'}
 changed=set()
 for i,e in enumerate(entries):
  w=e['form'];no=e['row']
  hom={2998: ('H03.B21AO.V01650', 'shěng', 'shěng', '名词', '动词'), 4007: ('H03.B21AR.V02369', 'fù', 'fù', '量词', '形容词'), 4769: ('H03.B21AR.V02989', 'shēng', 'shēng', '动词', '量词'), 4854: ('H03.B21AR.V03098', 'suǒ', 'suǒ', '量词', '助词'), 4354: ('H03.B21AS.V04353', 'juǎn', 'juàn', '动词', '名词')}
  if no in hom:
   prior,old_read,new_read,old_pos,new_pos=hom[no]
   assert data[prior]['lemma']==w and e['source']['pinyin']==new_read and e['pos']==new_pos
   assert data[prior+'.SENSE']['part_of_speech']==old_pos
   assert [data[x['stable_id']]['notation'] for x in data[prior]['reading_refs']]==[old_read]
  elif no in {2826: (2825, '批', '量词', '动词'), 4342: (4341, '局', '量词', '名词'), 4451: (4450, '料', '名词', '动词')}:
   old_no,old_form,old_pos,new_pos={2826: (2825, '批', '量词', '动词'), 4342: (4341, '局', '量词', '名词'), 4451: (4450, '料', '名词', '动词')}[no]
   pk=f'H03.B21AT.V{old_no:05d}'
   assert data[pk]['lemma']==w==old_form
   assert data[pk+'.READ']['notation']==e['source']['pinyin']
   assert data[pk+'.SENSE']['part_of_speech']==old_pos and e['pos']==new_pos
   assert src[old_no]['pos']!=e['source']['pos']
  else:assert w not in lemmas
  lemmas.add(w)
  p=prov(f'/entries/{i}');b=e['boundary']+' '+boundary
  c=['项目原创例句：'+e['example'],('项目原创用法片段：' if e['fragment_kind']=='USAGE_FRAME' else '项目原创候选搭配：')+'；'.join(e['collocations']),f"来源表第{e['row']}行，原始词形：{e['source']['form']}，原词性：{e['source']['pos']}；项目候选词性：{e['pos']}；分类依据：{e['classification_basis']}；仅所列语境。"]
  forms=[]
  for ch in dict.fromkeys(w):
   if ch not in chars:
    assert '\u4e00'<=ch<='\u9fff',ch
    k=f'H02.B21AT.U{ord(ch):04X}'; cb='仅字形身份，不推断单字读音、笔顺、等级或字义。'
    cc=claim(k+'.CLAIM','H02',p,[f'词形{w}包含该字。'],cb,f'字形{ch}：Unicode U+{ord(ch):04X}。','HSK_GLYPH_IDENTITY_CANDIDATE')
    chars[ch]=add(record('HanCharacter',k,'H02',p,[f'词形{w}包含该字。'],cb,character=ch,codepoint=f'U+{ord(ch):04X}',script='HAN',claim_refs=[cc]))
   forms.append(chars[ch])
  k=f'H03.B21AT.V{e["row"]:05d}'
  cr=claim(k+'.CLAIM','H03',p,c,b,w+'：'+e['gloss'])
  rd=add(record('Reading',k+'.READ','H03',p,['来源表拼音记法，不是声学见证。'],boundary,notation=e['source']['pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='SUPPLIED_SYLLABUS_PINYIN_NOT_ACOUSTIC_WITNESS',claim_refs=[cr]))
  le=add(record('Lexeme',k,'H03',p,c,b,lemma=w,form_refs=forms,reading_refs=[rd],claim_refs=[cr]))
  se=add(record('Sense',k+'.SENSE','H03',p,c,b,lexeme_ref=le,gloss=e['gloss'],part_of_speech=e['pos'],domain='HSK_CONTEXT_CANDIDATE',claim_refs=[cr]))
  mid=e['membership_id'];r=data[mid];assert r['mapping_status']==e['prior_mapping'] and not r['semantic_refs'] and r['ordinal']==e['row']
  r['status']='CANDIDATE';r['mapping_status']='CANDIDATE_MAPPED';r['semantic_refs']=[le,rd,se];r['provenance']+=p;r['conditions']+=['新增项目原创限定义项连接，非来源原文。'];changed.add(mid)
  l=byrow[e['row']];l.update(status='B21AT_BOUNDED_SENSE_MAPPING',mapping_status='CANDIDATE_MAPPED',linked_ids=[k,k+'.READ',k+'.SENSE'],exact_form_candidate_ids=[k],reading_match_lexeme_ids=[k],sense_scope='PROJECT_AUTHORED_BOUNDED_ONLY')
 # Explicit bounded Sense-to-Sense relationships, using existing shared ConditionSpec records.
 # No automatic inference, endpoint merging, new vocabulary type or new condition vocabulary.
 newrels=[];changed_conditions=set()
 ctx_contract=json.loads((HERE/'b21t-reuse/context-query-contract.json').read_text())
 old_keys={(r['relation_type'],r['from_ref']['stable_id'],r['to_ref']['stable_id']) for r in data.values() if r['kind']=='Relation'}
 for i,e in enumerate(relation_entries):
  typ=e['type'];value=e['context_value'];aid=e['from_id'];bid=e['to_id']
  for sid,form in [(aid,e['from_form']),(bid,e['to_form'])]:
   sr=data[sid];assert sr['kind']=='Sense' and sr['status']=='CANDIDATE' and data[sr['lexeme_ref']['stable_id']]['lemma']==form,(sid,form)
  assert aid!=bid and (typ,aid,bid) not in old_keys
  if typ!='collocation_component':assert aid<bid and (typ,bid,aid) not in old_keys
  old_keys.add((typ,aid,bid))
  field={'antonym_in_dimension':'semantic_dimension','usage_contrast':'contrast_function','collocation_component':'collocation_pattern'}[typ]
  assert value in ctx_contract['context_fields'][field]['allowed_values']
  cs=[r for r in data.values() if r['kind']=='ConditionSpec' and r['stable_id'].startswith('H03.V012.COND.') and r['clauses']==[dict(field=field,op='EQ',value=value)]]
  assert len(cs)==1,(field,value)
  cond=cs[0];assert cond['status']=='CANDIDATE'
  k=f'H03.B21AT.REL.{i+1:03d}';p=prov(f'/relations/{i}')
  cb='限所列义项及比较语境，不表示语义等价、任意语境适用、自动逆边或传递性。' if typ!='collocation_component' else '限所列动词及对象/目的地义项，非语料频率，不推广至其他宾语或句法框架。'
  cc=[f'查询上下文 {field} 必须等于 {value}。','原创限定候选；缺少必要上下文按HOLD，不提升资格。']
  cr=claim(k+'.CLAIM','H03',p,cc,cb,e['statement'],{'antonym_in_dimension':'ANTONYM_IN_DIMENSION_CANDIDATE','usage_contrast':'USAGE_CONTRAST_CANDIDATE','collocation_component':'COLLOCATION_COMPONENT_CANDIDATE'}[typ])
  cond['claim_refs'].append(cr);cond['provenance']+=p;changed_conditions.add(cond['stable_id'])
  rel=record('Relation',k,'H03',p,cc,cb,relation_type=typ,from_ref=ref('Sense',aid,'H03'),to_ref=ref('Sense',bid,'H03'),direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr],condition_refs=[ref('ConditionSpec',cond['stable_id'],'H03')])
  add(rel);newrels.append(rel)
 assert len(newrels)==10 and len(changed_conditions)==1
 # Refresh exact raw form candidates in the entire ledger after introducing homographs.
 exact=collections.defaultdict(list)
 for rr in data.values():
  if rr['kind']=='Lexeme':exact[rr['lemma']].append(rr['stable_id'])
 for e in ledger:e['exact_form_candidate_ids']=sorted(exact[e['form']])
 assert all(data[r['stable_id']]==rebind(r) for r in old if r['stable_id'] not in changed|changed_conditions)
 assert not any(r['mapping_status']=='HOLD' for r in ledger)
 assert not any(r['mapping_status']=='CANDIDATE_MAPPED' and r['sense_scope']=='NOT_LINKED' for r in ledger)
 assert collections.Counter(r['mapping_status'] for r in ledger)=={'CANDIDATE_MAPPED':5109,'UNMAPPED':291}
 assert len(changed)==131
 assert all(r['mapping_status']=='CANDIDATE_MAPPED' for r in ledger if r['level'] in '1234')
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21AT bounded lexical successor\n\n124 original bounded senses and 10 typed lexical relationships; existing B21AS source memberships linked without duplication. No professional certification.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
 mp=DEST/'chinese.manifest.json';dump(mp,m);lp=DEST/'coverage-ledger.jsonl';lp.write_text(''.join(js(r)+'\n' for r in ledger))
 cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in m['dependencies']:
  for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   mm=json.loads(f.read_text())
   if (mm['package_id'],mm['version'])==(d['package_id'],d['version']):
    assert sha(f)==d['manifest_sha256'];cat[(mm['package_id'],mm['version'])]=ManifestPin(str(f.relative_to(ROOT)),sha(f))
 from tools.knowledge_import import importer as imp
 import tempfile,shutil
 profile=HERE/'b21t-reuse'
 profile_pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'}
 for name,h in profile_pins.items():assert sha(profile/name)==h
 with tempfile.TemporaryDirectory(prefix='learnkg-b21at-profile-') as td:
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
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert len(im.packages[('chinese',VER)][3])==len(data)
  assert c.execute("SELECT count(*) FROM record_sourcemembership WHERE section='HSK词汇大纲'").fetchone()==(5400,)
  for e in entries:
   k=f'H03.B21AT.V{e["row"]:05d}'
   assert c.execute('select lemma from record_lexeme where stable_id=?',(k,)).fetchone()==(e['form'],)
   assert c.execute('select gloss,part_of_speech from record_sense where stable_id=?',(k+'.SENSE',)).fetchone()==(e['gloss'],e['pos'])
   assert c.execute('select notation from record_reading where stable_id=?',(k+'.READ',)).fetchone()==(e['source']['pinyin'],)
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(e['membership_id'],)).fetchone()==(e['row'],)
   assert c.execute('select count(*) from record_claim where stable_id=?',(k+'.CLAIM',)).fetchone()==(1,)
   got={x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(e['membership_id'],))}
   assert got==set(byrow[e['row']]['linked_ids'])
  for e in entries:
   k=f'H03.B21AT.V{e["row"]:05d}.SENSE'
   value=c.execute('select conditions from record_sense where stable_id=?',(k,)).fetchone()[0]
   conditions=json.loads(value)
   tag='项目原创用法片段：' if e['fragment_kind']=='USAGE_FRAME' else '项目原创候选搭配：'
   assert tag+'；'.join(e['collocations']) in conditions
  for no in [5014, 2825, 2826, 2859, 2998, 4007, 4341, 4342, 4450, 4451, 4769, 4854, 2586, 2761, 3496, 4354]:
   l=byrow[no]; k=f'H03.B21AT.V{no:05d}'
   got={x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(l['membership_id'],))}
   assert got=={k,k+'.READ',k+'.SENSE'},(no,got)
   raw=c.execute('select raw_fields from record_sourcemembership where stable_id=?',(l['membership_id'],)).fetchone()[0]
   assert json.loads(raw),no
   conditions=json.loads(c.execute('select conditions from record_sense where stable_id=?',(k+'.SENSE',)).fetchone()[0])
   expected='SOURCE_POS_MISSING_PROJECT_CANDIDATE' if no in [5014] else 'SOURCE_POS_DIFFERENCE_PROJECT_CANDIDATE' if no in {2586: ('动', '名词'), 2761: ('动', '名词'), 3496: ('动', '连词')} else 'SOURCE_POS_COMPATIBLE_PROJECT_CANDIDATE'
   assert any(expected in x for x in conditions),(no,conditions)
  assert c.execute("select count(*) from record_relation where relation_type in ('antonym_in_dimension','near_synonym_comparison','usage_contrast','collocation_component')").fetchone()==(386,)
  for no,(prior,old_read,new_read,old_pos,new_pos) in {2998: ('H03.B21AO.V01650', 'shěng', 'shěng', '名词', '动词'), 4007: ('H03.B21AR.V02369', 'fù', 'fù', '量词', '形容词'), 4769: ('H03.B21AR.V02989', 'shēng', 'shēng', '动词', '量词'), 4854: ('H03.B21AR.V03098', 'suǒ', 'suǒ', '量词', '助词'), 4354: ('H03.B21AS.V04353', 'juǎn', 'juàn', '动词', '名词')}.items():
   k=f'H03.B21AT.V{no:05d}'
   assert c.execute('select notation from record_reading where stable_id=?',(prior+'.READ',)).fetchone()==(old_read,)
   assert c.execute('select notation from record_reading where stable_id=?',(k+'.READ',)).fetchone()==(new_read,)
  for no,(old_no,w,old_pos,new_pos) in {2826: (2825, '批', '量词', '动词'), 4342: (4341, '局', '量词', '名词'), 4451: (4450, '料', '名词', '动词')}.items():
   k=f'H03.B21AT.V{no:05d}';pk=f'H03.B21AT.V{old_no:05d}'
   assert c.execute('select part_of_speech from record_sense where stable_id=?',(pk+'.SENSE',)).fetchone()==(old_pos,)
   assert c.execute('select part_of_speech from record_sense where stable_id=?',(k+'.SENSE',)).fetchone()==(new_pos,)
   assert set(byrow[no]['linked_ids']).isdisjoint(byrow[old_no]['linked_ids'])
  import importlib.util
  def need(ok,detail):
   if not ok:raise AssertionError(detail)
  vocab=json.loads((profile/'relation-vocabulary.json').read_text())
  for name,h in {'query_relations.py':'8b6fb58dc3934d433d1df2e76e4ff29330ddefe0d699a4f9cd3f8f5b28c84ff1','relation-vocabulary.json':'441e51117cbc08386b1f6cbafdca635fe71211c1022000c8b7253e4ad7d62d64','context-query-contract.json':'8886d0f1b98eb2bc8866973ffdbcb48823796e0dc77a639379b3f0b1930d7db0'}.items():assert sha(profile/name)==h
  c.row_factory=sqlite3.Row
  def get(kind,id):
      cfg=im.mapping['record_tables'][kind]
      row=c.execute(f"select t.*,r.kind,r.owner,r.status from {cfg['table']} t join local_registry r using(package_id,version,stable_id) where t.stable_id=?",(id,)).fetchone()
      need(row is not None,'SQL record '+id)
      out={k:row[k] for k in ('stable_id','kind','owner','status')}
      for k,f in cfg['fields'].items():
          val=row[k]
          if f['encoding']=='CANONICAL_JSON':val=json.loads(val)
          elif k in ('automatic_inverse','automatic_transitive'):val=val in (True,1,'true','1')
          out[k]=val
      return out
  spec=importlib.util.spec_from_file_location('b21t_query',profile/'query_relations.py');query=importlib.util.module_from_spec(spec);spec.loader.exec_module(query)
  query.NEW_VERSION=VER
  contract=json.loads((profile/'context-query-contract.json').read_text())
  counts=collections.Counter()
  for r in newrels:
      actual=get('Relation',r['stable_id']);need(actual==r,'SQL exact relation')
      records=[actual]
      for rf in [r['from_ref'],r['to_ref'],*r['claim_refs'],*r['condition_refs']]:
          item=get(rf['kind'],rf['stable_id']);records.append(item)
          need(c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(r['stable_id'],rf['stable_id'])).fetchone()[0]>=1,'typed edge')
      cond=records[-1];clause=cond['clauses'][0];ctx={clause['field']:clause['value']}
      for rf in cond['claim_refs']:
          if not any(x['stable_id']==rf['stable_id'] for x in records):records.append(get('Claim',rf['stable_id']))
      typ=r['relation_type'];a,b=r['from_ref'],r['to_ref']
      def check(a,b,ctx,want):
          out=query.lookup_relation(records,typ,a,b,ctx,vocab,contract)
          need(out['query_status']==want,(r['stable_id'],want,out))
          if want=='FOUND':need(out['status']=='CANDIDATE','status')
          counts[want]+=1
      check(a,b,ctx,'FOUND');check(a,b,{},'HOLD_MISSING_CONTEXT')
      check(b,a,ctx,'NO_MATCH' if typ=='collocation_component' else 'FOUND')
      other=next(x for x in contract['context_fields'][clause['field']]['allowed_values'] if x!=clause['value'])
      check(a,b,{clause['field']:other},'NOT_APPLICABLE')
  c.row_factory=None
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 added=[r for id,r in data.items() if id not in old_ids]
 receipt=dict(profile_pins=profile_pins,inherited_bounded_relations_verified=376,new_relation_counts=dict(collections.Counter(r['relation_type'] for r in newrels)),relation_query_checks=dict(counts),updated_shared_conditions=len(changed_conditions),status='ACTUAL_B21AT_BOUNDED_LEXICAL_IMPORT',pins=PINS,prior_records=len(old),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),added_records=len(added),total_chinese_records=len(data),updated_memberships=131,updated_existing_lexemes=0,previous_hold_resolved=0,new_unmapped_resolved=131,primary_source_memberships=5400,coverage=dict(collections.Counter(r['mapping_status'] for r in ledger)),coverage_by_level={l:dict(collections.Counter(r['mapping_status'] for r in ledger if r['level']==l)) for l in '123456'},sense_scope_by_level={l:dict(collections.Counter(r['sense_scope'] for r in ledger if r['level']==l and r['mapping_status']=='CANDIDATE_MAPPED')) for l in '123456'},lexemes=sum(r['kind']=='Lexeme' for r in data.values()),senses=sum(r['kind']=='Sense' for r in data.values()),collocation_examples=242,usage_frame_fragments=20,functional_sense_candidates=10,numbered_source_members=11,source_pos_missing_members=1,distinct_reading_homographs=1,distinct_role_numbered_pairs=7,source_pos_disagreement_candidates=3,existing_member_supplementary_senses=0,original_examples=131,manifest_sha256=sha(mp),ledger_sha256=sha(lp),candidate_sha256=sha(proj),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21at-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()

