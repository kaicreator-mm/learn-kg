"""R4-C4 task support projection, independent of canonical Relation vocabulary.
Usage: python build-r4-c4-task25-26-routes.py PARENT_DIR PILOT_INDEX INPUT_JSON OUTPUT_DIR
No formal relations, qualification, persistent SQLite or learner scores.
"""
import pathlib,json,hashlib,sqlite3,collections,sys
P=pathlib.Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
parent,index,source,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
assert sha(parent/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
assert sha(index)=='85f48926b1854a677650ec3bb380dfeec87f7ac090e78d1b0c6ae0643d4d02d4'
m=read(parent/'chinese.manifest.json');by={}
for f in m['files']:
 p=parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in p.open():
   r=json.loads(l);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
a=read(index); rows={r['ordinal']:r for r in a['members']}; base=a['routes'];assert len(rows)==1000 and len(base)==1002
spec=read(source); tasks={t['n']:t for t in spec['tasks']};assert set(tasks)=={25,26}
for n,t in tasks.items():
 target=f'H04.B19K.T4.{n:02}.MEMBER';t['member_id']=target
 record=by[target]; fields={f['name']:f['value'] for f in record['raw_fields']}
 assert record['section']=='HSK任务大纲' and fields['level']=='4' and fields['task_title'].endswith(t['title'])
 assert len(t['descriptors'])==int(fields['descriptor_count'])
 comp=by[record['semantic_refs'][0]['stable_id']];assert comp['kind']=='Competency'
 t['competency_id']=comp['stable_id'];t['status']='CANDIDATE_NOT_QUALIFIED'
 assert {d['modality'] for d in t['descriptors']}==({'LISTEN','SPEAK','READ','WRITE'} if n==25 else {'LISTEN','SPEAK','READ'})
 for d in t['descriptors']:d['status']='AUTHORED_NOT_EXECUTED';d['descriptor_id']=f'R4C4.T{n}.D{d["ordinal"]}'
routes=[]
for n,i,w,example,boundary in spec['mappings']:
 member=rows[i]; assert member['disposition']=='CANDIDATE'
 r=by[member['member_id']];s=by[member['historical_sense_id']];assert r['ordinal']==i and s['kind']=='Sense'
 fields={f['name']:f['value'] for f in r['raw_fields']};assert fields['form']==w and fields['level']=='4' and w in example
 assert s['stable_id'] in [x['stable_id'] for x in r['semantic_refs']]
 prior=[b for b in base if b['ordinal']==i and b['status']=='CANDIDATE_NOT_QUALIFIED'];assert len(prior)==1
 target=tasks[n]['member_id']; assert prior[0]['task_member_id']!=target
 routes.append(dict(route_id=f'R4C4.V{i:05}.T{n:02}.SUPPORT',ordinal=i,member_id=r['stable_id'],knowledge_id=s['stable_id'],knowledge_kind='Sense',task_member_id=target,source='PROJECT_AUTHORED_SECONDARY_TASK_SUPPORT',status='CANDIDATE_NOT_QUALIFIED',prior_route_id=prior[0]['route_id'],original_word_source=member['source'],word=w,authored_example=example,negative_boundary=boundary,scope='场景辅助词汇，非官方必需词、非先修、非新的教材词汇定位。'))
assert len(routes)==10 and len({r['route_id'] for r in routes})==10
assert len({(r['ordinal'],r['task_member_id']) for r in routes+base if r['status']=='CANDIDATE_NOT_QUALIFIED'})==960
assert not {r['route_id'] for r in routes}&{r['route_id'] for r in base}
# Keep held routes intact. For index replay, compare entire serialized route, not just the key.
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('CREATE TABLE member(ordinal INTEGER PRIMARY KEY,disposition TEXT); CREATE TABLE task(id TEXT PRIMARY KEY); CREATE TABLE route(id TEXT PRIMARY KEY,ordinal INTEGER REFERENCES member(ordinal),task_id TEXT REFERENCES task(id),status TEXT,payload TEXT NOT NULL);')
db.executemany('INSERT INTO member VALUES(?,?)',[(i,r['disposition']) for i,r in rows.items()])
db.executemany('INSERT INTO task VALUES(?)',[(r['stable_id'],) for r in by.values() if r['kind']=='SourceMembership' and r.get('section')=='HSK任务大纲'])
def load(rs):
 with db:
  for r in rs:
   payload=json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))
   old=db.execute('SELECT payload FROM route WHERE id=?',(r['route_id'],)).fetchone()
   if old is not None:
    if old[0]!=payload:raise ValueError('CONFLICTING_ROUTE_ID')
   else:db.execute('INSERT INTO route VALUES(?,?,?,?,?)',(r['route_id'],r['ordinal'],r['task_member_id'],r['status'],payload))
