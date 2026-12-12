"""New R5-C4 slice: 12 distinct source members, excluding B023."""
import json,pathlib,hashlib,re,sqlite3,sys
import pymupdf
P=pathlib.Path
root=P(__file__).resolve().parent;work=root.parent
sys.path.insert(0,str(work))
import r5_l456_grammar_query_v5 as prior
read=lambda p:json.loads(P(p).read_text())
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
dump=lambda p,d:P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pdf=work/'syllabus.pdf';pin=sha(pdf)
assert pin=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
manifest=work/'reconstructed-parent/chinese.manifest.json'
assert sha(manifest)=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
members,_,ex=prior.load(work)
by={}
for f in read(manifest)['files']:
 p=manifest.parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
norm=lambda x:re.sub(r'\s+','',x)
doc=pymupdf.open(pdf)
inputs=read(root/'r5-l4-grammar-functional-input.json')
records=[]
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table member(id text primary key);create table construction(id text primary key);create table case_row(id text primary key,member text references member(id),construction text references construction(id),payload text);')
for cid,scope,example,question,answer,cloze,fill,bound in inputs:
 mid=cid+'.MEMBER';m=by[mid];c=by[cid]
 raw={f['name']:f['value'] for f in m['raw_fields']};page=int(raw['pdf_page'])
 assert mid not in members and m['status']==c['status']=='CANDIDATE' and c['kind']=='Construction'
 assert m['band_ref']['stable_id']=='H04.B17A.L4.BAND' and any(x['stable_id']==cid for x in m['semantic_refs'])
 assert norm(raw['source_pattern']) in norm(doc[page-1].get_text())
 assert cloze.count('___')==len(fill.split('；'))
 solved=cloze
 for token in fill.split('；'):solved=solved.replace('___',token,1)
 a={'id':'R5.L4.'+cid+'.FUNCTIONAL028','member_id':mid,'construction_id':cid,'source_page':page,'source_pattern':raw['source_pattern'],'pattern':c['pattern'],'meaning':c['meaning'],'scope':scope,'original_example':example,'exercises':[{'mode':'READ_INTERPRETATION','prompt':question,'reference':answer},{'mode':'CONTROLLED_CLOZE','prompt':cloze,'reference':fill,'resolved_text':solved}],'negative_boundary':bound,'status':'ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'}
 records.append(a)
 db.execute('insert into member values(?)',(mid,));db.execute('insert into construction values(?)',(cid,));db.execute('insert into case_row values(?,?,?,?)',(a['id'],mid,cid,json.dumps(a,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from case_row where id=?',(a['id'],)).fetchone()[0])==a
assert len(records)==12 and not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
dump(root/'r5-l4-grammar-functional.json',{'status':'VERIFIED_RESEARCH_APPLICATION_SLICE','source_sha256':pin,'parent_manifest_sha256':sha(manifest),'records':records,'qualification':'NONE'})
print('12 source rows, 24 new exercises; source binding and SQLite readback PASS')
