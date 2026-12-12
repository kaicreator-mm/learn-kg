"""Build a reproducible, bounded internal query delivery for levels 1–4.
No level 5/6 inputs needed. Research only; no formal delivery closure.
Usage: python build-r5-d1234-delivery-preflight.py SOURCE_ROOT CANONICAL_PARENT R4_DELTA R5_DELTA OUTPUT_DIR
       python build-r5-d1234-delivery-preflight.py --verify BUNDLE_DIR
"""
import collections,hashlib,json,pathlib,shutil,sqlite3,sys
P=pathlib.Path
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,o):P(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def verify(root):
 root=P(root);sys.path.insert(0,str(root.resolve()))
 import r4_learning_loop as core
 import r5_l123_application_query_full as lower
 m=read(root/'r5-d1234-research-manifest.json')
 for n,h in m['files'].items():assert sha(root/n)==h,n
 low=lower.load(root)
 l4=core.load_catalog(root,root/'r4-c4-task25-26-route-delta.json',root/'r4-c4-learning-fixtures-closure.json')
 cat={**low,**{i:dict(f,level=4) for i,f in l4.items()}}
 assert len(cat)==383 and len({(f['level'],f['task_ordinal']) for f in cat.values()})==84
 db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
 db.executescript('create table member(id text primary key,level int,section text,form text,payload text);create table semantic(id text primary key,kind text,status text,payload text);create table link(member text references member(id),knowledge text references semantic(id),scope text,primary key(member,knowledge));create table exercise(id text primary key,member text references member(id),ordinal int,hash text,unique(member,ordinal));')
 def sem(sid,kind,status,content):
  assert status!='HOLD'
  db.execute('insert or ignore into semantic values(?,?,?,?)',(sid,kind,status,json.dumps(content,ensure_ascii=False)))
  assert db.execute('select kind,status from semantic where id=?',(sid,)).fetchone()==(kind,status)
 for line in (root/'r5-l4-semantic-content-index.jsonl').open():
  r=json.loads(line);sem(r['stable_id'],r['kind'],r['status'],r)
 counts={};taskrows={}
 for level in (1,2,3,4,0):
  name='r5-l12-shared-writing-candidates.json' if level==0 else f'r5-l{level}-research-query-package.json' if level<4 else 'r5-l4-research-member-index.json'
  rows=read(root/name)['members'];count=0
  for r in rows:
   mid=r['member_id'];raw=r['raw'];form=raw.get('form',raw.get('source_pattern',raw.get('task_title',mid)))
   db.execute('insert into member values(?,?,?,?,?)',(mid,level,r['section'],form,json.dumps(r,ensure_ascii=False)))
   for s in r['semantic']:
    sid=s.get('stable_id',s.get('id'))
    if level!=4:sem(sid,s['kind'],s['status'],s)
    assert db.execute('select kind,status from semantic where id=?',(sid,)).fetchone()==(s['kind'],s['status'])
    db.execute('insert into link values(?,?,?)',(mid,sid,'RESEARCH_BASE_CANDIDATE'));count+=1
   for s in r.get('supplemental_research_refs',[]):
    assert s['scope']=='RESEARCH_ONLY_NO_FORMAL_MAPPING'
    db.execute('insert into link values(?,?,?)',(mid,s['id'],'RESEARCH_SCOPED_SUPPLEMENT'));count+=1
   if 'descriptor_locators' in r:
    for d in r['descriptor_locators']:taskrows[mid,d['ordinal']]=d['text_sha256']
   assert json.loads(db.execute('select payload from member where id=?',(mid,)).fetchone()[0])==r
  counts[str(level)]={'member_rows':len(rows),'semantic_links':count}
 assert len(taskrows)==383
 actual={}
 for i,f in cat.items():
  k=(f['task_member_id'],f['descriptor_ordinal']);assert k not in actual;actual[k]=f['descriptor_sha256']
  db.execute('insert into exercise values(?,?,?,?)',(i,k[0],k[1],actual[k]))
  assert 'reference' not in core.fixture_view(f) and (f['modality']!='LISTEN' or not core.fixture_view(f)['materials'])
 assert actual==taskrows
 assert db.execute('select count(*) from member').fetchone()==(4112,)
 assert db.execute('select count(*) from exercise').fetchone()==(383,)
 assert db.execute("select count(*) from semantic where status='HOLD'").fetchone()==(0,)
 # actual lexical/construction/character content lookup in each level, not just counts
 checks=[]
 for l in (1,2,3,4):
  for pattern,kind in [('HSK词汇大纲','Sense'),('HSK语法大纲','Construction'),('HSK汉字大纲/read/%','HanCharacter')]:
   mid,sid,payload=db.execute('select m.id,s.id,s.payload from member m join link k on m.id=k.member join semantic s on s.id=k.knowledge where m.level=? and m.section like ? and s.kind=? order by m.id limit 1',(l,pattern,kind)).fetchone()
   p=json.loads(payload);content=p.get('content',p)
   field={'Sense':'gloss','Construction':'pattern','HanCharacter':'character'}[kind]
   assert content.get(field),(l,kind,sid)
   checks.append({'level':l,'member_id':mid,'knowledge_id':sid,'field':field,'value':content[field]})
 assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
 linked=db.execute('select count(*) from link').fetchone()[0];db.close()
 return {'status':'PASS_REBUILT_INTERNAL_QUERY_PREFLIGHT_NOT_ACCEPTED_DELIVERY','member_rows':4112,'joint_writing_members':100,'level_counts':counts,'semantic_links':linked,'tasks':84,'exercise_descriptors':383,'content_query_samples':checks,'files_verified':len(m['files']),'qualification':'NONE','actual_learner_attempts':0,'formal_release':False,'limitations':m['limitations']}
def build(root,parent,r4,r5,out):
 root,parent,r4,r5,out=map(P,(root,parent,r4,r5,out))
 assert sha(parent/'chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
 assert sha(r4)=='b6354f163888eae0f8effec923ccb25139ac09e348d6e45a7a947c0b659b5b5c' and sha(r5)=='440c9d4367475bccaa7e4fd5163ee720f2ba9707abf8eae95779209b1f939877'
 by={}
 for f in read(parent/'chinese.manifest.json')['files']:
  p=parent/f['path'];assert sha(p)==f['sha256']
  if f['format']=='JSONL_RECORDS':
   for line in p.open():
    r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
 for p in (r4,r5):
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
 assert len(by)==53808
 assert sha(root/'r5-l4-research-member-index.json')=='bbe631b87f7af2d5d7abca0f45ff8a54a5bd372643a9695b9b9b1b343abc02b4'
 rows=read(root/'r5-l4-research-member-index.json')['members']
 refs={s['id'] for r in rows for s in r['semantic']};supp={s['id'] for r in rows for s in r['supplemental_research_refs']}
 assert len(refs)==3564 and len(supp)==48
 out.mkdir(exist_ok=False)
 fields=('lemma','form_refs','reading_refs','notation','reading_scope','system','tone','gloss','part_of_speech','domain','lexeme_ref','character','codepoint','script','pattern','meaning','slot_constraints','dimensions','statement','conditions','negative_boundary','provenance','claim_refs','subject_ref','predicate','object_ref','assertion')
 with (out/'r5-l4-semantic-content-index.jsonl').open('w') as f:
  for sid in sorted(refs|supp):
   r=by[sid];assert r['status']!='HOLD'
   x={k:r[k] for k in ('stable_id','kind','status')+fields if k in r}
   f.write(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
 names={'r4_learning_loop.py':'ecc3c56378e2f6d0cc59e439096527f94293dad9539548d09dd071381a01f656','r5_l123_application_query_full.py':'a8dc9b0efbc1af42af2272c0558b0f0beaa47044165c4d1e5dce7cd37344cc32','task-dag-r5.json':'de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda','r4-c4-learning-fixtures-closure.json':'d009435bb2c9b1e0243a2171e3608c116453d8b87828812f992036daebe52cf7','r5-l123-query-receipt.json':'d29e24ae7859f942fe3508f2527562b14b42545c824bb08e6357f468bf8215e9','r5-l123-application-full-query-receipt.json':'29832b6bc6cb723867244643ea7b954b56bef0a16c305ac6c1f53752184e8394','r5-l4-research-member-index.json':'bbe631b87f7af2d5d7abca0f45ff8a54a5bd372643a9695b9b9b1b343abc02b4'}
 names.update(read(root/'r5-l123-query-receipt.json')['source_sha256'])
 names.update(read(root/'r5-l123-application-full-query-receipt.json')['source_pins'])
 names.update(read(root/'r4-c4-learning-fixtures-closure.json')['source_hashes'])
 for n,h in names.items():
  p=root/n;assert sha(p)==h,n;shutil.copyfile(p,out/n)
 files=dict(names,**{'r5-l4-semantic-content-index.jsonl':sha(out/'r5-l4-semantic-content-index.jsonl')})
 m={'status':'INTERNAL_RESEARCH_REBUILD_MANIFEST_NOT_FORMAL_DELIVERY','baseline_canonical_records':53808,'files':files,'levels':[1,2,3,4],'l4_base_semantic_ids':3564,'l4_scoped_supplement_ids':48,'rights':'HOLD','methodology':'M09.5: 分级交付重建只依赖1–4级内容；四级引用解析为真实规范记录内容，保留限定增补与基础义的区别；联合认写单列。','limitations':['历史1–3查询投影及四级范围仅候选，未取得独立交付资格。','一级教材缺页、二级音视频及笔顺、三级听力残余、四级四P1及音频/教材缺口维持。','不包括原教材或完整规范主包、不公开发布，不依赖五六级知识数据。']}
 dump(out/'r5-d1234-research-manifest.json',m)
 receipt=verify(out);dump(out/'r5-d1234-rebuild-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':
 if sys.argv[1]=='--verify':print(json.dumps(verify(sys.argv[2]),ensure_ascii=False))
 else:build(*sys.argv[1:6])
