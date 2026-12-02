"""Build B10 as a full successor snapshot with two common HSK senses and a held word-list item."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4];B08=ROOT/'knowledge/v0.1.1/chinese-integrated-b08';OUT=ROOT/'knowledge/v0.1.1/chinese-integrated-b10';D=pathlib.Path(__file__).resolve().parent;V='0.1.1-hsk-integrated-b10';B08_SHA='d1eb1e928428f37c94ed3ea69a3913387ce93f6bc77b8ed455cbac847830430b'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def prov(path,pointer,status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW'):
 q=ROOT/path;return dict(source_path=path,source_sha256=sha(q),json_pointer=pointer,source_status=status)
def main():
 mpath=B08/'chinese.manifest.json';need(sha(mpath)==B08_SHA,'B08 manifest pin');old=[]
 for f in json.loads(mpath.read_text())['files']:
  q=B08/f['path'];need(sha(q)==f['sha256'],'B08 shard hash');rows=list(map(json.loads,q.read_text().splitlines()));need(len(rows)==f['record_count'],'B08 shard count');old+=rows
 need(len(old)==6126,'B08 total');ids={(r['kind'],r['stable_id']):r for r in old};need(len(ids)==len(old),'duplicate B08 ID')
 def rewrite(x):
  if isinstance(x,list):return [rewrite(v) for v in x]
  if isinstance(x,dict):
   if set(x)=={'package_id','version','kind','owner','stable_id'}:
    need(x['package_id']=='chinese' and x['version']=='0.1.1-hsk-integrated-b08','unexpected external ref');return {**x,'version':V}
   return {k:rewrite(v) for k,v in x.items()}
  return x
 out=[rewrite(x) for x in old];by={(r['kind'],r['stable_id']):r for r in out};
 need(('Lexeme','H03.B03.L0298') in by and ('Lexeme','H03.CORE.L006') in by,'target lexemes')
 inputs=D/'candidate-inputs.json';word=D/'word-json-extract.json';need(sha(inputs)=='a4a0d214e221df1c0f56500977e50b4490ef010f68b8a9dc9af5775896061be3','candidate inputs pin');need(sha(word)=='ea9dd028daa165669e4a90cd09c912391c7cadbc916b56a4d718e0132d4bf149','word extract pin')
 input_obj=json.loads(inputs.read_text());rows=input_obj['source_examples'];
 def find_example(text):
  for x in rows:
   if x['example']==text:return x
  raise ValueError('missing exact example '+text)
 # H02: record only the codepoint identity of 址 as seen in the HSK level-4 word 地址; no membership claim.
 h02_claim=dict(kind='Claim',stable_id='H02.B10.CLAIM.ZHI',owner='H02',status='CANDIDATE',conditions=['只证明该字形出现在 owner Drive word.json 的 HSK level-4 词项“地址”中。'],negative_boundary='不证明址单字单独列入任何官方汉字等级、认写资格、笔顺或部件规范。',provenance=[prov('docs/implementation/v0.1.1/basic-b10/word-json-extract.json','/record','OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY')],topic_id='H02.CORE.TOPIC',requirement_id='H02.CORE.REQ',claim_type='HSK_GLYPH_IDENTITY_CANDIDATE',statement='地址词项中的字形址对应 Unicode U+5740；仅登记字形身份。',source_status='OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 zhi=dict(kind='HanCharacter',stable_id='H02.B10.U5740',owner='H02',status='CANDIDATE',conditions=['在 word.json level-4 词项“地址”中出现。'],negative_boundary='不声明该字单独的官方成员资格、认读能力或笔顺/部件知识。',provenance=[prov('docs/implementation/v0.1.1/basic-b10/word-json-extract.json','/record','OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY')],character='址',codepoint='U+5740',script='HAN',claim_refs=[ref('Claim','H02','H02.B10.CLAIM.ZHI')])
 out += [h02_claim,zhi]
 # H03: add distinct, bounded senses to existing lexemes, retaining their original posture/reading senses.
 sense_specs=[
  dict(id='H03.B10.SENSE.ZUO.TRANSPORT',lexeme='H03.B03.L0298',form='坐',gloss='乘坐交通工具出行',pos='动词',domain='HSK_TRANSPORT_USE',input_index=0,examples=['我坐地铁上班。','下雨的话，我们坐车。','我们坐车或者走路都可以。','我平时坐公交车上班。','我选择坐地铁。'],boundary='仅覆盖乘坐交通工具的用法；与坐姿义项分开，不自动推广到未见的交通方式。'),
  dict(id='H03.B10.SENSE.KAN.VIEWING',lexeme='H03.CORE.L006',form='看',gloss='用视觉观看电视节目或影片等内容',pos='动词',domain='HSK_MEDIA_VIEWING',input_index=1,examples=['我晚上看电视。','我们去看电影。','她和男朋友去看电影。'],boundary='仅覆盖观看电视节目/影片的常用语境；与阅读文字材料的既有义项分开，不合并义项。')]
 for x in sense_specs:
  claim_id=x['id']+'.CLAIM';idx=x['input_index'];ip='/new_senses/'+str(idx);c=dict(kind='Claim',stable_id=claim_id,owner='H03',status='CANDIDATE',conditions=['限定于本次来源例句及所述常用语境。'],negative_boundary=x['boundary'],provenance=[prov('docs/implementation/v0.1.1/basic-b10/candidate-inputs.json',ip)],topic_id='H03.CORE.TOPIC',requirement_id='H03.CORE.REQ',claim_type='HSK_LEXICAL_SENSE_SUPPLEMENT_CANDIDATE',statement=f"{x['form']}：补充独立词义“{x['gloss']}”，保留原有义项。",source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
  examples=[find_example(t) for t in x['examples']]
  ps=[]
  for e in examples:ps.append(dict(source_path=e['source_path'],source_sha256=e['source_sha256'],json_pointer=e['json_pointer'],source_status=e['source_status']))
  ps.append(prov('docs/implementation/v0.1.1/basic-b10/candidate-inputs.json',ip))
  s=dict(kind='Sense',stable_id=x['id'],owner='H03',status='CANDIDATE',conditions=['原创例句：'+t for t in x['examples']],negative_boundary=x['boundary'],provenance=list({(p['source_path'],p['json_pointer']):p for p in ps}.values()),lexeme_ref=ref('Lexeme','H03',x['lexeme']),gloss=x['gloss'],part_of_speech=x['pos'],domain=x['domain'],claim_refs=[ref('Claim','H03',claim_id)])
  out.extend([c,s])
 # Address: preserve exact level and pinyin from Drive word.json; POS is undefined, so keep the Lexeme/Reading held with no Sense.
 word_obj=json.loads(word.read_text());record=word_obj['record'];need(record=={'序号':'185','拼音':'dìzhǐ','等级':'中等','级别':4,'词性':'undefined','词语':'地址'},'address word record')
 address_claim=dict(kind='Claim',stable_id='H03.B10.CLAIM.ADDRESS',owner='H03',status='HOLD',conditions=['word.json 给出 HSK level 4 词形和拼音；B04 例句展示使用语境。'],negative_boundary='原词表词性字段为 undefined；未确认词性和义项前，不作为可学习 Sense 或搭配关系端点。',provenance=[prov('docs/implementation/v0.1.1/basic-b10/word-json-extract.json','/record','OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY'),prov('docs/implementation/v0.1.1/basic-b04/lexicon.json','/21')],topic_id='H03.CORE.TOPIC',requirement_id='H03.CORE.REQ',claim_type='HSK_LEXEME_INTAKE_POS_HOLD',statement='地址：登记 level-4 词形和拼音 dìzhǐ；因来源词性未提供，暂不创建 Sense。',source_status='OWNER_DRIVE_WORD_JSON_POS_UNSPECIFIED',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 address_lex=dict(kind='Lexeme',stable_id='H03.B10.L.ADDRESS',owner='H03',status='HOLD',conditions=['word.json：HSK level 4，词形地址，原始拼音 dìzhǐ。','B04 原创例句：请告诉我地址。'],negative_boundary='POS 未提供，当前仅作词项/读音候选，不创建语义 Sense 或正式搭配关系。',provenance=[prov('docs/implementation/v0.1.1/basic-b10/word-json-extract.json','/record','OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY'),prov('docs/implementation/v0.1.1/basic-b04/lexicon.json','/21')],lemma='地址',form_refs=[ref('HanCharacter','H02','H02.B08.U5730'),ref('HanCharacter','H02','H02.B10.U5740')],reading_refs=[ref('Reading','H03','H03.B10.L.ADDRESS.READ')],claim_refs=[ref('Claim','H03','H03.B10.CLAIM.ADDRESS')])
 address_read=dict(kind='Reading',stable_id='H03.B10.L.ADDRESS.READ',owner='H03',status='HOLD',conditions=['原始拼音：dìzhǐ；转换为数字调值记法 di4 zhi3。'],negative_boundary='仅为词表拼音转写，不构成声学证据或官方成员资格。',provenance=[prov('docs/implementation/v0.1.1/basic-b10/word-json-extract.json','/record','OWNER_DRIVE_SOURCE_BYTE_IDENTITY_ONLY')],notation='di4 zhi3',system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=[ref('Claim','H03','H03.B10.CLAIM.ADDRESS')])
 out.extend([address_claim,address_lex,address_read])
 # Validate no collisions and all refs stay in the new snapshot.
 ids2={(r['kind'],r['stable_id']):r for r in out};need(len(ids2)==len(out),'duplicate output IDs')
 for r in out:
  def walk(v):
   if isinstance(v,dict):
    if set(v)=={'package_id','version','kind','owner','stable_id'}:
     need(v['package_id']=='chinese' and v['version']==V and (v['kind'],v['stable_id']) in ids2,'dangling '+str(v))
    else:
     for z in v.values():walk(z)
   elif isinstance(v,list):
    for z in v:walk(z)
  walk(r)
 byowner=collections.defaultdict(list)
 for r in out:byowner[r['owner']].append(r)
 OUT.mkdir(parents=True,exist_ok=True);files=[]
 for owner,rs in sorted(byowner.items()):
  q=OUT/(owner+'.jsonl');q.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in sorted(rs,key=lambda x:x['stable_id'])),encoding='utf-8');files.append(dict(path=q.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(q)))
 readme_text='''# B10 — common HSK sense gaps and lexical intake\n\nB08 successor snapshot with two new bounded senses: 坐=乘坐交通工具、看=观看电视节目/影片；existing posture/read-text senses remain separate. Add 址 glyph identity and 地址 lexeme/reading from owner Drive word.json level 4. word.json source POS is undefined, so 地址 Lexeme/Reading/Claim remain HOLD and no Sense is created. `打电话`, `睡觉`, `上班`, `开车` are already whole Lexemes; do not split their internal characters into relations. HSK only. No official membership or rights promotion.\n''';(D/'README.md').write_text(readme_text,encoding='utf-8');readme=OUT/'README.md';readme.write_text(readme_text,encoding='utf-8');files.append(dict(path='README.md',format='MARKDOWN',record_count=0,sha256=sha(readme)))
 meta=dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=V,status='CANDIDATE',rights='HOLD',owners=sorted(byowner),dependencies=[],files=files,qualification_receipt_refs=[]);mp=OUT/'chinese.manifest.json';mp.write_text(json.dumps(meta,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 counts=collections.Counter(r['kind'] for r in out);summary=dict(status='B10_BUILT_CANDIDATE',base_manifest_sha256=B08_SHA,input_records=len(old),output_records=len(out),added_records=len(out)-len(old),counts=dict(counts),new_senses=[x['id'] for x in sense_specs],new_lexeme='H03.B10.L.ADDRESS',new_han_character='H02.B10.U5740',address_sense_created=False,address_hold_reason='word.json POS undefined',manifest_sha256=sha(mp),files=files,source_hashes={'candidate-inputs.json':sha(inputs),'word-json-extract.json':sha(word)})
 (D/'build-results.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
