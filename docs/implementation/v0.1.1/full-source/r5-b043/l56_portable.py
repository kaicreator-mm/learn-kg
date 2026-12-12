"""Standalone level research projection. Manual review only; no formal graph import."""
import argparse,collections,json,pathlib,sys,sqlite3,tempfile,os
import r5_learning_loop_v2 as old
import r5_learning_loop_v3 as feedback
P=pathlib.Path;ROOT=P(__file__).resolve().parent
def load(root=ROOT):
 root=P(root);m=old.read(root/'manifest.json')
 for n,h in m['files'].items():
  assert P(n).name==n and old.sha(root/n)==h,n
 d=old.read(root/'knowledge.json');cat=old.read(root/'fixtures.json');g=old.read(root/'grammar.json');s=old.read(root/'study.json')
 assert old.core.content_hash(cat)==m['catalog_pin']
 assert all(f['level']==m['level'] for f in cat.values())
 return m,d,cat,g,s
def database(d):
 db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
 db.executescript('create table member(id text primary key,section text,form text,payload text);create table knowledge(id text primary key,payload text);create table link(member text references member(id),knowledge text references knowledge(id),primary key(member,knowledge));')
 db.executemany('insert into knowledge values(?,?)',[(i,json.dumps(r,ensure_ascii=False)) for i,r in d['knowledge'].items()])
 for i,r in d['members'].items():
  db.execute('insert into member values(?,?,?,?)',(i,r['section'],r['raw'].get('form'),json.dumps(r,ensure_ascii=False)))
  db.executemany('insert into link values(?,?)',[(i,k['id']) for k in r['semantic']])
 return db
def member(d,i):
 r=d['members'][i];return dict(r,knowledge=[d['knowledge'][k['id']] for k in r['semantic']])
def study(s,i):
 t=s['tasks'][i]
 return dict(t,vocabulary=[dict(v,member=s['members'][v['member_id']],sense=s['senses'][v['sense_id']]) for v in t['vocabulary']],boundary='可选复习，不是先修、作答提示或错误原因。')
def grammar(g,i,facilitator=False):
 r=g['members'][i]
 return dict(r,exercises=[g['exercises'][j] if facilitator else {k:v for k,v in g['exercises'][j].items() if k not in ('reference','reason','boundary')} for j in r['exercise_ids']])
def selftest(root=ROOT):
 m,d,cat,g,s=load(root);c=m['counts'];pin=m['catalog_pin']
 assert len(d['members'])==c['members'] and len(cat)==c['fixtures'] and len(g['members'])==c['grammar_members'] and len(g['exercises'])==c['grammar_exercises']
 db=database(d);assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
 assert db.execute('select count(*) from link').fetchone()==(c['semantic_links'],)
 for i,r in d['members'].items():
  assert json.loads(db.execute('select payload from member where id=?',(i,)).fetchone()[0])==r
  assert {x[0] for x in db.execute('select knowledge from link where member=?',(i,))}=={k['id'] for k in r['semantic']}
 for i,k in d['knowledge'].items():assert json.loads(db.execute('select payload from knowledge where id=?',(i,)).fetchone()[0])==k
 assert {r['member_id'] for r in d['exclusions']}=={i for i,r in d['members'].items() if not r['semantic']}
 assert set(s['fixtures'])==set(cat)
 for tid,t in s['tasks'].items():
  assert tid in d['members'] and len(study(s,tid)['vocabulary'])==5
  for i in t['fixture_ids']:
   f=cat[i];assert f['task_member_id']==tid and old.core.content_hash(f)==s['fixtures'][i]['fixture_content_sha256']
  for x in t['optional_grammar']:assert x['exercise_ids']==g['members'][x['member_id']]['exercise_ids']
 for i,r in g['members'].items():
  assert i in d['members'] and any(k['id']==r['construction_id'] for k in d['members'][i]['semantic'])
  for e in grammar(g,i)['exercises']:assert 'reference' not in e
  for e in grammar(g,i,True)['exercises']:assert e['member_id']==i and 'reference' in e
 for i,f in cat.items():
  a={'attempt_id':'SIM.'+i,'fixture_id':i,'descriptor_sha256':f['descriptor_sha256'],'day':0,'evidence_kind':'SIMULATED_TEST','reviewer_role':'SIMULATED_TEST','evidence_ref':'SYNTHETIC_TEST_ONLY','delivery':{'LISTEN':'LIVE_READ_ALOUD','SPEAK':'LIVE_ORAL','READ':'READ_TEXT','WRITE':'WRITTEN_RESPONSE'}[f['modality']],'point_results':['NOT_MET']+['MET']*(len(f['reference'])-1)}
  l,fb=feedback.record(old,cat,pin,old.fresh(pin),a)
  assert not old.derive(cat,pin,l) and fb['points'][0]['next_action']==f['review_actions'][0]
  assert 'reference' not in old.view(f) and old.view(f,True)['reference']==f['reference']
  if f['modality']=='LISTEN':assert not old.view(f)['materials']
  assert feedback.recommend(old,cat,pin,old.fresh(pin),0,level=f['level'],task=f['task_ordinal'],mode=f['modality'])
 assert sum(len(f['reference']) for f in cat.values())==c['review_points']
 try:old.derive(cat,pin,old.fresh(m['full_catalog_pin']))
 except ValueError as e:assert str(e)=='STATE_PIN'
 else:raise AssertionError('wrong catalog admitted')
 return dict(c,status='PASS_STANDALONE_LEVEL_RESEARCH_PACKAGE',sqlite_integrity='ok',foreign_keys='PASS',actual_learner_attempts=0,qualification='NONE')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','lookup','member','reverse','task','fixture','study','grammar','recommend','record','progress']);p.add_argument('--id');p.add_argument('--form');p.add_argument('--facilitator',action='store_true');p.add_argument('--state',type=P);p.add_argument('--attempt',type=P);p.add_argument('--day',type=int,default=0);p.add_argument('--task',type=int);p.add_argument('--mode',choices=old.MODES);a=p.parse_args()
 m,d,cat,g,s=load();pin=m['catalog_pin'];l=old.read(a.state) if a.state and a.state.exists() else old.fresh(pin)
 if a.command=='selftest':out=selftest()
 elif a.command=='summary':out=m
 elif a.command=='lookup':out=[member(d,i) for i,r in d['members'].items() if r['raw'].get('form')==a.form]
 elif a.command=='member':out=member(d,a.id)
 elif a.command=='reverse':out=[member(d,i) for i,r in d['members'].items() if any(k['id']==a.id for k in r['semantic'])]
 elif a.command=='task':out=[old.view(cat[i],a.facilitator) for i in s['tasks'][a.id]['fixture_ids']]
 elif a.command=='fixture':out=old.view(cat[a.id],a.facilitator)
 elif a.command=='study':out=study(s,s['fixtures'][a.id]['task_member_id'] if a.id in s['fixtures'] else a.id)
 elif a.command=='grammar':out=grammar(g,a.id,a.facilitator)
 elif a.command=='recommend':out=feedback.recommend(old,cat,pin,l,a.day,level=m['level'],task=a.task,mode=a.mode)
 elif a.command=='progress':out=old.summary(cat,pin,l)
 else:
  old.need(a.state is not None and a.attempt is not None,'STATE_AND_ATTEMPT_REQUIRED');new,out=feedback.record(old,cat,pin,l,old.read(a.attempt))
  with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=a.state.parent,delete=False) as f:
   json.dump(new,f,ensure_ascii=False,indent=2);f.write('\n');name=f.name
  os.replace(name,a.state)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
