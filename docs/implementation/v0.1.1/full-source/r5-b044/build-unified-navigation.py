"""Build a navigation projection from delivered packages, never merge knowledge definitions."""
import pathlib,json,hashlib,sys,collections,sqlite3
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):return json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'r5-b033/fresh/snapshot-manifest.json':'afec3e90956653709be0383f19d7c0cd787da9d2032e0199f3361a3f0b47d38e','r5-b043/fresh5/manifest.json':'35958056d57684ccb55f37cf2e513915554430c0e57506c5ca6fcdf8ae5a5041','r5-b043/fresh6/manifest.json':'b6f84668efdad475d7b3fb38a693594bfee1a597be069ce25234afc243af3819','r5-b035/r5-l4-vocab-practice.json':'7005dfe5846c228946d90c170083a69e756c91fdbd0d4d7b32332f2f6e5b792f','r5-b031/r5-l4-lesson08-context.json':'a11870a58a75c267ce9e3ec1709452a9837e6c234d45ebb30a039e63d16311de','r5-b042/l56-study-routes.json':'d96d78a7e53ce3a3ac93be4ef6508c3b9d1bf17611d950e8eb3f245981f03596'}
for n,h in pins.items():assert sha(ROOT/n)==h,n
members={};fixtures={};tasks={};gram={};lex={};context={};support=[]
sys.path.insert(0,str(ROOT/'r5-b033/fresh'));import r5_d1234_portable_v3 as lower
_,d,_,_=lower.load(ROOT/'r5-b033/fresh')
m,forms,rev,cat,ts,links,bm,bk,gm,ge,_,_=d
def add_member(i,r,package,refs):
 assert i not in members and len({x['id'] for x in refs})==len(refs)
 members[i]={'id':i,'level':r['level'],'section':r['section'],'raw':r['raw'],'package':package,'refs':refs}
def add_fixture(i,f,package):
 assert i not in fixtures
 fixtures[i]={k:f[k] for k in ('fixture_id','level','task_member_id','task_ordinal','descriptor_ordinal','descriptor_sha256','modality')}
 fixtures[i]['package']=package
def add_grammar(g,package):
 i=g['member_id'];assert i not in gram
 gram[i]={'member_id':i,'construction_id':g['construction_id'],'exercise_ids':g['exercise_ids'],'package':package}
for i,r in m.items():
 add_member(i,r,'HSK1-4-V3',[{'id':k['knowledge']['stable_id'],'kind':k['knowledge']['kind'],'scope':k['scope']} for k in r['knowledge']])
for i,f in cat.items():add_fixture(i,f,'HSK1-4-V3')
for i,g in gm.items():add_grammar(g,'HSK1-4-V3')
for i,rows in links.items():
 for x in rows:support.append({'target_type':'FIXTURE','target_id':i,'member_id':x['member_id'],'sense_id':x['knowledge_id'],'relation':x['relation']})
exclusions=[]
for lv in (5,6):
 root=ROOT/f'r5-b043/fresh{lv}';mf=read(root/'manifest.json')
 for n,h in mf['files'].items():assert P(n).name==n and sha(root/n)==h,n
 k=read(root/'knowledge.json');package=f'HSK{lv}-B043'
 for i,r in k['members'].items():
  add_member(i,dict(r,level=lv),package,[{'id':x['id'],'kind':x['kind'],'scope':'RESEARCH_BASE_CANDIDATE'} for x in r['semantic']])
 exclusions.extend(k['exclusions'])
 for i,f in read(root/'fixtures.json').items():add_fixture(i,f,package)
 for g in read(root/'grammar.json')['members'].values():add_grammar(g,package)
 s=read(root/'study.json')
 for tid,t in s['tasks'].items():
  for x in t['vocabulary']:support.append({'target_type':'TASK','target_id':tid,'member_id':x['member_id'],'sense_id':x['sense_id'],'relation':'INHERITED_TASK_OPTIONAL_SUPPORT'})
  for x in t['optional_grammar']:
   assert x['member_id'] in gram and x['exercise_ids']==gram[x['member_id']]['exercise_ids']
  tasks[tid]={'task_member_id':tid,'level':lv,'ordinal':t['ordinal'],'fixture_ids':t['fixture_ids'],'optional_grammar':t['optional_grammar'],'package':package}
for (lv,ord),ids in ts.items():
 tid=fixtures[ids[0]]['task_member_id'];assert tid not in tasks
 tasks[tid]={'task_member_id':tid,'level':lv,'ordinal':ord,'fixture_ids':ids,'optional_grammar':[],'package':'HSK1-4-V3'}
