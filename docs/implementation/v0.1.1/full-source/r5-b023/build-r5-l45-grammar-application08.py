"""B023 isolation recovery: completes the 20 authored candidates from the pinned original input plus the 2 planned shared construction mappings; V7 historical catalog preserved untouched."""
import collections,json,pathlib,hashlib,re,sqlite3,sys
import pymupdf
P=pathlib.Path;here=P(__file__).resolve().parent;work=here.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
dump=lambda p,x:P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert sha(work/'syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha(here/'r5-l5-shared-construction023-input.json')=='c2532593aeaf624fdf92a7a5197f7b28d6cb8cbf4645ddccfa63129e4c435316'
assert sha(work/'r5-l45-grammar-application08-input.json')=='f14c0bcbb1d3031cd7a426407c021168adfd8cf2d22fe553f94b26fadddfe1c8'
assert sha(work/'r5-b029/r5_l456_grammar_query_v7.py')=='a38902262be1d82075eb74e7477c5d8f931d07626858c7f5102caa44682e58f7'
sys.path.insert(0,str(work/'r5-b029'));sys.path.insert(0,str(work))
import r5_l456_grammar_query_v7 as previous
ms,_,es=previous.load(work);assert len(ms)==195 and len(es)==366
manifest=work/'reconstructed-parent/chinese.manifest.json'
assert sha(manifest)=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
by={}
for f in read(manifest)['files']:
 p=manifest.parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
doc=pymupdf.open(work/'syllabus.pdf')
norm=lambda x:re.sub(r'\s+','',x)
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table member(id text primary key,level int);create table construction(id text primary key);create table application(id text primary key,member text references member(id),construction text references construction(id),payload text);')
records=[];levels=[];shared_ids=[]
def build_row(level,mid0,cid,scope,example,question,answer,cloze,fill,bound,suffix):
 mid=mid0+'.MEMBER';m=by[mid];c=by[cid];raw={f['name']:f['value'] for f in m['raw_fields']};page=int(raw['pdf_page'])
 assert mid not in ms,(mid,'already covered by V7')
 assert m['band_ref']['stable_id']==f'H04.B17A.L{level}.BAND',(mid,m['band_ref'])
 assert m['status']==c['status']=='CANDIDATE' and c['kind']=='Construction' and raw['level']==str(level)
 assert any(x['stable_id']==cid for x in m['semantic_refs']),(mid,'semantic binding',cid)
 assert norm(raw['source_pattern']) in norm(doc[page-1].get_text()),(cid,'syllabus page mismatch',page)
 assert cloze.count('___')==len(fill.split('；'))
 # Fill slots mechanically and retain explicit semantic review boundary. Not an automatic assessment of free response.
 solved=cloze
 for token in fill.split('；'):solved=solved.replace('___',token,1)
 r={'id':f'R5.L{level}.{mid0}.{suffix}','member_id':mid,'construction_id':cid,'source_page':page,'source_pattern':raw['source_pattern'],'pattern':c['pattern'],'meaning':c['meaning'],'scope':scope,'original_example':example,'exercises':[{'mode':'READ_INTERPRETATION','prompt':question,'reference':answer},{'mode':'CONTROLLED_CLOZE','prompt':cloze,'reference':fill,'resolved_text':solved}],'negative_boundary':bound,'status':'ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'}
 records.append(r);levels.append(level)
 db.execute('insert into member values(?,?)',(mid,level));db.execute('insert or ignore into construction values(?)',(cid,));db.execute('insert into application values(?,?,?,?)',(r['id'],mid,cid,json.dumps(r,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from application where id=?',(r['id'],)).fetchone()[0])==r
for level,cid,scope,example,question,answer,cloze,fill,bound in read(work/'r5-l45-grammar-application08-input.json'):
 build_row(level,cid,cid,scope,example,question,answer,cloze,fill,bound,'APPLICATION08')
for mid0,cid,scope,example,question,answer,cloze,fill,bound in read(here/'r5-l5-shared-construction023-input.json'):
 build_row(5,mid0,cid,scope,example,question,answer,cloze,fill,bound,'SHARED023')
 shared_ids.append(mid0+'.MEMBER')
 users=[k for k,v in ms.items() if v['construction_id']==cid]
 assert users,(cid,'planned shared construction unused by historical members')
assert len(records)==22 and len(set(r['member_id'] for r in records))==22
assert sorted(collections.Counter(levels).items())==[(4,12),(5,10)]
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
src={}
for l in (4,5):
 ix=read(work/f'r5-l{l}-research-member-index.json')['members']
 src[l]={r['member_id'] for r in ix if r['section']=='HSK语法大纲'}
covered={l:{k for k,v in ms.items() if v['level']==l} for l in (4,5)}
newm={r['member_id'] for r in records}
l4_remaining=src[4]-covered[4]-{m for m in newm if m in src[4]}
l5_remaining=src[5]-covered[5]-{m for m in newm if m in src[5]}
assert l4_remaining==set(),l4_remaining
assert l5_remaining=={'H04.B21Q.P399R01.MEMBER'},l5_remaining
counts={'4':{'new_grammar_members':12,'new_exercises':24,'cumulative_specialized_members':95,'grammar_denominator':95},'5':{'new_grammar_members':10,'new_exercises':20,'cumulative_specialized_members':70,'grammar_denominator':71,'no_mapping_hold':sorted(l5_remaining)},'6':{'cumulative_specialized_members':52,'grammar_denominator':52}}
dump(here/'r5-l45-grammar-application08.json',{'task':'R5-C4/R5-C5','status':'VERIFIED_RESEARCH_APPLICATION_SLICE','counts':counts,'source_pins':{'syllabus_sha256':sha(work/'syllabus.pdf'),'original_input_sha256':sha(work/'r5-l45-grammar-application08-input.json'),'parent_manifest_sha256':sha(manifest)},'records':records,'shared_existing_construction_member_ids':shared_ids,'isolation_overlap':0,'ready_level4_members_remaining':0,'ready_level5_members_remaining':0,'limitations':['原创解释和受控填空仅候选；并非完整语法子型覆盖或专业验收。','2项共享构式映射复用已有构式身份，不新增规范节点；相似例不虚增教学深度。','五级剩余1成员无语义映射保持HOLD；不改变原规范记录，不赋予真实学习者成绩。'],'qualification':'NONE'})
print('22 members, 44 exercises; L4',len(covered[4])+12,'/95; L5',len(covered[5])+10,'/71; L6 52/52; shared',len(shared_ids))
print('OUTPUT_SHA256',sha(here/'r5-l45-grammar-application08.json'))
