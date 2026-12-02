"""B13 exact B12 successor, source membership and actual SQLite verification."""
import collections,hashlib,json,pathlib,sqlite3,sys
D=pathlib.Path(__file__).resolve().parent;ROOT=pathlib.Path(__file__).resolve().parents[4]
B12=ROOT/'knowledge/v0.1.1/chinese-integrated-b12';B13=ROOT/'knowledge/v0.1.1/chinese-integrated-b13';E13=ROOT/'knowledge/v0.1.1/hsk-task-topic-b13-evidence'
V='0.1.1-hsk-integrated-b13';EV='0.1.1-hsk-task-topic-b13';B12_SHA='e24333aa811ea10e133a8314ffeeea175f867f8bdce4357489f79879821f0119'
B13_SHA='fd99b76080746efc7d5434e7a639a6542a32db133ea845c0fc26da77bd5d1232';E13_SHA='a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254'
EVIDENCE_SHA='a274ea1e4f74365946360190fb34e2167f56c8339ac7a7fb092309ff28e9c70b'
SOURCE_VERIFY_SHA='616b38b44955e5bff050296847debc2ab25ed87fddbcab04ee59bda009bfeadb'
sys.path.insert(0,str(ROOT));from tools.knowledge_import.importer import Importer,ManifestPin
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(kind,owner,id):return dict(package_id='chinese',version=V,kind=kind,owner=owner,stable_id=id)
def need(x,m):
 if not x:raise AssertionError(m)
def rewrite(x):
 if isinstance(x,list):return [rewrite(v) for v in x]
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:
   need(x['package_id']=='chinese' and x['version']=='0.1.1-hsk-integrated-b12','bad B12 ref')
   return {**x,'version':V}
  return {k:rewrite(v) for k,v in x.items()}
 return x
