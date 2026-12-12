"""Resolve syllabus-side semantic gaps without claiming new textbook evidence."""
import hashlib,json,pathlib,sqlite3
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
p=pymupdf.open('syllabus.pdf');s=p[388].get_text()
assert '万、好多、多' in s and '引出原因\n因为1' in s and '虽然、还是2、因为2、所以' in s
by={r['stable_id']:r for f in P('reconstructed-parent').glob('*.jsonl') for r in map(json.loads,f.open())}
assert len(by)==53667
def f(r):return {x['name']:x['value'] for x in r['raw_fields']}
rows=[
 {'row':10,'member_id':'H04.B21P.P389R10.MEMBER','construction_id':'H04.B21P.P389R10','source_pattern':'万、好多、多','prior_textbook':'PARTIAL','representation':'SUPPLEMENTAL_SUBCONSTRUCTION_CANDIDATE','pattern':'好多+名词；好多+量词+名词（如好多本书）','meaning':'表示说话者认为数量较多，通常不指定确切数值。','conditions':['名词指可计量对象；量词与名词搭配适当。','可用于存现、宾语等位置；数量判断依语境。'],'negative_boundary':'好多了中的好不是此数量子构式；不把好多解释为精确数量，也不替代数词+万。','positive_examples':['图书馆里有好多本杂志。','今天来了好多客人。'],'contrasts':['他今天好多了。','这个城市有三万人。'],'cases':[{'prompt':'选出表示物品数量多的一句。','options':['桌上有好多本书。','他的病好多了。'],'expected':0,'reason':'前句好多修饰数量，后句为程度改善。'},{'prompt':'有人说来了好多客人，能否确定来了一百人？','options':['可以','不可以'],'expected':1,'reason':'好多没有指定确切数值。'},{'prompt':'选择能明确表示数量30000的表达。','options':['三万','好多'],'expected':0,'reason':'三万明确数值，好多不确定。'}]},
 {'row':27,'member_id':'H04.B21P.P389R27.MEMBER','construction_id':'H04.B21P.P389R27','source_pattern':'因为1','prior_textbook':'HOLD','representation':'REUSE_EXISTING_CONSTRUCTION_WITH_BOUNDED_EXAMPLES','pattern':'因为+名词性原因，后接主句','meaning':'用名词或名词性短语表示后项事件的原因。','conditions':['原因与后项事件具有明确语义联系；后项可独立陈述。','区分因为引导含主谓关系的分句，不强制出现所以。'],'negative_boundary':'语言中的原因陈述不证明真实因果；避免把因为下雨了等完整分句冒充名词性原因。','positive_examples':['因为大雾，航班取消了。','因为工作原因，他今天不能来。'],'contrasts':['因为今天下大雨，所以比赛取消了。','比赛取消了，但原因还不清楚。'],'cases':[{'prompt':'选出因为后接名词性原因的句子。','options':['因为大雾，飞机晚点了。','因为雾很大，飞机晚点了。'],'expected':0,'reason':'大雾为名词短语；雾很大含主谓关系。'},{'prompt':'因为工作原因，他没来。是否必须加所以？','options':['必须','不必须'],'expected':1,'reason':'后项可以不带所以。'},{'prompt':'仅凭说话者用因为表述原因，是否证明现实中的因果已调查属实？','options':['是','否'],'expected':1,'reason':'语言表达与实际事实核定分离。'}]}
]
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table member(id text primary key);create table construction(id text primary key);create table supplement(id text primary key, member_id text references member(id), construction_id text references construction(id), payload text);')
for r in rows:
 m=by[r['member_id']];c=by[r['construction_id']];assert m['ordinal']==r['row'] and f(m)['source_pattern']==r['source_pattern'] and f(m)['level']=='2' and c['kind']=='Construction' and c['stable_id'] in [x['stable_id'] for x in m['semantic_refs']]
 r.update(source={'pdf_page':389,'printed_page':386,'sha256':sha('syllabus.pdf')},prior_construction_pattern=c['pattern'],prior_construction_meaning=c['meaning'],textbook_disposition_unchanged=True,status='SYLLABUS_AUTHORED_CANDIDATE_NOT_QUALIFIED')
 db.execute('insert into member values(?)',(r['member_id'],));db.execute('insert into construction values(?)',(r['construction_id'],));db.execute('insert into supplement values(?,?,?,?)',(f'R5.L2.G389R{r["row"]}',r['member_id'],r['construction_id'],json.dumps(r,ensure_ascii=False)))
 for q in r['cases']:assert len(q['options'])==2 and q['expected'] in (0,1) and q['reason']
assert db.execute('select count(*) from supplement').fetchone()==(2,) and not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
out={'task':'R5-L2-GAP','status':'VERIFIED_SYLLABUS_SEMANTIC_SUPPLEMENT_SLICE','counts':{'source_rows_rechecked':2,'supplemental_subconstruction_candidates':1,'existing_construction_reuse':1,'original_application_cases':6,'textbook_direct':76,'textbook_partial':1,'textbook_hold':1,'grammar_total':78,'actual_learners':0,'independent_qualification':0},'records':rows,'validation':'原考纲内容、成员及构式引用核对，SQLite内存消费/外键/完整性通过；六个案例为原创参考答案，非独立执行。','methodology':'M09.5: 原行多子型不能由一个既有构式冒充全覆盖，补必要子构式；考纲知识补充与教材缺口分账。','limitations':['教材直接定位缺口2项原状态不变；字帖、音视频和独立专业核定未完成。','未修改规范主包或授予正式资格。']}
P('r5-l2-grammar-gap-supplement.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
