"""Research-only curriculum task support index. No canonical Relation extension.
CLI: python r4_task_support.py PARENT DELTA BASE_INDEX SECONDARY SOURCE_DIR COMMAND [KEY] [--include-held]
"""
import argparse,collections,hashlib,json,pathlib,sqlite3
P=pathlib.Path
PREFIX='docs/implementation/v0.1.1/full-source/'
PINS={'parent':'5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5','delta':'80ada3321b04a811aa4948f798a4389e8da849b13eabea1c0409a423ff2d900b','base':'85f48926b1854a677650ec3bb380dfeec87f7ac090e78d1b0c6ae0643d4d02d4','secondary':'d474eac9a11a0b205915106aa295106b7c85cfbaa826f0eea065cf2ca755524a'}
ACTIVE='CANDIDATE_NOT_QUALIFIED';HELD='HOLD_PENDING_INDEPENDENT_REVIEW'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def fields(r):return {f['name']:f['value'] for f in r['raw_fields']}
def pointer(doc,ptr):
 need(isinstance(ptr,str) and ptr.startswith('/'),'INVALID_POINTER')
 for t in ptr[1:].split('/'):
  t=t.replace('~1','/').replace('~0','~');doc=doc[int(t)] if isinstance(doc,list) else doc[t]
 return doc
class TaskSupportIndex:
 """Generic normalized row consumer; the HSK-specific adapter validates all source and endpoint bindings."""
 def __init__(self,members,tasks,knowledge):
  self.db=sqlite3.connect(':memory:'); self.db.row_factory=sqlite3.Row
  self.db.execute('PRAGMA foreign_keys=ON')
  self.db.executescript("""CREATE TABLE member(id TEXT PRIMARY KEY,ordinal INTEGER NOT NULL,form TEXT NOT NULL,pinyin TEXT,pos TEXT,level_label TEXT NOT NULL,disposition TEXT NOT NULL);
  CREATE TABLE task(id TEXT PRIMARY KEY,ordinal INTEGER NOT NULL,title TEXT NOT NULL);
  CREATE TABLE knowledge(id TEXT PRIMARY KEY,kind TEXT NOT NULL,status TEXT NOT NULL);
  CREATE TABLE route(id TEXT PRIMARY KEY,member_id TEXT NOT NULL REFERENCES member(id),knowledge_id TEXT NOT NULL REFERENCES knowledge(id),task_id TEXT NOT NULL REFERENCES task(id),status TEXT NOT NULL CHECK(status IN ('CANDIDATE_NOT_QUALIFIED','HOLD_PENDING_INDEPENDENT_REVIEW')),payload TEXT NOT NULL);
  CREATE INDEX route_task ON route(task_id,status);CREATE INDEX route_knowledge ON route(knowledge_id,status);CREATE INDEX route_member ON route(member_id,status);CREATE INDEX member_form ON member(form);""")
  self.db.executemany('INSERT INTO member VALUES(?,?,?,?,?,?,?)',members);self.db.executemany('INSERT INTO task VALUES(?,?,?)',tasks);self.db.executemany('INSERT INTO knowledge VALUES(?,?,?)',knowledge);self.db.commit()
 def close(self):self.db.close()
 def load(self,rows):
  with self.db:
   for r in rows:
    s=js(r); prior=self.db.execute('SELECT payload FROM route WHERE id=?',(r['route_id'],)).fetchone()
    if prior:
     need(prior[0]==s,'CONFLICTING_ROUTE_ID')
     continue
    m=self.db.execute('SELECT disposition FROM member WHERE id=?',(r['member_id'],)).fetchone()
    need(m is not None and ((m[0]=='HOLD')==(r['status']==HELD)),'HOLD_SCOPE_MISMATCH')
    k=self.db.execute('SELECT kind,status FROM knowledge WHERE id=?',(r['knowledge_id'],)).fetchone()
    need(k is not None and k[0]==r['knowledge_kind'] and k[0] in ('Sense','Claim') and ((k[1]=='HOLD')==(r['status']==HELD)),'KNOWLEDGE_SCOPE_MISMATCH')
    self.db.execute('INSERT INTO route VALUES(?,?,?,?,?,?)',(r['route_id'],r['member_id'],r['knowledge_id'],r['task_member_id'],r['status'],s))
 def lookup(self,kind,key,include_held=False):
  col={'by-task':'t.id','by-member':'m.id','by-knowledge':'r.knowledge_id','by-form':'m.form','evidence':'r.id'}[kind]
  q=f'SELECT r.payload,m.form,m.pinyin,m.pos,m.level_label,t.title,t.ordinal AS task_ordinal FROM route r JOIN member m ON r.member_id=m.id JOIN task t ON r.task_id=t.id WHERE {col}=?'
  args=[key]
  if not include_held:q+=' AND r.status=?';args.append(ACTIVE)
  q+=' ORDER BY t.ordinal,m.ordinal,r.id'
  return [dict(json.loads(x['payload']),form=x['form'],pinyin=x['pinyin'],pos=x['pos'],level_label=x['level_label'],task_title=x['title'],task_ordinal=x['task_ordinal']) for x in self.db.execute(q,args)]
 def tasks(self,include_held=False):
  return [dict(x) for x in self.db.execute('SELECT t.id,t.ordinal,t.title,count(r.id) AS route_count FROM task t LEFT JOIN route r ON t.id=r.task_id'+('' if include_held else ' AND r.status=?')+' GROUP BY t.id ORDER BY t.ordinal',() if include_held else (ACTIVE,))]
 def summary(self):
  return {'members':self.db.execute('SELECT count(*) FROM member').fetchone()[0],'tasks':len(self.tasks()),'tasks_with_candidate_support':sum(x['route_count']>0 for x in self.tasks()),'nonheld_routes':sum(x['route_count'] for x in self.tasks()),'held_routes':self.db.execute('SELECT count(*) FROM route WHERE status=?',(HELD,)).fetchone()[0],'status':'RESEARCH_CANDIDATE_ONLY'}
