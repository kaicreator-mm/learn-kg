"""Project inherited exact task support and bounded optional grammar practice."""
import pathlib,json,hashlib,sys,collections,sqlite3
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'reconstructed-parent/chinese.manifest.json':'5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5','r5-l5-research-member-index.json':'369af07f39a5b6b6fe2880fa889f8ca8a682bf1206e043a6ed5537cf4ff1eb34','r5-l6-research-member-index.json':'a4bddc8af3af95123c774d948f5b00a6096a4559da7af2f3ade6a67109257a2c','r5-b041/review-overlay-manifest.json':'385d21472799143e1c5d0f96edbaa2588cb6b77f98ef88453de9db59677d0a66','r5-b023/r5_l456_grammar_query_v8.py':'6e48ff81c0c9d9c46187f0c047519ac208662ab9f279026e0d556f8108a4fbf1','r5-b038/r5_review_overlay_engine.py':'1803d506aaf17f42c9d704d8711065362c3420b50cfbd136be11414a0aabbf8c','r5-b032/r5-c4-focused-replacement-delta.jsonl':'1959c4da84b4f9785b5dc21ce82cd35adb73f9e27c01c741158ca8b5ece988e7'}
for n,h in pins.items():assert sha(ROOT/n)==h,n
parent=ROOT/'reconstructed-parent';canon={}
for f in read(parent/'chinese.manifest.json')['files']:
 p=parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for r in map(json.loads,p.open()):assert r['stable_id'] not in canon;canon[r['stable_id']]=r
assert len(canon)==53667
# The later focused replacement must not silently change inherited task endpoints.
replaced={r['stable_id'] for r in map(json.loads,(ROOT/'r5-b032/r5-c4-focused-replacement-delta.jsonl').open())}
sys.path.insert(0,str(ROOT/'r5-b038'));import r5_review_overlay_engine as eng
_,old,cat,pin=eng.load(ROOT,ROOT/'r5-b041/review-overlay-manifest.json')
assert pin=='797c9f1974d85f01cf82f072d8d6236ffce84084683c4075bf14a24af2a415c0'
sys.path.insert(0,str(ROOT/'r5-b023'));import r5_l456_grammar_query_v8 as grammar
gm,_,ge=grammar.load(ROOT)
assert len(gm)==217 and len(ge)==410
tasks={};members={};senses={};fixtures={};gram={};exercises={}
for lv in (5,6):
 for t in read(ROOT/f'r5-l{lv}-research-member-index.json')['members']:
  if t['section']!='HSK任务大纲':continue
  mid=t['member_id'];assert mid not in tasks
  tr={'task_member_id':mid,'level':lv,'ordinal':t['ordinal'],'title':t['raw']['task_title'],'descriptor_count':len(t['descriptor_locators']),'vocabulary':[],'fixture_ids':[],'optional_grammar':[]}
  tasks[mid]=tr
  for s in t['task_support']:
   member,sid=s['member_id'],s['sense_id'];m=canon[member];k=canon[sid];raw={x['name']:x['value'] for x in m['raw_fields']}
   assert member not in replaced and sid not in replaced
   assert m['kind']=='SourceMembership' and m['section']=='HSK词汇大纲' and m['status']=='CANDIDATE'
   assert k['kind']=='Sense' and k['status']=='CANDIDATE' and k['gloss']==s['gloss']
   assert raw['form']==s['form'] and raw['level']==s['source_level'] and (int(raw['level'])!=lv)==s['cross_level']
   assert sid in {x['stable_id'] for x in m['semantic_refs']}
   members[member]={'member_id':member,'form':raw['form'],'level':int(raw['level']),'pinyin':raw.get('pinyin'),'source_provenance':m['provenance']}
   senses[sid]={'sense_id':sid,'gloss':k['gloss'],'part_of_speech':k.get('part_of_speech'),'negative_boundary':k['negative_boundary'],'provenance':k['provenance']}
   tr['vocabulary'].append({'member_id':member,'sense_id':sid,'claim_id':s['claim_id'],'cross_level':s['cross_level'],'relation':'INHERITED_TASK_OPTIONAL_SUPPORT'})
  assert len(tr['vocabulary'])==5 and len({(s['member_id'],s['sense_id']) for s in tr['vocabulary']})==5
  for x in t['fixture_support']:
   fid=x['id'];f=cat[fid]
   assert f['task_member_id']==mid and f['descriptor_sha256']==x['descriptor']['text_sha256'] and f['descriptor_ordinal']==x['descriptor']['ordinal'] and f['source_sha256']==x['source_sha256']
   assert 'review_actions' in f and fid not in fixtures
   # Literal occurrence is navigation only, not automatic word segmentation or sense confirmation.
   matches=[]
   for s in tr['vocabulary']:
    form=members[s['member_id']]['form']
    loc=[]
    if form in f['prompt']:loc.append({'kind':'PROMPT'})
    loc.extend({'kind':'MATERIAL','material_id':a['material_id']} for a in f['materials'] if form in a['text'])
    if loc:matches.append({'member_id':s['member_id'],'locations':loc,'relation':'SURFACE_OCCURRENCE_ONLY'})
   fixtures[fid]={'fixture_id':fid,'task_member_id':mid,'descriptor_sha256':f['descriptor_sha256'],'fixture_content_sha256':old.core.content_hash(f),'modality':f['modality'],'review_point_count':len(f['reference']),'surface_occurrences':matches}
   tr['fixture_ids'].append(fid)
  assert len(tr['fixture_ids'])==tr['descriptor_count']
