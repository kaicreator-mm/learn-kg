"""Syllabus band projections and bounded high-frequency grammar contrast cases; local research only."""
import json,pathlib,hashlib,collections,sqlite3,re
import pymupdf
P=pathlib.Path
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
def dump(p,x):P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
pins={'syllabus.pdf':'ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941','reconstructed-parent/chinese.manifest.json':'5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5','task-dag-r5.json':'de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda','scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl':'b6354f163888eae0f8effec923ccb25139ac09e348d6e45a7a947c0b659b5b5c','r5-batch006-output/r5-batch006-canonical-delta.jsonl':'440c9d4367475bccaa7e4fd5163ee720f2ba9707abf8eae95779209b1f939877','r5-batch006-output/r5-batch006-query-index.json':'cff48e5d8ea3a0560549953c703d357ec0cfea430e3be759cf16132c9bf44ca3','scoped-semantic-output/r4-c4-scoped-semantic-query-index.json':'706e2d64b7d7330f039120761bb85dda0dbb5e72106884a193311d3c60d65255'}
for p,h in pins.items():assert sha(p)==h,p
manifest=read('reconstructed-parent/chinese.manifest.json');by={}
for f in manifest['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
for p in ('scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl','r5-batch006-output/r5-batch006-canonical-delta.jsonl'):
 for line in P(p).open():
  r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53808
def fields(r):return {f['name']:f['value'] for f in r['raw_fields']}
def norm(s):return re.sub(r'\s+','',s)
doc=pymupdf.open('syllabus.pdf');dag=read('task-dag-r5.json')
t={x['member_id']:x for n in dag['nodes'] for x in n.get('targets',[])}
# Keep both research scope and HOLD dispositions, never expose inactive/held supplemental senses as active.
c4=read('scoped-semantic-output/r4-c4-scoped-semantic-query-index.json');supp=collections.defaultdict(list)
for q in c4['records']:
 assert q['member_id'] in by and q['knowledge_id'] in by
 a=by[q['knowledge_id']]
 assert a['status']!='HOLD' and a['stable_id'] not in c4['inactive_senses']
 supp[q['member_id']].append({'id':q['knowledge_id'],'kind':a['kind'],'scope':q['scope'],'decision':q['decision']})
ix=read('r5-batch006-output/r5-batch006-query-index.json');task_support=collections.defaultdict(list);fixture_support=collections.defaultdict(list)
for q in ix['routes']:
 if 'sense_id' not in q:continue
 assert by[q['sense_id']]['status']!='HOLD' and by[q['claim_id']]['status']!='HOLD' and any(x['stable_id']==q['sense_id'] for x in by[q['member_id']]['semantic_refs'])
 task_support[q['task_member_id']].append(q)
for q in ix['fixtures']:
 fixture_support[q['task_member_id']].append(q)
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table member(id text primary key,level int,section text,payload text);create table knowledge(id text primary key,kind text,status text);create table link(member text references member(id),knowledge text references knowledge(id),primary key(member,knowledge));create table grammar_case(id text primary key,member text references member(id),construction text references knowledge(id),payload text);')
out=collections.defaultdict(list);gaps=[];summary={}
for level,expected in [(4,(1000,441,150,95,30,139)),(5,(1600,431,150,71,28,109)),(6,(1800,413,150,52,24,97))]:
 ms=[r for r in by.values() if r['kind']=='SourceMembership' and r.get('band_ref',{}).get('stable_id')==f'H04.B17A.L{level}.BAND' and r.get('section','').startswith('HSK')]
 counts=collections.Counter(r['section'] for r in ms)
 v,rd,wr,gr,ta,des=expected
 assert counts=={'HSK词汇大纲':v,f'HSK汉字大纲/read/{level}':rd,f'HSK汉字大纲/write/{level}':wr,'HSK语法大纲':gr,'HSK任务大纲':ta,'HSK能力描述':1}
 assert {r['stable_id'] for r in ms if r['section']=='HSK任务大纲'}=={k for k,x in t.items() if x['level']==str(level)}
 for r in sorted(ms,key=lambda x:(x['section'],x['ordinal'],x['stable_id'])):
  mid=r['stable_id'];raw=fields(r);sem=[]
  for q in r['semantic_refs']:
   a=by[q['stable_id']];assert a['kind']==q['kind'] and a['owner']==q['owner'] and a['status']!='HOLD'
   sem.append({'id':a['stable_id'],'kind':a['kind'],'status':a['status']})
  if not sem:
   assert r['mapping_status'] in ('HOLD','UNMAPPED')
   page=int(raw['pdf_page']);text=doc[page-1].get_text()
   if 'form' in raw:
    assert f"{r['ordinal']}\n{raw['level']}\n{raw['form']}\n{raw['pinyin']}\n{raw['pos']}" in text
    reason='源词形、拼音、词性已核实；同形编号或同字异读不自动合并，需独立义项证据。'
   else:
    assert raw['source_pattern'] in text
    reason='原固定格式存在，仍缺可靠用例和用法解释，维持HOLD。'
   gaps.append({'level':level,'member_id':mid,'source_row':raw,'source_page':page,'mapping_status':r['mapping_status'],'reason':reason})
  x={'member_id':mid,'section':r['section'],'ordinal':r['ordinal'],'raw':raw,'status':r['status'],'mapping_status':r['mapping_status'],'semantic':sem,'supplemental_research_refs':supp[mid],'source_provenance':r['provenance']}
  if mid in t:
   x['descriptor_locators']=t[mid]['descriptor_locators']
   if level>=5:
    assert len(task_support[mid])==5 and len(fixture_support[mid])==t[mid]['descriptor_count']
    assert {(q['descriptor']['ordinal'],q['descriptor']['text_sha256']) for q in fixture_support[mid]}=={(q['ordinal'],q['text_sha256']) for q in t[mid]['descriptor_locators']}
    x['task_support']=task_support[mid];x['fixture_support']=fixture_support[mid]
  out[level].append(x)
  db.execute('insert into member values(?,?,?,?)',(mid,level,r['section'],json.dumps(x,ensure_ascii=False)))
  for q in sem:
   db.execute('insert or ignore into knowledge values(?,?,?)',(q['id'],q['kind'],q['status']))
   db.execute('insert into link values(?,?)',(mid,q['id']))
 summary[str(level)]={'members':len(ms),'vocabulary':v,'reading':rd,'writing':wr,'grammar':gr,'tasks':ta,'descriptor_locators':des,'semantic_links':sum(len(x['semantic']) for x in out[level]),'unmapped_or_hold_members':sum(not x['semantic'] for x in out[level]),'specialized_grammar_cases':0}
assert len(gaps)==5 and {g['member_id'] for g in gaps}=={'H04.B21J.V02132.MEMBER','H04.B21J.V02133.MEMBER','H04.B21J.V03757.MEMBER','H04.B21J.V04726.MEMBER','H04.B21Q.P399R01.MEMBER'}
cases=collections.defaultdict(list)
for i,pos,contrast,q,answer,bound in read('r5-l456-grammar-application-input.json'):
 cid=f'H04.B17B.G{i:03}';mid=cid+'.MEMBER';r=by[mid];c=by[cid];raw=fields(r);level=int(raw['level']);page=int(raw['pdf_page'])
 assert c['kind']=='Construction' and c['status']=='CANDIDATE' and any(v['stable_id']==cid for v in r['semantic_refs'])
 assert norm(raw['source_pattern']) in norm(doc[page-1].get_text()),(i,raw)
 # Alternate answer positions; examples stay original and independently unqualified.
 options=[pos,contrast] if i%2 else [contrast,pos];expected=0 if i%2 else 1
 a={'id':f'R5.L{level}.G{i:03}.CONTRAST','member_id':mid,'construction_id':cid,'source_page':page,'source_pattern':raw['source_pattern'],'construction_pattern':c['pattern'],'meaning':c['meaning'],'conditions':c['slot_constraints'],'positive_example':pos,'contrast_example':contrast,'prompt':q,'options':options,'reference_answer_index':expected,'reason':c['meaning']+'；'+bound,'negative_boundary':bound,'status':'ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'}
 assert answer=='第一句' and options[expected]==pos and pos!=contrast
 db.execute('insert into grammar_case values(?,?,?,?)',(a['id'],mid,cid,json.dumps(a,ensure_ascii=False)))
 cases[level].append(a)
for level in (4,5,6):
 assert len(cases[level])==8
 summary[str(level)]['specialized_grammar_cases']=8
 for r in out[level]:
  assert json.loads(db.execute('select payload from member where id=?',(r['member_id'],)).fetchone()[0])==r
  assert db.execute('select count(*) from link where member=?',(r['member_id'],)).fetchone()==(len(r['semantic']),)
 for a in cases[level]:
  assert json.loads(db.execute('select payload from grammar_case where id=?',(a['id'],)).fetchone()[0])==a
 dump(f'r5-l{level}-specialized-grammar-candidates.json',{'task':f'R5-C{level}','status':'LOCAL_RESEARCH_CANDIDATE','source_pins':{'syllabus_sha256':pins['syllabus.pdf'],'parent_manifest_sha256':pins['reconstructed-parent/chinese.manifest.json']},'counts':{'grammar_source_rows':8,'contrast_cases':8,'original_examples':16,'independent_qualification':0},'records':cases[level],'limitations':['只核定选中原表行及现有构式连接；例句与辨析为原创候选，非教材例句或独立验收。']})
 dump(f'r5-l{level}-research-member-index.json',{'task':f'R5-C{level}','status':'LOCAL_RESEARCH_PROJECTION_NOT_COMPLETE_DELIVERY','counts':summary[str(level)],'members':out[level],'unmapped_or_hold':[g for g in gaps if g['level']==level],'limitations':['不将成员登记、知识引用、练习候选等同专业资格。','四级增补只显示已限定接受的候选；原HOLD不解除。','五六级教材未取得；话题子主题尚需专项核定。']})
assert db.execute('select count(*) from member').fetchone()==(6438,)
assert db.execute('select count(*) from grammar_case').fetchone()==(24,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
names=[f'r5-l{l}-{s}.json' for l in (4,5,6) for s in ('specialized-grammar-candidates','research-member-index')]
dump('r5-l456-specialized-local-receipt.json',{'status':'LOCAL_VERIFIED_RESEARCH_SLICES_NOT_PERSISTED','baseline_records':53808,'counts':summary,'gaps':gaps,'source_pins':pins,'outputs':{n:sha(n) for n in names},'new_canonical_records':0,'formal_release':False,'methodology':'M09.5: 分级band与原始等级标签分离；无语义映射的同形编号、异读词及未核固定格式保留原状态；精确原表行绑定高频构式对比，必要与充分条件分离。','limitations':['尚未独立专业验收或正式入图；BATCH-009/010/011均未持久化。']})
print(json.dumps({'summary':summary,'gaps':[(g['member_id'],g['mapping_status']) for g in gaps],'test':'PASS'},ensure_ascii=False))