assert len(members)==8833 and len(fixtures)==589 and len(tasks)==136
assert sum(len(x['refs']) for x in members.values())==19751
assert len(gram)==217 and sum(len(x['exercise_ids']) for x in gram.values())==410
assert len(exclusions)==5
for i,f in fixtures.items():
 t=tasks[f['task_member_id']];assert i in t['fixture_ids'] and t['level']==f['level']
for i,g in gram.items():assert any(r['id']==g['construction_id'] and r['kind']=='Construction' for r in members[i]['refs'])
for x in support:
 mid=x['member_id'];assert any(r['id']==x['sense_id'] and r['kind']=='Sense' for r in members[mid]['refs'])
 assert x['target_id'] in (tasks if x['target_type']=='TASK' else fixtures)
assert len(support)==2395 and sum(x['target_type']=='TASK' for x in support)==260
assert len({(x['target_type'],x['target_id'],x['member_id'],x['sense_id']) for x in support})==len(support)
for x in read(ROOT/'r5-b035/r5-l4-vocab-practice.json')['records']:
 i=x['id'];mid=x['member_id'];assert i not in lex and any(r['id']==x['sense_id'] for r in members[mid]['refs'])
 lex[i]={'id':i,'member_id':mid,'knowledge_id':x['sense_id'],'source':'B035','location_status':x['location_status']}
for x in read(ROOT/'r5-b031/r5-l4-lesson08-context.json')['records']:
 i=x['practice']['id'];mid=x['member_id'];assert i not in context and i not in lex
 assert any(r['id']==x['knowledge_id'] and r['kind']==x['knowledge_kind'] for r in members[mid]['refs'])
 context[i]={'id':i,'member_id':mid,'knowledge_id':x['knowledge_id'],'knowledge_kind':x['knowledge_kind'],'source':'B031','qualification':'NONE'}
assert len(lex)==297 and len(context)==8
# Normalized edges for endpoint checks only; preserve original definition scopes.
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table m(id text primary key);create table k(id text primary key);create table mk(m text references m(id),k text references k(id),primary key(m,k));create table t(id text primary key references m(id));create table f(id text primary key,t text references t(id));create table route(target_type text,target_id text,m text,k text,primary key(target_type,target_id,m,k),foreign key(m,k) references mk(m,k));')
ks={r['id'] for m in members.values() for r in m['refs']}
db.executemany('insert into m values(?)',[(i,) for i in members]);db.executemany('insert into k values(?)',[(i,) for i in ks]);db.executemany('insert into mk values(?,?)',[(i,r['id']) for i,m in members.items() for r in m['refs']]);db.executemany('insert into t values(?)',[(i,) for i in tasks]);db.executemany('insert into f values(?,?)',[(i,f['task_member_id']) for i,f in fixtures.items()]);db.executemany('insert into route values(?,?,?,?)',[(x['target_type'],x['target_id'],x['member_id'],x['sense_id']) for x in support])
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
cross=sum(members[x['member_id']]['level']!=tasks[x['target_id']]['level'] for x in support if x['target_type']=='TASK')
assert cross==97
byk=collections.defaultdict(set)
for i,m in members.items():
 for r in m['refs']:byk[r['id']].add(m['level'])
counts={'members':len(members),'links':sum(len(m['refs']) for m in members.values()),'distinct_reference_ids':len(ks),'shared_cross_level_reference_ids':sum(len(v)>1 for v in byk.values()),'tasks':len(tasks),'fixtures':len(fixtures),'grammar_members':len(gram),'grammar_exercises':sum(len(x['exercise_ids']) for x in gram.values()),'lower_fixture_support':2135,'upper_task_support':260,'upper_cross_level_support':cross,'lexical_practice_routes':len(lex),'context_practice_routes':len(context),'upper_unmapped_or_hold':len(exclusions),'new_canonical_records':0}
dump(HERE/'unified-navigation.json',{'status':'RESEARCH_NAVIGATION_ONLY','source_pins':pins,'counts':counts,'members':members,'tasks':tasks,'fixtures':fixtures,'grammar':gram,'support':support,'lexical_practices':lex,'context_practices':context,'upper_exclusions':exclusions,'limits':['导航索引并非统一正式知识定义或规范导入包；不同来源的同一ID只表示引用身份，不宣称内容版本相同。','同形不是义项等价；任务支持与题级支持保持原粒度，不作为先修或错误归因。','词汇与语境练习路由仅引用现有资产，无重复题目新增；原专业、来源、听辨及发布限制不变。','导航不提供参考答案或听力脚本，详细消费仍使用各原交付包或既有查询。']})
print(counts)
