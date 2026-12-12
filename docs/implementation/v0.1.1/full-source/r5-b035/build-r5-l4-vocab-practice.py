"""Reuse existing authored lexical practice; exact location-gap partition and two-stage learner views."""
import collections,copy,hashlib,json,pathlib,sqlite3,sys
P=pathlib.Path;here=P(__file__).resolve().parent;work=here.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'r5-b034/r5-l4-gap-witness04.json':'97bc8e8bd0385d9071beccf30efcc44e77ab3aac492b32f351e002f5efd224d8','r5-b034/r5_l4_source_gap_query.py':'00fab9bc2169484844444aa9b316d896bc96fe3e71a5c125027e98351091eb85','lower.pdf':'ca041a0ff1cad6ec64bbceb7eb89dde0c8e9907e1fc5bb05d8b1d574ef0f562f'}
hashes=['2830bd0f38f23aec46f2458068dca8c1e3ccfcfe3c451faad6b8dc6e2b715789','2b2abf856a3be8dcc768de2d8c64f312b03ff9963f0df94e7cbe3e8d2ea7d6db','8090187466ca2a5ab66fc12549caf60760388badd306e0d2c1bb9757ac4ca02d','cae147a16f97d193a4af7fc58164766973bc2bfc411922efad0058884f8ac3a8','48d54f7dc42a00dcf8777cfe1733f9bdfcc0ec5188a0c8b78a5ea48ca8329edf']
for j,h in enumerate(hashes,1):pins[f'c4-stage/r4-c4-syllabus-gap-authored-context-batch-{j:02}.json']=h
for n,h in pins.items():assert sha(work/n)==h,n
sys.path.insert(0,str(work/'r5-b034'));import r5_l4_source_gap_query as prior
base=prior.load(work);assert len(base)==1000
missing={i for i,r in base.items() if r['location_status']=='MISSING_DIRECT_LOCATION'};assert len(missing)==282
obs=[
 {'form':'桥','member_id':'H04.B21J.V01581.MEMBER','knowledge_id':'H03.B21AA.V01581.SENSE','anchor':'这座桥','section':'综合练习第9题已给定题干','decision':'DIRECT_ALIGNED','observation':'量词座与后面的长度说明指供通行的桥梁；不依赖填空答案。'},
 {'form':'发出','member_id':'H04.B21J.V01185.MEMBER','knowledge_id':'H03.B21R.V01185.SENSE','anchor':'电子邮件发出后','section':'综合练习第12题已给定题干','decision':'DIRECT_ALIGNED','observation':'电子邮件送出后发现时间错误，发出不等于收件人收到或阅读。'},
 {'form':'江','member_id':'H04.B21J.V01355.MEMBER','knowledge_id':'H03.B21W.V01355.SENSE','anchor':'长江','section':'综合练习第9题题干','decision':'RELATED_FORM_ONLY','observation':'地理专名长江的组成部分不作为独立普通名词江的直接用例。'}]
new=set()
for r in obs:
 mid=r['member_id'];assert mid in missing and base[mid]['historical_sense_id']==r['knowledge_id']
 r.update(volume='4B',pdf_page=51,printed_page=47,source_sha256=pins['lower.pdf'],observation_method='IMPLEMENTER_DIRECT_VISUAL',qualification='NONE')
 if r['decision']=='DIRECT_ALIGNED':new.add(mid)
assert len(new)==2
# Preserve original rows. Only replace the prompt in the new learner projection.
fix={'擦':'他用湿布把桌子____干净了。','琴':'他在房间里弹____，练习一首曲子。','整':'她花了____个下午核对资料。'}
rows=[];changed=[]
for n,h in pins.items():
 if not n.startswith('c4-stage/'):continue
 for j,r in enumerate(read(work/n)['records']):
  s=r['syllabus'];mid=s['membership_id'];b=base[mid];f=r['learning_fixture'];target=f['target_answer'];prompt=f['prompt']
  assert b['historical_sense_id']==r['historical_sense_id'] and f['type']=='guided_recall_and_contrast' and f['status']=='AUTHORED_NOT_EXECUTED'
  assert target==s['form'] or (s['form'] in ('生1','生2','省1','为1') and s['form'][:-1]==target)
  if s['form'] in fix:
   changed.append({'member_id':mid,'original_prompt':prompt,'revised_prompt':fix[s['form']],'reason':'target character in original prompt or compound cue; remove answer leakage and keep bounded sense'})
   prompt=fix[s['form']]
  assert prompt.count('____')==1 and target not in prompt
  assert r['contrast']['form_or_expression'] and f['reference_distinction'] and f['scoring']
  rows.append({'id':r['id']+'.PRACTICE','member_id':mid,'form':s['form'],'sense_id':r['historical_sense_id'],'prompt':prompt,'target':target,'contrast':r['contrast']['form_or_expression'],'reference_distinction':f['reference_distinction'],'scoring':f['scoring'],'source':{'path':n,'sha256':h,'pointer':f'/records/{j}/learning_fixture'},'location_status':'RECOVERED_DIRECT_CANDIDATE' if mid in new else b['location_status'],'qualification':'NONE','origin':'EXISTING_PROJECT_AUTHORED_RESEARCH_CANDIDATE'})
assert len(rows)==297 and len({r['member_id'] for r in rows})==297 and len(changed)==3
assert sum(base[r['member_id']]['source']=='AUTHORED' for r in rows)==296
assert {r['member_id'] for r in rows if base[r['member_id']]['source']=='AUTHORED'}=={i for i,r in base.items() if r['source']=='AUTHORED'}
assert sum(r['location_status']=='MISSING_DIRECT_LOCATION' for r in rows)==280
db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on');db.executescript('create table member(id text primary key);create table practice(id text primary key, member text unique references member(id),payload text);')
db.executemany('insert into member values(?)',[(i,) for i in base])
for r in rows:
 db.execute('insert into practice values(?,?,?)',(r['id'],r['member_id'],json.dumps(r,ensure_ascii=False)))
 assert json.loads(db.execute('select payload from practice where member=?',(r['member_id'],)).fetchone()[0])==r
assert not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',)
dump(here/'r5-l4-vocab-practice.json',{'status':'RESEARCH_CANDIDATE_EXECUTABLE_PROJECTION','source_pins':pins,'counts':{'members':297,'original_gap_members':296,'baseline_textbook_overlap':1,'prompt_repairs':3,'new_direct_candidates':2,'related_only':1,'effective_direct_location_candidates':720,'remaining_missing':280,'new_authored_practices':0},'witnesses':obs,'prompt_repairs':changed,'remaining_member_ids':sorted(missing-new),'records':rows,'limits':['既有原创练习的执行投影，结构与展示检查通过，未逐项独立专业复核。','回忆与辨析分开，其他合适答案人工复核，不自动判错或授予掌握资格。','教材题干证据不作为原创练习或答案；来源定位候选不改变规范映射。']})
print('297 existing authored practices, 3 prompt fixes, 2 direct witnesses, 280 remaining')
