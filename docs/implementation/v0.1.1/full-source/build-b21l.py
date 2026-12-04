#!/usr/bin/env python3
"""B21L: explicit bounded mapping of previously held primary vocabulary rows."""
import argparse,collections,hashlib,importlib.util,json,pathlib,re,sqlite3,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4];HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
spec=importlib.util.spec_from_file_location('b21j',HERE/'build-b21j.py');b21j=importlib.util.module_from_spec(spec);spec.loader.exec_module(b21j)
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21k';DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21l'
OLD='0.1.1-hsk-integrated-b21k';VER='0.1.1-hsk-integrated-b21l'
PINS={'manifest':'5b2842253f8dcdd63f4cf7121383922c67ad7544bc25b319800ea7f743f0f737','ledger':'798ea1e78f620be1221bc42abe370332b731298eed268e93faa32e3e6794a2c1','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','rows':'0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a'}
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
def numeric_variant(old,reason):
 # Existing numbered readings use a trailing r after the tone number for erhua.
 parts=old.split();out=[]
 for p in parts:
  mm=re.fullmatch(r'([a-zü]+)([0-5])(r?)',p)
  assert mm,(old,reason)
  base,t,er=mm.groups();out.append([base,int(t),er])
 if 'SANDHI' in reason:
  assert len(out)>=2 and out[0][0] in ('yi','bu') and out[0][1] in (1,4)
  nxt=out[1][1]
  assert nxt in (1,2,3,4)
  if reason.startswith('BU_'):
   assert out[0][:2]==['bu',4] and nxt==4
   out[0][1]=2
  else:
   assert out[0][:2]==['yi',1]
   out[0][1]=2 if nxt==4 else 4
 else:assert reason=='ERHUA_NOTATION'
 assert any(x[2] for x in out)==('ERHUA' in reason)
 # The comparison checks source notation, not acoustic realization or syllable quality.
 return ''.join(b21j.reading_key(base+str(t))+er for base,t,er in out)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source-archive',type=pathlib.Path,required=True);a=ap.parse_args()
 assert sha(a.source_archive)==PINS['archive'] and sha(BASE/'chinese.manifest.json')==PINS['manifest'] and sha(BASE/'coverage-ledger.jsonl')==PINS['ledger']
 with zipfile.ZipFile(a.source_archive) as z:b=z.read('vocab-memberships.jsonl')
 assert hashlib.sha256(b).hexdigest()==PINS['rows']
 src={x['row']:x for x in map(json.loads,b.splitlines())}
 ledger=list(map(json.loads,(BASE/'coverage-ledger.jsonl').read_text().splitlines()));byrow={r['row']:r for r in ledger}
 m=json.loads((BASE/'chinese.manifest.json').read_text());old=[]
 for f in m['files']:
  assert sha(BASE/f['path'])==f['sha256']
  if f['format']=='JSONL_RECORDS':old+=list(map(json.loads,(BASE/f['path']).read_text().splitlines()))
 data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)==22477
 senses=collections.defaultdict(list)
 for r in data.values():
  if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r)
 inp=HERE/'b21l-mapping-decisions.tsv';entries=[]
 for line in inp.read_text().splitlines():
  no,ids,reason=line.split('|');no=int(no);s=src[no];l=byrow[no]
  assert l['mapping_status']=='HOLD' and all(l[k]==s[k] for k in ('row','form','pinyin','pos','level','pdf_page'))
  # PARTIAL_READING retained as HOLD, not counted as a resolved mapping.
  if reason=='PARTIAL_READING':
   assert no==1688
   continue
  lx=[]
  for id in ids.split(','):
   r=data['H03.'+id];assert r['kind']=='Lexeme' and r['lemma']==(re.sub(r'[0-9]+$','',s['form']) if reason=='NUMBERED' else s['form'])
   rs=[data[x['stable_id']] for x in r['reading_refs']]
   assert senses[r['stable_id']]
   v='SANDHI' in reason or 'ERHUA' in reason
   if v:
    assert len(rs)==1 and numeric_variant(rs[0]['notation'],reason)==b21j.reading_key(s['pinyin']),(no,reason,rs[0]['notation'],s['pinyin'])
    rs_match=rs
   else:
    keys=set(b21j.variants(s['pinyin']));assert None not in keys
    rs_match=[rd for rd in rs if keys & set(b21j.variants(rd['notation']))]
    assert rs_match and keys<=set(k for rd in rs_match for k in b21j.variants(rd['notation'])),(no,s['pinyin'],rs)
   lx.append(dict(lexeme_id=r['stable_id'],readings=[dict(id=rd['stable_id'],notation=rd['notation']) for rd in rs_match],senses=[dict(id=x['stable_id'],pos=x['part_of_speech'],gloss=x['gloss']) for x in sorted(senses[r['stable_id']],key=lambda x:x['stable_id'])]))
  entries.append(dict(row=no,source=s,reason=reason,membership_id=l['membership_id'],selected=lx))
 assert len(entries)==132 and len({e['row'] for e in entries})==132
 assert {e['row'] for e in entries if e['source']['level'] in '123'}=={r['row'] for r in ledger if r['mapping_status']=='HOLD' and r['level'] in '123'}
 proj=HERE/'b21l-mapping-evidence.json';dump(proj,dict(scope='Explicit project candidate mapping of held source rows to bounded existing senses; source sandhi/erhua notation separately retained.',decision_sha256=sha(inp),source_archive_sha256=PINS['archive'],entries=entries,retained_partial_row=1688))
 ph=sha(proj)
 def prov(ptr):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=ptr,source_status='EXACT_SOURCE_ROW_AND_PROJECT_BOUNDED_MAPPING')]
 boundary='仅源行到已有候选词项、限定词义及读音记法的项目映射；不证明源词性体系等价、完整词义、真实发音、官方等级资格或专业核定。'
 def rec(k,id,p,c,b,**kw):return dict(kind=k,stable_id=id,owner='H03',status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'],r['owner'])
 topic='H03.B21L.TOPIC';req='H03.B21L.REQ'
 tr=add(rec('Topic',topic,prov('/scope'),['本批限定范围'],boundary,label='词汇来源映射及拼音记法',depth=1,parent_ref=None))
 add(rec('Requirement',req,prov('/scope'),['本批限定范围'],boundary,topic_ref=tr,scope='HSK1–3 HOLD映射及源记法保留',source_leads=[PINS['archive']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 notes={'NUMBERED':'按源行编号及原词性范围选择对应既有义项，保留编号原字段；不合并另一编号。','MULTI':'本源行允许多个词性或义项，分别连接已有不同词义，未合并词项。','READING_DISAMBIGUATION':'按源行读音及词性选取既有对应义项，不连接其他读音。','MULTIPLE_READINGS':'源行两个读音分别连接同一限定词义的已有读音记录。','BU_SANDHI':'不在四声前的二声变调源记法单独保留，原四声词典记法不覆盖。','YI_SANDHI':'一的变调源记法单独保留，原一声词典记法不覆盖。','ERHUA_NOTATION':'儿化数字记法转换为源表拼音记法，保留原读音记录。','YI_SANDHI_ERHUA':'一的变调及儿化源记法单独保留，不覆盖原读音。'}
 changed=set();new_read=0;new_claim=0
 for i,e in enumerate(entries):
  p=prov(f'/entries/{i}');s=e['source'];reason=e['reason'];note=notes[reason];refs=[];rids=[];k=f'H03.B21L.V{e["row"]:05d}'
  variant='SANDHI' in reason or 'ERHUA' in reason
  if variant:
   cr=add(rec('Claim',k+'.CLAIM',p,[note],boundary,topic_id=topic,requirement_id=req,claim_type='SOURCE_READING_NOTATION_CANDIDATE',statement=f"来源第{e['row']}行记法：{s['form']} {s['pinyin']}；{note}",source_status='EXACT_SOURCE_ROW_AND_PROJECT_BOUNDED_MAPPING',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
   new_claim+=1
  for j,x in enumerate(e['selected']):
   lx=data[x['lexeme_id']];refs.append(ref('Lexeme',lx['stable_id'],'H03'))
   if variant:
    rd=add(rec('Reading',k+f'.READ{j+1}',p,[note],boundary,notation=s['pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='SUPPLIED_SYLLABUS_VARIANT_NOT_ACOUSTIC_WITNESS',claim_refs=[cr]))
    lx['reading_refs'].append(rd);changed.add(lx['stable_id']);refs.append(rd);new_read+=1
   else:refs.extend(ref('Reading',rd['id'],'H03') for rd in x['readings'])
   refs.extend(ref('Sense',se['id'],'H03') for se in x['senses'])
  refs=list({x['stable_id']:x for x in refs}.values())
  mid=e['membership_id'];r=data[mid];assert r['mapping_status']=='HOLD' and r['status']=='HOLD' and not r['semantic_refs'] and r['ordinal']==e['row']
  r.update(status='CANDIDATE',mapping_status='CANDIDATE_MAPPED',semantic_refs=refs)
  r['conditions']=[r['conditions'][0],note,'仅已列限定义项的项目映射，未核定其余义项。']
  r['provenance']+=p;changed.add(mid)
  l=byrow[e['row']];l.update(status='B21L_'+reason,mapping_status='CANDIDATE_MAPPED',linked_ids=[x['stable_id'] for x in refs],sense_scope='PRIOR_BOUNDED_ONLY',reading_match_lexeme_ids=[x['lexeme_id'] for x in e['selected']])
 assert all(data[r['stable_id']]==rebind(r) for r in old if r['stable_id'] not in changed)
 assert not any(r['mapping_status']=='HOLD' for r in ledger if r['level'] in '123')
 DEST.mkdir(exist_ok=True,parents=True);m['version']=VER;m['files']=[]
 for o in m['owners']:
  f=DEST/(o+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==o),key=lambda r:r['stable_id']);f.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=f.name,record_count=len(rs),sha256=sha(f)))
 f=DEST/'README.md';f.write_text('# B21L bounded primary vocabulary mapping\n\nExplicit source row disambiguation; no merge or official/professional qualification.\n');m['files'].append(dict(format='MARKDOWN',path=f.name,record_count=0,sha256=sha(f)))
 mp=DEST/'chinese.manifest.json';dump(mp,m);lp=DEST/'coverage-ledger.jsonl';lp.write_text(''.join(js(r)+'\n' for r in ledger))
 cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in m['dependencies']:
  for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   mm=json.loads(f.read_text())
   if (mm['package_id'],mm['version'])==(d['package_id'],d['version']):
    assert sha(f)==d['manifest_sha256'];cat[(mm['package_id'],mm['version'])]=ManifestPin(str(f.relative_to(ROOT)),d['manifest_sha256'])
 im=Importer(ROOT,mode='research',catalog=cat);conns=[]
 try:
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert c.execute("SELECT count(*) FROM record_sourcemembership WHERE section='HSK词汇大纲'").fetchone()==(5400,)
  for e in entries:
   mid=e['membership_id'];r=byrow[e['row']]
   assert c.execute('select ordinal from record_sourcemembership where stable_id=?',(mid,)).fetchone()==(e['row'],)
   got={x[0] for x in c.execute("select target_id from typed_refs where origin_id=? and field_pointer like '/semantic_refs/%'",(mid,))}
   assert got==set(r['linked_ids']),(mid,got,r['linked_ids'])
   for x in e['selected']:
    assert c.execute('select lemma from record_lexeme where stable_id=?',(x['lexeme_id'],)).fetchone()==(data[x['lexeme_id']]['lemma'],)
    for se in x['senses']:
     assert c.execute('select gloss,part_of_speech from record_sense where stable_id=?',(se['id'],)).fetchone()==(se['gloss'],se['pos'])
  for r in data.values():
   if r['kind']=='Reading' and r['stable_id'].startswith('H03.B21L.'):
    assert c.execute('select notation from record_reading where stable_id=?',(r['stable_id'],)).fetchone()==(r['notation'],)
  for c in conns:assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 receipt=dict(status='ACTUAL_B21L_PRIMARY_HOLD_RECONCILIATION',pins=PINS,prior_records=len(old),added_records=len(data)-len(old),new_readings=new_read,new_claims=new_claim,updated_existing_records=len(changed),updated_memberships=len(entries),resolved_by_reason=dict(collections.Counter(e['reason'] for e in entries)),coverage=dict(collections.Counter(r['mapping_status'] for r in ledger)),coverage_by_level={l:dict(collections.Counter(r['mapping_status'] for r in ledger if r['level']==l)) for l in '123456'},total_chinese_records=len(data),manifest_sha256=sha(mp),ledger_sha256=sha(lp),evidence_sha256=ph,packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,professional_acceptance='NOT_PERFORMED')
 dump(HERE/'b21l-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()

