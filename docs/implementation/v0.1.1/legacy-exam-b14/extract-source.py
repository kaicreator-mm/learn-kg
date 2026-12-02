"""Extract only hashes and compact structural metadata from selected private HSK exam PDFs."""
import argparse,hashlib,json,pathlib,re,sys
from pypdf import PdfReader
D=pathlib.Path(__file__).resolve().parent
ROOT=pathlib.Path(__file__).resolve().parents[4]
CN={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):return sha_bytes(p.read_bytes())
def norm(s):return re.sub(r'\s+','',s)
def date_from_pdf(v):
 if not v:return None
 m=re.search(r'D:(\d{4})(\d{2})(\d{2})',str(v))
 return '-'.join(m.groups()) if m else None
def metadata(r):
 m=r.metadata or {}
 return {k:str(m.get(k)) if m.get(k) is not None else None for k in ('/Title','/Author','/Creator','/CreationDate','/ModDate','/Producer')}
def read_doc(catalog,lev,role,input_dir):
 d=catalog['samples'][str(lev)]['documents'][role];p=input_dir/pathlib.Path(d['local_file']).name
 if not p.is_file():raise ValueError('missing local PDF '+str(p))
 raw=p.read_bytes();actual=sha_bytes(raw)
 if len(raw)!=d['bytes'] or actual!=d['sha256']:raise ValueError(f'byte identity mismatch {lev}/{role}: {len(raw)} {actual}')
 r=PdfReader(p);texts=[pg.extract_text() or '' for pg in r.pages];joined='\n'.join(texts);compact=norm(joined)
 page_hashes=[sha_bytes(t.encode('utf-8')) for t in texts]
 if not texts:raise ValueError('PDF has no pages '+str(p))
 return {'source_id':d['source_id'],'locator_id':d['locator_id'],'role':role,'source_index_role':d['source_index_role'],'file_id':d['file_id'],'modified_at':d['modified_at'],'name':d['name'],'drive_path':d['drive_path'],'drive_url':d['drive_url'],'bytes':len(raw),'sha256':actual,'page_count':len(r.pages),'pdf_metadata':metadata(r),'metadata_creation_date':date_from_pdf((r.metadata or {}).get('/CreationDate')),'page_text_sha256':page_hashes,'page_text_char_counts':[len(t) for t in texts],'raw_page_text_stored':False},compact

def parse_question(compact,lev,expected_code):
 code=re.search(r'H\d{5}',compact)
 level=re.search(r'HSK（([一二三四五六七八九]+)级）',compact)
 part=re.search(r'分(两|三)部分',compact)
 total=re.search(r'全部考试约(\d+)分钟',compact)
 if not code or code.group(0)!=expected_code or not level or CN[level.group(1)]!=lev or not part or not total:
  raise ValueError(f'question cover identity/format mismatch L{lev}')
 sections={}
 for name in ('听力','阅读','书写'):
  m=re.search(name+r'[（(](\d+)题[，,](?:约)?(\d+)分钟[）)]',compact)
  if m:sections[name]={'items':int(m.group(1)),'minutes':int(m.group(2))}
 if ('书写' in sections)!=(lev==3) or '听力' not in sections or '阅读' not in sections:
  raise ValueError(f'question section set mismatch L{lev}')
 publisher='国家汉办/孔子学院总部编制' if '国家汉办/孔子学院总部编制' in compact else None
 return {'body_test_code':code.group(0),'body_level':lev,'overall_section_count':{'两':2,'三':3}[part.group(1)],'sections':sections,'total_minutes':int(total.group(1)),'publisher_self_description':publisher}

def parse_answer(compact,meta,expected_code,expected_total):
 code=re.search(r'H\d{5}',compact)
 if not code or code.group(0)!=expected_code:raise ValueError('answer body test code mismatch '+expected_code)
 nums=sorted(set(int(x) for x in re.findall(r'(?<!\d)(\d{1,3})[．.]',compact)))
 contiguous=nums==list(range(1,expected_total+1))
 if not contiguous:raise ValueError(f'answer key item coverage mismatch {expected_code}: count={len(nums)} range={nums[:2]}..{nums[-2:]}')
 title=(meta or {}).get('/Title')
 title_code=re.search(r'H\d{5}',str(title or ''))
 section_headers=[x for x in ('一、听力','二、阅读','三、书写') if x in compact]
 return {'body_test_code':code.group(0),'metadata_title':title,'metadata_title_test_code':title_code.group(0) if title_code else None,'metadata_title_code_matches_body':bool(title_code and title_code.group(0)==code.group(0)),'answer_key_item_count':len(nums),'answer_key_item_range':[nums[0],nums[-1]],'answer_key_contiguous':contiguous,'section_headers':section_headers}

