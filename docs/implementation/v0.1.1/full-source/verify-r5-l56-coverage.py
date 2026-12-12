"""Complete task/descriptor candidate coverage reconciliation, not level qualification."""
import hashlib,json,pathlib,collections,sqlite3
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
dag=json.load(open('task-dag-r5.json'));assert sha('task-dag-r5.json')=='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda'
target={t['member_id']:t for n in dag['nodes'] if n['id'].startswith(('R5-L5-','R5-L6-')) for t in n.get('targets',[])}
assert len(target)==52
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table task(id text primary key,level integer,ordinal integer, unique(level,ordinal));create table descriptor(task text references task(id),ordinal integer,hash text,modality text,primary key(task,ordinal));create table candidate(id text primary key,task text,ordinal integer,hash text,modality text,source text,pointer text,unique(task,ordinal),foreign key(task,ordinal) references descriptor(task,ordinal));')
for mid,t in target.items():
 lev=int(t['level']);db.execute('insert into task values(?,?,?)',(mid,lev,t['ordinal']))
 db.executemany('insert into descriptor values(?,?,?,?)',[(mid,d['ordinal'],d['text_sha256'],d['candidate_modality']) for d in t['descriptor_locators']])
pins={};seen=set();summ={};records=[]
for lev,num in [(5,5),(6,4)]:
 for n in range(1,num+1):
  f=P(f'r5-l{lev}-{n:02}-candidate-knowledge.json');d=json.load(f.open());pins[f.name]=sha(f)
  for j,r in enumerate(d['records']):
   mid=r['task_member_id'];t=target[mid];assert mid not in seen and r['level']==lev and r['task_ordinal']==t['ordinal'];seen.add(mid)
   assert r['textbook_status']=='SOURCE_NOT_AVAILABLE' and len(r['knowledge_links'])==5 and len(r['fixtures'])==t['descriptor_count']
   assert r['materials']['LISTEN_SCRIPT']['status']=='AUTHORED_SCRIPT_NO_AUDIO'
   assert r['materials']['READ_MATERIAL']['status']=='AUTHORED_NOT_TEXTBOOK'
   for k,(x,loc) in enumerate(zip(r['fixtures'],t['descriptor_locators'])):
    assert x['descriptor']==loc and x['status']=='AUTHORED_CANDIDATE_NOT_EXECUTED'
    assert x['modality']==loc['candidate_modality'].replace('_CANDIDATE','') and x['prompt'] and (x['reference_answer'] or x['rubric'])
    db.execute('insert into candidate values(?,?,?,?,?,?,?)',(x['id'],mid,loc['ordinal'],loc['text_sha256'],x['modality'],f.name,f'/records/{j}/fixtures/{k}'))
   records.append({'level':lev,'task_member_id':mid,'task_ordinal':t['ordinal'],'descriptor_count':t['descriptor_count'],'source':f.name,'json_pointer':f'/records/{j}','qualification':'CANDIDATE_ONLY'})
 assert len([r for r in records if r['level']==lev])==(28 if lev==5 else 24)
assert seen==set(target)
assert db.execute('select count(*) from descriptor d left join candidate c on d.task=c.task and d.ordinal=c.ordinal where c.id is null or c.hash<>d.hash').fetchone()==(0,)
assert db.execute('select count(*) from candidate').fetchone()==(206,)
assert db.execute('select count(distinct hash) from candidate').fetchone()==(205,)
shared=db.execute('select task,ordinal from candidate where hash=? order by task',('f6fba9f2de8b7f3abec6298a2047ffc9f35a6f88c7589ab821b70c3c5a8f6f69',)).fetchall()
assert shared==[('H04.B19K.T5.22.MEMBER',3),('H04.B19K.T6.18.MEMBER',3)]
for lev,tcount,dcount in [(5,28,109),(6,24,97)]:
 q=db.execute('select modality,count(*) from candidate c join task t on c.task=t.id where level=? group by modality',(lev,)).fetchall()
 assert sum(v for _,v in q)==dcount
 summ[str(lev)]={'task_candidates':tcount,'task_denominator':tcount,'descriptor_fixture_candidates':dcount,'descriptor_denominator':dcount,'modality_counts':dict(q),'textbook_evidence_coverage':None,'actual_audio':0,'actual_learner_executions':0,'independent_qualification':0,'complete_level':False}
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
out={'status':'ALL_L5_L6_TASK_DESCRIPTOR_CANDIDATES_RECONCILED','task_count':52,'descriptor_count':206,'distinct_text_hashes':205,'identical_text_distinct_memberships':shared,'source_files':pins,'levels':summ,'records':records,'methodology':'M09.5: 以固定考纲任务及描述哈希为分母，按任务成员与描述序号逐项唯一对账，文本哈希只用于证据一致性，保留跨级相同描述，保留实际技能模态；候选覆盖与完整等级、教材证据、真实音频和专业验收分离。','remaining':['全部52任务的子主题广度、语法/汉字/词义/文化事实专项专业核定未完成。','教材、真实音频、真实学习者评价以及完整等级交付尚未完成。']}
P('r5-l56-task-descriptor-coverage-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(summ)