def build(parent,delta,base,secondary,source_dir):
 for p,k in [(parent/'chinese.manifest.json','parent'),(delta,'delta'),(base,'base'),(secondary,'secondary')]:need(sha(p)==PINS[k],'PIN_MISMATCH:'+k)
 manifest=read(parent/'chinese.manifest.json');by={}
 for f in manifest['files']:
  p=parent/f['path'];need(sha(p)==f['sha256'],'PARENT_FILE_HASH')
  if f['format']=='JSONL_RECORDS':
   for l in p.open():
    r=json.loads(l);need(r['stable_id'] not in by,'DUPLICATE_CANONICAL_ID');by[r['stable_id']]=r
 need(len(by)==53667,'PARENT_COUNT')
 for l in delta.open():
  r=json.loads(l);need(r['status']=='HOLD' and r['stable_id'] not in by,'DELTA_STATUS_OR_ID');by[r['stable_id']]=r
 need(len(by)==53750,'DELTA_COUNT')
 a=read(base); b=read(secondary);members={r['member_id']:r for r in a['members']};need(len(members)==1000,'MEMBER_COUNT')
 tasks={r['stable_id']:r for r in by.values() if r['kind']=='SourceMembership' and r.get('section')=='HSK任务大纲' and fields(r).get('level')=='4'}
 need(len(tasks)==30 and {r['ordinal'] for r in tasks.values()}==set(range(1,31)),'TASK_COUNT')
 cache={}
 def resolve(locator):
  path=locator['source_path'];need(path.startswith(PREFIX) and P(path).name==path[len(PREFIX):],'SOURCE_PATH_SCOPE')
  p=secondary if P(path).name==secondary.name else source_dir/P(path).name
  h=locator['source_sha256'];key=(path,h)
  if key not in cache:need(sha(p)==h,'SOURCE_HASH:'+path);cache[key]=read(p)
  return pointer(cache[key],locator['json_pointer'])
 mr=[]
 for k,r in members.items():
  v=by[k];f=fields(v);need(v['kind']=='SourceMembership' and v['section']=='HSK词汇大纲' and f['level'] in ('4','4（5）','4（6）','4（7-9）') and v['ordinal']==r['ordinal'],'MEMBER_SCOPE')
  need(r['historical_sense_id'] in [x['stable_id'] for x in v['semantic_refs'] if x['kind']=='Sense'],'MEMBER_SENSE')
  ev=resolve(r);need(ev['syllabus']['ordinal']==r['ordinal'] and ev['syllabus']['membership_id']==k,'MEMBER_SOURCE_BINDING')
  mr.append((k,r['ordinal'],f['form'],f['pinyin'],f['pos'],f['level'],r['disposition']))
 tr=[(k,v['ordinal'],fields(v)['task_title']) for k,v in tasks.items()]
 old={r['route_id']:r for r in a['routes']};need(len(old)==1002,'BASE_ROUTE_COUNT')
 normalized=[]
 for route in a['routes']+b['routes']:
  r=dict(route);member=members[r['member_id']];knowledge=by[r['knowledge_id']]
  need(member['ordinal']==r['ordinal'] and r['task_member_id'] in tasks and knowledge['kind']==r['knowledge_kind'],'ROUTE_ENDPOINT')
  if r['source']=='PROJECT_AUTHORED_SECONDARY_TASK_SUPPORT':
   prior=old[r['prior_route_id']];need(prior['member_id']==r['member_id'] and prior['knowledge_id']==r['knowledge_id'] and prior['task_member_id']!=r['task_member_id'] and prior['status']==ACTIVE,'SECONDARY_PRIOR')
   j=next(i for i,v in enumerate(b['routes']) if v['route_id']==r['route_id'])
   r.update(source_path=PREFIX+secondary.name,source_sha256=sha(secondary),json_pointer=f'/routes/{j}',prior_evidence={k:prior[k] for k in ('source_path','source_sha256','json_pointer')})
   need(resolve(r)==route and resolve(prior) is not None,'SECONDARY_SOURCE')
  elif r['source']=='REPAIR':
   ev=resolve(r);need(r['status']==HELD and knowledge['status']=='HOLD' and ev['member_id']==r['member_id'] and ev['ordinal']==r['ordinal'] and ev['task_mapping_candidate']['target_member_id']==r['task_member_id'],'REPAIR_BINDING')
   need(r['knowledge_id'] in (ev['candidate_id'],ev['candidate_id']+'.CLAIM'),'REPAIR_KNOWLEDGE')
  else:
   ev=resolve(r); target=(ev.get('task_candidate') or {}).get('target_member_id') or ev.get('target_member_id')
   need(ev['syllabus']['ordinal']==r['ordinal'] and ev['syllabus']['membership_id']==r['member_id'] and target==r['task_member_id'] and r['knowledge_id']==member['historical_sense_id'],'BASE_ROUTE_BINDING')
  need((r['status']==HELD)==(member['disposition']=='HOLD'),'HOLD_BINDING')
  r['scope']={'curriculum':'HSK3.0','subject':'zh','level':'4'};normalized.append(r)
 need(len(normalized)==len({r['route_id'] for r in normalized})==1012,'ROUTE_COUNT')
 ix=TaskSupportIndex(mr,tr,[(k,by[k]['kind'],by[k]['status']) for k in sorted({r['knowledge_id'] for r in normalized})]);ix.load(normalized)
 return ix,normalized,len(cache)