def parse_transcript(compact,meta,expected_code,expected_listening):
 code=re.search(r'H\d{5}',compact)
 if not code or code.group(0)!=expected_code:raise ValueError('transcript body test code mismatch '+expected_code)
 # A section heading and its count can straddle PDF pages. Permit page markers between them.
 parts=[]
 for m in re.finditer(r'第([一二三四五六七八九十]+)部分.{0,24}?一共(\d+)个题',compact):
  parts.append({'part':CN[m.group(1)],'items':int(m.group(2))})
 total_match=re.search(r'听力考试分四部分，共(\d+)题',compact)
 if not total_match or sum(x['items'] for x in parts)!=expected_listening or len(parts)!=4:
  raise ValueError(f'listening transcript structure mismatch {expected_code}: parts={parts}')
 return {'body_test_code':code.group(0),'listening_total_items':int(total_match.group(1)),'listening_part_count':len(parts),'listening_parts':parts,'metadata_creation_date':date_from_pdf((meta or {}).get('/CreationDate'))}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input-dir',type=pathlib.Path,required=True);args=ap.parse_args()
 catalog=json.loads((D/'source-catalog.json').read_text());samples={};verified=[];conflicts=[]
 for lev in (1,2,3):
  sc=catalog['samples'][str(lev)];docs={};texts={}
  for role in ('question','answer','transcript'):
   docs[role],texts[role]=read_doc(catalog,lev,role,args.input_dir)
  q=parse_question(texts['question'],lev,sc['test_code'])
  expected_total=sum(x['items'] for x in q['sections'].values())
  a=parse_answer(texts['answer'],docs['answer']['pdf_metadata'],q['body_test_code'],expected_total)
  t=parse_transcript(texts['transcript'],docs['transcript']['pdf_metadata'],q['body_test_code'],q['sections']['听力']['items'])
  if t['listening_total_items']!=q['sections']['听力']['items']:raise ValueError('question/transcript listening total mismatch')
  if a['answer_key_item_count']!=expected_total:raise ValueError('question/answer total mismatch')
  if not a['metadata_title_code_matches_body']:
   conflicts.append({'level':lev,'kind':'ANSWER_METADATA_TITLE_BODY_CODE_MISMATCH','metadata_title':a['metadata_title'],'metadata_title_test_code':a['metadata_title_test_code'],'body_test_code':a['body_test_code'],'handling':'retain both values; do not silently repair'})
  qdate=docs['question']['metadata_creation_date'];tdate=docs['transcript']['metadata_creation_date']
  if qdate and tdate and qdate!=tdate:
   conflicts.append({'level':lev,'kind':'QUESTION_TRANSCRIPT_PDF_METADATA_DATE_DIFFERENCE','question_pdf_creation_date':qdate,'transcript_pdf_creation_date':tdate,'handling':'metadata dates only; not interpreted as exam administration dates'})
  samples[str(lev)]={'level':lev,'group_code':sc['group_code'],'group_path':sc['group_path'],'classification':'LEGACY_FORMAT_SAMPLE_CANDIDATE_NOT_OFFICIAL_EDITION','documents':docs,'question_paper_structure':q,'answer_key_crosscheck':a,'listening_transcript_structure':t,'cross_checks':{'question_answer_body_code_match':q['body_test_code']==a['body_test_code'],'question_transcript_body_code_match':q['body_test_code']==t['body_test_code'],'answer_key_covers_all_declared_items':a['answer_key_contiguous'],'transcript_listening_items_match_question_paper':t['listening_total_items']==q['sections']['听力']['items']},'negative_boundary':'One sample group only; no representativeness/frequency claim; no current HSK 3.0 mapping; no official source authority, rights or edition qualification.'}
  for role,d in docs.items():verified.append({'level':lev,'role':role,'source_index_role':d['source_index_role'],'file_id':d['file_id'],'bytes':d['bytes'],'sha256':d['sha256'],'page_count':d['page_count'],'page_text_sha256':d['page_text_sha256']})
 result={'schema':'learn-kg-b14-exam-evidence-v1','scope':'one legacy-format exam sample per HSK level 1-3; sample facts only','extractor':'pypdf==5.9.0','samples':samples,'metadata_conflicts':conflicts,'source_authority':'UNVERIFIED','rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD','current_hsk3_mapping':'NONE','raw_exam_text_stored':False,'raw_exam_files_committed':False}
 (D/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 vr={'status':'SOURCE_BYTES_AND_PAGE_TEXT_HASHES_VERIFIED_LOCALLY','extractor':'pypdf==5.9.0','verified_documents':len(verified),'verified_pdf_pages':sum(x['page_count'] for x in verified),'verified_page_text_hashes':sum(len(x['page_text_sha256']) for x in verified),'documents':verified,'metadata_conflicts':conflicts,'source_authority':'UNVERIFIED','rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD','raw_exam_text_stored':False}
 (D/'source-verification-results.json').write_text(json.dumps(vr,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':vr['status'],'verified_documents':vr['verified_documents'],'verified_pdf_pages':vr['verified_pdf_pages'],'verified_page_text_hashes':vr['verified_page_text_hashes'],'levels':{k:{'code':v['question_paper_structure']['body_test_code'],'sections':v['question_paper_structure']['sections'],'total_minutes':v['question_paper_structure']['total_minutes'],'answer_key_items':v['answer_key_crosscheck']['answer_key_item_count'],'listening_parts':v['listening_transcript_structure']['listening_parts']} for k,v in samples.items()},'metadata_conflicts':conflicts},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
