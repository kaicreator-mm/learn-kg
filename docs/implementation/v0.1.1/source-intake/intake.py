"""Inventory owner-supplied HSK inputs. Outputs local metadata and aggregate facts, not a semantic qualification."""
import argparse,collections,hashlib,json,pathlib,unicodedata as ud
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):return ud.normalize('NFC',s).strip()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def main():
 p=argparse.ArgumentParser();p.add_argument('--inventory',type=pathlib.Path,required=True);p.add_argument('--word',type=pathlib.Path,required=True);p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 files=json.loads(a.inventory.read_text());groups=collections.defaultdict(list);kinds=collections.Counter();tests=collections.Counter();papers=collections.Counter();keywords=('语法','词汇','虚词','偏误','构式','汉字','语音','语料','阅读','写作','听力','口语','习得','教学','测评','HSK')
 for x in files:
  h=x['Hashes']['sha256'];assert len(h)==64;groups[h].append(x);t=x['Path'].split('/')
  category='ROOT' if len(t)==1 else 'EXAMS' if t[0]=='HSK-Test' else 'RESEARCH' if t[0].startswith('世界汉语') else 'OTHER'
  kinds[category]+=1
  if category=='EXAMS':tests[t[1].split('级真题')[0]]+=1
  if category=='RESEARCH':
   for k in keywords:
    if k in x['Name']:papers[k]+=1
 # preserve all occurrences; hash aliasing is not semantic equivalence
 index=[dict(sha256=h,bytes=xs[0]['Size'],occurrences=[dict(path=x['Path'],id=x['ID'],mime=x.get('MimeType')) for x in sorted(xs,key=lambda z:z['Path'])],status='SOURCE_CANDIDATE_NOT_QUALIFIED') for h,xs in sorted(groups.items())]
 assert all(len({x['Size'] for x in xs})==1 for xs in groups.values())
 dump(a.output/'source-index.local.json',index)
 word=json.loads(a.word.read_text());assert sha(a.word)==next(x['Hashes']['sha256'] for x in files if x['Path']=='word.json')
 expected={'序号','拼音','等级','级别','词性','词语'};assert all(set(x)==expected for x in word)
 m=a.stage/'manifest.json';manifest=json.loads(m.read_text());assert sha(m)=='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668'
 old=a.stage/'LexicalRecord.candidate.jsonl';assert sha(old)==manifest['private_outputs'][old.name]['sha256']
 def get(r,k):return r['raw_rdf']['properties']['urn:learn-kg:schema:'+k][0]['value']
 source=collections.Counter();forms=collections.defaultdict(list)
 for l in old.open():
  r=json.loads(l);f=norm(get(r,'headwordRaw'));source[f]+=1;forms[f].append(dict(row=r['provenance']['row_number_one_based'],reading_pos=get(r,'readingPosRaw'),raw_level=get(r,'levelRaw')))
 assert sum(source.values())==11000
 # literal NFC form candidate links only: no merge, no equivalence or membership approval
 current=collections.Counter(norm(x['词语']) for x in word)
 matched=sum(n for f,n in current.items() if f in source);old_matched=sum(n for f,n in source.items() if f in current)
 overlap=set(current)&set(source)
 local=[]
 for i,x in enumerate(word,1):
  f=norm(x['词语']);local.append(dict(word_source_row=i,source_sha256=sha_word,source_fields=x,previous_candidate_rows=forms.get(f,[]),status='FORM_LINK_ONLY' if f in source else 'UNMATCHED_FORM',semantic_qualification='NOT_RUN',official_membership='UNKNOWN_HOLD'))
 dump(a.output/'word-reconciliation.local.json',local)
 result=dict(status='SOURCE_INTAKE_AND_LITERAL_RECONCILIATION_ONLY',source_files=len(files),unique_byte_groups=len(groups),duplicate_groups=sum(len(xs)>1 for xs in groups.values()),extra_duplicate_occurrences=len(files)-len(groups),bytes=sum(x['Size'] for x in files),categories=dict(kinds),exam_file_groups=dict(tests),paper_title_keyword_hits=dict(papers),word_sha256=sha_word,word_rows=len(word),word_level_rows=dict(collections.Counter(x['级别'] for x in word)),distinct_word_forms=len(current),word_missing_pos=sum(not x['词性'].strip() for x in word),word_serial_duplicates=len(word)-len({x['序号'] for x in word}),word_exact_rows=len({json.dumps(x,sort_keys=True) for x in word}),previous_rows=sum(source.values()),previous_forms=len(source),matched_current_rows=matched,matched_previous_rows=old_matched,common_forms=len(overlap),only_current_forms=len(set(current)-set(source)),only_previous_forms=len(set(source)-set(current)),current_unmatched_rows=len(word)-matched,previous_unmatched_rows=sum(source.values())-old_matched,one_to_one_form_candidates=sum(current[f]==source[f]==1 for f in overlap),other_common_forms=sum(not(current[f]==source[f]==1) for f in overlap),old_manifest_sha256=sha(m),local_index_sha256=sha(a.output/'source-index.local.json'),local_reconciliation_sha256=sha(a.output/'word-reconciliation.local.json'),semantic_promotion=0,official_membership='UNKNOWN_HOLD',rights='LOCAL_SOURCE_CANDIDATES_ONLY')
 dump(a.output/'intake-results.json',result);print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
 # use exact downloaded word snapshot throughout
 import sys
 word_path=pathlib.Path(sys.argv[sys.argv.index('--word')+1]);sha_word=sha(word_path);main()
