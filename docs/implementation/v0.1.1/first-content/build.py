"""First authored HSK lexical candidate batch. Project original, selected by local source forms, no official qualification."""
import pathlib,json,hashlib,collections,unicodedata,sys
P=pathlib.Path
ROOT=P(__file__).resolve().parents[4]
D=ROOT/'docs/implementation/v0.1.1/first-content'
OUT=ROOT/'knowledge/v0.1.1/chinese-basic-b01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def norm(s):return unicodedata.normalize('NFC',s).strip()
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--word',type=P,required=True);p.add_argument('--stage',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args()
 assert sha(a.word)=='d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d'
 old=a.stage/'LexicalRecord.candidate.jsonl';m=json.loads((a.stage/'manifest.json').read_text());assert sha(a.stage/'manifest.json')=='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668' and sha(old)==m['private_outputs'][old.name]['sha256']
 w=json.loads(a.word.read_text());sources=collections.defaultdict(list)
 for i,x in enumerate(w):sources[norm(x['词语'])].append((i,x))
 oldforms=collections.defaultdict(list)
 for l in old.open():
  x=json.loads(l);raw=x['raw_rdf']['properties'];oldforms[norm(raw['urn:learn-kg:schema:headwordRaw'][0]['value'])].append(x['provenance']['row_number_one_based'])
 prior=ROOT/'knowledge/v0.1.0/chinese-core-semantics-v03/H03.jsonl';assert sha(prior)=='ab40e070b0d7e676751399a4b682e2ba205da0a7b654bcb56c76777d027d9cee'
 prior_forms={r['lemma'] for r in map(json.loads,prior.open()) if r['kind']=='Lexeme'}
 author=D/'lexicon.json';rows=json.loads(author.read_text());h=sha(author);pkg='chinese';ver='0.1.1-hsk-basic-b01';out=collections.defaultdict(list);loc=[];skipped=[]
 def ref(kind,owner,id):return dict(package_id=pkg,version=ver,kind=kind,owner=owner,stable_id=id)
 def base(kind,owner,id,idx,conditions,negative):
  return dict(kind=kind,owner=owner,stable_id=id,status='CANDIDATE',conditions=conditions,negative_boundary=negative,provenance=[dict(source_path=author.relative_to(ROOT).as_posix(),source_sha256=h,json_pointer='/'+str(idx),source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')])
 def add(r):out[r['owner']].append(r)
 for owner,scope in [('H02','仅本批实际汉字字形和Unicode码点'),('H03','本批原创限定语境词义、词性及词汇读音')]:
  t=owner+'.B01.TOPIC';q=owner+'.B01.REQ';b=base('Topic',owner,t,0,['有限批次'], '非全部HSK范围');add(dict(b,label=scope,depth=1,parent_ref=None));add(dict(base('Requirement',owner,q,0,['有限批次'],'非全部HSK范围'),topic_ref=ref('Topic',owner,t),scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION'))
 chars={};seen=set();lexemes={}
 for i,x in enumerate(rows):
  f=x['form'];key=(f,x['reading']);assert key not in seen;seen.add(key)
  if f in prior_forms:skipped.append(dict(form=f,reason='PRIOR_CORE_RETAINED'));continue
  candidates=[(j,r) for j,r in sources[f] if r['级别'] in (1,2,3)]
  if not candidates:skipped.append(dict(form=f,reason='NO_LOCAL_LEVEL1_3_FORM_CANDIDATE'));continue
  id='H03.B01.L'+hashlib.sha256((f+'|'+x['reading']).encode()).hexdigest()[:16];cl=id+'.CLAIM';cnd=['示例：'+x['example'],'本义项限定于所述常用语境'];neg=x['boundary']+'；不据此声称官方HSK成员、全部义项或声学能力。'
  claim=base('Claim','H03',cl,i,cnd,neg);add(dict(claim,topic_id='H03.B01.TOPIC',requirement_id='H03.B01.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=f+'：'+x['gloss'],source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  formrefs=[]
  for ch in f:
   assert '\u4e00'<=ch<='\u9fff'
   cid='H02.B01.U%04X'%ord(ch)
   if ch not in chars:
    cc=cid+'.CLAIM';add(dict(base('Claim','H02',cc,i,['原文词形中的单一Unicode汉字'],'不含部件、笔顺、读音或标准认写资格'),topic_id='H02.B01.TOPIC',requirement_id='H02.B01.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement='字形 '+ch+' 的Unicode码点 U+%04X'%ord(ch),source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
    add(dict(base('HanCharacter','H02',cid,i,['按单一码点表示'],'不含部件、笔顺、读音或标准认写资格'),character=ch,codepoint='U+%04X'%ord(ch),script='HAN',claim_refs=[ref('Claim','H02',cc)]));chars[ch]=cid
   r=ref('HanCharacter','H02',cid)
   if r not in formrefs:formrefs.append(r)
  cr=[ref('Claim','H03',cl)];add(dict(base('Reading','H03',id+'.READ',i,cnd,neg),notation=x['reading'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=cr))
  add(dict(base('Lexeme','H03',id,i,cnd,neg),lemma=f,form_refs=formrefs,reading_refs=[ref('Reading','H03',id+'.READ')],claim_refs=cr))
  add(dict(base('Sense','H03',id+'.SENSE',i,cnd,neg),lexeme_ref=ref('Lexeme','H03',id),gloss=x['gloss'],part_of_speech=x['pos'],domain='BASIC_CONTEXT',claim_refs=cr));lexemes[id]=x
  loc.append(dict(candidate_id=id,word_rows=[dict(json_pointer='/'+str(j),level_raw=r['级别'],reading_raw=r['拼音'],pos_raw=r['词性']) for j,r in candidates],old_form_candidate_rows=oldforms[f],link_scope='NFC_TRIM_FORM_ONLY',authority='UNKNOWN_HOLD',reading_pos_source_agreement='NOT_ASSERTED'))
 assert len(lexemes)>=70
 OUT.mkdir(parents=True,exist_ok=True);a.local.mkdir(parents=True,exist_ok=True);files=[]
 for owner,rs in sorted(out.items()):
  f=OUT/(owner+'.jsonl');f.write_text(''.join(canon(r)+'\n' for r in rs),encoding='utf-8');files.append(dict(path=f.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(f)))
 manifest=dict(schema_version='learn-kg-canonical-candidate-1',package_id=pkg,version=ver,status='CANDIDATE',rights='HOLD',owners=sorted(out),dependencies=[],files=files,qualification_receipt_refs=[])
 dump(OUT/'chinese.manifest.json',manifest);dump(a.local/'source-links.json',loc)
 result=dict(status='ACTUAL_PROJECT_AUTHORED_CANDIDATE_NOT_INDEPENDENTLY_QUALIFIED',authored_rows=len(rows),lexeme_records=len(lexemes),distinct_forms=len({r['form'] for r in lexemes.values()}),counts=dict(collections.Counter(r['kind'] for rs in out.values() for r in rs)),source_form_matches=len(loc),old_form_matches=sum(bool(r['old_form_candidate_rows']) for r in loc),word_rows=len(w),word_pos_undefined=sum(r['词性'].strip() in ('','undefined') for r in w),word_reading_digit_or_symbol=sum(any(c.isdigit() or c in '!∥//-' for c in r['拼音']) for r in w),skipped=skipped,prior_core_sha256=sha(prior),manifest_sha256=sha(OUT/'chinese.manifest.json'),local_source_link_sha256=sha(a.local/'source-links.json'),official_membership='UNKNOWN_HOLD',raw_source_export=False)
 dump(D/'build-results.json',result);print(canon(result))
if __name__=='__main__':main()
