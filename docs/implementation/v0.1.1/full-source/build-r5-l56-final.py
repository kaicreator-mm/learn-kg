"""Syllabus-first candidate knowledge and practice. Actual source hashes + in-memory consumer."""
import json,re,hashlib,pathlib,sqlite3,collections
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha('task-dag-r5.json')=='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda'
assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
m=json.load(open('reconstructed-parent/chinese.manifest.json'));by={}
for f in m['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in p.open():
   r=json.loads(l);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
def fields(r):return {f['name']:f['value'] for f in r['raw_fields']}
vocab=collections.defaultdict(list)
for r in by.values():
 if r['kind']=='SourceMembership' and r.get('section')=='HSK词汇大纲':vocab[fields(r)['form']].append(r)
dag=json.load(open('task-dag-r5.json'));p=pymupdf.open('syllabus.pdf')
sources={}
for lev,pages in [(5,list(range(32,40))),(6,list(range(40,48)))]:
 rows=[];cur=None
 for n in pages:
  for raw in p[n-1].get_text().splitlines():
   s=raw.strip()
   if not s or s in ['汉考国际','汉','际'] or s.isdigit() or s.startswith('HSK（'):continue
   if re.match(r'^[一二三四五六七八九十]+、',s):
    rows.append((s,[]));cur=None
   elif s=='\uf0d8':
    cur=[];rows[-1][1].append(cur)
   elif cur is not None:cur.append(s)
 ts=[t for n in dag['nodes'] if n['id'] in (f'R5-L{lev}-04',f'R5-L{lev}-05') for t in n['targets']]
 for t,(title,ds) in zip(ts,rows[18:]):
  got=[hashlib.sha256(re.sub(r'\s+','',''.join(v)).encode()).hexdigest() for v in ds]
  assert len(got)==t['descriptor_count'] and got==[v['text_sha256'] for v in t['descriptor_locators']]
  assert fields(by[t['member_id']])['task_title']==title
  sources[lev,t['ordinal']]=t
assert len(sources)==16
res=[]
for lev,n,topic,words,listen,read,lq,la,sq,s2,rq,ra,wq,boundary in json.load(open('r5-l56-final-input.json')):
 t=sources[lev,n];links=[]
 for word in words.split():
  v=vocab[word];assert len(v)==1,word
  mem=v[0];senses=[by[x['stable_id']] for x in mem['semantic_refs'] if x['kind']=='Sense']
  assert len(senses)==1 and senses[0]['status']!='HOLD',word
  links.append({'form':word,'member_id':mem['stable_id'],'sense_id':senses[0]['stable_id'],'source_level':fields(mem)['level'],'gloss':senses[0]['gloss'],'role':'REUSE_EXISTING_CANDIDATE_SENSE','cross_level':fields(mem)['level']!=str(lev)})
 exercises=[
 ('LISTEN',lq,la,'LISTEN_SCRIPT',None),
 ('SPEAK',sq,None,None,['准确回应任务情境','说明理由或条件','区分已发生、计划和未确认信息']),
 ]
 if s2:exercises.append(('SPEAK',s2,None,None,['交代经过与结果','区分实际进展和待确认事项','叙述连贯']))
 exercises += [('READ',rq,ra,'READ_MATERIAL',None)]
 if wq:exercises.append(('WRITE',wq,None,None,['符合指定文体和情境','内容连贯、关键条件完整','遵守语义及事实边界']))
 assert len(exercises)==t['descriptor_count']
 fixtures=[]
 for j,(mod,q,a,material,rubric) in enumerate(exercises):
  d=t['descriptor_locators'][j];assert d['candidate_modality']==('SPEAK_CANDIDATE' if mod=='SPEAK' else mod)
  fixtures.append({'id':f'R5.L{lev}.T{n:02}.D{j+1:02}','descriptor':d,'modality':mod,'prompt':q,'reference_answer':a,'rubric':rubric,'material_key':material,'status':'AUTHORED_CANDIDATE_NOT_EXECUTED','negative_boundary':boundary})
 res.append({'level':lev,'task_ordinal':n,'task_member_id':t['member_id'],'title':fields(by[t['member_id']])['task_title'],'topic':topic,'knowledge_links':links,'materials':{'LISTEN_SCRIPT':{'text':listen,'status':'AUTHORED_SCRIPT_NO_AUDIO'},'READ_MATERIAL':{'text':read,'status':'AUTHORED_NOT_TEXTBOOK'}},'fixtures':fixtures,'boundary':boundary,'status':'RESEARCH_CANDIDATE_NOT_QUALIFIED','textbook_status':'SOURCE_NOT_AVAILABLE'})
assert len(res)==16 and sum(len(x['fixtures']) for x in res)==60
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('CREATE TABLE task(id TEXT PRIMARY KEY,level INTEGER); CREATE TABLE sense(id TEXT PRIMARY KEY); CREATE TABLE link(task TEXT REFERENCES task(id),sense TEXT REFERENCES sense(id),PRIMARY KEY(task,sense)); CREATE TABLE exercise(id TEXT PRIMARY KEY,task TEXT REFERENCES task(id),descriptor_hash TEXT UNIQUE,modality TEXT,payload TEXT);')
db.executemany('insert into task values(?,?)',[(r['task_member_id'],r['level']) for r in res])
db.executemany('insert into sense values(?)',[(s,) for s in sorted({v['sense_id'] for r in res for v in r['knowledge_links']})])
for r in res:
 db.executemany('insert into link values(?,?)',[(r['task_member_id'],v['sense_id']) for v in r['knowledge_links']])
 db.executemany('insert into exercise values(?,?,?,?,?)',[(f['id'],r['task_member_id'],f['descriptor']['text_sha256'],f['modality'],json.dumps(f,ensure_ascii=False)) for f in r['fixtures']])
assert db.execute('select count(*) from exercise').fetchone()==(60,)
assert db.execute('select count(distinct task) from link').fetchone()==(16,)
assert db.execute('select count(*) from link').fetchone()==(80,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
counts=dict(db.execute('select modality,count(*) from exercise group by modality'));assert counts=={'LISTEN':16,'READ':16,'SPEAK':16,'WRITE':12}
for r in res:
 for f in r['fixtures']:
  assert db.execute('select payload from exercise where id=?',(f['id'],)).fetchone() and f['prompt'] and (f['reference_answer'] or f['rubric'])
  assert f['material_key'] is None or f['material_key'] in r['materials']
db.close()
for level,batch,lo,hi in [(5,4,19,24),(5,5,25,28),(6,4,19,24)]:
 rows=[r for r in res if r['level']==level and lo<=r['task_ordinal']<=hi]
 count=sum(len(r['fixtures']) for r in rows);assert len(rows)==hi-lo+1
 out={'task':f'R5-L{level}-{batch:02}','status':'VERIFIED_CANDIDATE_SLICE_NOT_NODE_CLOSURE','source_pins':{'syllabus_sha256':sha('syllabus.pdf'),'dag_sha256':sha('task-dag-r5.json'),'historical_parent_manifest_sha256':sha('reconstructed-parent/chinese.manifest.json')},'counts':{'tasks':len(rows),'descriptor_hashes_rechecked':count,'authored_fixtures':count,'knowledge_links':len(rows)*5,'materials':len(rows)*2,'actual_learners':0,'independent_qualification':0},'records':rows,'methodology':'M09.5: 真实考纲全部源描述精确核对，跨级复用既有Sense，三技能文化任务不机械添加写作；原创文化史实与正式专业证据分账。','limitations':['仅能力描述候选练习与有限词义支持，未覆盖所有子主题、真实文化史实源和独立专业资格。','听力仅原创脚本；未实际学习者执行；无教材，不计教材覆盖。']}
 P(f'r5-l{level}-{batch:02}-candidate-knowledge.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS 16 tasks 60 descriptors 80 sense links 32 materials',counts)
