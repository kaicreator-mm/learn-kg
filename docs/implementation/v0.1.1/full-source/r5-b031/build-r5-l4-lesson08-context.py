"""Bounded direct textbook context and original practice, not formal sense promotion."""
import pathlib,json,hashlib,glob,sqlite3,sys
P=pathlib.Path;here=P(__file__).resolve().parent;work=here.parent
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'upper.pdf':'5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68','r5-l4-research-member-index.json':'bbe631b87f7af2d5d7abca0f45ff8a54a5bd372643a9695b9b9b1b343abc02b4','r5-d1234-rebuild/r5-l4-semantic-content-index.jsonl':'a6f1bf6f10259d52bb8b51afdeebd58f673288d9e65e073a951ebd6bee9e7674','r4-c4-semantic-disposition-four-p1-delta.json':'6fef24708ea129f3303af4b19d26bf771bec627b86ad29463343291f0aa5f56c'}
for n,h in pins.items():assert sha(work/n)==h,n
idx={r['member_id']:r for r in read(work/'r5-l4-research-member-index.json')['members']}
knowledge={r['stable_id']:r for r in map(json.loads,(work/'r5-d1234-rebuild/r5-l4-semantic-content-index.jsonl').open())}
prior=set();prior_pins={}
for p in sorted(work.glob('r4-c4-vocabulary-context-batch-*.json')):
 prior_pins[p.name]=sha(p)
 for r in read(p)['records']:
  if r.get('syllabus',{}).get('membership_id'):prior.add(r['syllabus']['membership_id'])
assert len(prior_pins)==7
disp={r['member_id']:r for r in read(work/'r4-c4-semantic-disposition-four-p1-delta.json')['all_dispositions']}
out=[]
for mid,kid,page,anchor,decision,bound,example,question,answer in read(here/'r5-l4-lesson08-context-input.json'):
 m=idx[mid];k=knowledge[kid];form=m['raw']['form']
 assert m['section']=='HSK词汇大纲' and m['raw']['level']=='4' and form in anchor
 assert page in (94,96) and mid not in prior
 if decision=='MATCH_EXISTING_SENSE':
  assert k['kind']=='Sense' and k['status']=='CANDIDATE' and any(s['id']==kid and s['kind']=='Sense' for s in m['semantic'])
  assert not m['supplemental_research_refs']
  gloss=k.get('gloss')
 else:
  assert decision=='CORROBORATE_EXISTING_SCOPED_CONTEXT'
  assert any(s['id']==kid and s['decision']=='ACCEPT_CONTEXT' for s in m['supplemental_research_refs'])
  assert disp[mid]['independent_decision']['decision']=='ACCEPT_CONTEXT'
  gloss=disp[mid]['recommended_content']['proposed_gloss']
 assert gloss and bound
 out.append({'id':'R5.L4.L08.'+mid+'.CONTEXT031','member_id':mid,'form':form,'knowledge_id':kid,'knowledge_kind':k['kind'],'existing_gloss':gloss,'source':{'volume':'4A','lesson':8,'pdf_page':page,'printed_page':page-10,'sha256':pins['upper.pdf'],'anchor':anchor,'observation':'IMPLEMENTER_DIRECT_VISUAL_BODY_TEXT','page_locator_evidence':'R5-BATCH-027'},'decision':decision,'negative_boundary':bound,'practice':{'id':'R5.L4.L08.'+mid+'.E1','material':example,'prompt':question,'reference':answer,'material_origin':'PROJECT_AUTHORED','qualification':'NONE'},'qualification':'NONE'})
assert len(out)==8 and len({r['member_id'] for r in out})==8
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table members(id text primary key);create table knowledge(id text primary key);create table observations(id text primary key,member text references members(id),knowledge text references knowledge(id),payload text)')
for r in out:
 db.execute('insert into members values(?)',(r['member_id'],));db.execute('insert or ignore into knowledge values(?)',(r['knowledge_id'],))
 db.execute('insert into observations values(?,?,?,?)',(r['id'],r['member_id'],r['knowledge_id'],json.dumps(r,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from observations where id=?',(r['id'],)).fetchone()[0])==r
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
dump(here/'r5-l4-lesson08-context.json',{'status':'VERIFIED_BOUNDED_CONTEXT_CANDIDATES','source_pins':pins,'prior_context_pins':prior_pins,'counts':{'new_matched_context_witnesses':7,'existing_scoped_context_corroborated':1,'authored_practice':8,'new_canonical_records':0},'records':out,'limitations':['正文短锚点由实施者直接目视读取，未授独立专业资格；无自动文本识别或听辨声明。','仅补充既有义项的语境与应用，不增加正式Sense或扩大已有上下文限定。','与七批历史上下文成员无重叠不表示与所有其他教材索引或早期见证无重叠。']})
print('7 matched sense witnesses, 1 scoped claim corroborated, 8 authored practice items; SQLite readback PASS')
