"""New source-member applications, shared existing construction IDs; no B023 input reuse."""
import json,pathlib,hashlib,re,sqlite3,sys
import pymupdf
P=pathlib.Path;here=P(__file__).resolve().parent;work=here.parent
sys.path.insert(0,str(work/'r5-b028'));sys.path.insert(0,str(work))
import r5_l456_grammar_query_v6 as previous
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,x):P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert sha(work/'syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha(work/'r5-b028/r5_l456_grammar_query_v6.py')=='2d5026e1fb390374eafd8041e6cc94ff52ffb7e7914ee9ee06279b694924843b'
ms,_,es=previous.load(work);assert len(ms)==184
manifest=work/'reconstructed-parent/chinese.manifest.json'
assert sha(manifest)=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
by={}
for f in read(manifest)['files']:
 p=manifest.parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for line in p.open():
   r=json.loads(line);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
# Isolation uses membership only; not the unvalidated authored examples or builder.
blocked={r[9] if len(r)>9 else r[1]+'.MEMBER' for r in read(work/'r5-l45-grammar-application08-input.json')}
# Two additional proposed B023 shared mappings were not persisted in its input.
blocked.update(['H04.B21Q.P398R09.MEMBER','H04.B21Q.P398R19.MEMBER'])
doc=pymupdf.open(work/'syllabus.pdf')
norm=lambda x:re.sub(r'\s+','',x)
rows=[]
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
db.executescript('create table member(id text primary key);create table construction(id text primary key);create table application(id text primary key,member text references member(id),construction text references construction(id),payload text);')
for mid0,cid,scope,example,question,answer,cloze,fill,bound in read(here/'r5-l4-shared-construction-input.json'):
 mid=mid0+'.MEMBER';m=by[mid];c=by[cid];raw={f['name']:f['value'] for f in m['raw_fields']};page=int(raw['pdf_page'])
 assert mid not in ms and mid not in blocked and m['band_ref']['stable_id']=='H04.B17A.L4.BAND'
 assert m['status']==c['status']=='CANDIDATE' and c['kind']=='Construction' and any(x['stable_id']==cid for x in m['semantic_refs'])
 assert norm(raw['source_pattern']) in norm(doc[page-1].get_text())
 assert cloze.count('___')==len(fill.split('；'))
 solved=cloze
 for token in fill.split('；'):solved=solved.replace('___',token,1)
 r={'id':'R5.L4.'+mid0+'.SHARED029','member_id':mid,'construction_id':cid,'source_page':page,'source_pattern':raw['source_pattern'],'pattern':c['pattern'],'meaning':c['meaning'],'scope':scope,'original_example':example,'exercises':[{'mode':'READ_INTERPRETATION','prompt':question,'reference':answer},{'mode':'CONTROLLED_CLOZE','prompt':cloze,'reference':fill,'resolved_text':solved}],'negative_boundary':bound,'status':'ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'}
 rows.append(r)
 db.execute('insert into member values(?)',(mid,));db.execute('insert or ignore into construction values(?)',(cid,));db.execute('insert into application values(?,?,?,?)',(r['id'],mid,cid,json.dumps(r,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from application where id=?',(r['id'],)).fetchone()[0])==r
assert len(rows)==11 and not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
source={r['member_id'] for r in read(work/'r5-l4-research-member-index.json')['members'] if r['section']=='HSK语法大纲'}
assert len(source)==95
ready=source-set(ms)-blocked
assert ready=={r['member_id'] for r in rows}
shared=[r['member_id'] for r in rows if any(m['construction_id']==r['construction_id'] for m in ms.values())]
dump(here/'r5-l4-shared-construction.json',{'status':'VERIFIED_RESEARCH_APPLICATION_SLICE','source_sha256':sha(work/'syllabus.pdf'),'parent_manifest_sha256':sha(manifest),'records':rows,'shared_existing_construction_member_ids':shared,'isolation_overlap':0,'ready_level4_members_remaining':0,'qualification':'NONE'})
print('11 new members, 22 exercises, shared existing construction',len(shared),'ready remaining',len(ready)-len(rows))
