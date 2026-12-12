"""Exact source reconciliation and bounded evidence-to-practice projection."""
import pathlib,json,hashlib,sqlite3,collections
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent;SRC=ROOT/'r5-b045-src'
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):return json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
assert sha(SRC/'sources.jsonl')=='de94eabcb2065f22dde7d8e72e4d202dfb90f8e797addebd7ca4e46c8018259d'
assert sha(ROOT/'r5-b044/unified-navigation.json')=='12d354ec200092819c53f26a54a078893e505ed1301e74c0408f08548bfddf1b'
assert sha(ROOT/'r5-b035/r5-l4-vocab-practice.json')=='7005dfe5846c228946d90c170083a69e756c91fdbd0d4d7b32332f2f6e5b792f'
idx={r['sha256']:r for r in map(json.loads,(SRC/'sources.jsonl').open())}
d=read(HERE/'evidence-input.json');nav=read(ROOT/'r5-b044/unified-navigation.json')
for i,s in d['sources'].items():
 assert sha(SRC/s['file'])==s['sha256']
 if i=='STD':
  assert s['sha256'] not in idx
  old=idx['e451fdf0899d9267bbd122db66e7e75bdd2851ad1e6732e47b6e960290d73a63']
  assert old['alias_conflict']
  s.update(identity='NEW_BYTE_IDENTITY_EXISTING_STANDARD_FAMILY_NOT_MERGED',historical_related_source=old['source_id'],historical_alias_conflict=old['paths'],path='规范/GF 0025-2021 国际中文教育中文水平等级标准.pdf')
 else:
  x=idx[s['sha256']];assert 'research' in x['category_hints']
  s.update(identity='EXACT_HISTORICAL_INDEX_BYTE_MATCH',drive_id=x['preferred_file_id'],path=x['paths'][0])
 s['qualification']='NONE'
claims={x['id']:x for x in d['claims']};assert len(claims)==9
for x in claims.values():assert x['source'] in d['sources'] and x['pages'] and x['claim'] and x['boundary']
lex={r['id']:r for r in read(ROOT/'r5-b035/r5-l4-vocab-practice.json')['records']}
for x in d['applications']:
 assert set(x['claim_ids'])<=claims.keys() and x['evaluation'] and len(x['stages'])>=3
 typ,i=x['target_type'],x['target_id']
 if typ=='FIXTURE':
  f=nav['fixtures'][i];assert f['modality']=='LISTEN'
  x['binding']={'fixture':f,'support_count':sum(r['target_type']=='FIXTURE' and r['target_id']==i for r in nav['support'])}
 elif typ=='GRAMMAR':
  g=nav['grammar'][i];assert g['exercise_ids'];x['binding']=g
 else:
  r=lex[i];assert r['target']=='爱心' and r['contrast']=='爱情';x['binding']=nav['lexical_practices'][i]
 x['qualification']='NONE';x['status']='PROJECT_AUTHORED_UNTESTED_LEARNER_EFFECT'
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table src(id text primary key);create table claim(id text primary key,src text references src(id));create table app(id text primary key);create table link(app text references app(id),claim text references claim(id),primary key(app,claim));')
db.executemany('insert into src values(?)',[(i,) for i in d['sources']]);db.executemany('insert into claim values(?,?)',[(i,r['source']) for i,r in claims.items()]);db.executemany('insert into app values(?)',[(r['id'],) for r in d['applications']]);db.executemany('insert into link values(?,?)',[(r['id'],i) for r in d['applications'] for i in r['claim_ids']])
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
d['counts']={'selected_research_sources':3,'standard_partial_sources':1,'source_claim_candidates':9,'application_designs':3,'actual_learner_attempts':0,'new_canonical_records':0}
d['limits']=['本批实际阅读指定范围，非全文穷尽或独立专业审核；570是历史资料目录数量，不能将本批3篇视作全部累计完成。','GF0025另一个字节身份与旧别名冲突未合并；不改变考试大纲分母。','研究观点、实证结果及本项目设计分别标注；不声称真实学习效果或正式入图。']
d['status']='PASS_SOURCE_BOUND_RESEARCH_APPLICATION_CANDIDATES'
dump(HERE/'research-evidence.json',d)
print(d['counts'])
