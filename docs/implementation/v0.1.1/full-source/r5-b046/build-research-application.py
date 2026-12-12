import pathlib,json,hashlib,sqlite3,collections
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent;S=R/'r5-b046-src'
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
assert sha(R/'r5-b045/research-evidence.json')=='68346e43e7516e66c3286cdd590d0c921765057abee52a5f92abcaeee3306fe2'
assert sha(R/'r5-b044/unified-navigation.json')=='12d354ec200092819c53f26a54a078893e505ed1301e74c0408f08548bfddf1b'
idx={r['sha256']:r for r in map(json.loads,(R/'r5-b045-src/sources.jsonl').open())}
assert sha(R/'r5-b045-src/sources.jsonl')=='de94eabcb2065f22dde7d8e72e4d202dfb90f8e797addebd7ca4e46c8018259d'
nav=read(R/'r5-b044/unified-navigation.json');mf=read(R/'r5-b043/fresh5/manifest.json');assert sha(R/'r5-b043/fresh5/manifest.json')=='35958056d57684ccb55f37cf2e513915554430c0e57506c5ca6fcdf8ae5a5041'
assert sha(R/'r5-b043/fresh5/fixtures.json')==mf['files']['fixtures.json']
cat=read(R/'r5-b043/fresh5/fixtures.json');d=read(H/'evidence-input.json');sources={};claims={};apps={}
for i,path,h,title,scope,drive in d['sources']:
 assert sha(S/path)==h
 if i=='STD':assert read(R/'r5-b045/research-evidence.json')['sources']['STD']['sha256']==h
 else:assert idx[h]['preferred_file_id']==drive
 sources[i]={'sha256':h,'title':title,'scope':scope,'drive_id':drive,'identity':'INHERITED_EXACT_STANDARD' if i=='STD' else 'EXACT_HISTORICAL_INDEX_MATCH'}
for i,s,ps,k,c,b in d['claims']:
 assert s in sources and ps and c and b
 claims['R5.046.'+i]={'source':s,'pages':ps,'kind':k,'claim':c,'boundary':b,'status':'CANDIDATE'}
for a in d['apps']:
 a=dict(a);a['claims']=['R5.046.'+i for i in a['claims']];assert set(a['claims'])<=claims.keys()
 f=cat[a['target']];n=nav['fixtures'][a['target']];assert all(f[k]==n[k] for k in ('fixture_id','descriptor_sha256','task_member_id','modality'))
 a['binding']={**n,'existing_review_points':f['reference'],'optional_support':[x for x in nav['support'] if x['target_type']=='TASK' and x['target_id']==f['task_member_id']]}
 assert len(a['binding']['optional_support'])==5
 assert len(a['points'])==3 and any(p[0]=='INDEPENDENT' for p in a['phases'])
 a['qualification']='NONE';a['origin']='PROJECT_AUTHORED_TRANSFER_CANDIDATE';apps[a['id']]=a
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table s(id text primary key);create table c(id text primary key,s text references s(id));create table a(id text primary key);create table l(a text references a(id),c text references c(id),primary key(a,c));')
db.executemany('insert into s values(?)',[(i,) for i in sources]);db.executemany('insert into c values(?,?)',[(i,x['source']) for i,x in claims.items()]);db.executemany('insert into a values(?)',[(i,) for i in apps]);db.executemany('insert into l values(?,?)',[(i,c) for i,a in apps.items() for c in a['claims']])
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
counts={'new_research_sources':3,'standard_followup_pages':1,'claims':len(claims),'applications':len(apps),'authored_transfer_tasks':3,'review_points':sum(len(a['points']) for a in apps.values()),'inherited_task_support_links':sum(len(a['binding']['optional_support']) for a in apps.values()),'new_canonical_records':0,'actual_learner_attempts':0}
limits=['限定章节阅读，不计全文或独立专业资格。','标准与旧考试、新考纲各自身份不变；标准PDF12本轮未成功目视读取。','转移任务是原创候选，不计入589正式研究目录或真实学习效果；现有练习及评价点保持。']
dump(H/'research-application.json',{'status':'PASS_BOUND_RESEARCH_APPLICATION','sources':sources,'claims':claims,'applications':apps,'counts':counts,'limits':limits})
print(counts)
