#!/usr/bin/env python3
"""B21J: full primary vocabulary source ledger and conservative existing lexical links."""
import argparse,collections,hashlib,json,pathlib,re,sqlite3,subprocess,sys,unicodedata as u,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[4];HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b21h';DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b21j'
OLD='0.1.1-hsk-integrated-b21h';VER='0.1.1-hsk-integrated-b21j'
PINS={'archive':'336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f','rows':'0906c293d351f56240be56604b457dec193e5470a2ac4f4042ce200314293b0a','manifest':'85e5a87b5320b6bcf7791cf4a59fdc79db2d091c26a8aca931f07095c8f8212f','pdf':'ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def ref(k,id,owner,package='chinese',version=VER):return dict(kind=k,stable_id=id,owner=owner,package_id=package,version=version)
def rebind(x):
 if isinstance(x,list):return [rebind(v) for v in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
TONE={1:'\u0304',2:'\u0301',3:'\u030c',4:'\u0300'}
def reading_key(s):
 """Compare notation only, not syllable boundaries, sandhi, pronunciation or sense."""
 s=u.normalize('NFC',s.strip().lower()).replace('u:','ü').replace('v','ü')
 if any(ch.isdigit() for ch in s):
  parts=re.split(r"[\s'’\-]+",s)
  if not all(re.fullmatch(r"[a-züê]+[0-5]",p) for p in parts):return None
  out=[]
  for p in parts:
   text,t=p[:-1],int(p[-1]);v=[i for i,ch in enumerate(text) if ch in 'aeiouüê']
   if not v:return None
   if t in TONE:
    i=text.index('a') if 'a' in text else text.index('e') if 'e' in text else text.index('o') if 'ou' in text else v[-1]
    text=text[:i+1]+TONE[t]+text[i+1:]
   out.append(text)
  s=''.join(out)
 else:
  s=re.sub(r"[\s'’\-]+",'',s)
 s=u.normalize('NFD',s)
 if not s or any(ch not in 'abcdefghijklmnopqrstuvwxyz\u0300\u0301\u0304\u030c\u0308\u0302' for ch in s):return None
 return s
def variants(s):return [reading_key(x) for x in s.split('/')]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source-archive',type=pathlib.Path,required=True);a=ap.parse_args()
 assert sha(a.source_archive)==PINS['archive']
 with zipfile.ZipFile(a.source_archive) as z:b=z.read('vocab-memberships.jsonl')
 assert hashlib.sha256(b).hexdigest()==PINS['rows']
 src=[json.loads(x) for x in b.splitlines()];assert len(src)==11000 and [r['row'] for r in src]==list(range(1,11001))
 primary=[r for r in src if r['level'] in ('1','2','3','4','5','6')];assert len(primary)==5400 and len({r['form'] for r in primary})==5362
 assert sha(BASE/'chinese.manifest.json')==PINS['manifest'];m=json.loads((BASE/'chinese.manifest.json').read_text())
 old=[json.loads(s) for f in m['files'] if f['format']=='JSONL_RECORDS' for s in (BASE/f['path']).read_text().splitlines()];assert len(old)==17073
 data={r['stable_id']:rebind(r) for r in old};assert len(data)==len(old)
 lex=collections.defaultdict(list);read={r['stable_id']:r for r in data.values() if r['kind']=='Reading'};senses=collections.defaultdict(list)
 for r in data.values():
  if r['kind']=='Lexeme':lex[r['lemma']].append(r)
  if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r)
 prior={r['ordinal']:r for r in data.values() if r['kind']=='SourceMembership' and r['section']=='HSK词汇大纲'}
 assert len(prior)==300
 DEST.mkdir(exist_ok=True,parents=True)
 proj=DEST/'source-vocabulary-rows.json'
 dump(proj,dict(source_sha256=PINS['pdf'],archive_sha256=PINS['archive'],rows=primary))
 ph=sha(proj)
 boundary='仅登记所提供大纲副本原表及候选词形/读音对照；不证明官方生效资格、词性义项一致、音节划分、实际发音、学习者掌握或再发布许可。'
 def add(r):
  assert r['stable_id'] not in data;data[r['stable_id']]=r
 def rec(k,id,i,conditions,**kw):return dict(kind=k,stable_id=id,owner='H04',status='CANDIDATE',conditions=conditions,negative_boundary=boundary,provenance=[dict(source_path=str(proj.relative_to(ROOT)),source_sha256=ph,json_pointer=f'/rows/{i}',source_status='EXACT_B17_VOCABULARY_SOURCE_ROW')],**kw)
 standard=ref('Standard','H04.B13.STANDARD.HSK','H04');source=ref('Source','H04.B13.SOURCE.SYLLABUS','EVIDENCE','evidence','0.1.1-hsk-task-topic-b13')
 bands={str(l):ref('StandardBand',f'H04.B13.BAND.L{l}' if l<=3 else f'H04.B17A.L{l}.BAND','H04') for l in range(1,7)}
 ledger=[]
 for i,r in enumerate(primary):
  no=r['row'];form=r['form'];ks=variants(r['pinyin']);candidates=sorted(lex.get(form,[]),key=lambda r:r['stable_id']);match=[]
  for lx in candidates:
   for rr in lx['reading_refs']:
    rd=read[rr['stable_id']];rk=variants(rd['notation'])
    if all(k is not None for k in ks+rk) and set(ks)&set(rk):match.append((lx,rd,set(ks)<=set(rk)))
  full=[(lx,rd) for lx,rd,ok in match if ok]
  matched_ids=sorted({lx['stable_id'] for lx,_,_ in match})
  refs=[];mapping='UNMAPPED'
  if no in prior:
   p=prior[no];raw={v['name']:v['value'] for v in p['raw_fields']}
   assert raw=={'level':r['level_label'],'form':form,'pinyin':r['pinyin'],'pos':r['pos']},(no,raw,r)
   status='PRIOR_BOUNDED_SENSE_MAPPING';refs=p['semantic_refs'];mapping=p['mapping_status'];id=p['stable_id']
  else:
   id=f'H04.B21J.V{no:05d}.MEMBER'
   if len(full)==1 and len(matched_ids)==1 and len(candidates)==1 and len(ks)==1:
    lx,rd=full[0];status='UNIQUE_FORM_READING_NOTATION_MATCH';mapping='CANDIDATE_MAPPED';refs=[ref('Lexeme',lx['stable_id'],lx['owner']),ref('Reading',rd['stable_id'],rd['owner'])]
   elif match:
    status='HOLD_MULTIPLE_OR_PARTIAL_READING_MATCH';mapping='HOLD'
   elif candidates:
    status='HOLD_FORM_WITHOUT_READING_MATCH';mapping='HOLD'
   elif re.search(r'[0-9]+$',form) and lex.get(re.sub(r'[0-9]+$','',form)):
    status='HOLD_NUMBERED_SOURCE_FORM';mapping='HOLD'
   else:status='UNMAPPED_NO_EXACT_FORM'
   p=rec('SourceMembership',id,i,['原表词形、读音、词性与等级标签完整保留。','候选映射只连接唯一词形/读音记法；不自动连接义项。'],standard_ref=standard,band_ref=bands[r['level']],source_ref=source,section='HSK词汇大纲',ordinal=no,printed_page=r['pdf_page']-3,raw_fields=[dict(name=k,value=v) for k,v in [('level',r['level_label']),('form',form),('pinyin',r['pinyin']),('pos',r['pos']),('pdf_page',str(r['pdf_page']))]],mapping_status=mapping,semantic_refs=refs)
   if mapping=='HOLD':p['status']='HOLD'
   add(p)
  ledger.append(dict(row=no,level=r['level'],form=form,pinyin=r['pinyin'],pos=r['pos'],pdf_page=r['pdf_page'],membership_id=id,status=status,mapping_status=mapping,exact_form_candidate_ids=[x['stable_id'] for x in candidates],reading_match_lexeme_ids=matched_ids,linked_ids=[x['stable_id'] for x in refs],sense_scope='PRIOR_BOUNDED_ONLY' if status=='PRIOR_BOUNDED_SENSE_MAPPING' else 'NOT_LINKED'))
 assert all(data[r['stable_id']]==rebind(r) for r in old)
 m['version']=VER;m['files']=[]
 for owner in m['owners']:
  fp=DEST/(owner+'.jsonl');rs=sorted((r for r in data.values() if r['owner']==owner),key=lambda x:x['stable_id']);fp.write_text(''.join(js(r)+'\n' for r in rs));m['files'].append(dict(format='JSONL_RECORDS',path=fp.name,record_count=len(rs),sha256=sha(fp)))
 fp=DEST/'README.md';fp.write_text('# B21J primary vocabulary source membership ledger\n\nExact B17 source archive, conservative candidate links; no inferred senses or complete learning coverage.\n');m['files'].append(dict(format='MARKDOWN',path=fp.name,record_count=0,sha256=sha(fp)))
 mp=DEST/'chinese.manifest.json';dump(mp,m);cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
 for d in m['dependencies']:
  for fp in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   dd=json.loads(fp.read_text())
   if (dd['package_id'],dd['version'])==(d['package_id'],d['version']):
    assert sha(fp)==d['manifest_sha256'];cat[(dd['package_id'],dd['version'])]=ManifestPin(str(fp.relative_to(ROOT)),d['manifest_sha256'])
 im=Importer(ROOT,mode='research',catalog=cat);conns=[]
 try:
  run=im.run(('chinese',VER));conns=list(im.connections.values());c=im.connections[('chinese',VER)]
  assert c.execute("SELECT count(*) FROM record_sourcemembership WHERE section='HSK词汇大纲'").fetchone()==(5400,)
  for r in ledger:
   assert c.execute('SELECT ordinal,section FROM record_sourcemembership WHERE stable_id=?',(r['membership_id'],)).fetchone()==(r['row'],'HSK词汇大纲')
   for id in r['linked_ids']:assert c.execute('SELECT kind FROM local_registry WHERE stable_id=?',(id,)).fetchone()[0] in ('Lexeme','Reading','Sense')
  for c in conns:assert c.execute('PRAGMA query_only').fetchone()==(1,) and c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall()
 finally:im.close()
 for c in conns:
  try:c.execute('SELECT 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
 out=DEST/'coverage-ledger.jsonl';out.write_text(''.join(js(x)+'\n' for x in ledger))
 cov=[]
 for l in '123456':
  v=[r for r in ledger if r['level']==l];cov.append(dict(level=l,total=len(v),exact_form_rows=sum(bool(r['exact_form_candidate_ids']) for r in v),statuses=dict(collections.Counter(r['status'] for r in v)),mapping=dict(collections.Counter(r['mapping_status'] for r in v))))
 receipt=dict(status='ACTUAL_B21J_PRIMARY_VOCABULARY_SOURCE_LEDGER',pins=PINS,prior_records=17073,added_records=len(data)-len(old),total_chinese_records=len(data),primary_source_rows=5400,primary_distinct_forms=5362,auxiliary_source_rows=5600,prior_memberships=len(prior),source_projection_sha256=ph,ledger_sha256=sha(out),coverage=cov,status_counts=dict(collections.Counter(r['status'] for r in ledger)),mapping_counts=dict(collections.Counter(r['mapping_status'] for r in ledger)),exact_form_rows=sum(bool(r['exact_form_candidate_ids']) for r in ledger),existing_lexemes=sum(len(x) for x in lex.values()),existing_senses=sum(len(x) for x in senses.values()),manifest_sha256=sha(mp),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='SourceMembership count is not lexical/semantic coverage. New links only unique exact raw form and reading notation (not sense or POS match). Numbered forms and multiple/partial readings are not silently merged. Existing bounded mappings are preserved, not newly professionally certified. No auxiliary level promotion, no new lexical meanings.')
 dump(HERE/'b21j-import-receipt.json',receipt);print(js(receipt))
if __name__=='__main__':
 assert reading_key('dong1 xi5')==reading_key('dōngxi') and reading_key('lü4')==reading_key('lǜ') and reading_key('shui2')!=reading_key('shui3') and reading_key('xian1')==reading_key('xiān') and reading_key('ma0')==reading_key('ma')
 main()
