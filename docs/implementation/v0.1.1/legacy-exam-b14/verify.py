"""B14 exact B13 successor, source/locator closure and actual SQLite verification."""
import collections,hashlib,json,pathlib,sqlite3,sys
D=pathlib.Path(__file__).resolve().parent;ROOT=pathlib.Path(__file__).resolve().parents[4]
B13=ROOT/'knowledge/v0.1.1/chinese-integrated-b13';E13=ROOT/'knowledge/v0.1.1/hsk-task-topic-b13-evidence'
B14=ROOT/'knowledge/v0.1.1/chinese-integrated-b14';E14=ROOT/'knowledge/v0.1.1/hsk-legacy-exam-b14-evidence'
V='0.1.1-hsk-integrated-b14';EV='0.1.1-hsk-legacy-exam-b14';BV='0.1.1-hsk-integrated-b13';BEV='0.1.1-hsk-task-topic-b13'
B13_SHA='fd99b76080746efc7d5434e7a639a6542a32db133ea845c0fc26da77bd5d1232';E13_SHA='a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254'
sys.path.insert(0,str(ROOT));from tools.knowledge_import.importer import Importer,ManifestPin
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise AssertionError(m)
def ref(pkg,version,kind,owner,id):return dict(package_id=pkg,version=version,kind=kind,owner=owner,stable_id=id)
def refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   if x['package_id']=='chinese':
    need(x['version']==BV,'bad B13 Chinese ref '+x['stable_id']);return {**x,'version':V}
   return x
  return {k:rewrite(v) for k,v in x.items()}
 return x
def load_rows(manifest_dir,manifest):
 rows=[]
 for f in manifest['files']:
  p=manifest_dir/f['path'];need(p.is_file() and sha(p)==f['sha256'],'shard hash '+f['path'])
  if f['format']=='JSONL_RECORDS':
   rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'shard count '+f['path']);rows+=rr
 return rows
