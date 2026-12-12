"""Seventh bounded grammar application slice; exact source row and existing construction binding."""
import json,pathlib,hashlib,re,sqlite3,collections
import pymupdf
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
dump=lambda p,x:P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
prior=read('r5-l456-specialized-local-receipt.json')
for p,h in prior['outputs'].items():assert sha(p)==h
manifest=read('reconstructed-parent/chinese.manifest.json')
assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
by={}
for f in manifest['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
doc=pymupdf.open('syllabus.pdf');norm=lambda x:re.sub(r'\s+','',x)
seen=set();cases=collections.defaultdict(list)
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table member(id text primary key,level int);create table construction(id text primary key);create table case_row(id text primary key,member text references member(id),construction text references construction(id),payload text);')
for l in (4,5,6):
 for r in read(f'r5-l{l}-specialized-grammar-candidates.json')['records']:seen.add(r['member_id'])
assert len(seen)==24
prior2=read('r5-l456-grammar-application02-receipt.json');assert sha('r5-l456-grammar-application02-receipt.json')=='9915cf081469512fdb0a82e5447214375decede0d62987b82c79626eddb604c1'
for name,h in prior2['files'].items():
 assert sha(name)==h
 for r in read(name)['records']:
  assert r['member_id'] not in seen;seen.add(r['member_id'])
assert len(seen)==48
prior3=read('r5-l456-grammar-application03-receipt.json');assert sha('r5-l456-grammar-application03-receipt.json')=='f5e3a296842f8670822c24f6e526abc76735a00516508261ae8e998366440694'
for name,h in prior3['files'].items():
 assert sha(name)==h
 for r in read(name)['records']:
  assert r['member_id'] not in seen;seen.add(r['member_id'])
assert len(seen)==72
prior4=read('r5-l456-grammar-application04-receipt.json');assert sha('r5-l456-grammar-application04-receipt.json')=='4044b17390f6dd04d852635c4595ad82bcffc157dccc97a1b9ff0b41c7f4d7ff'
for name,h in prior4['files'].items():
 assert sha(name)==h
 for r in read(name)['records']:
  assert r['member_id'] not in seen;seen.add(r['member_id'])
assert len(seen)==96
prior5=read('r5-l456-grammar-application05-receipt.json');assert sha('r5-l456-grammar-application05-receipt.json')=='113bfac34b63720e9313531520fb02af519ff8671b21d3ef8329579d829f4411'
for name,h in prior5['files'].items():
 assert sha(name)==h
 for r in read(name)['records']:
  assert r['member_id'] not in seen;seen.add(r['member_id'])
assert len(seen)==120
prior6=read('r5-l456-grammar-application06-receipt.json');assert sha('r5-l456-grammar-application06-receipt.json')=='ce46a7bf1592e9d8439a3f7f85c262e3278d234a6c42afacb7fc1b03d9d3d545'
for name,h in prior6['files'].items():
 assert sha(name)==h
 for r in read(name)['records']:
  assert r['member_id'] not in seen;seen.add(r['member_id'])
assert len(seen)==148
for level,cid,scope,example,question,answer,cloze,fill,bound in read('r5-l45-grammar-application07-input.json'):
 mid=cid+'.MEMBER';m=by[mid];c=by[cid];raw={f['name']:f['value'] for f in m['raw_fields']};page=int(raw['pdf_page'])
 assert mid not in seen and m['status']==c['status']=='CANDIDATE' and c['kind']=='Construction' and raw['level']==str(level)
 assert m['band_ref']['stable_id']==f'H04.B17A.L{level}.BAND' and any(x['stable_id']==cid for x in m['semantic_refs'])
 assert norm(raw['source_pattern']) in norm(doc[page-1].get_text()),(cid,raw)
 assert cloze.count('___')==len(fill.split('；'))
 # Fill slots mechanically and retain explicit semantic review boundary. Not an automatic assessment of free response.
 solved=cloze
 for token in fill.split('；'):solved=solved.replace('___',token,1)
 a={'id':f'R5.L{level}.{cid}.APPLICATION07','member_id':mid,'construction_id':cid,'source_page':page,'source_pattern':raw['source_pattern'],'pattern':c['pattern'],'meaning':c['meaning'],'scope':scope,'original_example':example,'exercises':[{'mode':'READ_INTERPRETATION','prompt':question,'reference':answer},{'mode':'CONTROLLED_CLOZE','prompt':cloze,'reference':fill,'resolved_text':solved}],'negative_boundary':bound,'status':'ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'}
 seen.add(mid);cases[level].append(a)
 db.execute('insert into member values(?,?)',(mid,level));db.execute('insert into construction values(?)',(cid,))
 db.execute('insert into case_row values(?,?,?,?)',(a['id'],mid,cid,json.dumps(a,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from case_row where id=?',(a['id'],)).fetchone()[0])==a
assert len(seen)==172 and db.execute('select count(*) from case_row').fetchone()==(24,)
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
db.close()
summary={}
for l,d in ((4,95),(5,71)):
 n=12
 assert len(cases[l])==n
 summary[str(l)]={'new_grammar_members':n,'new_exercises':2*n,'cumulative_specialized_members':48+n,'grammar_denominator':d}
 dump(f'r5-l{l}-grammar-application07.json',{'task':f'R5-C{l}','status':'VERIFIED_RESEARCH_APPLICATION_SLICE','counts':summary[str(l)],'source_pins':{'syllabus_sha256':sha('syllabus.pdf'),'prior_grammar_sha256':sha(f'r5-l{l}-specialized-grammar-candidates.json'),'parent_manifest_sha256':sha('reconstructed-parent/chinese.manifest.json')},'records':cases[l],'limitations':['原创解释和受控填空仅候选；并非完整语法子型覆盖或专业验收。','不改变原规范记录，不赋予真实学习者成绩。']})
dump('r5-l45-grammar-application07-receipt.json',{'status':'PASS_RESEARCH_APPLICATION_SLICES','counts':summary,'new_grammar_members':24,'new_exercises':48,'cumulative_specialized_members':172,'new_canonical_records':0,'files':{f'r5-l{l}-grammar-application07.json':sha(f'r5-l{l}-grammar-application07.json') for l in (4,5)},'methodology':'M09.5: 精确原表身份绑定已有构式，单一对比扩展为理解和受控产出两类练习；保留限定子型与否定边界；与历史148成员无重叠；同一复合原表模式的不同成员与子型保留身份，不以文字重复推断全面覆盖。','qualification':'NONE'})
print(summary)