load(base);load(routes); first=db.total_changes;load(routes);assert db.total_changes==first
bad=dict(routes[0],negative_boundary='conflicting content')
try:load([bad]);raise AssertionError('conflict should reject')
except ValueError as e:assert str(e)=='CONFLICTING_ROUTE_ID'
assert db.execute('SELECT count(*) FROM route').fetchone()==(1012,)
assert db.execute("SELECT count(*) FROM route WHERE status='HOLD_PENDING_INDEPENDENT_REVIEW'").fetchone()==(52,)
assert db.execute("SELECT count(*) FROM route r JOIN member m ON r.ordinal=m.ordinal WHERE r.status='CANDIDATE_NOT_QUALIFIED' AND m.disposition='HOLD'").fetchone()==(0,)
counts=dict(db.execute("SELECT task_id,count(*) FROM route WHERE status='CANDIDATE_NOT_QUALIFIED' GROUP BY task_id"))
assert len(counts)==30 and sum(counts.values())==960 and counts[tasks[25]['member_id']]==6 and counts[tasks[26]['member_id']]==4
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
result={'task':'R4-C4','stage':'TASK25_26_CONTEXT_AND_SECONDARY_ROUTE_DELTA','status':'CANDIDATE_NOT_QUALIFIED','parent_ref':'7a58506b19e7fae93ffa2e7881933fdd783c50af','sources':{'parent_manifest_sha256':sha(parent/'chinese.manifest.json'),'prior_route_index_sha256':sha(index),'syllabus_sha256':'ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941','syllabus_pages_visually_read':[29,30],'textbook_sha256':{'4A':'5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68','4B':'ca041a0ff1cad6ec64bbceb7eb89dde0c8e9907e1fc5bb05d8b1d574ef0f562f'},'textbook_pages_visually_read':{'4A':[20],'4B':[12,110,123]}},'tasks':list(tasks.values()),'routes':routes,'counts':{'new_secondary_routes':10,'new_original_descriptor_fixtures':7,'task_coverage_with_nonheld_lexical_support':30,'total_tasks':30,'nonheld_route_candidates':960,'held_routes':52,'all_route_candidates':1012,'distinct_syllabus_word_members':1000,'formal_relations_added':0,'independent_qualified_descriptors_added':0},'index_validation':{'duplicate_exact_replay_changes':0,'conflicting_same_id_rejected':True,'foreign_key_violations':0,'integrity':'ok','task_counts':counts,'scope':'research sidecar; canonical parent unchanged; no new canonical import run'},'methodology':{'id':'M09.3','lesson':'任务支持为多对多关系，保留原主映射并增加限定场景辅助路由；完整表达不机械拆成词汇义项。考纲模态与练习模态精确对账；文本、朗读脚本、真实音频及已执行表现分离。重复回放要求内容完全相同，同ID异内容拒绝。'},'limitations':['新增10条仅为辅助候选映射，未扩展正式Relation契约；不等于30任务完整能力达成或139描述验收。','7项练习未执行、听力未录音或复听；未增加教材词汇定位。','50义项HOLD、296教材位置、独立评价及正式发布仍待处理。']}
dump(out/'r4-c4-task25-26-route-delta.json',result)
print(json.dumps({'counts':result['counts'],'validation':{k:v for k,v in result['index_validation'].items() if k!='task_counts'},'sha256':sha(out/'r4-c4-task25-26-route-delta.json')},ensure_ascii=False))