def selftest(ix,routes,source_count):
 tests=[]
 def ck(name,ok):need(ok,name);tests.append(name)
 s=ix.summary();ck('exact_counts',s=={'members':1000,'tasks':30,'tasks_with_candidate_support':30,'nonheld_routes':960,'held_routes':52,'status':'RESEARCH_CANDIDATE_ONLY'})
 ck('task25',len(ix.lookup('by-task','H04.B19K.T4.25.MEMBER'))==6)
 ck('task26',len(ix.lookup('by-task','H04.B19K.T4.26.MEMBER'))==4)
 ck('all_task_forward',sum(len(ix.lookup('by-task',t['id'])) for t in ix.tasks())==960)
 ck('all_held_diagnostic',sum(len(ix.lookup('by-task',t['id'],True)) for t in ix.tasks())==1012)
 for r in routes:
  got=ix.lookup('by-member',r['member_id'],True);need(any(x['route_id']==r['route_id'] for x in got),'REVERSE_MEMBER')
  got=ix.lookup('by-knowledge',r['knowledge_id'],True);need(any(x['route_id']==r['route_id'] for x in got),'REVERSE_KNOWLEDGE')
  got=ix.lookup('evidence',r['route_id'],True);need(len(got)==1 and got[0]['source_sha256']==r['source_sha256'],'EVIDENCE_POINTER')
  need(len(ix.lookup('evidence',r['route_id']))==(0 if r['status']==HELD else 1),'DEFAULT_HOLD_EXCLUSION')
 tests+=['all_1012_member_reverse','all_1012_knowledge_reverse','all_1012_evidence','all_1012_default_hold_exclusion']
 hom=ix.lookup('by-form','空');ck('homograph_no_merge',len({x['member_id'] for x in hom})==2 and len({x['pinyin'] for x in hom})==2)
 multi=ix.lookup('by-form','交流');ck('multitask',len({x['task_member_id'] for x in multi})==2)
 ck('raw_level_labels',dict(ix.db.execute('SELECT level_label,count(*) FROM member GROUP BY level_label'))=={'4':968,'4（5）':20,'4（6）':4,'4（7-9）':8})
 ck('missing_pos_preserved',ix.db.execute('SELECT count(*) FROM member WHERE pos IS NULL').fetchone()[0]==6)
 ck('unknown',ix.lookup('by-form','不存在的词形')==[] and ix.lookup('evidence','UNKNOWN')==[])
 first=ix.db.total_changes;ix.load(routes);ck('exact_replay_no_change',ix.db.total_changes==first)
 # Rollback a newly inserted row if the next row conflicts; use a valid candidate member.
 good=next(r for r in routes if r['status']==ACTIVE);probe=dict(good,route_id='TEST.PROBE')
 try:ix.load([probe,dict(good,source_sha256='bad')]);raise AssertionError('conflict admitted')
 except ValueError as e:ck('conflicting_id_rejected',str(e)=='CONFLICTING_ROUTE_ID')
 ck('atomic_rollback',ix.lookup('evidence','TEST.PROBE',True)==[] and ix.summary()==s)
 hold=next(r for r in routes if r['status']==HELD)
 try:ix.load([dict(hold,route_id='TEST.HELD',status=ACTIVE)]);raise AssertionError('hold promoted')
 except ValueError as e:ck('hold_promotion_rejected',str(e)=='HOLD_SCOPE_MISMATCH')
 try:ix.load([dict(good,route_id='TEST.INVALID.KNOWLEDGE',knowledge_id='UNKNOWN')]);raise AssertionError('unknown knowledge admitted')
 except ValueError as e:ck('unknown_knowledge_rejected',str(e)=='KNOWLEDGE_SCOPE_MISMATCH')
 ck('sqlite_integrity',ix.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not ix.db.execute('PRAGMA foreign_key_check').fetchall())
 return {'status':'PASS_RESEARCH_CONSUMER_TEST','counts':s,'tests':tests,'source_files_verified':source_count,'canonical_record_count':53750,'formal_relations_added':0,'independent_qualification':0}
def main():
 p=argparse.ArgumentParser();p.add_argument('parent',type=P);p.add_argument('delta',type=P);p.add_argument('base',type=P);p.add_argument('secondary',type=P);p.add_argument('sources',type=P);p.add_argument('command',choices=['tasks','by-task','by-member','by-knowledge','by-form','evidence','summary','selftest']);p.add_argument('key',nargs='?');p.add_argument('--include-held',action='store_true');a=p.parse_args()
 ix,rs,sc=build(a.parent,a.delta,a.base,a.secondary,a.sources)
 try:
  if a.command=='selftest':out=selftest(ix,rs,sc)
  elif a.command=='summary':out=ix.summary()
  elif a.command=='tasks':out=ix.tasks(a.include_held)
  else:
   need(a.key is not None,'LOOKUP_KEY_REQUIRED');out=ix.lookup(a.command,a.key,a.include_held)
  print(json.dumps(out,ensure_ascii=False,indent=2))
 finally:ix.close()
if __name__=='__main__':main()
