"""Visual glyph rows in six actually inspected copybook pages. Pinyin labels corroborated by text layer."""
import json,pathlib,hashlib,collections,re,sqlite3,unicodedata
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('r5-l2-copybook.pdf')=='20fcf24f7dad702573596b74def68b4ab69a3b84418671a69e1f675b149850f5'
assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
doc=pymupdf.open('r5-l2-copybook.pdf');assert len(doc)==41
manifest=json.load(open('reconstructed-parent/chinese.manifest.json'));by={}
for f in manifest['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in p.open():
   r=json.loads(l);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
glyphs=collections.defaultdict(list);mems=collections.defaultdict(list)
for r in by.values():
 if r['kind']=='HanCharacter':glyphs[r['character']].append(r)
 if r['kind']=='SourceMembership' and r.get('section','').startswith('HSK汉字大纲/'):
  fields={f['name']:f['value'] for f in r['raw_fields']};mems[fields['form']].append(r)
# Physical practice-row indices include continuation rows; no duplicated glyph counted as new identity.
observations={
1:[('啊','a'),('爱','ài'),('好','hào'),('白','bái'),('色','sè'),('班','bān'),('帮','bāng'),('帮','bāng'),('忙','máng')],
2:[('包','bāo'),('本','běn'),('子','zi'),('比','bǐ'),('笔','bǐ'),('别','bié'),('不','bù'),('错','cuò'),None],
3:[('不','bù'),('好','hǎo'),('意','yì'),None,('思','sī'),('长','cháng'),('车','chē'),('站','zhàn'),('出','chū')],
4:[('国','guó'),('出','chū'),('门','mén'),('出','chū'),('去','qù'),('床','chuáng'),('词','cí'),('次','cì'),('从','cóng')],
5:[('从','cóng'),('小','xiǎo'),('错','cuò'),None,('打','dǎ'),('打','dǎ'),('车','chē'),('打','dǎ'),('开','kāi')],
41:[('球','qiú'),('最','zuì'),None,('左','zuǒ'),('左','zuǒ'),('边','biān')]}
rows=[];continuations=[]
for page,obs in observations.items():
 text=unicodedata.normalize('NFC',doc[page-1].get_text())
 assert page==41 or f'{page}/41' in text
 for i,pair in enumerate(obs,1):
  if pair is None:
   continuations.append({'page':page,'physical_row':i,'previous_glyph':obs[i-2][0],'kind':'TRACING_CONTINUATION_NO_NEW_GLYPH'});continue
  char,pin=pair;assert pin in text,(page,pin)
  candidates=glyphs[char];assert len(candidates)==1,(char,len(candidates))
  g=candidates[0];assert g['codepoint']==f'U+{ord(char):04X}'
  mrefs=[]
  for m in mems[char]:
   assert any(a['stable_id']==g['stable_id'] for a in m['semantic_refs'])
   mrefs.append({'member_id':m['stable_id'],'section':m['section'],'status':m['status']})
  rows.append({'page':page,'physical_row':i,'glyph':char,'pinyin_source_label':pin,'character_id':g['stable_id'],'codepoint':g['codepoint'],'syllabus_memberships':mrefs,'evidence':'DIRECT_VISUAL_ROW_HEAD_AND_TEXT_LAYER_LABEL','status':'CANDIDATE_SOURCE_WITNESS'})
assert len(rows)==47 and len(continuations)==4
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table glyph(id text primary key,character text unique);create table row(page int,n int,glyph_id text references glyph(id),pinyin text,primary key(page,n));')
db.executemany('insert into glyph values(?,?)',sorted({(r['character_id'],r['glyph']) for r in rows}))
db.executemany('insert into row values(?,?,?,?)',[(r['page'],r['physical_row'],r['character_id'],r['pinyin_source_label']) for r in rows])
assert db.execute('select count(*) from row').fetchone()==(47,) and not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
distinct=db.execute('select count(*) from glyph').fetchone()[0];db.close()
out={'task':'R5-L2-GAP','status':'ACTUAL_COPYBOOK_VISUAL_GLYPH_SLICE','source':{'drive_path':'learn-kg/HSK3.0/HSK-2/新hsk2字帖.pdf','sha256':sha('r5-l2-copybook.pdf'),'actual_pages':41,'visually_read_pages':list(observations)},'counts':{'actual_pages':41,'visually_read_pages':6,'remaining_pages':35,'glyph_rows':47,'continuation_rows':4,'distinct_glyphs':distinct,'exact_character_refs':47,'new_canonical_records':0},'records':rows,'continuations':continuations,'methodology':'M09.5: 拼音文本层与视觉字形双证据，逐行保留多音字标签和重复书写行；同一Unicode字形复用，认读、书写成员仅按现有考纲身份关联，不自动赋予认写资格。','limitations':['只读取6页行首及拼音，未核完整笔画序列；35页尚待视觉读取。','字帖单行并不表示独立词义、标准发音或二级全部汉字，未授予独立资格。','原件仅临时读取，未上传GitHub。']}
P('r5-l2-copybook-slice01.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
