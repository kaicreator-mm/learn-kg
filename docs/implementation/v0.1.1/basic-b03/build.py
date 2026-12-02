"""B03: first complete source-form coverage of supplied syllabus level 1.
Authored candidates, no official membership or all-sense qualification."""
import argparse,collections,hashlib,json,pathlib,re,unicodedata as ud
P=pathlib.Path;ROOT=P(__file__).resolve().parents[4];D=P(__file__).resolve().parent;OUT=ROOT/'knowledge/v0.1.1/chinese-basic-b03'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def need(x,msg):
 if not x:raise ValueError(msg)
def form(s):return re.sub(r'[0-9]+$','',ud.normalize('NFC',s).strip())
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args();a.local.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
 m=a.stage/'manifest.json';need(sha(m)=='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668','SOURCE_MANIFEST');man=json.loads(m.read_text())
 def shard(name):
  f=a.stage/(name+'.candidate.jsonl');need(sha(f)==man['private_outputs'][f.name]['sha256'],'SHARD '+name)
  for l in f.open():
   r=json.loads(l);q=r['raw_rdf']['properties'];yield r,lambda k:q['urn:learn-kg:schema:'+k][0]['value']
 source={}
 for r,g in shard('LexicalRecord'):
  n=int(g('ordinal'))
  if n<=1000:
   need(n not in source,'ORDINAL_DUP');source[n]=dict(ordinal=n,form_raw=g('headwordRaw'),form_candidate=form(g('headwordRaw')),level_raw=g('levelRaw'),reading_pos_raw=g('readingPosRaw'),printed_page=int(g('printedPage')))
 need(set(source)==set(range(1,1001)),'ORDINALS')
 versions={}
 for batch,path,expected,ver in [('BASE','knowledge/v0.1.0/chinese-core-semantics-v03/H03.jsonl','ab40e070b0d7e676751399a4b682e2ba205da0a7b654bcb56c76777d027d9cee','0.1.0-hsk-core-semantics-candidate-3'),('B01','knowledge/v0.1.1/chinese-basic-b01/H03.jsonl','8d74eb7bfb4df0f791710e6bb387fa3137d3df9b59440f266e149d917505d76f','0.1.1-hsk-basic-b01')]:
  f=ROOT/path;need(sha(f)==expected,'PRIOR_PIN');rs=list(map(json.loads,f.open()));versions[batch]=collections.defaultdict(list)
  byid={r['stable_id']:r for r in rs}
  senses=collections.defaultdict(list)
  for r in rs:
   if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r['stable_id'])
  for r in rs:
   if r['kind']=='Lexeme':versions[batch][r['lemma']].append(dict(package_id='chinese',version=ver,stable_id=r['stable_id'],reading_ids=[q['stable_id'] for q in r['reading_refs']],sense_ids=senses[r['stable_id']]))
 prior=set(versions['BASE'])|set(versions['B01']);rows=json.loads((D/'lexicon.json').read_text());need(len(rows)==207,'AUTHOR_COUNT')
 required={i for i,r in source.items() if i<=300 and r['form_candidate'] not in prior};need(required=={r['ordinal'] for r in rows},'AUTHOR_EXACT_GAP')
 h=sha(D/'lexicon.json');ver='0.1.1-hsk-basic-b03';out=collections.defaultdict(list);new=collections.defaultdict(list)
 def ref(kind,owner,id):return dict(package_id='chinese',version=ver,kind=kind,owner=owner,stable_id=id)
 def base(kind,owner,id,i,c,b):return dict(kind=kind,owner=owner,stable_id=id,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=[dict(source_path=(D/'lexicon.json').relative_to(ROOT).as_posix(),source_sha256=h,json_pointer='/'+str(i),source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')])
 def add(r):out[r['owner']].append(r)
 for owner,scope in [('H02','单一汉字字形与码点'),('H03','一级词形缺口的有限语境词义及读音')]:
  t=owner+'.B03.TOPIC';q=owner+'.B03.REQ';add(dict(base('Topic',owner,t,0,['本批次有限内容'],'不含完整资格'),label=scope,depth=1,parent_ref=None));add(dict(base('Requirement',owner,q,0,['本批次有限内容'],'不含完整资格'),topic_ref=ref('Topic',owner,t),scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION'))
 def claim(owner,id,i,c,b,statement):
  add(dict(base('Claim',owner,id,i,c,b),topic_id=owner+'.B03.TOPIC',requirement_id=owner+'.B03.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=statement,source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 chars=set()
 for i,x in enumerate(rows):
  f=x['form'];n=x['ordinal'];need(f==source[n]['form_candidate'] and f not in prior,'FORM '+str(n));need(f not in new,'DUP_FORM');need(re.fullmatch(r'[a-züv]+[1-5]r?(?: [a-züv]+[1-5]r?)*',x['reading']) is not None,'READING '+str(n))
  id='H03.B03.L%04d'%n;cl=id+'.CLAIM';c=['原创示例：'+x['example'],'仅限明确的常用语境'];b=x['boundary']+'；非全部义项、官方等级或声学能力资格。';claim('H03',cl,i,c,b,f+'：'+x['gloss'])
  cr=[ref('Claim','H03',cl)];fr=[]
  for ch in f:
   need('\u4e00'<=ch<='\u9fff','HAN');cid='H02.B03.U%04X'%ord(ch)
   if ch not in chars:
    cc=cid+'.CLAIM';claim('H02',cc,i,['单一码点字形'],'不含笔顺、部件、读音或认写资格','字形 '+ch+' 的码点 U+%04X'%ord(ch));add(dict(base('HanCharacter','H02',cid,i,['单一码点字形'],'不含笔顺、部件、读音或认写资格'),character=ch,codepoint='U+%04X'%ord(ch),script='HAN',claim_refs=[ref('Claim','H02',cc)]));chars.add(ch)
   z=ref('HanCharacter','H02',cid)
   if z not in fr:fr.append(z)
  add(dict(base('Reading','H03',id+'.READ',i,c,b),notation=x['reading'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=cr))
  add(dict(base('Lexeme','H03',id,i,c,b),lemma=f,form_refs=fr,reading_refs=[ref('Reading','H03',id+'.READ')],claim_refs=cr));add(dict(base('Sense','H03',id+'.SENSE',i,c,b),lexeme_ref=ref('Lexeme','H03',id),gloss=x['gloss'],part_of_speech=x['pos'],domain='BASIC_CONTEXT',claim_refs=cr))
  new[f].append(dict(package_id='chinese',version=ver,stable_id=id,reading_ids=[id+'.READ'],sense_ids=[id+'.SENSE']))
 levels=collections.defaultdict(collections.Counter);links=[]
 for n,s in sorted(source.items()):
  f=s['form_candidate'];matched=[dict(batch=k,refs=v[f]) for k,v in [*versions.items(),('B03',new)] if f in v];lev=str(1 if n<=300 else 2 if n<=500 else 3)
  need(s['level_raw'].startswith(lev),'BASE_LEVEL');levels[lev]['denominator']+=1
  if matched:levels[lev]['form_linked']+=1
  else:levels[lev]['unlinked']+=1
  for x in matched:levels[lev][x['batch']+'_linked']+=1
  links.append(dict(**s,base_level=int(lev),source_sha256='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941',pdf_page=s['printed_page']+3,matched=matched,link_scope='FORM_ONLY_NUMBERED_HOMOGRAPH_SUFFIX_REMOVED_FOR_LOOKUP_NOT_IDENTITY',semantic_reading_pos_match='NOT_ESTABLISHED',official_membership='UNKNOWN_HOLD'))
 need(levels['1']['form_linked']==300,'LEVEL1_FORM_COVERAGE')
 # Reuse byte-verified historical Han source memberships; count read/write separately, never claim official identity.
 cm=collections.Counter();gids=set();hanlinks=[]
 for r,g in shard('CharacterMembership'):
  mode=g('mode');band=g('levelBand').split(':')[-1];cid=g('character');ordinal=g('ordinal');cm[(mode,band)]+=1;gids.add(cid)
  hanlinks.append(dict(source_record_id=r['raw_rdf']['stable_id'],character_id=cid,mode_raw=mode,level_raw=band,ordinal_raw=ordinal,printed_page=g('printedPage'),status='HISTORICAL_SOURCE_CANDIDATE_NOT_QUALIFIED'))
 need(sum(cm.values())==4288 and len(gids)==3088,'HAN_MEMBERSHIP')
 dump(a.local/'lexical-coverage.json',links);dump(a.local/'han-membership-index.json',hanlinks)
 fs=[]
 for owner,rs in sorted(out.items()):
  f=OUT/(owner+'.jsonl');f.write_text(''.join(canon(r)+'\n' for r in rs),encoding='utf8');fs.append(dict(path=f.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(f)))
 dump(OUT/'chinese.manifest.json',dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=ver,status='CANDIDATE',rights='HOLD',owners=sorted(out),dependencies=[],files=fs,qualification_receipt_refs=[]))
 result=dict(status='ACTUAL_B03_AUTHORED_CANDIDATE_AND_SOURCE_FORM_COVERAGE',counts=dict(collections.Counter(r['kind'] for rs in out.values() for r in rs)),coverage_by_base_level={k:dict(v) for k,v in sorted(levels.items())},coverage_denominator=1000,first_level_new_forms=len(new),previous_form_overlap=0,han_membership_rows=sum(cm.values()),han_source_ids=len(gids),han_counts=[dict(mode=k[0],band=k[1],rows=v) for k,v in sorted(cm.items())],source_coverage_sha256=sha(a.local/'lexical-coverage.json'),han_index_sha256=sha(a.local/'han-membership-index.json'),manifest_sha256=sha(OUT/'chinese.manifest.json'),qualification='FORM_LINK_ONLY_NOT_ALL_SENSES_NOT_OFFICIAL_MEMBERSHIP',rights='HOLD')
 dump(D/'build-results.json',result);print(canon(result))
if __name__=='__main__':main()