def main():
 b13m=B13/'chinese.manifest.json';need(sha(b13m)==B13_SHA,'B13 manifest pin');b13_manifest=json.loads(b13m.read_text());base=load_rows(B13,b13_manifest)
 need(len(base)==6893,'B13 baseline count');bidx={(r['kind'],r['stable_id']):r for r in base};need(len(bidx)==len(base),'B13 duplicate IDs')
 e13m=E13/'evidence.manifest.json';need(sha(e13m)==E13_SHA,'B13 evidence manifest pin');e13_manifest=json.loads(e13m.read_text());e13rows=load_rows(E13,e13_manifest);e13idx={(r['kind'],r['stable_id']):r for r in e13rows}
 need(len(e13rows)==2 and {r['kind'] for r in e13rows}=={'Source'},'B13 evidence baseline')
 mp=B14/'chinese.manifest.json';need(mp.is_file(),'missing B14 manifest');msha=sha(mp);manifest=json.loads(mp.read_text())
 need(manifest['version']==V and manifest['status']=='CANDIDATE' and manifest['rights']=='HOLD','B14 manifest scope')
 emp=E14/'evidence.manifest.json';need(emp.is_file(),'missing B14 evidence manifest');emsha=sha(emp);em=json.loads(emp.read_text())
 need(em['package_id']=='evidence' and em['version']==EV and em['owners']==['EVIDENCE'] and em['status']=='CANDIDATE' and em['rights']=='HOLD' and em['dependencies']==[],'B14 evidence manifest scope')
 need(manifest['dependencies']==[{'package_id':'evidence','version':BEV,'manifest_sha256':E13_SHA},{'package_id':'evidence','version':EV,'manifest_sha256':emsha}],'B14 dependencies')
 evrows=load_rows(E14,em);eidx={(r['kind'],r['stable_id']):r for r in evrows};need(len(evrows)==9 and len(eidx)==9 and all(r['kind']=='Source' for r in evrows),'B14 Source-only evidence record count')
 rows=load_rows(B14,manifest);idx={(r['kind'],r['stable_id']):r for r in rows};need(len(rows)==6907 and len(idx)==len(rows),'B14 Chinese record count/unique IDs')
 for r in base:need(idx[(r['kind'],r['stable_id'])]==rewrite(r),'B13 baseline changed '+r['stable_id'])
 for r in rows:
  for q in refs(r):
   if q['package_id']=='chinese':need(q['version']==V and (q['kind'],q['stable_id']) in idx,'dangling Chinese ref '+q['stable_id']);target=idx[(q['kind'],q['stable_id'])]
   elif q['version']==BEV:need((q['kind'],q['stable_id']) in e13idx,'dangling B13 evidence ref '+q['stable_id']);target=e13idx[(q['kind'],q['stable_id'])]
   else:need(q['version']==EV and (q['kind'],q['stable_id']) in eidx,'dangling B14 evidence ref '+q['stable_id']);target=eidx[(q['kind'],q['stable_id'])]
   need(target['owner']==q['owner'],'typed ref owner '+q['stable_id'])
 for r in evrows:
  for q in refs(r):
   need(q['package_id']=='evidence' and q['version']==EV and (q['kind'],q['stable_id']) in eidx,'B14 evidence ref target');need(eidx[(q['kind'],q['stable_id'])]['owner']==q['owner'],'B14 evidence ref owner')
 evp=D/'source-evidence.json';svp=D/'source-verification-results.json';catp=D/'source-catalog.json'
 for p in (evp,svp,catp):need(p.is_file(),'missing B14 source artifact '+p.name)
 evidence=json.loads(evp.read_text());verification=json.loads(svp.read_text());catalog=json.loads(catp.read_text())
 need(evidence['schema']=='learn-kg-b14-exam-evidence-v1' and evidence['rights']=='HOLD' and evidence['current_hsk3_mapping']=='NONE','B14 source evidence scope')
 need(verification['status']=='SOURCE_BYTES_AND_PAGE_TEXT_HASHES_VERIFIED_LOCALLY' and verification['extractor']=='pypdf==5.9.0' and verification['verified_documents']==9 and verification['verified_pdf_pages']==55 and verification['verified_page_text_hashes']==55,'B14 source verification receipt')
 need(catalog['scope'].startswith('one metadata-complete candidate sample group per HSK level 1-3') and all(x['group_qualification'].startswith('SOURCE_INDEX_FILENAME_GROUP_CANDIDATE') for x in catalog['samples'].values()),'source catalog scope')
 expected={1:{'code':'H11008','items':40,'sections':{'听力':20,'阅读':20},'total_minutes':40,'parts':[5,5,5,5]},2:{'code':'H21008','items':60,'sections':{'听力':35,'阅读':25},'total_minutes':55,'parts':[10,10,10,5]},3:{'code':'H31327','items':80,'sections':{'听力':40,'阅读':30,'书写':10},'total_minutes':90,'parts':[10,10,10,10]}}
 for lev in (1,2,3):
  s=evidence['samples'][str(lev)];ex=expected[lev];q=s['question_paper_structure'];a=s['answer_key_crosscheck'];t=s['listening_transcript_structure']
  need(q['body_test_code']==ex['code'] and sum(v['items'] for v in q['sections'].values())==ex['items'] and q['total_minutes']==ex['total_minutes'] and q['publisher_self_description']=='国家汉办/孔子学院总部编制','question format/publisher self-description '+str(lev))
  need({k:v['items'] for k,v in q['sections'].items()}==ex['sections'],'section counts '+str(lev))
  need(a['body_test_code']==ex['code'] and a['answer_key_item_count']==ex['items'] and a['answer_key_contiguous'] and a['answer_key_item_range']==[1,ex['items']],'answer key coverage '+str(lev))
  need(t['body_test_code']==ex['code'] and t['listening_total_items']==ex['sections']['听力'] and [x['items'] for x in t['listening_parts']]==ex['parts'],'transcript section counts '+str(lev))
  for role in ('question','answer','transcript'):
   d=s['documents'][role];c=catalog['samples'][str(lev)]['documents'][role]
   need(d['sha256']==c['sha256'] and d['bytes']==c['bytes'] and d['file_id']==c['file_id'] and d['source_index_role']==c['source_index_role'] and q['body_test_code']==catalog['samples'][str(lev)]['test_code'] and len(d['page_text_sha256'])==d['page_count'],'source catalog/hash/page binding '+str(lev)+'/'+role)
   src=eidx[('Source',d['source_id'])];loc=idx[('Locator',d['locator_id'])]
   need(src['identifier']=='sha256:'+d['sha256'] and src['recorded_locator']==d['drive_url'] and src['rights']=='HOLD' and src['qualification']=='HOLD','Source identity/rights '+d['source_id'])
   need(loc['owner']=='H04' and loc['source_ref']==ref('evidence',EV,'Source','EVIDENCE',d['source_id']) and loc['attribution']=='RECORDED_NOT_REVERIFIED' and d['drive_path'] in loc['location'],'Locator identity '+d['locator_id'])
  claim=idx[('Claim',f'H04.B14.CLAIM.LEGACY_EXAM_FORMAT.L{lev}')]
  expected_locs=[ref('chinese',V,'Locator','H04',s['documents'][r]['locator_id']) for r in ('question','answer','transcript')]
  need(claim['locator_refs']==expected_locs and claim['topic_id']=='H04.B14.TOPIC.LEGACY_EXAM_FORMAT' and claim['requirement_id']=='H04.B14.REQ.LEGACY_EXAM_EVIDENCE','Claim source/semantic links '+str(lev))
  need(claim['status']=='CANDIDATE' and 'HSK3.0' in claim['negative_boundary'] and '不' in claim['negative_boundary'],'Claim qualification boundary '+str(lev))
 need(len([r for r in evrows if r['kind']=='Source'])==9 and len([r for r in rows if r['kind']=='Locator' and r['stable_id'].startswith('E01.B14.')])==9,'Source/Locator totals')
 need(idx[('Topic','H04.B14.TOPIC.LEGACY_EXAM_FORMAT')]['depth']==1 and idx[('Requirement','H04.B14.REQ.LEGACY_EXAM_EVIDENCE')]['topic_ref']==ref('chinese',V,'Topic','H04','H04.B14.TOPIC.LEGACY_EXAM_FORMAT'),'B14 topic/requirement')
 need(len([r for r in rows if r['kind']=='Claim' and r['stable_id'].startswith('H04.B14.CLAIM.')])==3,'B14 claim count')
 need(not any(r['kind'] in ('TaskSpec','Goal') and r['stable_id'].startswith('H04.B14.') for r in rows),'no unsupported TaskSpec/Goal')
 need(evidence['metadata_conflicts']==verification['metadata_conflicts'] and len(evidence['metadata_conflicts'])==3,'source metadata conflicts retained')
 # Actual importer: Chinese B14 plus both pinned Evidence dependencies.
 key=('chinese',V);ekey=('evidence',EV);bkey=('evidence',BEV)
 catalog_pins={key:ManifestPin(str(mp.relative_to(ROOT)),msha),ekey:ManifestPin(str(emp.relative_to(ROOT)),emsha),bkey:ManifestPin(str(e13m.relative_to(ROOT)),E13_SHA)}
 importer=Importer(ROOT,mode='research',catalog=catalog_pins);result=importer.run(key)
 conns=[importer.connections[x] for x in (key,bkey,ekey)]
 for db in conns:
  need(db.execute('pragma integrity_check').fetchone()==('ok',),'SQLite integrity')
  need(db.execute('pragma foreign_key_check').fetchall()==[],'SQLite foreign keys')
  need(db.execute('pragma query_only').fetchone()==(1,),'SQLite query_only')
 tmap=importer.mapping['record_tables'];c=importer.connections[key];bdb=importer.connections[bkey];edb=importer.connections[ekey]
 sql_counts={k:c.execute('select count(*) from '+tmap[k]['table']).fetchone()[0] for k in ('Requirement','Topic','Claim','Locator','TaskSpec','Goal')}
 need(sql_counts=={'Requirement':20,'Topic':206,'Claim':2153,'Locator':9,'TaskSpec':0,'Goal':0},'B14 Chinese SQL counts')
 need(bdb.execute('select count(*) from '+tmap['Source']['table']).fetchone()==(2,),'B13 evidence SQL baseline')
 need(edb.execute('select count(*) from '+tmap['Source']['table']).fetchone()==(9,),'B14 evidence SQL Source count')
 need(c.execute('select count(*) from '+tmap['Locator']['table']).fetchone()==(9,),'B14 Chinese SQL Locator count')
 assertions=0
 for lev in (1,2,3):
  sid=f'H04.B14.CLAIM.LEGACY_EXAM_FORMAT.L{lev}'
  need(c.execute('select stable_id from '+tmap['Claim']['table']+' where stable_id=?',(sid,)).fetchone()==(sid,),'SQL Claim '+sid);assertions+=1
 for kind,sid in [('Topic','H04.B14.TOPIC.LEGACY_EXAM_FORMAT'),('Requirement','H04.B14.REQ.LEGACY_EXAM_EVIDENCE')]:
  need(c.execute('select stable_id from '+tmap[kind]['table']+' where stable_id=?',(sid,)).fetchone()==(sid,),'SQL '+kind+' '+sid);assertions+=1
 need(edb.execute('select count(*) from '+tmap['Source']['table']).fetchone()==(9,),'SQL evidence Source');assertions+=1
 need(c.execute('select count(*) from '+tmap['Locator']['table']+' where attribution=?',('RECORDED_NOT_REVERIFIED',)).fetchone()==(9,),'SQL locator attribution');assertions+=1
 importer.close()
 for db in conns:
  try:db.execute('select 1');raise AssertionError('SQLite connection not closed')
  except sqlite3.ProgrammingError:pass
 pkg_results={tuple(x['package']):x for x in result['packages']}
 out={'status':'B14_ACTUAL_SOURCE_STRUCTURE_AND_SQL_VERIFIED_CANDIDATE','base_records':len(base),'package_records':len(rows),'added_records':len(rows)-len(base),'evidence_records':len(evrows),'source_records':9,'locator_records':9,'typed_refs':pkg_results[key]['typed_refs'],'evidence_typed_refs':pkg_results[ekey]['typed_refs'],'B13_evidence_typed_refs':pkg_results[bkey]['typed_refs'],'sql_counts':sql_counts,'sqlite_integrity':'ok','foreign_keys':'ok','query_only':1,'connections_closed':True,'targeted_sql_assertions':assertions,'verified_documents':verification['verified_documents'],'verified_pdf_pages':verification['verified_pdf_pages'],'verified_page_text_hashes':verification['verified_page_text_hashes'],'metadata_conflicts':evidence['metadata_conflicts'],'raw_exam_text_stored':False,'raw_exam_files_committed':False,'task_specs_created':0,'goals_created':0,'current_hsk3_mapping':'NONE','source_authority':'UNVERIFIED','rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD'}
 (D/'verify-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