def refs(x):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','kind','owner','stable_id'}:yield x
  else:
   for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def main():
 bm=B12/'chinese.manifest.json';need(sha(bm)==B12_SHA,'B12 manifest pin')
 base=[]
 for f in json.loads(bm.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  p=B12/f['path'];need(sha(p)==f['sha256'],'B12 shard '+f['path']);base+=list(map(json.loads,p.read_text().splitlines()))
 need(len(base)==6191,'B12 base count');bidx={(r['kind'],r['stable_id']):r for r in base};need(len(bidx)==len(base),'B12 duplicate IDs')
 mp=B13/'chinese.manifest.json';need(sha(mp)==B13_SHA,'B13 manifest hash')
 manifest=json.loads(mp.read_text());need(manifest['version']==V and manifest['status']=='CANDIDATE' and manifest['rights']=='HOLD','B13 manifest scope')
 emp=E13/'evidence.manifest.json';need(sha(emp)==E13_SHA,'B13 evidence manifest hash')
 em=json.loads(emp.read_text());need(em['package_id']=='evidence' and em['version']==EV and em['owners']==['EVIDENCE'] and em['status']=='CANDIDATE' and em['rights']=='HOLD' and em['dependencies']==[],'B13 evidence manifest scope')
 need(manifest['dependencies']==[{'package_id':'evidence','version':EV,'manifest_sha256':E13_SHA}],'B13 direct evidence dependency pin')
 evidence_rows=[]
 for f in em['files']:
  p=E13/f['path'];need(p.is_file() and sha(p)==f['sha256'],'B13 evidence shard hash')
  rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B13 evidence shard count');evidence_rows+=rr
 need(len(evidence_rows)==2 and all(r['kind']=='Source' and r['owner']=='EVIDENCE' for r in evidence_rows),'B13 evidence source records')
 eidx={(r['kind'],r['stable_id']):r for r in evidence_rows};need(len(eidx)==len(evidence_rows),'B13 evidence duplicate IDs')
 rows=[]
 for f in manifest['files']:
  p=B13/f['path'];need(p.is_file() and sha(p)==f['sha256'],'B13 shard hash '+f['path'])
  if f['format']=='JSONL_RECORDS':
   rr=list(map(json.loads,p.read_text().splitlines()));need(len(rr)==f['record_count'],'B13 shard count');rows+=rr
 need(len(rows)==6893 and not any(r['kind']=='Source' for r in rows),'B13 Chinese package record count/source separation');idx={(r['kind'],r['stable_id']):r for r in rows};need(len(idx)==len(rows),'B13 duplicate IDs')
 for r in base:need(idx[(r['kind'],r['stable_id'])]==rewrite(r),'B12 baseline changed '+r['stable_id'])
 def target(r,kind=None):
  need(set(r)=={'package_id','version','kind','owner','stable_id'},'typed ref shape')
  if kind:need(r['kind']==kind,'typed ref kind')
  if r['package_id']=='chinese':need(r['version']==V and (r['kind'],r['stable_id']) in idx,'Chinese typed ref target');q=idx[(r['kind'],r['stable_id'])]
  else:need(r['package_id']=='evidence' and r['version']==EV and (r['kind'],r['stable_id']) in eidx,'evidence typed ref target');q=eidx[(r['kind'],r['stable_id'])]
  need(q['owner']==r['owner'],'typed ref owner');return q
 for r in rows:
  for q in refs(r):target(q)
 evp=D/'task-topic-evidence.json';need(sha(evp)==EVIDENCE_SHA,'source evidence hash')
 ev=json.loads(evp.read_text());need(ev['scope']=='HSK1-3_ONLY' and ev['rights']=='HOLD','evidence scope')
 svp=D/'source-verification-results.json';need(sha(svp)==SOURCE_VERIFY_SHA,'source verification receipt hash')
 sv=json.loads(svp.read_text());need(sv['status']=='SOURCE_BYTES_AND_PAGE_TEXT_HASH_VERIFIED_LOCALLY' and sv['extractor']=='pypdf==5.9.0' and sv['source_authority']=='UNVERIFIED' and sv['rights']=='HOLD','source verification status')
 need(sv['verified_page_text_hashes']==24 and sv['syllabus_sha256']==ev['sources']['syllabus']['sha256'] and sv['ability_sha256']==ev['sources']['ability']['sha256'],'source byte/page verification receipt')
 for name in ('syllabus','ability'):
  need(ev['sources'][name]['drive_file_id']==sv['source_drive_metadata'][name]['drive_file_id'] and ev['sources'][name]['drive_locator']==sv['source_drive_metadata'][name]['drive_locator'],'Drive source locator binding '+name)
 expected={1:{'tasks':15,'topics':(5,15,30)},2:{'tasks':17,'topics':(5,18,34)},3:{'tasks':22,'topics':(6,22,54)}}
 source_ids={'H04.B13.SOURCE.SYLLABUS','H04.B13.SOURCE.ABILITY'}
 sources=[r for r in evidence_rows if r['kind']=='Source' and r['stable_id'].startswith('H04.B13')]
 need(len(sources)==2 and {r['stable_id'] for r in sources}==source_ids,'two B13 source records')
 need(all(r['status']=='HOLD' and r['rights']=='HOLD' and r['qualification']=='HOLD' for r in sources),'source qualification/rights hold')
 for r in sources:
  src=ev['sources']['syllabus' if r['stable_id'].endswith('SYLLABUS') else 'ability']
  need(r['identifier']=='sha256:'+src['sha256'] and r['recorded_locator']==src['drive_locator'] and src['drive_file_id'] in r['bibliography'],'source Drive locator/identity '+r['stable_id'])
 std=idx[('Standard','H04.B13.STANDARD.HSK')];need(std['status']=='CANDIDATE' and std['effective_date'] is None and len(std['source_refs'])==2,'standard status')
 bands={lev:idx[('StandardBand',f'H04.B13.BAND.L{lev}')] for lev in (1,2,3)}
 comps={lev:idx[('Competency',f'H04.B13.COMPETENCY.L{lev}')] for lev in (1,2,3)}
 claims={lev:idx[('Claim',f'H04.B13.CLAIM.ABILITY.L{lev}')] for lev in (1,2,3)}
 reqs={lev:idx[('Requirement',f'H04.B13.REQ.L{lev}')] for lev in (1,2,3)}
 all_topic_paths={}
 topic_counts={};task_counts={};membership_counts=collections.Counter()
 for lev in (1,2,3):
  key=str(lev);data=ev['levels'][key];ex=expected[lev]
  need(len(data['tasks'])==ex['tasks'],'task count '+key)
  tc=data['topic_counts'];need((tc['level1'],tc['level2'],tc['level3'])==ex['topics'],'topic count '+key)
  band=bands[lev];need(band['standard_ref']['stable_id']==std['stable_id'] and band['raw_band']==data['raw_band'],'band binding '+key)
  req=reqs[lev];need(req['topic_ref']['stable_id'].startswith(f'H04.B13.TOPIC.L{lev}.') and req['coverage_status']=='PARTIAL_CANDIDATE_SOURCE_TAXONOMY','requirement binding '+key)
  claim=claims[lev];comp=comps[lev];dimension_claim=idx[('Claim',f'H04.B13.CLAIM.TASK_DIMENSIONS.L{lev}')];topic_map_claim=idx[('Claim',f'H04.B13.CLAIM.TASK_TOPIC_MAP.L{lev}')];topic_membership_claim=idx[('Claim',f'H04.B13.CLAIM.TOPIC_MEMBERSHIP.L{lev}')]
  expected_claims=[ref('Claim','H04',claim['stable_id']),ref('Claim','H04',dimension_claim['stable_id'])]
  need(claim['statement'].startswith(f'HSK{lev}：') and dimension_claim['claim_type']=='HSK_TASK_DERIVED_COMPETENCY_DIMENSIONS' and topic_map_claim['claim_type']=='HSK_TASK_TOPIC_MAPPING_CANDIDATE' and comp['claim_refs']==expected_claims,'ability/dimension claims '+key)
  need(comp['evidence_refs']==expected_claims and comp['dimensions']==data['ability']['dimensions'],'competency evidence/dimensions '+key)
  need(any(p['json_pointer']==f'/levels/{key}/tasks' for p in dimension_claim['provenance']) and any(p['json_pointer']==f'/levels/{key}/tasks' for p in comp['provenance']),'competency task-derived dimension provenance '+key)
  # Check every Topic node and its exact parent relation.
  pathrefs={z['path']:ref('Topic','H04',f'H04.B13.TOPIC.L{lev}.{z["ordinal"]:03d}') for z in data['topics']}
  all_topic_paths[lev]=pathrefs;topic_counts[lev]=len(data['topics']);task_counts[lev]=len(data['tasks'])
  for z in data['topics']:
   t=target(pathrefs[z['path']],'Topic');need(t['label']==z['label'] and t['depth']==z['depth'],'topic identity '+z['path'])
   expected_parent=pathrefs[z['parent_path']]['stable_id'] if z['parent_path'] else None
   actual_parent=t['parent_ref']['stable_id'] if t['parent_ref'] else None
   need(actual_parent==expected_parent,'topic parent '+z['path'])
   mid=f'H04.B13.MEMBERSHIP.TOPIC.L{lev}.{z["ordinal"]:03d}';m=idx[('SourceMembership',mid)]
   need(m['semantic_refs']==[] and m['section'].startswith('HSK话题大纲/'),'topic source membership '+z['path'])
   need(m['printed_page']==z['printed_page'] and m['mapping_status']=='CANDIDATE_MAPPED','topic source page/mapping '+z['path'])
   rid=f'H04.B13.REL.SCOPE_TOPIC.L{lev}.TOPIC.{z["ordinal"]:03d}';rel=idx[('Relation',rid)]
   need(rel['relation_type']=='scope_topic' and rel['from_ref']==ref('SourceMembership','H04',mid) and rel['to_ref']==pathrefs[z['path']],'topic source membership relation '+rid)
   need(rel['claim_refs']==[ref('Claim','H04',topic_membership_claim['stable_id'])] and rel['automatic_inverse'] is False and rel['automatic_transitive'] is False,'topic membership relation claim/flags '+rid)
   membership_counts['topic']+=1;membership_counts['topic_scope_topic']+=1
  # Task membership links to the level competency and all declared topic paths.
  for z in data['tasks']:
   mid=f'H04.B13.MEMBERSHIP.TASK.L{lev}.{z["ordinal"]:02d}';m=idx[('SourceMembership',mid)]
   need(m['raw_fields'][1]['value']==z['title'] and m['printed_page']==z['printed_page'],'task title/page '+str(lev)+'/'+str(z['ordinal']))
   need(m['semantic_refs']==[ref('Competency','H04',comp['stable_id'])],'task competency link')
   need(m['raw_fields'][4]['value']=='；'.join(z['topic_paths']),'task candidate topic paths '+str(lev)+'/'+str(z['ordinal']))
   topic_map_claim=idx[('Claim',f'H04.B13.CLAIM.TASK_TOPIC_MAP.L{lev}')]
   for topic_ordinal,path in enumerate(z['topic_paths'],1):
    rid=f'H04.B13.REL.SCOPE_TOPIC.L{lev}.{z["ordinal"]:02d}.{topic_ordinal:02d}';rel=idx[('Relation',rid)]
    need(rel['relation_type']=='scope_topic' and rel['from_ref']==ref('SourceMembership','H04',mid) and rel['to_ref']==pathrefs[path],'task scope-topic relation '+rid)
    need(rel['claim_refs']==[ref('Claim','H04',topic_map_claim['stable_id'])] and rel['automatic_inverse'] is False and rel['automatic_transitive'] is False,'task scope-topic relation claim/flags '+rid)
    membership_counts['scope_topic']+=1
   membership_counts['task']+=1
  # Ability membership is a source descriptor, not performance evidence.
  am=idx[('SourceMembership',f'H04.B13.MEMBERSHIP.ABILITY.L{lev}')]
  need(am['semantic_refs']==[ref('Competency','H04',comp['stable_id'])],'ability membership')
  membership_counts['ability']+=1
 need(membership_counts=={'topic':189,'task':54,'ability':3,'scope_topic':56,'topic_scope_topic':189},'membership/relation counts')
 need(sum(1 for r in rows if r['kind']=='Relation' and r['stable_id'].startswith('H04.B13.REL.SCOPE_TOPIC.'))==245,'scope-topic relation total')
 need(sum(topic_counts.values())==189 and sum(task_counts.values())==54,'cumulative topic/task totals')
 need(not any(r['kind'] in ('Goal','TaskSpec') and r['stable_id'].startswith('H04.B13.') for r in rows),'no false Goal/TaskSpec promotion')
 # Actual importer and read-only SQL consumption.
 key=('chinese',V);ekey=('evidence',EV);d=Importer(ROOT,mode='research',catalog={key:ManifestPin(str(mp.relative_to(ROOT)),sha(mp)),ekey:ManifestPin(str(emp.relative_to(ROOT)),sha(emp))});result=d.run(key);c=d.connections[key];ec=d.connections[ekey];t=d.mapping['record_tables']
 for db in (c,ec):
  need(db.execute('pragma integrity_check').fetchone()==('ok',),'SQLite integrity')
  need(db.execute('pragma foreign_key_check').fetchall()==[],'SQLite foreign keys')
  need(db.execute('pragma query_only').fetchone()==(1,),'SQLite query_only')
 evidence_source_count=ec.execute('select count(*) from '+t['Source']['table']).fetchone()[0]
 need(evidence_source_count==2,'evidence SQLite source count')
 counts={k:c.execute('select count(*) from '+t[k]['table']).fetchone()[0] for k in ('Requirement','Topic','Claim','Standard','StandardBand','Competency','SourceMembership','Relation','Lexeme','Sense','Construction')}
 need(counts=={'Requirement':19,'Topic':205,'Claim':2150,'Standard':1,'StandardBand':3,'Competency':3,'SourceMembership':246,'Relation':245,'Lexeme':1093,'Sense':1098,'Construction':72},'SQL counts')
 assertions=0
 for lev in (1,2,3):
  for kind,sid in [('StandardBand',f'H04.B13.BAND.L{lev}'),('Competency',f'H04.B13.COMPETENCY.L{lev}'),('Requirement',f'H04.B13.REQ.L{lev}')]:
   need(c.execute('select stable_id from '+t[kind]['table']+' where stable_id=?',(sid,)).fetchone()==(sid,),'SQL '+kind+' '+sid);assertions+=1
 for sid in ('H04.B13.SOURCE.SYLLABUS','H04.B13.SOURCE.ABILITY'):
  need(ec.execute('select stable_id from '+t['Source']['table']+' where stable_id=?',(sid,)).fetchone()==(sid,),'SQL evidence Source '+sid);assertions+=1
 need(c.execute('select stable_id from '+t['Standard']['table']+' where stable_id=?',('H04.B13.STANDARD.HSK',)).fetchone()==('H04.B13.STANDARD.HSK',),'SQL Standard');assertions+=1
 need(c.execute('select count(*) from '+t['SourceMembership']['table']+' where section like ?',( 'HSK任务大纲/%',)).fetchone()==(54,),'SQL task memberships');assertions+=1
 need(c.execute('select count(*) from '+t['SourceMembership']['table']+' where section like ?',( 'HSK话题大纲/%',)).fetchone()==(189,),'SQL topic memberships');assertions+=1
 need(c.execute('select count(*) from '+t['SourceMembership']['table']+' where section=?',('HSK能力描述',)).fetchone()==(3,),'SQL ability memberships');assertions+=1
 need(c.execute('select count(*) from '+t['Relation']['table']+' where relation_type=? and stable_id like ?',('scope_topic','H04.B13.REL.SCOPE_TOPIC.%')).fetchone()==(245,),'SQL scope-topic relations');assertions+=1
 d.close()
 for db in (c,ec):
  try:db.execute('select 1');raise AssertionError('connection not closed')
  except sqlite3.ProgrammingError:pass
 chinese_result=next(z for z in result['packages'] if z['package']==['chinese',V]);evidence_result=next(z for z in result['packages'] if z['package']==['evidence',EV])
 out={'status':'B13_ACTUAL_IMPORT_SOURCE_MEMBERSHIP_AND_SQL_VERIFIED_CANDIDATE','base_records':len(base),'package_records':len(rows),'evidence_records':len(evidence_rows),'evidence_sql_source_count':evidence_source_count,'total_records_across_packages':len(rows)+len(evidence_rows),'typed_refs':chinese_result['typed_refs'],'evidence_typed_refs':evidence_result['typed_refs'],'counts':counts,'topic_counts':{str(k):topic_counts[k] for k in topic_counts},'task_counts':{str(k):task_counts[k] for k in task_counts},'membership_counts':dict(membership_counts),'scope_topic_relations':245,'sqlite_integrity':'ok','foreign_keys':'ok','query_only':1,'connection_closed':True,'targeted_sql_assertions':assertions,'source_byte_and_page_hash_verification':'PASS_LOCAL','source_authority':'UNVERIFIED','rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD','learner_achievement_evidence':False,'actual_exam_items_created':False}
 (D/'verify-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
