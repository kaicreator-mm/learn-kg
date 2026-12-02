"""Reconcile exact supplied syllabus PDFs, reuse the old lexical records, generate original scoped grammar candidates.
PDF text only: no visual or authority/rights qualification. Source text stays in local sidecars."""
import argparse,collections,hashlib,json,pathlib,re,unicodedata as ud
P=pathlib.Path;ROOT=P(__file__).resolve().parents[4];D=P(__file__).resolve().parent;OUT=ROOT/'knowledge/v0.1.1/chinese-grammar-b02'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def textsha(t):return hashlib.sha256(t.encode()).hexdigest()
def norm(t):return re.sub(r'\s+','',ud.normalize('NFC',t))
def body(t,printed):
 t=re.sub(r'\s*汉考国际\s*','',t)
 return norm(re.sub(r'\n\s*'+str(printed)+r'\s*$','',t))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
def require(x,s):
 if not x:raise ValueError(s)
def main():
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=P,required=True);p.add_argument('--stage',type=P,required=True);p.add_argument('--local',type=P,required=True);a=p.parse_args();a.local.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
 files=json.load(open(a.inputs/'manifest.json'));pages=[]
 for i,x in enumerate(files):
  f=a.inputs/x['file'];require(sha(f)==x['sha256'],'INPUT_SHA');pages.append(json.load(open(a.inputs/(x['file']+'.text.json'))))
 require([len(x) for x in pages]==[330,406,1,14,10],'PAGE_COUNTS')
 short,full=pages[:2];pairs=[]
 for i in range(3,331):
  j=i+76;s=body(short[i-1],i-2);t=body(full[j-1],j-3);require(s==t,'PAGE_MISMATCH '+str(i));pairs.append(dict(short_pdf_page=i,full_pdf_page=j,normalized_sha256=textsha(s)))
 require(len(pairs)==328,'PAGES')
 rr=[]
 for i in range(79,354):
  for l in full[i].splitlines():
   m=re.fullmatch(r'\s*(\d+)\s+([1-6](?:[（(](?:[1-9]|7-9)[）)])*|7[-—–]9(?:[（(][1-9][）)])*)\s+(\S+)\s+(.+)',l)
   if m:rr.append((int(m[1]),m[2],m[3],m[4],i-2))
 require([r[0] for r in rr]==list(range(1,11001)),'ORDINAL_COVERAGE')
 m=json.load(open(a.stage/'manifest.json'));oldfile=a.stage/'LexicalRecord.candidate.jsonl';require(sha(a.stage/'manifest.json')=='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668' and sha(oldfile)==m['private_outputs'][oldfile.name]['sha256'],'OLD')
 old={}
 for l in oldfile.open():
  q=json.loads(l)['raw_rdf']['properties'];get=lambda k:q['urn:learn-kg:schema:'+k][0]['value'];old[int(get('ordinal'))]=(get('levelRaw'),get('headwordRaw'),get('readingPosRaw'),get('printedPage'))
 require(len(old)==11000,'OLD_SIZE')
 for idx,*fs in rr:require([norm(str(f)) for f in fs]==[norm(str(f)) for f in old[idx]],'ROW '+str(idx))
 rows=json.load(open(D/'grammar.json'));h=sha(D/'grammar.json');ver='0.1.1-hsk-grammar-b02';owner='H04'
 def ref(kind,id):return dict(package_id='chinese',version=ver,owner=owner,kind=kind,stable_id=id)
 def base(kind,id,idx,c,b):
  return dict(kind=kind,owner=owner,stable_id=id,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=[dict(source_path=(D/'grammar.json').relative_to(ROOT).as_posix(),source_sha256=h,json_pointer='/'+str(idx),source_status='PROJECT_AUTHORED_CANDIDATE_WITH_LOCAL_SOURCE_PAGE_MATCH')])
 rs=[dict(base('Topic','H04.B02.TOPIC',0,['有限常用构式'],'非全部语法'),label='常用构式增量',depth=1,parent_ref=None),dict(base('Requirement','H04.B02.REQ',0,['本批有限语境'],'非完整等级资格'),scope='常用构式解释及边界',topic_ref=ref('Topic','H04.B02.TOPIC'),source_leads=[],coverage_status='RESEARCH_PREPARATION')]
 links=[];seen=set()
 for i,r in enumerate(rows):
  pg=r['page'];require(386<=pg<=394 and norm(r['anchor']) in norm(full[pg-1]),'ANCHOR '+r['id']);require(r['pattern'] not in seen,'DUPLICATE_PATTERN');seen.add(r['pattern'])
  id='H04.B02.'+r['id'];cl=id+'.CLAIM';c=[r['condition'],'原创示例：'+r['example']];b=r['boundary']+'；仅限候选语境；不声称官方等级成员、全部用法或学习效果。'
  rs.append(dict(base('Claim',cl,i,c,b),topic_id='H04.B02.TOPIC',requirement_id='H04.B02.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=r['pattern']+'：'+r['meaning'],source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
  rs.append(dict(base('Construction',id,i,c,b),pattern=r['pattern'],slot_constraints=[r['condition']],meaning=r['meaning'],claim_refs=[ref('Claim',cl)],condition_refs=[]))
  links.append(dict(candidate_id=id,source_sha256=files[1]['sha256'],pdf_page=pg,printed_page=pg-3,extracted_page_sha256=textsha(full[pg-1]),anchor=r['anchor'],link_scope='EXACT_NORMALIZED_TEXT_ANCHOR_NOT_SEMANTIC_VALIDATION'))
 out=OUT/'H04.jsonl';out.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rs),encoding='utf8')
 dump(OUT/'chinese.manifest.json',dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=ver,status='CANDIDATE',rights='HOLD',owners=[owner],dependencies=[],files=[dict(path=out.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(out))],qualification_receipt_refs=[]))
 # Ability descriptions: reference-only paraphrases, not promoted standards/membership.
 ab=['生活场景中的简单交流','日常、学习及工作中的基础交流','在上述场景中有效沟通','在上述场景中完整且连贯地表达','工作与学业中的准确适切沟通','职场、学业及一般专业场景中丰富顺畅沟通','职场、一般专业与通用学术场景中规范流利交流','职场、一般专业与通用学术场景中适切深入交流','职业、专业及学术等场景中精准深入交流']
 for level,v in enumerate(ab,1):require('HSK（'+'一二三四五六七八九'[level-1]+'级）' in pages[2][0],'ABILITY_ANCHOR')
 research=[dict(id='E01.B02.R01',page=1,summary='该研究将虚词知识资源、初始知识与核心知识分层，强调从资源采集到重构再到学习服务。',scope='论文提出的建设方法，不是实证学习效果'),dict(id='E01.B02.R02',page=2,summary='近义虚词释义不够，还须区分使用语境、句法和用法。',scope='该研究对既有教学资源的分析，不泛化为所有词典缺陷'),dict(id='E01.B02.R03',page=5,summary='该文在限定增补义下分析“还”的前后内容属于同一说明对象；“也”的类同义允许比较不同主体或事件。',scope='论文所分析的具体义项，不是全部还和也的普遍句法规则'),dict(id='E01.B02.R04',page=5,summary='该研究提出结合母语语料和学习者中介语语料，按虚词需求进行资源整理与重构。',scope='研究方法建议，不能凭该文断言具体偏误率')]
 for x in research:x.update(source_sha256=files[4]['sha256'],extracted_page_sha256=textsha(pages[4][x['page']-1]),status='REFERENCE_RESEARCH_CANDIDATE')
 dump(D/'reference-notes.json',dict(ability=[dict(level=i+1,summary=v,source_sha256=files[2]['sha256'],page=1,status='SOURCE_PARAPHRASE_REFERENCE_ONLY') for i,v in enumerate(ab)],research=research))
 dump(a.local/'source-links.json',dict(pages=pairs,grammar=links,ability_pdf_sha256=files[2]['sha256'],research_pdf_sha256=files[4]['sha256']))
 result=dict(status='ACTUAL_TEXT_RECONCILIATION_AND_AUTHORED_GRAMMAR_CANDIDATE',pdfs=[dict(source_sha256=x['sha256'],pages=len(ps),text_pages=sum(bool(t.strip()) for t in ps),chars=sum(map(len,ps))) for x,ps in zip(files,pages)],common_normalized_pages=328,matched_legacy_lexical_rows=11000,raw_base_level_rows=dict(collections.Counter(re.sub(r'[（(].*','',x[1]) for x in rr)),old_lexical_fields=['ordinal','raw_level','raw_headword','raw_reading_pos','printed_page'],grammar_candidates=len(rows),grammar_anchor_matches=len(links),canonical_records=len(rs),ability_reference_notes=len(ab),paper_reference_notes=len(research),local_sidecar_sha256=sha(a.local/'source-links.json'),package_manifest_sha256=sha(OUT/'chinese.manifest.json'),semantic_qualification='NOT_INDEPENDENTLY_ACCEPTED',authority='SUPPLIED_PDF_TEXT_IDENTITY_ONLY_OFFICIAL_MEMBERSHIP_UNKNOWN_HOLD',visual_layout='NOT_VALIDATED',rights='HOLD')
 dump(D/'build-results.json',result);print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
