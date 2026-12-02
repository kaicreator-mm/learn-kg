"""Shared lexical gap builder; exact source ordinals, bounded batch, immutable prior pins.
Authored candidates, no official membership or all-sense qualification."""
import argparse,collections,hashlib,json,pathlib,re,unicodedata as ud
P=pathlib.Path;ROOT=P(__file__).resolve().parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def need(x,msg):
 if not x:raise ValueError(msg)
def form(s):return re.sub(r'[0-9]+$','',ud.normalize('NFC',s).strip())
def main():
 p=argparse.ArgumentParser();p.add_argument('--batch-dir',type=P,required=True);p.add_argument('--stage',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args();D=a.batch_dir.resolve();cfg=json.loads((D/'batch.json').read_text());batch=cfg['batch'];need(re.fullmatch(r'B[0-9]{2}',batch) is not None,'BATCH');ver='0.1.1-hsk-basic-'+batch.lower();OUT=ROOT/('knowledge/v0.1.1/chinese-basic-'+batch.lower());a.local.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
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
 for prior_batch,path,expected,prior_ver in cfg['priors']:
  f=ROOT/path;need(sha(f)==expected,'PRIOR_PIN');rs=list(map(json.loads,f.open()));versions[prior_batch]=collections.defaultdict(list)
  byid={r['stable_id']:r for r in rs}
  senses=collections.defaultdict(list)
  for r in rs:
   if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r['stable_id'])
  for r in rs:
   if r['kind']=='Lexeme':versions[prior_batch][r['lemma']].append(dict(package_id='chinese',version=prior_ver,stable_id=r['stable_id'],reading_ids=[q['stable_id'] for q in r['reading_refs']],sense_ids=senses[r['stable_id']]))
 prior=set().union(*(set(v) for v in versions.values()));rows=json.loads((D/'lexicon.json').read_text());need(len(rows)==cfg['limit'],'AUTHOR_COUNT')
 before={str(level):sum(1 for n,r in source.items() if (1 if n<=300 else 2 if n<=500 else 3)==level and r['form_candidate'] in prior) for level in (1,2,3)};need(before==cfg['expected_previous_coverage'],'PRIOR_COVERAGE')
 level=cfg['level'];need(level in (1,2,3),'LEVEL');bounds={1:(1,300),2:(301,500),3:(501,1000)}[level];required=sorted(i for i,r in source.items() if bounds[0]<=i<=bounds[1] and r['form_candidate'] not in prior);need(required[:cfg['limit']]==[r['ordinal'] for r in rows],'AUTHOR_EXACT_GAP_PREFIX')
 h=sha(D/'lexicon.json');out=collections.defaultdict(list);new=collections.defaultdict(list)
 def ref(kind,owner,id):return dict(package_id='chinese',version=ver,kind=kind,owner=owner,stable_id=id)
 def base(kind,owner,id,i,c,b):return dict(kind=kind,owner=owner,stable_id=id,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=[dict(source_path=(D/'lexicon.json').relative_to(ROOT).as_posix(),source_sha256=h,json_pointer='/'+str(i),source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')])
 def add(r):out[r['owner']].append(r)
 for owner,scope in [('H02','单一汉字字形与码点'),('H03','选定等级词形缺口的有限语境词义及读音')]:
  t=owner+'.'+batch+'.TOPIC';q=owner+'.'+batch+'.REQ';add(dict(base('Topic',owner,t,0,['本批次有限内容'],'不含完整资格'),label=scope,depth=1,parent_ref=None));add(dict(base('Requirement',owner,q,0,['本批次有限内容'],'不含完整资格'),topic_ref=ref('Topic',owner,t),scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION'))
 def claim(owner,id,i,c,b,statement):
  add(dict(base('Claim',owner,id,i,c,b),topic_id=owner+'.'+batch+'.TOPIC',requirement_id=owner+'.'+batch+'.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=statement,source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 chars=set()
 for i,x in enumerate(rows):
  f=x['form'];n=x['ordinal'];need(f==source[n]['form_candidate'] and f not in prior,'FORM '+str(n));need(re.fullmatch(r'[a-züv]+[1-5]r?(?: [a-züv]+[1-5]r?)*',x['reading']) is not None,'READING '+str(n))
  id='H03.'+batch+'.L%04d'%n;cl=id+'.CLAIM';c=['原创示例：'+x['example'],'仅限明确的常用语境'];b=x['boundary']+'；非全部义项、官方等级或声学能力资格。';claim('H03',cl,i,c,b,f+'：'+x['gloss'])
  cr=[ref('Claim','H03',cl)];fr=[]
  for ch in f:
   need('\u4e00'<=ch<='\u9fff','HAN');cid='H02.'+batch+'.U%04X'%ord(ch)
   if ch not in chars:
    cc=cid+'.CLAIM';claim('H02',cc,i,['单一码点字形'],'不含笔顺、部件、读音或认写资格','字形 '+ch+' 的码点 U+%04X'%ord(ch));add(dict(base('HanCharacter','H02',cid,i,['单一码点字形'],'不含笔顺、部件、读音或认写资格'),character=ch,codepoint='U+%04X'%ord(ch),script='HAN',claim_refs=[ref('Claim','H02',cc)]));chars.add(ch)
   z=ref('HanCharacter','H02',cid)
   if z not in fr:fr.append(z)
  add(dict(base('Reading','H03',id+'.READ',i,c,b),notation=x['reading'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=cr))
  add(dict(base('Lexeme','H03',id,i,c,b),lemma=f,form_refs=fr,reading_refs=[ref('Reading','H03',id+'.READ')],claim_refs=cr));add(dict(base('Sense','H03',id+'.SENSE',i,c,b),lexeme_ref=ref('Lexeme','H03',id),gloss=x['gloss'],part_of_speech=x['pos'],domain='BASIC_CONTEXT',claim_refs=cr))
  new[f].append(dict(package_id='chinese',version=ver,stable_id=id,reading_ids=[id+'.READ'],sense_ids=[id+'.SENSE']))
 levels=collections.defaultdict(collections.Counter);links=[]
 for n,s in sorted(source.items()):
  f=s['form_candidate'];matched=[dict(batch=k,refs=v[f]) for k,v in [*versions.items(),(batch,new)] if f in v];lev=str(1 if n<=300 else 2 if n<=500 else 3)
  need(s['level_raw'].startswith(lev),'BASE_LEVEL');levels[lev]['denominator']+=1
  if matched:levels[lev]['form_linked']+=1
  else:levels[lev]['unlinked']+=1
  for x in matched:levels[lev][x['batch']+'_linked']+=1
  links.append(dict(**s,base_level=int(lev),source_sha256='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941',pdf_page=s['printed_page']+3,matched=matched,link_scope='FORM_ONLY_NUMBERED_HOMOGRAPH_SUFFIX_REMOVED_FOR_LOOKUP_NOT_IDENTITY',semantic_reading_pos_match='NOT_ESTABLISHED',official_membership='UNKNOWN_HOLD'))
 need(all(levels[k]['form_linked']>=v for k,v in before.items()),'COVERAGE_MONOTONIC');need(all(levels[str(i)]['form_linked']==bounds2 for i,bounds2 in [(1,300),(2,200),(3,500)] if i<level),'EARLIER_LEVEL_COVERAGE')
 diagnostics=[]
 def spelling_and_tones(t):
  t=t.lower().replace('v','ü');t=ud.normalize('NFD',t);letters=[];tones=[];marks={'\u0304':1,'\u0301':2,'\u030c':3,'\u0300':4}
  for ch in t:
   if ch in marks:tones.append(marks[ch])
   elif ch=='\u0308' and letters and letters[-1]=='u':letters[-1]='v'
   elif ch in 'abcdefghijklmnopqrstuvwxyz':letters.append(ch)
   elif ch in '1234':tones.append(int(ch))
  return ''.join(letters),tones
 posmap={'名词':'名','方位名词':'名','时间名词':'名','动词':'动','能愿动词':'动','形容词':'形','形容词性表达':'形','副词':'副','介词':'介','连词':'连','助词':'助','量词':'量','数量表达':'数量','数词性表达':'数'}
 for x in rows:
  sr=source[x['ordinal']];raw=sr['reading_pos_raw'];pieces=re.split(r'\s+(?=[\u4e00-\u9fff（(])',raw,maxsplit=1);source_read=pieces[0];source_pos=pieces[1] if len(pieces)>1 else '';a1,a2=spelling_and_tones(x['reading']);b1,b2=spelling_and_tones(source_read);abbr=posmap.get(x['pos']);diagnostics.append(dict(ordinal=x['ordinal'],candidate_id='H03.'+batch+'.L%04d'%x['ordinal'],source_reading=source_read,source_pos=source_pos,authored_reading=x['reading'],authored_pos=x['pos'],spelling_match=a1==b1,nonneutral_tone_sequence_match=a2==b2,pos_hint_match=(abbr in source_pos) if abbr and source_pos else None,status='DIAGNOSTIC_ONLY_NOT_SEMANTIC_ACCEPTANCE'))
 dump(a.local/'reading-pos-diagnostics.json',diagnostics)
 dump(a.local/'lexical-coverage.json',links)
 fs=[]
 for owner,rs in sorted(out.items()):
  f=OUT/(owner+'.jsonl');f.write_text(''.join(canon(r)+'\n' for r in rs),encoding='utf8');fs.append(dict(path=f.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(f)))
 dump(OUT/'chinese.manifest.json',dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=ver,status='CANDIDATE',rights='HOLD',owners=sorted(out),dependencies=[],files=fs,qualification_receipt_refs=[]))
 result=dict(status='ACTUAL_'+batch+'_AUTHORED_CANDIDATE_AND_SOURCE_FORM_COVERAGE',counts=dict(collections.Counter(r['kind'] for rs in out.values() for r in rs)),coverage_by_base_level={k:dict(v) for k,v in sorted(levels.items())},coverage_denominator=1000,previous_coverage=before,source_diagnostics=dict(spelling_mismatch=sum(not x['spelling_match'] for x in diagnostics),tone_sequence_mismatch=sum(not x['nonneutral_tone_sequence_match'] for x in diagnostics),pos_hint_mismatch=sum(x['pos_hint_match'] is False for x in diagnostics),pos_hint_unknown=sum(x['pos_hint_match'] is None for x in diagnostics)),diagnostics_sha256=sha(a.local/'reading-pos-diagnostics.json'),new_distinct_forms=len(new),new_lexeme_records=len(rows),previous_form_overlap=len(set(new)&prior),source_coverage_sha256=sha(a.local/'lexical-coverage.json'),manifest_sha256=sha(OUT/'chinese.manifest.json'),qualification='FORM_LINK_ONLY_NOT_ALL_SENSES_NOT_OFFICIAL_MEMBERSHIP',rights='HOLD')
 dump(D/'build-results.json',result);print(canon(result))
if __name__=='__main__':main()
