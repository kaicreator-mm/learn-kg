#!/usr/bin/env python3
"""B21M: add bounded original lexical knowledge to existing B21L source memberships."""
import argparse,collections,hashlib,json,pathlib,re,sqlite3,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4]; HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21l'; DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21m'
OLD='0.1.1-hsk-integrated-b21l'; VER='0.1.1-hsk-integrated-b21m'
PINS={'manifest':'484b3205877ee27b5898c79b40e85a203f2c6f2b60790fba877c6910fd4355bd','ledger':'94ee3e79959d9c26f5d1b311ef12d6066061b7ee37596fdc36ef84b8041bd1ee','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','rows':'0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a'}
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
 old_ids={r['stable_id'] for r in old};data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==22540
 inp=HERE/'b21m-lexical-content.tsv'; entries=[]
 for line in inp.read_text().splitlines():
  no,w,pos,gloss,c1,c2,example,limit=line.split('|');no=int(no);s=src[no];l=byrow[no]
  assert s['form']==l['form'] and re.sub(r'[0-9]+$','',s['form'])==w and s['pinyin']==l['pinyin'] and s['pos']==l['pos'] and l['mapping_status'] in ('UNMAPPED','HOLD')
  assert pos[0] in s['pos'],(w,pos,s['pos'])
  assert w in example and all(w in c for c in (c1,c2)),w
  entries.append(dict(row=no,form=w,pos=pos,gloss=gloss,collocations=[c1,c2],example=example,boundary=limit,source=s,membership_id=l['membership_id'],prior_mapping=l['mapping_status']))
 assert len(entries)==142 and len({e['row'] for e in entries})==142
 assert collections.Counter((e['source']['level'],e['prior_mapping']) for e in entries)=={('4','UNMAPPED'):41,('5','UNMAPPED'):40,('6','UNMAPPED'):40,('4','HOLD'):7,('5','HOLD'):11,('6','HOLD'):3}
 assert src[1688]['form']=='熟' and src[1688]['pinyin']=='shú/shóu' and byrow[1688]['mapping_status']=='HOLD'
 proj=HERE/'b21m-content-candidates.json';dump(proj,dict(scope='B21M original bounded candidate senses and examples',source_archive_sha256=PINS['archive'],input_sha256=sha(inp),entries=entries,existing_reading_extension=dict(source=src[1688],membership_id=byrow[1688]["membership_id"],lexeme_id="H03.B12.L.SHU",sense_id="H03.B12.SENSE.SHU",notation="shóu",boundary="口语读音变体，仅限熟练候选义；不覆盖所有熟的义项。")))
 def prov(ptr):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=sha(proj),json_pointer=ptr,source_status='EXACT_SOURCE_ROW_AND_ORIGINAL_BOUNDED_CANDIDATE')]
 boundary='来源行仅支持词形、读音记法及原词性标签；义项、例句与搭配为项目原创限定候选，不证明官方资格、专业核定或全部义项。'
 def record(k,id,o,p,c,b,**kw):return dict(kind=k,stable_id=id,owner=o,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'],r['owner'])
 for o,label in [('H02','词形所需字形身份'),('H03','HSK4–6词义及使用')]:
  t=o+'.B21M.TOPIC';q=o+'.B21M.REQ'
  tr=add(record('Topic',t,o,prov('/scope'),['本批限定范围'],boundary,label=label,depth=1,parent_ref=None))
  add(record('Requirement',q,o,prov('/scope'),['本批限定范围'],boundary,topic_ref=tr,scope=label,source_leads=[PINS['archive']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 def claim(k,o,p,c,b,statement,typ='ORIGINAL_BOUNDED_PROJECT_CONTENT'):
  return add(record('Claim',k,o,p,c,b,topic_id=o+'.B21M.TOPIC',requirement_id=o+'.B21M.REQ',claim_type=typ,statement=statement,source_status='PROJECT_AUTHORED_CANDIDATE_WITH_SYLLABUS_ROW_IDENTITY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 chars={r['character']:ref('HanCharacter',r['stable_id'],'H02') for r in data.values() if r['kind']=='HanCharacter'}
 lemmas={r['lemma'] for r in data.values() if r['kind']=='Lexeme'}
 changed=set()
 for i,e in enumerate(entries):
  w=e['form'];assert e['prior_mapping']=='HOLD' or w not in lemmas;lemmas.add(w)
  p=prov(f'/entries/{i}');b=e['boundary']+' '+boundary
  c=['项目原创例句：'+e['example'],'项目原创候选搭配：'+'；'.join(e['collocations']),f"来源表第{e['row']}行，词性标记：{e['source']['pos']}；仅所列语境。"]
  forms=[]
  for ch in dict.fromkeys(w):
   if ch not in chars:
    assert '\u4e00'<=ch<='\u9fff',ch
    k=f'H02.B21M.U{ord(ch):04X}'; cb='仅字形身份，不推断单字读音、笔顺、等级或字义。'
    cc=claim(k+'.CLAIM','H02',p,[f'词形{w}包含该字。'],cb,f'字形{ch}：Unicode U+{ord(ch):04X}。','HSK_GLYPH_IDENTITY_CANDIDATE')
    chars[ch]=add(record('HanCharacter',k,'H02',p,[f'词形{w}包含该字。'],cb,character=ch,codepoint=f'U+{ord(ch):04X}',script='HAN',claim_refs=[cc]))
   forms.append(chars[ch])
  k=f'H03.B21M.V{e["row"]:05d}'
  cr=claim(k+'.CLAIM','H03',p,c,b,w+'：'+e['gloss'])
  rd=add(record('Reading',k+'.READ','H03',p,['来源表拼音记法，不是声学见证。'],boundary,notation=e['source']['pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='SUPPLIED_SYLLABUS_PINYIN_NOT_ACOUSTIC_WITNESS',claim_refs=[cr]))
  le=add(record('Lexeme',k,'H03',p,c,b,lemma=w,form_refs=forms,reading_refs=[rd],claim_refs=[cr]))
  se=add(record('Sense',k+'.SENSE','H03',p,c,b,lexeme_ref=le,gloss=e['gloss'],part_of_speech=e['pos'],domain='HSK_CONTEXT_CANDIDATE',claim_refs=[cr]))
  mid=e['membership_id'];r=data[mid];assert r['mapping_status']==e['prior_mapping'] and not r['semantic_refs'] and r['ordinal']==e['row']
  r['status']='CANDIDATE';r['mapping_status']='CANDIDATE_MAPPED';r['semantic_refs']=[le,rd,se];r['provenance']+=p;r['conditions']+=['新增项目原创限定义项连接，非来源原文。'];changed.add(mid)
  l=byrow[e['row']];l.update(status='B21M_BOUNDED_SENSE_MAPPING',mapping_status='CANDIDATE_MAPPED',linked_ids=[k,k+'.READ',k+'.SENSE'],exact_form_candidate_ids=[k],reading_match_lexeme_ids=[k],sense_scope='PROJECT_AUTHORED_BOUNDED_ONLY')
 # Existing 熟 identity: source has two readings, add shóu without new lexeme or sense.
 e=byrow[1688];mid=e['membership_id'];r=data[mid]
 assert r['mapping_status']=='HOLD' and not r['semantic_refs']
 lx=data['H03.B12.L.SHU']; se=data['H03.B12.SENSE.SHU']
 assert lx['lemma']=='熟' and se['lexeme_ref']['stable_id']==lx['stable_id']
 assert [data[x['stable_id']]['notation'] for x in lx['reading_refs']]==['shu2']
 p=prov('/existing_reading_extension');k='H03.B21M.V01688'
 cr=claim(k+'.CLAIM','H03',p,['源行同时列shú/shóu；口语读音变体。'],boundary,'熟的源表第二种拼音记法为shóu。','SOURCE_READING_NOTATION_CANDIDATE')
 rd=add(record('Reading',k+'.READ','H03',p,['源表第二种记法；不作为声学见证。'],boundary,notation='shóu',system='HANYU_PINYIN',tone=None,reading_scope='SUPPLIED_SYLLABUS_VARIANT_NOT_ACOUSTIC_WITNESS',claim_refs=[cr]))
 lx['reading_refs'].append(rd);changed.add(lx['stable_id'])
 refs=[ref('Lexeme',lx['stable_id'],'H03'),*lx['reading_refs'],ref('Sense',se['stable_id'],'H03')]
 r.update(status='CANDIDATE',mapping_status='CANDIDATE_MAPPED',semantic_refs=refs)
 r['provenance']+=p;r['conditions']+=['两种源表读音记法均保留，现有熟练限定义项，不证明完整义项。'];changed.add(mid)
 e.update(status='B21M_BOUNDED_READING_EXTENSION',mapping_status='CANDIDATE_MAPPED',linked_ids=[x['stable_id'] for x in refs],sense_scope='PRIOR_BOUNDED_ONLY')
 # Refresh exact raw form candidates in the entire ledger after introducing homographs.
 exact=collections.defaultdict(list)
 for rr in data.values():
  if rr['kind']=='Lexeme':exact[rr['lemma']].append(rr['stable_id'])
 for e in ledger:e['exact_form_candidate_ids']=sorted(exact[e['form']])
 assert all(data[r['stable_id']]==rebind(r) for r in old if r['stable_id'] not in changed)
 assert not any(r['mapping_status']=='HOLD' for r in ledger)
 assert len(changed)==144
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21M bounded lexical successor\n\n142 original bounded senses and one existing reading extension; existing B21L source memberships linked without duplication. No professional certification.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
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
  for e in entries:
   k=f'H03.B21M.V{e["row"]:05d}'
   assert c.execute('select lemma from record_lexeme where stable_id=?',(k,)).fetchone()==(e['form'],)
   assert c.execute('select gloss,part_of_speech from record_sense where stable_id=?',(k+'.SENSE',)).fetchone()==(e['gloss'],e['pos'])
   assert c.execute('select notation from record_reading where stable_id=?',(k+'.READ',)).fetchone()==(e['source']['pinyin'],)
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(e['membership_id'],)).fetchone()==(e['row'],)
   assert c.execute('select count(*) from record_claim where stable_id=?',(k+'.CLAIM',)).fetchone()==(1,)
   got={x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(e['membership_id'],))}
   assert got==set(byrow[e['row']]['linked_ids'])
  e=byrow[1688]
  assert c.execute('select notation from record_reading where stable_id=?',('H03.B21M.V01688.READ',)).fetchone()==('shóu',)
  assert {x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(e['membership_id'],))}==set(e['linked_ids'])
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 added=[r for id,r in data.items() if id not in old_ids]
 receipt=dict(status='ACTUAL_B21M_BOUNDED_LEXICAL_IMPORT',pins=PINS,prior_records=len(old),added_by_kind=dict(collections.Counter(r['kind'] for r in added)),added_records=len(added),total_chinese_records=len(data),updated_memberships=143,updated_existing_lexemes=1,previous_hold_resolved=22,new_unmapped_resolved=121,primary_source_memberships=5400,coverage=dict(collections.Counter(r['mapping_status'] for r in ledger)),coverage_by_level={l:dict(collections.Counter(r['mapping_status'] for r in ledger if r['level']==l)) for l in '123456'},lexemes=sum(r['kind']=='Lexeme' for r in data.values()),senses=sum(r['kind']=='Sense' for r in data.values()),collocation_examples=284,original_examples=142,manifest_sha256=sha(mp),ledger_sha256=sha(lp),candidate_sha256=sha(proj),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21m-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()

