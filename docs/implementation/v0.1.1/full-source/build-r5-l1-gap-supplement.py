"""Reuse three known constructions for missing L1 exposition, keep source gaps explicit."""
import json,pathlib,hashlib,sqlite3,re
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha('r5-l1-prior-gap.json')=='39043f1a936724b64d02cd8abba88fbd8e7aed18d3078abd30ddf3f0f15af4a4'
p=pymupdf.open('syllabus.pdf')
manifest=json.load(open('reconstructed-parent/chinese.manifest.json'));assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
by={}
for f in manifest['files']:
 q=P('reconstructed-parent')/f['path'];assert sha(q)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in q.open():
   r=json.loads(l);assert r['stable_id'] not in by;by[r['stable_id']]=r
prior=json.load(open('r5-l1-prior-gap.json'));assert len(by)==53667
rows=[
 {'point':1,'id':'H04.CORE.G01','members':['H04.B21O.P387R25.MEMBER'],'meaning':'是用于身份或类别判断。','conditions':['主语为人或事物；后项是身份、类别等名词性成分。','否定可用不是。'],'examples':['我是学生。','这不是学校。'],'boundary':'不把所有形容词谓语套用是，也不把是字句扩展到所有是的用法。','cases':[{'prompt':'哪句回答职业身份？','options':['我是老师。','我很忙。'],'expected':0,'reason':'前句为身份判断。'},{'prompt':'改为否定身份：他是医生。','options':['他不是医生。','他是没医生。'],'expected':0,'reason':'不是否定身份判断。'},{'prompt':'哪句表达一般状态？','options':['我很累。','我是学生。'],'expected':0,'reason':'累为状态，不需要身份判断的系词。'}]},
 {'point':2,'id':'H04.B02.G08','members':['H04.B21O.P386R24.MEMBER','H04.B21O.P387R12.MEMBER'],'meaning':'修饰语通过的与中心名词建立限定关系；本次只核定明确的领属、描述语境。','conditions':['中心名词在本批实例中明示；领属关系根据语境理解。','的前成分可以提供所有者或描述。'],'examples':['这是我的书。','她买了一件红色的衣服。'],'boundary':'不推断所有定语必须加的，不推断省略中心语或的的全部规则。','cases':[{'prompt':'选择表达小李拥有的书的词组。','options':['小李的书','书的小李'],'expected':0,'reason':'领属者放在中心语书前。'},{'prompt':'红色的衣服中，红色描述什么？','options':['衣服','购买动作'],'expected':0,'reason':'红色限定衣服。'},{'prompt':'我的书是否说明书的具体内容？','options':['是','否'],'expected':1,'reason':'领属信息不说明内容。'}]},
 {'point':3,'id':'H04.CORE.G08','members':['H04.B21O.P386R26.MEMBER','H04.B21O.P387R20.MEMBER'],'meaning':'在陈述命题后加吗，询问该命题是否成立。','conditions':['本批限定简单是非确认问句。','回答可以肯定、否定或说明不确定。'],'examples':['你是学生吗？','他今天来吗？'],'boundary':'不把吗机械加在谁、什么等已有疑问焦点的普通特指问句末；不将问句当作事实陈述。','cases':[{'prompt':'选择询问对方是否上班的句子。','options':['你上班吗？','你在哪儿上班？'],'expected':0,'reason':'前句询问是否，后句询问地点。'},{'prompt':'他今天来吗？能否直接判断他已经来了？','options':['能','不能'],'expected':1,'reason':'问句本身不确立事实。'},{'prompt':'选择与问题你是老师吗相符的否定回答。','options':['我不是老师。','我在哪里？'],'expected':0,'reason':'前句明确否定身份命题。'}]}
]
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table construction(id text primary key); create table member(id text primary key); create table support(construction_id text references construction(id),member_id text references member(id),primary key(construction_id,member_id)); create table fixture(id text primary key,construction_id text references construction(id),payload text);')
for r,old in zip(rows,prior['rows']):
 assert r['point']==old['point'] and [r['id']]==old['reuse']
 c=by[r['id']];assert c['kind']=='Construction' and c['status']=='CANDIDATE'
 refs=[]
 db.execute('insert into construction values(?)',(r['id'],))
 for mid in r['members']:
  m=by[mid];fields={f['name']:f['value'] for f in m['raw_fields']};assert fields['level']=='1' and any(x['stable_id']==r['id'] for x in m['semantic_refs'])
  loc=[int(fields['pdf_page']),m['ordinal']];assert loc in old['syllabus_rows']
  raw=re.sub(r'\s+','',''+fields['source_pattern']);actual=re.sub(r'\s+','',p[loc[0]-1].get_text());assert raw in actual,(mid,raw)
  refs.append({'member_id':mid,'pdf_page':loc[0],'row':loc[1],'pattern':fields['source_pattern']})
  db.execute('insert into member values(?)',(mid,));db.execute('insert into support values(?,?)',(r['id'],mid))
 r.update(syllabus_refs=refs,historical_pattern=c['pattern'],historical_meaning=c['meaning'],prior_textbook_evidence=old,disposition='REUSED_CONSTRUCTION_WITH_ORIGINAL_APPLICATION_CANDIDATE',textbook_disposition='PARTIAL_UNCHANGED')
 for n,f in enumerate(r['cases'],1):
  assert len(f['options'])==2 and f['expected'] in (0,1) and f['reason']
  db.execute('insert into fixture values(?,?,?)',(f'R5.L1.C03.P{r["point"]}.Q{n}',r['id'],json.dumps(f,ensure_ascii=False)))
assert db.execute('select count(*) from support').fetchone()==(5,) and db.execute('select count(*) from fixture').fetchone()==(9,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
out={'task':'R5-L1-GAP','status':'VERIFIED_SYLLABUS_REUSE_APPLICATION_SLICE','source_pins':{'syllabus_sha256':sha('syllabus.pdf'),'historical_gap_sha256':sha('r5-l1-prior-gap.json'),'historical_gap_commit':'fbcc290d09a9e2f82e1cd6b6dd84298b3d22fe0a','historical_parent_manifest_sha256':sha('reconstructed-parent/chinese.manifest.json')},'counts':{'syllabus_rows_rechecked':5,'existing_constructions_reused':3,'authored_application_cases':9,'textbook_points_direct':37,'textbook_points_partial':3,'textbook_points_total':40,'actual_learner_executions':0,'independent_qualification':0},'records':rows,'methodology':'M09.5: 缺页保留，真实考纲行与既有构式精确对账；原创应用填补可用性而非原教材证据；不重复新增同义构式。','limitations':['印刷5–6、11–14缺页仍未取得，37/40完整正文证据保持。','本次仅实际核对考纲、历史来源收据及内存查询；未重新视觉读取教材、未人工听辨或独立专业核定。','一级词义、听力及完整等级交付未关闭。']}
P('r5-l1-gap-supplement.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
