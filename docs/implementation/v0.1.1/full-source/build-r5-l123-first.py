"""Generate bounded original application fixtures from exact syllabus descriptors.
Heuristic original candidate modality is retained; mixed receptive/productive requirements get explicit response modes."""
import json,hashlib,pathlib,re,collections,sqlite3
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha('task-dag-r5.json')=='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda'
q=read('r5-l123-query-receipt.json')
assert sha('r5-l123-query-receipt.json')=='d29e24ae7859f942fe3508f2527562b14b42545c824bb08e6357f468bf8215e9'
vocab=collections.defaultdict(list)
packages={}
for lev in (1,2,3):
 n=f'r5-l{lev}-research-query-package.json';assert sha(n)==q['source_sha256'][n]
 packages[lev]=read(n)
 for r in packages[lev]['members']:
  if r['section']=='HSK词汇大纲':vocab[r['raw']['form']].append((lev,r))
dag=read('task-dag-r5.json');doc=pymupdf.open('syllabus.pdf')
sources={}
for lev,pages in [(1,[5,6]),(2,[9,10]),(3,[14,15])]:
 rows=[];cur=None
 for n in pages:
  for raw in doc[n-1].get_text().splitlines():
   s=raw.strip()
   if not s or s in ('汉考国际','汉','际') or s.isdigit() or s.startswith('HSK（'):continue
   if re.match(r'^[一二三四五六七八九十]+、',s):rows.append((s,[]));cur=None
   elif s=='\uf0d8':cur=[];rows[-1][1].append(cur)
   elif cur is not None:cur.append(s)
 ts=next(n['targets'] for n in dag['nodes'] if n['id']==f'R5-L{lev}-01')
 for t,(title,ds) in zip(ts,rows):
  got=[hashlib.sha256(re.sub(r'\s+','',''.join(v)).encode()).hexdigest() for v in ds]
  assert got==[v['text_sha256'] for v in t['descriptor_locators']],(lev,t['ordinal'])
  m=next(r for r in packages[lev]['members'] if r['member_id']==t['member_id'])
  assert re.sub(r'^[一二三四五六七八九十]+、','',title)==m['raw']['task_title'],(title,m['raw']['task_title'])
  sources[lev,t['ordinal']]=(t,title)
assert len(sources)==18
inp=read('r5-l123-first-input.json');res=[]
for lev,n,words,ex in inp['tasks']:
 t,title=sources[lev,n];links=[]
 for word in words.split():
  candidates=[(l,r) for l,r in vocab[word] if l<=lev]
  assert len(candidates)==1,(lev,n,word,candidates)
  l,r=candidates[0];ss=[v for v in r['semantic'] if v['kind']=='Sense' and v['status']=='CANDIDATE']
  selector=inp['selected_sense'].get(f'{lev}:{n}:{word}')
  if selector:ss=[v for v in ss if v['stable_id']==selector]
  assert len(ss)==1,(lev,n,word,ss)
  links.append({'form':word,'source_band':l,'source_level':r['raw']['level'],'member_id':r['member_id'],'sense_id':ss[0]['stable_id'],'gloss':ss[0]['content']['gloss'],'cross_level':l!=lev})
 assert len(links)==5 and len(ex)==t['descriptor_count']
 fixtures=[]
 for i,(mod,material,prompt,answer) in enumerate(ex):
  loc=t['descriptor_locators'][i];old=loc['candidate_modality'];m={'L':'LISTEN','S':'SPEAK','R':'READ','W':'WRITE','M':'WRITE_MESSAGE'}[mod]
  assert old.replace('_CANDIDATE','')==m or (lev,n,i,old,m)==(3,3,4,'SPEAK_CANDIDATE','WRITE_MESSAGE')
  mixed=mod=='L' and (n==6 and lev<3 or (lev,n,i)==(3,3,0))
  fixtures.append({'id':f'R5.L{lev}.T{n:02}.D{i+1:02}','descriptor':loc,'source_candidate_modality':old,'exercise_modality':m,'required_response_mode':'COMPREHEND_AND_ORAL_RESPOND' if mixed else 'WRITE_MESSAGE' if mod=='M' else m,'material':{'text':material,'type':'ORIGINAL_LISTEN_SCRIPT_NO_AUDIO' if mod=='L' else 'ORIGINAL_WRITTEN_MATERIAL'} if material else None,'prompt':prompt,'reference_answer':answer if isinstance(answer,str) else None,'rubric':answer if isinstance(answer,list) else ['按材料理解并回应'] if mixed else None,'status':'AUTHORED_CANDIDATE_NOT_EXECUTED','boundary':'原创虚构情境，不声称教材原句、真实考题或学习者表现；单个练习不覆盖描述全部子主题。'})
 res.append({'level':lev,'task_ordinal':n,'task_member_id':t['member_id'],'title':title,'knowledge_links':links,'fixtures':fixtures,'status':'RESEARCH_CANDIDATE_NOT_QUALIFIED'})
assert len(res)==18 and sum(len(r['fixtures']) for r in res)==82
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table task(id text primary key,level int);create table sense(id text primary key);create table link(task text references task(id),sense text references sense(id),primary key(task,sense));create table fixture(id text primary key,task text references task(id),ordinal int,hash text,modality text,payload text,unique(task,ordinal));')
db.executemany('insert into sense values(?)',[(s,) for s in sorted({v['sense_id'] for r in res for v in r['knowledge_links']})])
for r in res:
 mid=r['task_member_id'];db.execute('insert into task values(?,?)',(mid,r['level']))
 db.executemany('insert into link values(?,?)',[(mid,s['sense_id']) for s in r['knowledge_links']])
 for f in r['fixtures']:
  d=f['descriptor'];db.execute('insert into fixture values(?,?,?,?,?,?)',(f['id'],mid,d['ordinal'],d['text_sha256'],f['exercise_modality'],json.dumps(f,ensure_ascii=False)))
  assert json.loads(db.execute('select payload from fixture where id=?',(f['id'],)).fetchone()[0])==f
assert db.execute('select count(*) from fixture').fetchone()==(82,) and db.execute('select count(*) from link').fetchone()==(90,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
for lev,total in [(1,24),(2,27),(3,31)]:
 rows=[r for r in res if r['level']==lev];fs=[f for r in rows for f in r['fixtures']];assert len(rows)==6 and len(fs)==total
 d={'task':f'R5-L{lev}-01','status':'ACTUAL_SOURCE_VERIFIED_APPLICATION_CANDIDATE_SLICE','source_pins':{'syllabus_sha256':sha('syllabus.pdf'),'dag_sha256':sha('task-dag-r5.json'),'level_query_receipt_sha256':sha('r5-l123-query-receipt.json')},'counts':{'tasks':6,'descriptors':total,'knowledge_links':30,'materials':sum(f['material'] is not None for f in fs),'actual_audio':0,'actual_learner_executions':0,'independent_qualification':0,'modalities':dict(collections.Counter(f['exercise_modality'] for f in fs)),'mixed_listen_respond':sum(f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND' for f in fs)},'records':rows,'methodology':'M09.5: 源描述身份按任务成员和序号保留，精确词义复用、跨级标签分账；原启发式模态不覆盖实际要求，混合听说和书面消息交互分别登记。','limitations':['仅首批6任务的每描述原创练习候选，未独立专业核定，未核所有子主题。','听力为脚本，未生成或播放音频；实际学习者执行0；原教材不变；未新增规范记录。']}
 P(f'r5-l{lev}-01-application-candidates.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
 print(lev,d['counts'])
