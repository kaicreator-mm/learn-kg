#!/usr/bin/env python3
"""B21S: reconcile bounded existing senses with source memberships."""
import argparse,collections,hashlib,json,pathlib,re,sqlite3,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21r'; DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21s'
OLD='0.1.1-hsk-integrated-b21r'; VER='0.1.1-hsk-integrated-b21s'
PINS={'manifest':'1ef61cb460f067aa5f05dbcd2667654faf6712d64787c63836f1a469abab7cda','ledger':'49243f9dad063642304284af94d9475290c58a0b2861895779c1372abadbd1e5','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','rows':'0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a'}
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
 old_ids={r['stable_id'] for r in old};data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==24850
 # Explicit source POS compatibility classes; labels on existing candidate records stay unchanged.
 aliases={'名词':'名','时间名词':'名','时间词':'名','方位词':'名','方位名词':'名','专名':'名','名词性表达':'名',
 '动词':'动','能愿动词':'动','动词短语':'动','动词性表达':'动','形容词':'形','形容词性表达':'形',
 '副词':'副','数词':'数','数词性表达':'数','量词':'量','代词':'代','指示代词':'代','疑问代词':'代',
 '疑问词':'代','代词性短语':'代','限定词':'代','连词':'连','介词':'介','助词':'助','前缀':'前缀','后缀':'后缀','数量表达':'数量'}
 # A phrase with no source POS is only a same-identity existing meaning, not a POS verification.
 # Four verb-tagged idiomatic expressions are individually reviewed, not a general POS equivalence.
 idioms={45,121,166,272}
 senses=collections.defaultdict(list)
 for r in data.values():
  if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r)
 entries=[];addr=None
 for l in ledger:
  if l['mapping_status']!='CANDIDATE_MAPPED' or l['sense_scope']!='NOT_LINKED':continue
  e=src[l['row']]
  assert all(e[k]==l[k] for k in ('form','pinyin','pos','level'))
  mbr=data[l['membership_id']]
  assert mbr['ordinal']==l['row'] and mbr['mapping_status']=='CANDIDATE_MAPPED'
  assert [x['stable_id'] for x in mbr['semantic_refs']]==l['linked_ids']
  ls=[data[i] for i in l['linked_ids'] if data[i]['kind']=='Lexeme']
  rd=[data[i] for i in l['linked_ids'] if data[i]['kind']=='Reading']
  assert len(ls)==len(rd)==1 and ls[0]['stable_id'] in l['reading_match_lexeme_ids']
  lx=ls[0]; assert lx['lemma']==e['form'] and rd[0]['stable_id'] in [r['stable_id'] for r in lx['reading_refs']]
  if l['row']==1156:
   assert lx['stable_id']=='H03.B10.L.ADDRESS' and lx['status']==rd[0]['status']=='HOLD' and not senses[lx['stable_id']]
   addr=dict(source=e,membership_id=l['membership_id'],lexeme_id=lx['stable_id'],reading_id=rd[0]['stable_id'],prior_claim_id='H03.B10.CLAIM.ADDRESS',gloss='用来指明某个地点的文字或编号信息。',pos='名词',collocations=['家庭地址','填写地址'],example='请在表格上填写你的地址。',boundary='限地点或通信地址，不覆盖计算机内存或网络地址；不涉及真实个人地址。')
   continue
  assert lx['status']==rd[0]['status']=='CANDIDATE'
  chosen=[]
  for sr in sorted(senses[lx['stable_id']],key=lambda r:r['stable_id']):
   assert sr['status']=='CANDIDATE' and sr['claim_refs'] and sr['conditions'] and sr['negative_boundary']
   pos=sr['part_of_speech']
   if not e['pos']:mode='SOURCE_POS_ABSENT_LEXEME_IDENTITY_ONLY'
   elif l['row'] in idioms and pos=='惯用语' and e['pos']=='动':mode='INDIVIDUAL_IDIOM_USE_COMPATIBLE_NOT_POS_EQUIVALENCE'
   elif aliases.get(pos) and aliases[pos] in e['pos']:mode='BOUNDED_POS_COMPATIBILITY'
   else:raise AssertionError((e,pos,sr['stable_id']))
   chosen.append(dict(id=sr['stable_id'],pos=pos,gloss=sr['gloss'],conditions=sr['conditions'],negative_boundary=sr['negative_boundary'],mode=mode))
  assert chosen
  # The only alternate readings are existing neutral-tone variants; no new pronunciation claim.
  if len(lx['reading_refs'])!=1:assert l['row'] in {235,248,356}
  entries.append(dict(source=e,membership_id=l['membership_id'],lexeme_id=lx['stable_id'],reading_id=rd[0]['stable_id'],selected=chosen))
 assert addr and len(entries)==877 and sum(len(x['selected']) for x in entries)==882
 assert collections.Counter(e['source']['level'] for e in entries)=={'1':260,'2':163,'3':446,'4':5,'5':3}
 proj=HERE/'b21s-sense-reconciliation.json'
 dump(proj,dict(scope='Existing bounded project senses, not exhaustive official senses or independently qualified meanings',source_archive_sha256=PINS['archive'],base_manifest_sha256=PINS['manifest'],entries=entries,address=addr,pos_aliases=aliases,idiom_rows=sorted(idioms)))
 ph=sha(proj)
 def prov(ptr):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=ptr,source_status='EXACT_SOURCE_ROW_AND_BOUNDED_EXISTING_SENSE_RECONCILIATION')]
 changed=set()
 for i,e in enumerate(entries):
  l=byrow[e['source']['row']];r=data[e['membership_id']]
  refs=[ref('Sense',sr['id'],'H03') for sr in e['selected']]
  assert not any(x['kind']=='Sense' for x in r['semantic_refs'])
  r['semantic_refs']+=refs;r['provenance']+=prov(f'/entries/{i}')
  r['conditions']+=['关联既有词项的限定候选义项，保留原义项条件及负向边界；并非源表提供定义或全部义项。']
  l['linked_ids']=[x['stable_id'] for x in r['semantic_refs']]
  l.update(status='B21S_BOUNDED_EXISTING_SENSE_RECONCILIATION',sense_scope='PRIOR_BOUNDED_ONLY')
  changed.add(r['stable_id'])
 # Address: original word.json lacked POS; the pinned new syllabus explicitly supplies noun.
 # Preserve historical HOLD claim and old provenance; add new actual bounded content.
 a=addr;l=byrow[1156];r=data[a['membership_id']];lx=data[a['lexeme_id']];rd=data[a['reading_id']]
 pr=prov('/address');k='H03.B21S.V01156';cr=k+'.CLAIM';se=k+'.SENSE'
 bd=a['boundary']+' 大纲仅给词形、读音与词性，定义与例句是项目原创候选。'
 cond=['来源新版大纲名词；旧word.json词性未提供的历史记录保留。','项目原创例句：'+a['example'],'项目原创搭配：'+'；'.join(a['collocations'])]
 assert data[a['prior_claim_id']]['status']=='HOLD'
 data[cr]=dict(kind='Claim',stable_id=cr,owner='H03',status='CANDIDATE',conditions=cond,negative_boundary=bd,provenance=pr,topic_id='H03.CORE.TOPIC',requirement_id='H03.CORE.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement='地址：'+a['gloss'],source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 data[se]=dict(kind='Sense',stable_id=se,owner='H03',status='CANDIDATE',conditions=cond,negative_boundary=bd,provenance=pr,lexeme_ref=ref('Lexeme',lx['stable_id'],'H03'),gloss=a['gloss'],part_of_speech=a['pos'],domain='HSK_CONTEXT_CANDIDATE',claim_refs=[ref('Claim',cr,'H03')])
 lx['status']='CANDIDATE';lx['negative_boundary']=bd;lx['conditions']+=cond;lx['claim_refs'].append(ref('Claim',cr,'H03'));lx['provenance']+=pr
 rd['status']='CANDIDATE';rd['conditions']+=['新版大纲确认同一拼音记法；不构成声学见证。'];rd['claim_refs'].append(ref('Claim',cr,'H03'));rd['provenance']+=pr
 r['semantic_refs'].append(ref('Sense',se,'H03'));r['provenance']+=pr;r['conditions']+=['新版大纲名词标签与原创限定义项，旧来源词性未知不再阻塞该候选。']
 l.update(status='B21S_ADDRESS_BOUNDED_SENSE',sense_scope='PROJECT_AUTHORED_BOUNDED_ONLY',linked_ids=[x['stable_id'] for x in r['semantic_refs']])
 changed.update([lx['stable_id'],rd['stable_id'],r['stable_id']])
 assert len(changed)==880 and all(data[r['stable_id']]==rebind(r) for r in old if r['stable_id'] not in changed)
 assert len(data)==len(old)+2
 assert not any(r['mapping_status']=='CANDIDATE_MAPPED' and r['sense_scope']=='NOT_LINKED' for r in ledger)
 assert collections.Counter(r['mapping_status'] for r in ledger)=={'CANDIDATE_MAPPED':1680,'UNMAPPED':3720}
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21S bounded lexical successor\n\n877 existing-sense reconciliations plus one new bounded address sense; no duplicate lexemes. No professional certification.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
 mp=DEST/'chinese.manifest.json';dump(mp,m);lp=DEST/'coverage-ledger.jsonl';lp.write_text(''.join(js(r)+'\n' for r in ledger))
 cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in m['dependencies']:
  for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   mm=json.loads(f.read_text())
   if (mm['package_id'],mm['version'])==(d['package_id'],d['version']):
    assert sha(f)==d['manifest_sha256'];cat[(mm['package_id'],mm['version'])]=ManifestPin(str(f.relative_to(ROOT)),sha(f))
 im=Importer(ROOT,mode='research',catalog=cat);conns=[]
 try:
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert len(im.packages[('chinese',VER)][3])==len(data)
  assert c.execute("SELECT count(*) FROM record_sourcemembership WHERE section='HSK词汇大纲'").fetchone()==(5400,)
  for e in entries+[addr]:
   l=byrow[e['source']['row']]
   got={x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(e['membership_id'],))}
   assert got==set(l['linked_ids'])
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(e['membership_id'],)).fetchone()==(e['source']['row'],)
   if e is not addr:
    for sr in e['selected']:
     assert c.execute('select gloss,part_of_speech from record_sense where stable_id=?',(sr['id'],)).fetchone()==(sr['gloss'],sr['pos'])
   else:
    assert c.execute('select gloss,part_of_speech from record_sense where stable_id=?',(se,)).fetchone()==(addr['gloss'],addr['pos'])
    assert c.execute('select count(*) from record_claim where stable_id=?',(cr,)).fetchone()==(1,)
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 added=[r for id,r in data.items() if id not in old_ids]
 receipt=dict(status='ACTUAL_B21S_EXISTING_SENSE_RECONCILIATION',pins=PINS,prior_records=len(old),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),added_records=len(added),total_chinese_records=len(data),updated_memberships=878,updated_existing_lexemes=1,updated_existing_readings=1,existing_sense_refs_added=882,new_senses=1,new_unmapped_resolved=0,primary_source_memberships=5400,coverage=dict(collections.Counter(r['mapping_status'] for r in ledger)),coverage_by_level={l:dict(collections.Counter(r['mapping_status'] for r in ledger if r['level']==l)) for l in '123456'},sense_scope_by_level={l:dict(collections.Counter(r['sense_scope'] for r in ledger if r['level']==l and r['mapping_status']=='CANDIDATE_MAPPED')) for l in '123456'},lexemes=sum(r['kind']=='Lexeme' for r in data.values()),senses=sum(r['kind']=='Sense' for r in data.values()),collocation_examples=2,original_examples=1,manifest_sha256=sha(mp),ledger_sha256=sha(lp),candidate_sha256=sha(proj),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21s-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()

