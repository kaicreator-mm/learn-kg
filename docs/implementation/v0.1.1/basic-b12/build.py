"""Build B12: HSK common lexical-gap intake, bounded senses and construction bindings."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4]
D=pathlib.Path(__file__).resolve().parent
B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10'
B11=D.parent/'grammar-b11'/'construction-lexical-map.json'
OUT=ROOT/'knowledge/v0.1.1/chinese-integrated-b12'
V='0.1.1-hsk-integrated-b12'
B10_SHA='eef2f99a6c2d07a9660812fe04883ec53777ede2e28d2178558c17c73a38c6d2'
B11_SHA='ec5d0533eb7fc260f0da24bd132619c2583ed4d75e01c59f9d7d0518b7438906'
WORD_SHA='d0e73deed827ef0e23cc90cf53754e00062721b107d5a70485da24cc2db49162'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def prov(path,pointer,status):
 p=ROOT/path
 return dict(source_path=path,source_sha256=sha(p),json_pointer=pointer,source_status=status)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   need(x['package_id']=='chinese' and x['version']=='0.1.1-hsk-integrated-b10','unexpected base ref')
   return {**x,'version':V}
  return {k:rewrite(v) for k,v in x.items()}
 return x
def main():
 b10m=B10/'chinese.manifest.json';need(sha(b10m)==B10_SHA,'B10 manifest pin')
 b11=json.loads(B11.read_text());need(sha(B11)==B11_SHA,'B11 map pin');need(b11['manifest_sha256']==B10_SHA and len(b11['mappings'])==72,'B11 map identity')
 wordp=D/'word-json-extract.json';need(sha(wordp)==WORD_SHA,'word extract pin')
 word=json.loads(wordp.read_text());need(word['upstream']['sha256']=='d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d' and word['upstream']['record_count']==11094,'word upstream identity')
 rows=word['records'];sel=word['selected']
 def wr(term):
  i=sel[term];r=rows[i];need(r['词语']==term,'word form '+term);return i,r
 # Load and pin the complete B10 snapshot.
 base=[]
 for f in json.loads(b10m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  p=B10/f['path'];need(sha(p)==f['sha256'],'B10 shard '+f['path'])
  rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B10 count '+f['path']);base+=rr
 need(len(base)==6135,'B10 record total')
 base_ids={(r['kind'],r['stable_id']):r for r in base};need(len(base_ids)==len(base),'B10 duplicate IDs')
 out=[rewrite(r) for r in base]
 by={(r['kind'],r['stable_id']):r for r in out}
 chars={r['character']:r for r in out if r['kind']=='HanCharacter'}
 # Exact construction example lookup from B11's source-pinned map.
 cm={m['construction_ref']['stable_id']:m for m in b11['mappings']}
 def ex(cid):
  m=cm[cid];s=m['source'];p=ROOT/s['source_path'];need(p.is_file() and sha(p)==s['source_sha256'],'example source hash '+s['source_path'])
  return m
 def word_prov(i):
  return prov('docs/implementation/v0.1.1/basic-b12/word-json-extract.json','/records/'+str(i),'OWNER_DRIVE_WORD_JSON_EXTRACT_BYTE_IDENTITY_ONLY')
 def example_provs(cids):
  return [dict(source_path=ex(cid)['source']['source_path'],source_sha256=ex(cid)['source']['source_sha256'],json_pointer=ex(cid)['source']['json_pointer'],source_status=ex(cid)['source']['source_status']) for cid in cids]
 def uniq(ps):
  d={}
  for p in ps:d[(p['source_path'],p['json_pointer'])]=p
  return list(d.values())
 # Add only the four missing character identities needed by this high-value batch.
 char_terms={'排':'排','墙':'墙','挂':'挂','熟':'熟','梨':'梨'}
 new_chars={}
 for ch,term in char_terms.items():
  if ch in chars:
   new_chars[ch]=chars[ch]['stable_id'];continue
  i,r=wr(term);cp=f'U+{ord(ch):04X}';key=cp[2:]
  claim_id='H02.B12.CLAIM.CHAR.U'+key;char_id='H02.B12.U'+key
  c=dict(kind='Claim',stable_id=claim_id,owner='H02',status='CANDIDATE',conditions=[f'owner Drive word.json 词项“{term}”中出现字形“{ch}”。'],negative_boundary='只登记Unicode字形身份；不证明官方HSK汉字成员资格、单字认读/书写能力、笔顺、部件或完整字义。',provenance=[word_prov(i)],topic_id='H02.CORE.TOPIC',requirement_id='H02.CORE.REQ',claim_type='HSK_GLYPH_IDENTITY_CANDIDATE',statement=f'词项“{term}”包含字形“{ch}”，Unicode {cp}；仅作字形身份候选。',source_status='OWNER_DRIVE_WORD_JSON_EXTRACT_BYTE_IDENTITY_ONLY',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
  h=dict(kind='HanCharacter',stable_id=char_id,owner='H02',status='CANDIDATE',conditions=[f'在owner Drive word.json词项“{term}”中出现。'],negative_boundary='不声明该字单独的官方成员资格、认读能力、笔顺、部件或独立语义。',provenance=[word_prov(i)],character=ch,codepoint=cp,script='HAN',claim_refs=[ref('Claim','H02',claim_id)])
  out.extend([c,h]);by[('Claim',claim_id)]=c;by[('HanCharacter',char_id)]=h;new_chars[ch]=char_id
 # Resolve character identities after the four candidate glyph records are present.
 chars={r['character']:r for r in out if r['kind']=='HanCharacter'}
 def char_ref(ch):
  need(ch in chars,'missing HanCharacter '+ch);return ref('HanCharacter','H02',chars[ch]['stable_id'])
 # Candidate lexical entries: word.json supplies form/reading/level; the exact project examples bound the POS and sense.
 specs=[
  dict(key='MEI',form='没',reading='mei2',pos='副词',gloss='与动词连用，否定动作发生或完成',domain='HSK_NEGATION',examples=['H04.B02.G29','H04.CORE.G07','H04.CORE.G19'],boundary='仅覆盖所列例句中对动作发生/完成的否定；不代表“没”的所有义项、结构或语用条件。'),
  dict(key='PAI',form='排',reading='pai2',pos='名词',gloss='成行排列的座位或物品中的一行',domain='HSK_POSITIONAL_NOUN',examples=['H04.B02.G02'],boundary='仅覆盖“第三排”中的行/排次名词用法；词表另有级别3动词同形条目，本批不合并该词性。'),
  dict(key='SHICHANG',form='市场',reading='shi4 chang3',pos='名词',gloss='进行商品买卖的场所',domain='HSK_DAILY_LIFE',examples=['H04.B02.G13'],boundary='仅覆盖“去市场买菜”中的场所义；不据此扩展经济学、抽象市场或其他专业义。'),
  dict(key='LI',form='梨',reading='li2',pos='名词',gloss='梨树的果实，可食用的水果',domain='HSK_DAILY_LIFE',examples=['H04.B02.G07'],boundary='仅覆盖“我买了苹果和梨”中的水果名词义；不扩展到植物学、品种分类或其他转义。'),
  dict(key='QIANG',form='墙',reading='qiang2',pos='名词',gloss='用于围护或分隔空间的墙体',domain='HSK_HOME',examples=['H04.B02.G23'],boundary='仅覆盖“墙上挂画”中的实体墙体义；不声明墙体类型或建筑专业知识。'),
  dict(key='GUA',form='挂',reading='gua4',pos='动词',gloss='使物体悬挂在某处；本例句描述其悬挂状态',domain='HSK_DAILY_ACTION',examples=['H04.B02.G23'],boundary='仅覆盖画悬挂在墙上的常用状态/动作语境；不自动扩展到电话、职务、账单等其他义项。'),
  dict(key='DAO',form='道',reading='dao4',pos='量词',gloss='用于题目、问题等的量词',domain='HSK_CLASSROOM',examples=['H04.B02.G30'],boundary='仅覆盖“这道题”中的题目量词；不自动扩展到道路、方法、菜肴等同形义项。'),
  dict(key='SHU',form='熟',reading='shu2',pos='形容词',gloss='对技能或事情掌握得熟练',domain='HSK_LEARNING_ACTION',examples=['H04.CORE.G34'],boundary='仅覆盖“越练越熟”中的熟练义；来源还列shóu变读，本批只为该语境保留shú读音候选。'),
  dict(key='JIZHU',form='记住',reading='ji4 zhu4',pos='动词',gloss='把信息保留在记忆中',domain='HSK_LEARNING_ACTION',examples=['H04.B02.G31'],boundary='按整体词项处理；不拆分“记/住”并推断可任意组合的补语规则。'),
  dict(key='NAZOU',form='拿走',reading='na2 zou3',pos='动词',gloss='拿着某物离开原处',domain='HSK_DAILY_ACTION',examples=['H04.CORE.G32'],boundary='按整体词项处理；不将其拆为任意“拿+走”组合，也不推断所有结果补语许可。'),
  dict(key='SHANGCHE',form='上车',reading='shang4 che1',pos='动词',gloss='登上交通工具',domain='HSK_TRANSPORT',examples=['H04.CORE.G28'],boundary='按整体词项处理；仅覆盖登上交通工具，不推广为所有“上+名词”组合。')
 ]
 # Build each H03 Lexeme/Reading/Sense/Claim group.
 new_lexemes={}
 for x in specs:
  i,r=wr(x['form']);lid='H03.B12.L.'+x['key'];rid=lid+'.READ';sid='H03.B12.SENSE.'+x['key'];cid='H03.B12.CLAIM.'+x['key']
  cids=x['examples'];ev=[ex(cid) for cid in cids];ps=uniq([word_prov(i)]+example_provs(cids))
  rawpos=r['词性'];level=r['级别']
  source_status='OWNER_DRIVE_WORD_JSON_POS_LISTED_CONTEXT_DISAMBIGUATED' if rawpos!='undefined' else 'PROJECT_AUTHORED_EXAMPLE_BOUNDED_CANDIDATE'
  conditions=[f'owner Drive word.json：级别{level}（{r["等级"]}），原始词性字段“{rawpos}”。']+[f'项目HSK例句：{z["example"]}' for z in ev]
  c=dict(kind='Claim',stable_id=cid,owner='H03',status='CANDIDATE',conditions=conditions,negative_boundary=x['boundary']+' 不证明官方HSK成员资格、全义项、自然语料频率或权利。',provenance=ps,topic_id='H03.CORE.TOPIC',requirement_id='H03.CORE.REQ',claim_type='HSK_LEXICAL_SENSE_SUPPLEMENT_CANDIDATE',statement=f'{x["form"]}：根据词表词形/拼音与项目例句，登记“{x["gloss"]}”候选义项；待独立专业复核。',source_status=source_status,locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
  lex=dict(kind='Lexeme',stable_id=lid,owner='H03',status='CANDIDATE',conditions=[f'owner Drive word.json：级别{level}（{r["等级"]}），词形{x["form"]}，原始词性“{rawpos}”。','作为整体词项登记；语义范围由关联的单一候选Sense限定。'],negative_boundary=x['boundary']+' 不声明官方HSK成员资格或完整词汇覆盖。',provenance=[word_prov(i)],lemma=x['form'],form_refs=[char_ref(ch) for ch in dict.fromkeys(x['form'])],reading_refs=[ref('Reading','H03',rid)],claim_refs=[ref('Claim','H03',cid)])
  read=dict(kind='Reading',stable_id=rid,owner='H03',status='CANDIDATE',conditions=[f'来源拼音：{r["拼音"]}。', '数字调值形式仅用于词项索引，不构成声学证据。'],negative_boundary='不构成发音能力、声学质量或官方成员资格证明。',provenance=[word_prov(i)],notation=x['reading'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=[ref('Claim','H03',cid)])
  sense=dict(kind='Sense',stable_id=sid,owner='H03',status='CANDIDATE',conditions=conditions,negative_boundary=x['boundary']+' 不代表其他语境/词性/义项已完成审核。',provenance=ps,lexeme_ref=ref('Lexeme','H03',lid),gloss=x['gloss'],part_of_speech=x['pos'],domain=x['domain'],claim_refs=[ref('Claim','H03',cid)])
  out.extend([c,lex,read,sense]);new_lexemes[x['form']]=dict(lexeme_ref=ref('Lexeme','H03',lid),reading_ref=ref('Reading','H03',rid),sense_ref=ref('Sense','H03',sid),pos=x['pos'],gloss=x['gloss'])
 # Extend the existing 看 lexeme with one distinct, bounded everyday looking sense.
 i,r=wr('看');cid='H03.B12.CLAIM.KAN_LOOKING';sid='H03.B12.SENSE.KAN.LOOKING';cidlist=['H04.B02.G16'];ev=[ex(z) for z in cidlist];ps=uniq([word_prov(i)]+example_provs(cidlist))
 oldkan=by[('Lexeme','H03.CORE.L006')]
 old_readings=[by[('Reading',z['stable_id'])] for z in oldkan['reading_refs']]
 need(any(z['notation']=='kan4' for z in old_readings),'B10 看 kàn reading absent')
 kan_gloss='用眼睛查看、观察；常用于“看一看”'
 c=dict(kind='Claim',stable_id=cid,owner='H03',status='CANDIDATE',conditions=[f'owner Drive word.json：级别{r["级别"]}（{r["等级"]}），读音记录{r["拼音"]}。','项目例句：请你看一看。'],negative_boundary='仅补充一般察看/观察的常用候选义；与阅读文字材料、观看电视节目/影片两个既有义项分开，仍需专业审核。',provenance=ps,topic_id='H03.CORE.TOPIC',requirement_id='H03.CORE.REQ',claim_type='HSK_LEXICAL_SENSE_SUPPLEMENT_CANDIDATE',statement=f'看：补充独立候选义项“{kan_gloss}”，保留阅读义与媒介观看义。',source_status='PROJECT_AUTHORED_EXAMPLE_BOUNDED_CANDIDATE',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
 s=dict(kind='Sense',stable_id=sid,owner='H03',status='CANDIDATE',conditions=['项目HSK例句：请你看一看。','词表kàn（级别1）与既有看字词项对应；本义项只覆盖一般察看语境。'],negative_boundary='不将看一看自动等同于阅读、看电视或看电影；不据一个例句推断所有宾语和语体。',provenance=ps,lexeme_ref=ref('Lexeme','H03','H03.CORE.L006'),gloss=kan_gloss,part_of_speech='动词',domain='HSK_VISUAL_LOOKING',claim_refs=[ref('Claim','H03',cid)])
 out.extend([c,s])
 # Build B12's construction map: rebind B11, resolve 12 common lexical gaps and the two 看一看 occurrences.
 cmap=rewrite(b11);cmap['version']=V;cmap['manifest_sha256']='PENDING_B12_MANIFEST';cmap['status']='CANDIDATE_OWNER_RESEARCH_SIDECAR'
 cm={m['construction_ref']['stable_id']:m for m in cmap['mappings']}
 add_specs=[
  ('H04.B02.G29','没'),('H04.CORE.G07','没'),('H04.CORE.G19','没'),
  ('H04.B02.G02','排'),('H04.B02.G13','市场'),('H04.B02.G07','梨'),('H04.B02.G23','墙'),('H04.B02.G23','挂'),
  ('H04.B02.G30','道'),('H04.CORE.G34','熟'),('H04.B02.G31','记住'),
  ('H04.CORE.G32','拿走'),('H04.CORE.G28','上车')
 ]
 for cid,form in add_specs:
  m=cm[cid];hits=[z for z in m['unmapped_spans'] if z['surface']==form]
  need(len(hits)==1,'expected one exact gap '+cid+'/'+form)
  gap=hits[0];entry=new_lexemes[form]
  m['lexical_occurrences'].append(dict(surface=form,span=gap['span'],match_mode='EXACT',lexeme_ref=entry['lexeme_ref'],sense_ref=entry['sense_ref'],part_of_speech=entry['pos'],sense_gloss=entry['gloss'],resolution='PROJECT_EXAMPLE_BOUNDED_SENSE_CANDIDATE'))
  m['unmapped_spans'].remove(gap)
 # Resolve the two ambiguous 看 tokens using the newly distinct general-looking sense.
 m=cm['H04.B02.G16'];need(len(m['ambiguous_spans'])==2,'expected two 看一看 ambiguities')
 for a in m['ambiguous_spans']:
  need(a['surface']=='看','unexpected ambiguous token')
  m['lexical_occurrences'].append(dict(surface='看',span=a['span'],match_mode='EXACT_REDOUPLICATED_BASE',lexeme_ref=ref('Lexeme','H03','H03.CORE.L006'),sense_ref=ref('Sense','H03',sid),part_of_speech='动词',sense_gloss=kan_gloss,resolution='PROJECT_EXAMPLE_BOUNDED_SENSE_CANDIDATE'))
 m['ambiguous_spans']=[]
 for m in cmap['mappings']:m['lexical_occurrences'].sort(key=lambda z:z['span'][0] if 'span' in z else z['span_parts'][0][0])
 # Build the new immutable package snapshot.
 ids={(r['kind'],r['stable_id']):r for r in out};need(len(ids)==len(out),'duplicate B12 record IDs')
 for r in out:
  def walk(v):
   if isinstance(v,dict):
    if set(v)=={'package_id','version','kind','owner','stable_id'}:
     need(v['package_id']=='chinese' and v['version']==V and (v['kind'],v['stable_id']) in ids,'dangling B12 ref '+v['stable_id'])
     t=ids[(v['kind'],v['stable_id'])];need(t['owner']==v['owner'],'B12 ref owner '+v['stable_id'])
    else:
     for q in v.values():walk(q)
   elif isinstance(v,list):
    for q in v:walk(q)
  walk(r)
 OUT.mkdir(parents=True,exist_ok=True)
 by_owner={o:[] for o in ('H02','H03','H04')}
 for r in out:by_owner[r['owner']].append(r)
 files=[]
 for owner in ('H02','H03','H04'):
  p=OUT/(owner+'.jsonl');p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in by_owner[owner]))
  files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(by_owner[owner]),sha256=sha(p)))
 package_readme='# Chinese HSK integrated candidate B12\n\nHSK-only successor snapshot to B10. Adds eleven context-bounded common lexical entries, a separate general-looking sense for 看, and four missing HanCharacter identities. All additions remain CANDIDATE; official HSK membership and rights remain HOLD. The package preserves all B10 records with typed refs rebound to this snapshot. No other subject or common-learning package is included.\n'
 rp=OUT/'README.md';rp.write_text(package_readme);files.append(dict(path='README.md',format='MARKDOWN',record_count=0,sha256=sha(rp)))
 manifest=dict(package_id='chinese',version=V,schema_version='learn-kg-canonical-candidate-1',status='CANDIDATE',rights='HOLD',owners=['H02','H03','H04'],dependencies=[],qualification_receipt_refs=[],files=files)
 mp=OUT/'chinese.manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n');manifest_sha=sha(mp)
 cmap['manifest_sha256']=manifest_sha
 residual=[dict(construction_id=m['construction_ref']['stable_id'],surface=z['surface'],reason=z['reason']) for m in cmap['mappings'] for z in m['unmapped_spans']]
 dispositions=dict(status='B12_GAP_DISPOSITION_CANDIDATE',added_lexemes=list(new_lexemes),added_existing_lexeme_senses=['看：一般察看/观察'],added_han_character_identities=sorted(new_chars),deferred=word['deferred'],residual_unmapped=residual,proper_names_excluded=['小李','小林','小王','北京'],negative_boundary='候选关联只证明项目原有例句中的实际词项和所选义项，不证明任意构式槽位可替换性、官方HSK成员资格或学习者掌握。')
 (D/'gap-disposition.json').write_text(json.dumps(dispositions,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 counts=collections.Counter(r['kind'] for r in out);coverage=cmap['coverage'] if 'coverage' in cmap else {}
 coverage=dict(total_constructions=len(cmap['mappings']),b02_constructions=sum(x['construction_ref']['stable_id'].startswith('H04.B02.') for x in cmap['mappings']),core_constructions=sum(x['construction_ref']['stable_id'].startswith('H04.CORE.') for x in cmap['mappings']),lexical_occurrences=sum(len(x['lexical_occurrences']) for x in cmap['mappings']),unmapped_spans=sum(len(x['unmapped_spans']) for x in cmap['mappings']),ambiguous_spans=sum(len(x['ambiguous_spans']) for x in cmap['mappings']))
 cmap['coverage']=coverage
 cmap['typed_refs_resolved']=coverage['lexical_occurrences']
 (D/'construction-lexical-map.json').write_text(json.dumps(cmap,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 result=dict(status='B12_BUILT_CANDIDATE',base_manifest_sha256=B10_SHA,manifest_sha256=manifest_sha,base_records=len(base),output_records=len(out),added_records=len(out)-len(base),counts=dict(counts),typed_refs=sum(1 for r in out for _ in typed_refs(r)),new_lexemes=len(new_lexemes),new_senses=len(specs)+1,new_readings=len(specs),new_han_characters=len(new_chars),construction_coverage=coverage,source_files_hash_verified=len({(p['source_path'],p['source_sha256']) for r in out for p in r.get('provenance',[])}),word_extract_sha256=WORD_SHA,b11_map_sha256=B11_SHA,package_files=files)
 (D/'build-results.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
def typed_refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from typed_refs(v)
 elif isinstance(x,list):
  for v in x:yield from typed_refs(v)
if __name__=='__main__':main()
