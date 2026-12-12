"""Recover actual source location gaps; do not duplicate previously covered members."""
import pathlib,json,hashlib,sqlite3,collections,sys
P=pathlib.Path;here=P(__file__).resolve().parent;work=here.parent
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'c4-output/r4-c4-candidate-route-index.json':'85f48926b1854a677650ec3bb380dfeec87f7ac090e78d1b0c6ae0643d4d02d4','upper.pdf':'5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68','lower.pdf':'ca041a0ff1cad6ec64bbceb7eb89dde0c8e9907e1fc5bb05d8b1d574ef0f562f','r4-c4-gap-witness-recovery01.json':'b8aca8dcb740c3c74daa0530ea43d6b31af403ee95b7776892280c195e18f57d','r4-c4-gap-witness-recovery02.json':'a39770942cb64f52ca6a56e6dd59bc010ae0d9808c2925fcc8a09bd7abe08013','r4-c4-gap-witness-recovery03.json':'41847ed05c44c70126c7c5d1b434b5e050001e6fc12b5b86576845d798f3cf6b'}
for p,h in pins.items():assert sha(work/p)==h,p
base=read(work/'c4-output/r4-c4-candidate-route-index.json')['members']
idx={r['member_id']:r for r in base};assert len(idx)==1000
orig={r['member_id'] for r in base if r['source']=='TEXTBOOK'};assert len(orig)==704
done={}
for p in sorted(work.glob('r4-c4-gap-witness-recovery0[123].json')):
 for r in read(p)['records']:
  if r.get('disposition')=='DIRECT_ALIGNED':
   mid=r['member_id'];assert mid not in orig and mid not in done;done[mid]=r
assert len(done)==12 and set(done)<=set(idx)
gap=collections.defaultdict(list)
for p in sorted((work/'c4-stage').glob('*syllabus-gap-authored*')):
 for j,r in enumerate(read(p)['records']):gap[r['syllabus']['form']].append((p,j,r))
rows=[];new=set()
for x in read(here/'r5-l4-gap-witness-input.json'):
 p,j,r=gap[x['form']][0];assert len(gap[x['form']])==1
 mid=r['syllabus']['membership_id'];b=idx[mid]
 assert mid not in orig and mid not in done and mid not in new and b['source']=='AUTHORED'
 assert b['historical_sense_id']==r['historical_sense_id'] and b['source_sha256']==sha(p)
 src='upper.pdf' if x['volume']=='4A' else 'lower.pdf'
 if x['decision']=='DIRECT_ALIGNED':assert x['form'] in x['anchor'];new.add(mid)
 rows.append(dict(x,member_id=mid,knowledge_id=b['historical_sense_id'],historical_gloss=r['historical_gloss'],prior_authored_pointer=b['json_pointer'],prior_authored_sha256=b['source_sha256'],source_sha256=pins[src],observation_method='IMPLEMENTER_DIRECT_VISUAL',qualification='NONE',authored_practice=r['learning_fixture']))
assert len(new)==2 and len(rows)==5
covered=orig|set(done)|new
assert len(covered)==718
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table member(id text primary key, source text);create table witness(id text primary key references member(id),decision text,payload text);')
db.executemany('insert into member values(?,?)',[(r['member_id'],r['source']) for r in base])
for x in rows:
 db.execute('insert into witness values(?,?,?)',(x['member_id'],x['decision'],json.dumps(x,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from witness where id=?',(x['member_id'],)).fetchone()[0])==x
assert db.execute("select count(*) from witness where decision='DIRECT_ALIGNED'").fetchone()==(2,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
status={'status':'PASS_ACTUAL_TEXTBOOK_GAP_WITNESSES','source_pins':pins,'counts':{'syllabus_vocabulary_members':1000,'canonical_textbook_baseline':704,'inherited_direct_candidates':12,'new_direct_candidates':2,'related_only_not_counted':3,'effective_direct_location_candidates':718,'remaining_without_aligned_location_candidates':282,'canonical_members_changed':0,'reused_authored_practice':5},'records':rows,'remaining_member_ids':sorted(set(idx)-covered),'methodology':'从原来源缺口集合反向选择目标，按完整词形、语境和历史义项三重对齐；区分课文、语言点例句和近义组合，已有练习复用而非重复生成。','limitations':['实施者视觉见证，仅研究候选；不宣称独立专业资格。','来源定位覆盖不等于语义深度、全部义项或实际学习效果；未改变规范知识库。','本次仅核对所选5成员，其他教材页不宣称穷尽。']}
dump(here/'r5-l4-gap-witness04.json',status)
print(status['counts'])
