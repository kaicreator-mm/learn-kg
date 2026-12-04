#!/usr/bin/env python3
"""B21G: close the primary HSK glyph identity and exact source membership gap.
No new schema; no new word meanings, readings, components or qualification inferred.
"""
import argparse,collections,hashlib,json,pathlib,sqlite3,subprocess,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4];HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b20d'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21g'
OLD='0.1.1-hsk-integrated-b20d';VER='0.1.1-hsk-integrated-b21g'
PINS={'manifest':'32eade2e6f4b9bed05c80a2ebcc19f31cbc3f6100567d551a51714785209d1aa','archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','archive_rows':'b6c9bcf0a14f3aac5e6195b6ac18d3589e0f6244c1e5f14fe2680aac032721c8','projection':'7f7c661c7b355c882872cafc611983668fdbd8fdf98879d8a901239b95b750ff','tsv':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5','pdf':'ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'}
PAGES={'read:1':[(356,168),(357,246)],'read:2':[(358,125)],'read:3':[(359,168),(360,284)],'read:4':[(361,168),(362,344),(363,441)],'read:5':[(364,168),(365,344),(366,431)],'read:6':[(367,168),(368,344),(369,413)],'write:1-2':[(377,100)],'write:3':[(378,150)],'write:4':[(379,150)],'write:5':[(380,150)],'write:6':[(381,150)]}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ref(kind,id,owner,package='chinese',version=VER):return dict(kind=kind,stable_id=id,owner=owner,package_id=package,version=version)
def rebind(x):
 if isinstance(x,list):return [rebind(v) for v in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
def main():
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source-archive',type=pathlib.Path);g.add_argument('--memberships',type=pathlib.Path);a=p.parse_args()
 if a.source_archive:
  assert sha(a.source_archive)==PINS['archive']
  with zipfile.ZipFile(a.source_archive) as z:b=z.read('character-memberships.jsonl')
  assert hashlib.sha256(b).hexdigest()==PINS['archive_rows']
  src=[r for r in map(json.loads,b.splitlines()) if r['mode']+':'+r['level'] in PAGES]
 else:
  assert sha(a.memberships)==PINS['tsv'];src=[]
  for line in a.memberships.read_text().splitlines():
   k,cs=line.split('\t');mode,level=k.split(':');assert len(cs)==PAGES[k][-1][1]
   for i,ch in enumerate(cs,1):src.append(dict(form=ch,level=level,mode=mode,pdf_page=next(pg for pg,end in PAGES[k] if i<=end),row=i))
 assert hashlib.sha256(''.join(js(x)+'\n' for x in src).encode()).hexdigest()==PINS['projection']
 assert len(src)==2640 and len({(x['mode'],x['level'],x['row']) for x in src})==2640
 assert collections.Counter(r['mode'] for r in src)=={'read':1940,'write':700}
 readchars={r['form'] for r in src if r['mode']=='read'};writechars={r['form'] for r in src if r['mode']=='write'};assert len(readchars)==1940 and len(writechars)==700 and writechars<=readchars
 if not (BASE/'chinese.manifest.json').exists():subprocess.run([sys.executable,str(HERE/'build-b20d.py')],check=True,stdout=subprocess.DEVNULL)
 assert sha(BASE/'chinese.manifest.json')==PINS['manifest'];manifest=read(BASE/'chinese.manifest.json')
 old=[json.loads(x) for f in manifest['files'] if f['format']=='JSONL_RECORDS' for x in (BASE/f['path']).read_text().splitlines()];assert len(old)==11948
 data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)
 chars={r['character']:ref('HanCharacter',r['stable_id'],r['owner']) for r in data.values() if r['kind']=='HanCharacter'};assert len(chars)==828 and set(chars)<=readchars
 assert not any(r['kind']=='SourceMembership' and any(z['kind']=='HanCharacter' for z in r['semantic_refs']) for r in data.values())
 # Provenance is a reproducible human-readable source projection, not published raw tables.
 DEST.mkdir(parents=True,exist_ok=True)
 proj=DEST/'source-memberships.json';dump(proj,dict(archive_sha256=PINS['archive'],source_pdf_sha256=PINS['pdf'],projection_sha256=PINS['projection'],rows=src))
 def prov(i):return [dict(source_path=str(proj.relative_to(ROOT)),source_sha256=sha(proj),json_pointer=f'/rows/{i}' if i is not None else '/projection_sha256',source_status='EXACT_B17_SOURCE_CHARACTER_MEMBERSHIP_PROJECTION')]
 boundary='仅限所提供新版HSK考试大纲副本的字形身份及原表成员；不推断官方生效资格、个人掌握、单字音义、部件或笔画轨迹。'
 def rec(kind,id,owner,pr,cond,**kw):return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=cond,negative_boundary=boundary,provenance=pr,**kw)
 def add(r):
  assert r['stable_id'] not in data,r['stable_id'];data[r['stable_id']]=r;return ref(r['kind'],r['stable_id'],r['owner'])
 topic='H02.B21G.TOPIC';req='H02.B21G.REQ'
 tr=add(rec('Topic',topic,'H02',prov(None),['HSK主范围实际字形身份缺口。'],label='HSK1–6字形身份与来源成员',depth=1,parent_ref=None))
 add(rec('Requirement',req,'H02',prov(None),['仅补齐原表未登记的字形身份，不重新生成已有记录。'],topic_ref=tr,scope='主范围1940认读字、700书写字；区分源表成员与已掌握',source_leads=[PINS['pdf']],coverage_status='BOUNDED_CANDIDATE_DELTA'))
 standard=ref('Standard','H04.B13.STANDARD.HSK','H04');source=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
 bands={str(l):ref('StandardBand',f'H04.B13.BAND.L{l}' if l<=3 else f'H04.B17A.L{l}.BAND','H04') for l in range(1,7)}
 # Original table combines 1–2 writing membership. Do not split or invent single-level qualification.
 wi=next(i for i,r in enumerate(src) if r['mode']=='write' and r['level']=='1-2')
 bands['1-2']=add(rec('StandardBand','H04.B21G.BAND.WRITE.L1-2','H04',prov(wi),['书写表合并一级和二级；不拆分为独立等级。'],standard_ref=standard,raw_band='1–2级书写表（合并来源分组）',band_scope='SOURCE_TABLE_GROUP_ONLY_NOT_INDEPENDENT_HSK_LEVEL'))
 missing=readchars-set(chars);assert len(missing)==1112
 for i,r in enumerate(src):
  if r['mode']!='read' or r['form'] not in missing:continue
  ch=r['form'];assert ch not in chars;id=f'H02.B21G.U{ord(ch):04X}'
  cc=add(rec('Claim',id+'.CLAIM','H02',prov(i),[f'认读表{r["level"]}级第{r["row"]}行；仅为Unicode字形身份。'],topic_id=topic,requirement_id=req,claim_type='HSK_GLYPH_IDENTITY_CANDIDATE',statement=f'字形{ch}：Unicode U+{ord(ch):04X}。',source_status='SOURCE_FORM_IDENTITY_ONLY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  chars[ch]=add(rec('HanCharacter',id,'H02',prov(i),['原认读表成员的精确Unicode字形身份。'],character=ch,codepoint=f'U+{ord(ch):04X}',script='HAN',claim_refs=[cc]))
 assert set(chars)==readchars
 members=[]
 for i,r in enumerate(src):
  key=f'H04.B21G.{r["mode"].upper()}.L{r["level"]}.R{r["row"]:04d}'
  mem=rec('SourceMembership',key,'H04',prov(i),['保留原表模式、分组、行号和PDF页；不推断单字义项或个人达成。'],standard_ref=standard,band_ref=bands[r['level']],source_ref=source,section=f'HSK汉字大纲/{r["mode"]}/{r["level"]}',ordinal=r['row'],printed_page=None,raw_fields=[dict(name='mode',value=r['mode']),dict(name='level',value=r['level']),dict(name='form',value=r['form']),dict(name='pdf_page',value=str(r['pdf_page']))],mapping_status='CANDIDATE_MAPPED',semantic_refs=[chars[r['form']]])
  add(mem);members.append(mem)
 assert all(data[r['stable_id']]==rebind(r) for r in old)
 manifest['version']=VER;manifest['files']=[]
 for owner in manifest['owners']:
  fp=DEST/(owner+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==owner),key=lambda x:x['stable_id']);fp.write_text(''.join(js(r)+'\n' for r in rs));manifest['files'].append(dict(format='JSONL_RECORDS',path=fp.name,record_count=len(rs),sha256=sha(fp)))
 fp=DEST/'README.md';fp.write_text('# B21G candidate successor\n\nPrimary HSK glyph identity and exact source membership. Rebuild from B20D and pinned B17 archive/projection; no official qualification or new lexical meanings inferred.\n')
 manifest['files'].append(dict(format='MARKDOWN',path=fp.name,record_count=0,sha256=sha(fp)))
 mp=DEST/'chinese.manifest.json';dump(mp,manifest);cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in manifest['dependencies']:
  for fp in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   m=read(fp)
   if (m['package_id'],m['version'])==(d['package_id'],d['version']):
    assert sha(fp)==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(fp.relative_to(ROOT)),sha(fp))
 im=Importer(ROOT,mode='research',catalog=cat);conns=[]
 try:
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert c.execute('SELECT count(*) FROM record_hancharacter').fetchone()==(1940,)
  assert dict(c.execute('SELECT character,stable_id FROM record_hancharacter'))=={g:r['stable_id'] for g,r in chars.items()}
  assert c.execute("SELECT count(*) FROM record_sourcemembership WHERE stable_id LIKE 'H04.B21G.%'").fetchone()==(2640,)
  # Actual importer registry and member table witnesses for every row.
  for m,r in zip(members,src):
   assert c.execute('SELECT section,ordinal FROM record_sourcemembership WHERE stable_id=?',(m['stable_id'],)).fetchone()==(m['section'],r['row'])
   assert c.execute('SELECT kind,status FROM local_registry WHERE stable_id=?',(m['semantic_refs'][0]['stable_id'],)).fetchone()==('HanCharacter','CANDIDATE')
  for q in conns:assert q.execute('PRAGMA query_only').fetchone()==(1,) and q.execute('PRAGMA integrity_check').fetchone()==('ok',) and not q.execute('PRAGMA foreign_key_check').fetchall()
 finally:im.close()
 for q in conns:
  try:q.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 old_ids={r['stable_id'] for r in old};delta=[r for r in data.values() if r['stable_id'] not in old_ids]
 receipt=dict(status='ACTUAL_B21G_PRIMARY_GLYPH_AND_MEMBERSHIP_IMPORT_VERIFIED',pins=PINS,baseline_records=len(old),added_records=len(delta),added_by_kind=dict(collections.Counter(r['kind'] for r in delta)),total_chinese_records=len(data),primary_identity_coverage=1940,read_memberships=1940,write_memberships=700,grouped_write_1_2=100,source_projection_file_sha256=sha(proj),manifest_sha256=sha(mp),delta_sha256=hashlib.sha256(''.join(js(r)+'\n' for r in sorted(delta,key=lambda x:x['stable_id'])).encode()).hexdigest(),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='All new records candidates; primary glyph identity is not glyph meaning, reading, component decomposition, stroke trajectory, official acceptance, or learner performance. No new schema, no auxiliary 7–9 promotion. Exact source PDF page recorded; printed_page left null rather than inferred. Generated full source rows not redistributed.')
 dump(HERE/'b21g-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':main()
