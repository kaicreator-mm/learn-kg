"""B07 supplemental semantics: keep source and earlier packages immutable.
A separate candidate package, not an official syllabus or approved semantic release."""
import argparse, collections, hashlib, json, pathlib, re, sys
P=pathlib.Path;D=P(__file__).resolve().parent;ROOT=D.parents[3]
import diagnose as dg
OUT=ROOT/'knowledge/v0.1.1/chinese-semantic-b07'
VER='0.1.1-hsk-semantic-b07'
def need(x,m):
 if not x:raise ValueError(m)
def dump(p,x):dg.dump(p,x)
def sha(p):return dg.sha(p)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args()
 a.local.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
 need(sha(a.source)=='3e7856392f38b6e49388784d6de2ecfa63e72979315234a73fc0b5af0adc1560','SOURCE_PIN')
 src=json.loads(a.source.read_text());need([x['ordinal'] for x in src]==list(range(1,1001)),'ORDINALS')
 cat=dg.load();draft=D/'lexicon-draft.json';dr=json.loads(draft.read_text());rows=dr['entries'];need(len(rows)==94 and len({(x['ordinal'],x['pos']) for x in rows})==94,'DRAFT')
 decisions=D/'decisions.json';cfg=json.loads(decisions.read_text());held={(x['ordinal'],x['pos']):x['reason'] for x in cfg['held_drafts']};variants={x['ordinal']:x for x in cfg['reading_variants']};label={x['ordinal']:x for x in cfg['label_review']};need(len(held)==8 and len(variants)==4 and len(label)==13,'DECISIONS')
 out=collections.defaultdict(list);links=[];new_by_ord=collections.defaultdict(list);var_by_ord={};seen=set();chars=set()
 def ref(kind,owner,id):return dict(package_id='chinese',version=VER,kind=kind,owner=owner,stable_id=id)
 def base(kind,owner,id,file,pointer,c,b):return dict(kind=kind,owner=owner,stable_id=id,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=[dict(source_path=file.relative_to(ROOT).as_posix(),source_sha256=sha(file),json_pointer=pointer,source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')])
 def add(r):out[r['owner']].append(r)
 for owner,scope in [('H02','补充义项的汉字字形身份'),('H03','常用补充义项及词汇读音差异')]:
  t=owner+'.B07.TOPIC';q=owner+'.B07.REQ';add(dict(base('Topic',owner,t,decisions,'/purpose',['有限批次'],'不含完整专业资格'),label=scope,depth=1,parent_ref=None));add(dict(base('Requirement',owner,q,decisions,'/purpose',['有限批次'],'不含完整专业资格'),topic_ref=ref('Topic',owner,t),scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION'))
 def claim(owner,id,file,pointer,c,b,statement):
  add(dict(base('Claim',owner,id,file,pointer,c,b),topic_id=owner+'.B07.TOPIC',requirement_id=owner+'.B07.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=statement,source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 def status(reading,notation):
  statuses=[dg.reading_status(s.strip(),notation) for s in reading.split('/') if s.strip()]
  return next(k for k in ('COARSE_MATCH','INITIAL_YI_BU_SANDHI_CANDIDATE','TONE_DIFFERENCE','SPELLING_DIFFERENCE') if k in statuses)
 def good(r):return r in ('COARSE_MATCH','INITIAL_YI_BU_SANDHI_CANDIDATE')
 def candidates(s):
  ans=[]
  for group in s['matched']:
   for rr in group['refs']:
    z=cat[(rr['version'],rr['stable_id'])];need(z['lexeme']['lemma']==s['form_candidate'],'FORM')
    ans.append((rr,z))
  return ans
 def prior_slots(s):
  rd,p,req,opt,unknown=dg.source_parts(s['reading_pos_raw']); covered=set();rs=[]
  for rr,z in candidates(s):
   st=[status(rd,t) for t in z['readings']];rs.extend(st)
   if any(map(good,st)):covered|={dg.POS.get(q['part_of_speech']) for q in z['senses']} & req
  return rd,req,covered,rs
 def common_boundary(b):return b+'；仅为有限语境候选，不声明完整义项、官方资格或声学能力。'
 for i,x in enumerate(rows):
  n=x['ordinal'];s=src[n-1];f=x['form'];need(f==s['form_candidate'],'DRAFT_FORM '+str(n));rd,req,covered,rs=prior_slots(s)
  pos=dg.POS.get(x['pos']);need(pos in req-covered,'SOURCE_POS '+str(n));key=(n,x['pos'])
  if key in held:
   links.append(dict(ordinal=n,draft_index=i,status='HOLD_POS_OR_USAGE_ANALYSIS',reason=held[key]));continue
  if n in variants:
   links.append(dict(ordinal=n,draft_index=i,status='READING_ONLY_NOT_NEW_SENSE'));continue
  need(good(status(rd,x['reading'])),'SOURCE_READING '+str(n));need((n,pos) not in seen,'DUP_POS');seen.add((n,pos))
  id='H03.B07.L%04d.%02d'%(n,i+1);cl=id+'.CLAIM';c=['原创示例：'+x['example'],'仅限所述常用语境'];b=common_boundary(x['boundary']);ptr='/entries/'+str(i)
  claim('H03',cl,draft,ptr,c,b,f+'：'+x['gloss']);cr=[ref('Claim','H03',cl)];fr=[]
  for ch in f:
   need('\u4e00'<=ch<='\u9fff','HAN');cid='H02.B07.U%04X'%ord(ch)
   if ch not in chars:
    cc=cid+'.CLAIM';claim('H02',cc,draft,ptr,['单一码点字形'],'不含部件、笔顺或认写资格','字形 '+ch+' 的码点 U+%04X'%ord(ch));add(dict(base('HanCharacter','H02',cid,draft,ptr,['单一码点字形'],'不含部件、笔顺或认写资格'),character=ch,codepoint='U+%04X'%ord(ch),script='HAN',claim_refs=[ref('Claim','H02',cc)]));chars.add(ch)
   rr=ref('HanCharacter','H02',cid)
   if rr not in fr:fr.append(rr)
  add(dict(base('Reading','H03',id+'.READ',draft,ptr,c,b),notation=x['reading'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=cr))
  add(dict(base('Lexeme','H03',id,draft,ptr,c,b),lemma=f,form_refs=fr,reading_refs=[ref('Reading','H03',id+'.READ')],claim_refs=cr))
  add(dict(base('Sense','H03',id+'.SENSE',draft,ptr,c,b),lexeme_ref=ref('Lexeme','H03',id),gloss=x['gloss'],part_of_speech=x['pos'],domain='BASIC_CONTEXT',claim_refs=cr))
  new_by_ord[n].append((pos,x['reading']))
  links.append(dict(ordinal=n,draft_index=i,status='SUPPLEMENTAL_SENSE_CANDIDATE',candidate_id=id,source_reading_status=status(rd,x['reading']),source_page=s['pdf_page'],source_sha256=s['source_sha256']))
 for i,v in enumerate(cfg['reading_variants']):
  n=v['ordinal'];s=src[n-1];rd,req,covered,rs=prior_slots(s);need(s['form_candidate']==v['form'],'VARIANT_FORM')
  # Resolve a single prior lexeme and sense. Explicit target refs are research sidecar links only.
  targets=[(rr,z) for rr,z in candidates(s) if v['old_reading'] in z['readings']]
  need(len(targets)==1,'VARIANT_TARGET '+str(n));rr,z=targets[0];need(good(status(rd,v['reading'])),'VARIANT_SOURCE')
  need(v['reading'] not in z['readings'],'VARIANT_NEW')
  id='H03.B07.V%04d'%n;cl=id+'.CLAIM';ptr='/reading_variants/'+str(i);c=['同一既有词义的来源读音补充',v['note']];b='不新建重复义项，不声明轻声变体全部正确或已完成语音验证。'
  claim('H03',cl,decisions,ptr,c,b,v['form']+' 的来源读音候选 '+v['reading']);add(dict(base('Reading','H03',id,decisions,ptr,c,b),notation=v['reading'],system='HANYU_PINYIN',tone=None,reading_scope='SOURCE_READING_VARIANT_CANDIDATE_NOT_ACOUSTIC_WITNESS',claim_refs=[ref('Claim','H03',cl)]))
  var_by_ord[n]=(v['reading'],{dg.POS.get(q['part_of_speech']) for q in z['senses']})
  links.append(dict(ordinal=n,status='READING_VARIANT_CANDIDATE',reading_id=id,target=rr,source_page=s['pdf_page'],source_sha256=s['source_sha256'],old_reading=v['old_reading']))
 # Diagnostics after supplementation: count exact ordinal evidence, not all same-form senses.
 result=collections.Counter();by_level=collections.defaultdict(collections.Counter);residual=[]
 for s in src:
  n=s['ordinal'];rd,req,covered,rs=prior_slots(s);pre=set(covered);post=set(covered);postrs=list(rs)
  for pos,reading in new_by_ord[n]:
   st=status(rd,reading);postrs.append(st)
   if good(st):post.add(pos)
  if n in var_by_ord:
   reading,positions=var_by_ord[n];st=status(rd,reading);postrs.append(st)
   if good(st):post|=positions&req
  gap=req-post
  for c in (result,by_level[str(s['base_level'])]):
   c['rows']+=1;c['required_pos_slots']+=len(req);c['pre_coarse_pos_slots']+=len(pre);c['post_coarse_pos_slots']+=len(post);c['remaining_pos_slots']+=len(gap);c['remaining_pos_rows']+=bool(gap);c['pre_reading_rows_with_match']+=any(map(good,rs));c['post_reading_rows_with_match']+=any(map(good,postrs))
  if gap:
   residual.append(dict(ordinal=n,form=s['form_candidate'],remaining_pos=sorted(gap),label_review=label.get(n),held=[{'pos':p,'reason':v} for (o,p),v in held.items() if o==n],status='UNQUALIFIED_REVIEW_REQUIRED'))
 need(sum(len(v) for v in new_by_ord.values())==83 and len(var_by_ord)==4,'CONTENT_COUNT')
 need(result['post_reading_rows_with_match']==1000,'READING_SCOPE')
 need(result['post_coarse_pos_slots']>=result['pre_coarse_pos_slots'],'NO_REGRESSION')
 need(all(x['label_review'] or x['held'] for x in residual),'UNEXPLAINED_RESIDUAL')
 fs=[]
 for owner,rs in sorted(out.items()):
  f=OUT/(owner+'.jsonl');f.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rs),encoding='utf8');fs.append(dict(path=f.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(f)))
 dump(OUT/'chinese.manifest.json',dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=VER,status='CANDIDATE',rights='HOLD',owners=sorted(out),dependencies=[],files=fs,qualification_receipt_refs=[]))
 dump(a.local/'source-links.json',links);dump(a.local/'remaining-pos-review.json',residual)
 summary=dict(status='ACTUAL_SUPPLEMENTAL_CANDIDATES_NOT_INDEPENDENTLY_ACCEPTED',drafts=94,added_senses=83,reading_variants=4,held_drafts=8,label_review_rows=len(label),counts=dict(collections.Counter(r['kind'] for rs in out.values() for r in rs)),coverage=dict(result),by_level={k:dict(v) for k,v in sorted(by_level.items())},manifest_sha256=sha(OUT/'chinese.manifest.json'),source_links_sha256=sha(a.local/'source-links.json'),remaining_review_sha256=sha(a.local/'remaining-pos-review.json'),qualification='COARSE_ANY_ALTERNATIVE_MATCH_NOT_FULL_PRONUNCIATION_OR_SEMANTICS',rights='HOLD',official_membership='UNKNOWN_HOLD')
 dump(D/'build-results.json',summary);print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