for lv,ordinal,mid,why in read(HERE/'grammar-route-input.json'):
 t=next(t for t in tasks.values() if (t['level'],t['ordinal'])==(lv,ordinal));g=gm[mid]
 assert g['level']==lv and g['status']=='CANDIDATE' and g['qualification']=='NONE'
 gram[mid]=g
 for i in g['exercise_ids']:
  assert ge[i]['member_id']==mid and ge[i]['qualification']=='NONE';exercises[i]=ge[i]
 t['optional_grammar'].append({'member_id':mid,'construction_id':g['construction_id'],'reason':why,'relation':'AUTHORED_OPTIONAL_TASK_GRAMMAR_PRACTICE','exercise_ids':g['exercise_ids'],'qualification':'NONE'})
assert len(tasks)==52 and len(fixtures)==206 and len(members)==197
assert sum(len(t['vocabulary']) for t in tasks.values())==260
assert sum(s['cross_level'] for t in tasks.values() for s in t['vocabulary'])==97
assert sum(len(t['optional_grammar']) for t in tasks.values())==10
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table t(id text primary key);create table m(id text primary key);create table s(id text primary key);create table f(id text primary key,t text references t(id));create table v(t text references t(id),m text references m(id),s text references s(id),primary key(t,m,s));create table g(id text primary key);create table e(id text primary key,g text references g(id));create table tg(t text references t(id),g text references g(id),primary key(t,g));')
for tab,items in [('t',tasks),('m',members),('s',senses),('g',gram)]:db.executemany('insert into '+tab+' values(?)',[(i,) for i in items])
db.executemany('insert into f values(?,?)',[(i,f['task_member_id']) for i,f in fixtures.items()])
db.executemany('insert into v values(?,?,?)',[(i,s['member_id'],s['sense_id']) for i,t in tasks.items() for s in t['vocabulary']])
db.executemany('insert into e values(?,?)',[(i,e['member_id']) for i,e in exercises.items()])
db.executemany('insert into tg values(?,?)',[(i,g['member_id']) for i,t in tasks.items() for g in t['optional_grammar']])
assert db.execute('select count(*) from v').fetchone()==(260,) and not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
counts={'tasks':len(tasks),'fixtures':len(fixtures),'inherited_task_support_links':260,'cross_level_links':97,'distinct_vocabulary_members':len(members),'distinct_senses':len(senses),'surface_occurrence_pairs':sum(len(f['surface_occurrences']) for f in fixtures.values()),'fixtures_with_surface_occurrence':sum(bool(f['surface_occurrences']) for f in fixtures.values()),'new_optional_grammar_routes':10,'grammar_members':len(gram),'reused_grammar_exercises':len(exercises),'new_canonical_records':0}
dump(HERE/'l56-study-routes.json',{'status':'RESEARCH_OPTIONAL_STUDY_ROUTES','source_pins':pins,'catalog_pin':pin,'counts':counts,'tasks':tasks,'fixtures':fixtures,'members':members,'senses':senses,'grammar_members':gram,'grammar_exercises':exercises,'limits':['任务级复习支持不等于每个描述符的直接义项证据、先修或评价点因果关系。','词形出现仅为子串导航线索，未经分词或语境核义不计直接语义关联。','新增语法路线为限定教学建议，复用既有练习，不授独立专业或学习效果资格。','必须与当前测试分开使用，不在练习作答视图显示词义支持、参考答案或听力材料。']})
print(counts)
