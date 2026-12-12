"""Produce level-scoped readable source-member projections, not standalone canonical packages."""
import json,pathlib,hashlib,sqlite3,collections
P=pathlib.Path
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
assert sha('task-dag-r5.json')=='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda'
assert sha('scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl')=='b6354f163888eae0f8effec923ccb25139ac09e348d6e45a7a947c0b659b5b5c'
assert sha('r5-batch006-output/r5-batch006-canonical-delta.jsonl')=='440c9d4367475bccaa7e4fd5163ee720f2ba9707abf8eae95779209b1f939877'
assert sha('r5-batch006-output/r5-batch006-import-receipt.json')=='4e3037aa58ac1a68915637c5757b151795df65c4a532206b9e56cbbe5ed25dd7'
assert sha('r5-l2-copybook-full-receipt.json')=='f63f6fc14e58eb58629360a40fb271e9df9d65074e1f93c6caad6bcdf167478b'
assert sha('r5-l1-gap-supplement.json')=='72b7454dd9ea5dc939d284c4993e21f96a121c48ecd60cb68a200c5c8648d175'
assert sha('r5-l2-grammar-gap-supplement.json')=='fa97f6f79c5ed8bfc3ee8ad1ada88d89b02f7583834f7ced7981ae6c4a1de7a7'
manifest=read('reconstructed-parent/chinese.manifest.json');by={}
for f in manifest['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
for p in ['scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl','r5-batch006-output/r5-batch006-canonical-delta.jsonl']:
 for line in P(p).open():
  r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53808
dag=read('task-dag-r5.json')
book=read('r5-l2-copybook-full-receipt.json')
bookidx=collections.defaultdict(list)
for j,r in enumerate(book['records']):
 bookidx[r['character_id']].append({'source':'r5-l2-copybook-full-receipt.json','sha256':sha('r5-l2-copybook-full-receipt.json'),'pointer':f'/records/{j}','page':r['page'],'physical_row':r['physical_row'],'pinyin_source_label':r['pinyin_source_label']})
supp=collections.defaultdict(list)
for name,level in [('r5-l1-gap-supplement.json',1),('r5-l2-grammar-gap-supplement.json',2)]:
 for j,r in enumerate(read(name)['records']):
  cid=f'H04.R5.L1.C03.P{r["point"]}.CLAIM' if level==1 else f'H04.R5.L2.G389R{r["row"]}.CLAIM'
  for mid in r.get('members',[r.get('member_id')]):
   assert by[cid]['status']=='CANDIDATE' and by[mid]['kind']=='SourceMembership'
   supp[mid].append({'claim_id':cid,'source':name,'sha256':sha(name),'pointer':f'/records/{j}','cases':r['cases'],'qualification':'PROJECT_AUTHORED_CANDIDATE'})
def fields(r):return {x['name']:x['value'] for x in r['raw_fields']}
def semantic(ref):
 r=by[ref['stable_id']];assert r['kind']==ref['kind'] and r['owner']==ref['owner']
 # Full original record preserved in source package. This is a usable read projection.
 keys={'Lexeme':['form','language','lexeme_type'],'Reading':['reading','pinyin','notation','value'],'Sense':['gloss','part_of_speech','lexeme_ref'],'HanCharacter':['character','codepoint'],'Construction':['pattern','meaning','slot_constraints'],'Competency':['name','description','level','statement','competency_type']}[r['kind']]
 return {'stable_id':r['stable_id'],'kind':r['kind'],'status':r['status'],'content':{k:r[k] for k in keys if k in r},'conditions':r.get('conditions',[]),'negative_boundary':r.get('negative_boundary'),'provenance':r['provenance']}
def member(r):
 raw=fields(r); sem=[semantic(ref) for ref in r['semantic_refs']]
 assert r['status']=='CANDIDATE' and all(x['status']=='CANDIDATE' for x in sem)
 return {'member_id':r['stable_id'],'section':r['section'],'ordinal':r['ordinal'],'raw':raw,'status':r['status'],'semantic':sem,'source_provenance':r['provenance'],'negative_boundary':r['negative_boundary'],'supplements':supp[r['stable_id']]}
shared=[member(r) for r in by.values() if r.get('section')=='HSK汉字大纲/write/1-2']
shared.sort(key=lambda r:r['ordinal']);assert len(shared)==100
for r in shared:r['copybook2_witnesses']=bookidx[r['semantic'][0]['stable_id']]
def dump(p,v):P(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
dump('r5-l12-shared-writing-candidates.json',{'scope':'JOINT_L1_L2_NOT_TWO_SEPARATE_DENOMINATORS','members':shared,'copybook2_located':sum(bool(r['copybook2_witnesses']) for r in shared),'status':'RESEARCH_CANDIDATE_NOT_QUALIFIED'})
summary={}
for level,expected in [(1,(300,246,70,50,15,59)),(2,(200,125,78,57,17,76)),(3,(500,284,96,82,22,109))]:
 band=f'H04.B13.BAND.L{level}'
 rows=[member(r) for r in by.values() if r['kind']=='SourceMembership' and r.get('band_ref',{}).get('stable_id')==band and r.get('section','').startswith('HSK')]
 rows.sort(key=lambda r:(r['section'],r['ordinal'],r['member_id']))
 targets={t['member_id']:t for n in dag['nodes'] if n['id'].startswith(f'R5-L{level}-') for t in n.get('targets',[])}
 assert set(targets)=={r['member_id'] for r in rows if r['section'].startswith('HSK任务大纲')}
 for r in rows:
  if r['member_id'] in targets:r['descriptor_locators']=targets[r['member_id']]['descriptor_locators']
  if r['section'].startswith('HSK汉字大纲'):r['copybook2_witnesses']=bookidx[r['semantic'][0]['stable_id']]
 db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
 db.executescript('create table member(id text primary key,section text,form text,payload text);create table sem(id text primary key,kind text,status text);create table link(member text references member(id),semantic text references sem(id),primary key(member,semantic));create table descriptor(member text references member(id),ordinal integer,hash text,primary key(member,ordinal));create table witness(member text references member(id),page int,row int,primary key(member,page,row));')
 for r in rows:
  form=r['raw'].get('form',r['raw'].get('source_pattern',r['raw'].get('task_title',r['raw'].get('topic_path',r['member_id']))))
  db.execute('insert into member values(?,?,?,?)',(r['member_id'],r['section'],form,json.dumps(r,ensure_ascii=False)))
  for s in r['semantic']:
   db.execute('insert or ignore into sem values(?,?,?)',(s['stable_id'],s['kind'],s['status']))
   db.execute('insert into link values(?,?)',(r['member_id'],s['stable_id']))
  for d in r.get('descriptor_locators',[]):db.execute('insert into descriptor values(?,?,?)',(r['member_id'],d['ordinal'],d['text_sha256']))
  for w in r.get('copybook2_witnesses',[]):db.execute('insert into witness values(?,?,?)',(r['member_id'],w['page'],w['physical_row']))
 v,rd,gr,tp,ta,de=expected
 counts={'vocabulary_members':v,'reading_character_members':rd,'grammar_members':gr,'topic_members':tp,'task_members':ta,'descriptor_locators':de,'writing_members':150 if level==3 else None,'joint_l1_l2_writing_members':100 if level<3 else None}
 actual=[db.execute('select count(*) from member where section like ?', (q,)).fetchone()[0] for q in ('HSK词汇大纲','HSK汉字大纲/read/%','HSK语法大纲','HSK话题大纲%','HSK任务大纲%')]
 assert actual==list(expected[:5])
 assert db.execute('select count(*) from descriptor').fetchone()==(de,)
 assert db.execute('select count(*) from member').fetchone()==(len(rows),)
 assert db.execute("select count(*) from sem where status='HOLD'").fetchone()==(0,)
 for r in rows:
  got=json.loads(db.execute('select payload from member where id=?',(r['member_id'],)).fetchone()[0]);assert got==r
  assert len(db.execute('select semantic from link where member=?',(r['member_id'],)).fetchall())==len(r['semantic'])
 assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
 counts.update(member_rows=len(rows),semantic_links=db.execute('select count(*) from link').fetchone()[0],unique_semantic_ids=db.execute('select count(*) from sem').fetchone()[0],copybook2_located_reading_members=sum(bool(r.get('copybook2_witnesses')) for r in rows if r['section'].startswith('HSK汉字大纲/read/')),supplement_member_links=sum(len(r['supplements']) for r in rows))
 db.close()
 missing=[r['raw']['form'] for r in rows if r['section'].startswith('HSK汉字大纲/read/') and not r.get('copybook2_witnesses')] if level==2 else None
 if level==2:assert sorted(missing)==['留','馆'] and counts['copybook2_located_reading_members']==123
 exclusions=['仅当前规范研究候选，未授予独立专业或公开发布资格；非完整等级交付。','任务描述为精确定位，不表示每项能力已生成练习或实际学习者达成。','词义原表多映射保留，不声明词义穷尽；话题目录无语义端点不虚造。','原始级别标签与band归属分开；联合认写100项单独计数，不重复计算。']
 exclusions+= {1:['教材缺页及听力语义未关闭；3个部分支持语言点补充为原创。'],2:['字帖全部行首定位，二级认读馆、留未定位；笔顺及音视频专业资格待核。'],3:['三级听力历史39题限定复核、171题剩余；第8课工具限制未绕过；本次仅分级查询投影。']}[level]
 out={'task':f'R5-C{level}','status':'QUERYABLE_RESEARCH_LEVEL_PROJECTION_NOT_COMPLETE_DELIVERY','baseline_records':53808,'baseline_import_receipt_sha256':sha('r5-batch006-output/r5-batch006-import-receipt.json'),'counts':counts,'missing_copybook2_reading_glyphs':missing,'members':rows,'limitations':exclusions}
 dump(f'r5-l{level}-research-query-package.json',out);summary[str(level)]=counts
 print(level,counts)
dump('r5-l123-query-receipt.json',{'status':'PASS_ACTUAL_LEVEL_QUERY_PROJECTIONS','level_counts':summary,'shared_writing_count':100,'shared_writing_copybook2_located':sum(bool(r['copybook2_witnesses']) for r in shared),'source_sha256':{p:sha(p) for p in ['r5-l1-research-query-package.json','r5-l2-research-query-package.json','r5-l3-research-query-package.json','r5-l12-shared-writing-candidates.json']},'methodology':'M09.5: 分级以考纲band为身份；联合书写分母单列；逐成员查询与逆向来源定位；字帖实际定位与资格隔离。','new_canonical_records':0,'formal_release':False})
