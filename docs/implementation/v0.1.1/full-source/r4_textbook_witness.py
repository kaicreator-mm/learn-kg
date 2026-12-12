"""Compose recovered textbook witnesses with the frozen research task-support consumer.
Preserve the original route payload and HOLD boundary. No canonical Relation or release.
Usage: python r4_textbook_witness.py PARENT HELD_DELTA BASE SECONDARY SOURCE_DIR WITNESS_DIR COMMAND [KEY]
"""
import argparse, collections, json
from pathlib import Path
import r4_task_support as support
PINS={
'r4-c4-gap-witness-recovery01.json':'b8aca8dcb740c3c74daa0530ea43d6b31af403ee95b7776892280c195e18f57d',
'r4-c4-gap-witness-recovery02.json':'a39770942cb64f52ca6a56e6dd59bc010ae0d9808c2925fcc8a09bd7abe08013',
'r4-c4-gap-witness-recovery03.json':'41847ed05c44c70126c7c5d1b434b5e050001e6fc12b5b86576845d798f3cf6b'}
BOOKS={'4A':'5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68','4B':'ca041a0ff1cad6ec64bbceb7eb89dde0c8e9907e1fc5bb05d8b1d574ef0f562f'}
def need(ok,msg):support.need(ok,msg)
class WitnessConsumer:
 def __init__(self,ix,base,parent,witness_dir):
  self.ix=ix;self.db=ix.db
  self.members={r['member_id']:r for r in support.read(base)['members']}
  need(len(self.members)==1000,'MEMBERS')
  manifest=support.read(parent/'chinese.manifest.json');by={}
  wanted={r['historical_sense_id'] for r in self.members.values()}
  for f in manifest['files']:
   p=parent/f['path'];need(support.sha(p)==f['sha256'],'PARENT_HASH')
   if f['format']=='JSONL_RECORDS':
    for line in p.open():
     r=json.loads(line)
     if r['stable_id'] in wanted:by[r['stable_id']]=r
  self.senses=by
  self.db.executescript("""CREATE TABLE textbook_witness(id TEXT PRIMARY KEY,member_id TEXT NOT NULL REFERENCES member(id),sense_id TEXT NOT NULL REFERENCES knowledge(id),disposition TEXT NOT NULL,payload TEXT NOT NULL);
  CREATE INDEX witness_member ON textbook_witness(member_id,disposition);CREATE INDEX witness_sense ON textbook_witness(sense_id,disposition);""")
  rows=[]
  for name,h in PINS.items():
   p=witness_dir/name;need(support.sha(p)==h,'WITNESS_SOURCE_HASH')
   for j,r in enumerate(support.read(p)['records']):
    m=self.members[r['member_id']];s=self.senses[r['sense_id']];w=r['new_witness']
    need(m['ordinal']==r['ordinal'] and m['historical_sense_id']==r['sense_id'] and s['gloss']==r['historical_gloss'],'EXACT_SENSE_BINDING')
    need(m['source']=='AUTHORED' and m['disposition']=='CANDIDATE','MEMBER_SCOPE')
    old=r.get('prior_authored_source') or {k:r[k] for k in ('source_path','source_sha256','json_pointer')}
    need(old=={k:m[k] for k in ('source_path','source_sha256','json_pointer')},'ORIGINAL_SOURCE_BINDING')
    need(w['source_sha256']==BOOKS[w['volume']] and w['printed_page']==w['pdf_page']-(10 if w['volume']=='4A' else 4),'BOOK_PIN_OR_PAGE')
    need(r['disposition'] in ('DIRECT_ALIGNED','CONSTRUCTION_ONLY','COMPOUND_ONLY','DIFFERENT_SENSE','DIFFERENT_USAGE'),'DISPOSITION')
    got=ix.lookup('by-member',r['member_id'])
    need(any(a['knowledge_id']==r['sense_id'] and a['form']==r['form'] for a in got),'EXACT_QUERY_ENDPOINT')
    rows.append(dict(r,witness_id=f'R4C4.V{r["ordinal"]:05}.W.{w["volume"]}.{w["pdf_page"]:03}.{w["kind"]}',source_path=support.PREFIX+name,source_sha256=h,json_pointer=f'/records/{j}',status='CANDIDATE_NOT_QUALIFIED',prior_authored_source=old))
  need(len(rows)==19 and len({r['witness_id'] for r in rows})==19,'WITNESS_COUNT')
  self.load(rows);self.rows=rows
 def load(self,rows):
  with self.db:
   for r in rows:
    payload=support.js(r)
    prev=self.db.execute('SELECT payload FROM textbook_witness WHERE id=?',(r['witness_id'],)).fetchone()
    if prev:
     need(prev[0]==payload,'CONFLICTING_WITNESS_ID');continue
    self.db.execute('INSERT INTO textbook_witness VALUES(?,?,?,?,?)',(r['witness_id'],r['member_id'],r['sense_id'],r['disposition'],payload))
 def witnesses(self,member,sense,diagnostic=False):
  q='SELECT payload FROM textbook_witness WHERE member_id=? AND sense_id=?'
  if not diagnostic:q+=" AND disposition='DIRECT_ALIGNED'"
  return [json.loads(r[0]) for r in self.db.execute(q+' ORDER BY id',(member,sense))]
 def lookup(self,kind,key,diagnostic=False,include_held=False):
  rows=self.ix.lookup(kind,key,include_held)
  for r in rows:
   # Only enrich the same historical Sense, never a different sense or a held route.
   w=self.witnesses(r['member_id'],r['knowledge_id'],diagnostic) if r['status']==support.ACTIVE else []
   aligned=[x for x in w if x['disposition']=='DIRECT_ALIGNED']
   r['additional_textbook_witnesses']=aligned
   r['textbook_context_status']='RECOVERED_TEXTBOOK_WITNESS_CANDIDATE' if aligned else 'BASE_TEXTBOOK_ROUTE' if r['source']=='TEXTBOOK' else 'NO_ADDITIONAL_ALIGNED_WITNESS'
   if diagnostic:r['nonaligned_witnesses']=[x for x in w if x['disposition']!='DIRECT_ALIGNED']
  return rows
 def summary(self):
  active={r[0] for r in self.db.execute("SELECT DISTINCT member_id FROM textbook_witness WHERE disposition='DIRECT_ALIGNED'")}
  base={k for k,r in self.members.items() if r['source']=='TEXTBOOK'}
  need(not active&base,'DUPLICATE_BASE_COVERAGE')
  return dict(self.ix.summary(),base_textbook_members=len(base),recovered_aligned_members=len(active),textbook_location_candidates=len(active|base),remaining_without_aligned_location=1000-len(active|base),nonaligned_witness_records=self.db.execute("SELECT count(*) FROM textbook_witness WHERE disposition!='DIRECT_ALIGNED'").fetchone()[0],formal_release=False)
 def selftest(self):
  tests=[]
  def ck(n,x):need(x,n);tests.append(n)
  s=self.summary()
  ck('coverage_716',s['textbook_location_candidates']==716 and s['remaining_without_aligned_location']==284)
  ck('unchanged_base_counts',s['nonheld_routes']==960 and s['held_routes']==52 and s['tasks']==30)
  for row in self.rows:
   a=self.lookup('by-member',row['member_id']);d=self.lookup('by-member',row['member_id'],True)
   key='additional_textbook_witnesses' if row['disposition']=='DIRECT_ALIGNED' else 'nonaligned_witnesses'
   need(any(any(w['witness_id']==row['witness_id'] for w in r.get(key,[])) for r in d),'DIAGNOSTIC_LOOKUP')
   need(any(any(w['witness_id']==row['witness_id'] for w in r['additional_textbook_witnesses']) for r in a)==(row['disposition']=='DIRECT_ALIGNED'),'DEFAULT_SCOPE')
   need(all('nonaligned_witnesses' not in r for r in a),'DIAGNOSTIC_LEAK')
   for r in a:
    old=self.ix.lookup('evidence',r['route_id'])[0]
    need(all(r[k]==v for k,v in old.items()),'ORIGINAL_PAYLOAD_CHANGED')
  tests+=['all_19_witness_lookup','all_19_default_scope','original_route_payload_preserved']
  recovered={r['member_id'] for r in self.rows if r['disposition']=='DIRECT_ALIGNED'}
  seen={r['member_id'] for t in self.ix.tasks() for r in self.lookup('by-task',t['id']) if r['additional_textbook_witnesses']}
  ck('task_query_all_12_recovered',seen==recovered and len(seen)==12)
  ck('hold_isolated',all(not r['additional_textbook_witnesses'] for t in self.ix.tasks(True) for r in self.lookup('by-task',t['id'],True,True) if r['status']==support.HELD))
  changes=self.db.total_changes;self.load(self.rows);ck('exact_replay',changes==self.db.total_changes)
  try:self.load([dict(self.rows[0],historical_gloss='conflict')])
  except ValueError as e:ck('conflict_rejected',str(e)=='CONFLICTING_WITNESS_ID')
  else:raise AssertionError('conflict admitted')
  ck('sqlite_integrity',not self.db.execute('pragma foreign_key_check').fetchall() and self.db.execute('pragma integrity_check').fetchone()[0]=='ok')
  return {'status':'PASS_RESEARCH_WITNESS_CONSUMER','counts':s,'tests':tests,'witness_source_files_verified':3,'canonical_records_changed':0,'methodology':'M09.3: 同一知识单元的教材定位与原创练习并存；证据增量独立于任务边；非对齐旁证仅诊断可见；不改变资格。'}
def main():
 p=argparse.ArgumentParser()
 for n in ('parent','delta','base','secondary','source_dir','witness_dir'):p.add_argument(n,type=Path)
 p.add_argument('command',choices=['summary','selftest','by-task','by-member','by-knowledge','by-form','evidence']);p.add_argument('key',nargs='?');p.add_argument('--diagnostic',action='store_true');p.add_argument('--include-held',action='store_true');a=p.parse_args()
 ix,rs,sc=support.build(a.parent,a.delta,a.base,a.secondary,a.source_dir)
 try:
  w=WitnessConsumer(ix,a.base,a.parent,a.witness_dir)
  if a.command=='summary':out=w.summary()
  elif a.command=='selftest':out=w.selftest()
  else:need(a.key is not None,'KEY_REQUIRED');out=w.lookup(a.command,a.key,a.diagnostic,a.include_held)
  print(json.dumps(out,ensure_ascii=False,indent=2))
 finally:ix.close()
if __name__=='__main__':main()
