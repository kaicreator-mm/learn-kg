"""Separate optional study navigation from assessment delivery; no inferred prerequisite."""
import argparse,collections,hashlib,json,pathlib
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='d96d78a7e53ce3a3ac93be4ef6508c3b9d1bf17611d950e8eb3f245981f03596'
def load():
 p=HERE/'l56-study-routes.json'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
 return json.loads(p.read_text())
def task(d,tid):
 t=d['tasks'][tid]
 return dict(t,vocabulary=[dict(s,member=d['members'][s['member_id']],sense=d['senses'][s['sense_id']]) for s in t['vocabulary']],stage='SEPARATE_STUDY_OR_POST_REVIEW',qualification='NONE')
def fixture(d,fid):
 f=d['fixtures'][fid]
 return dict(f,task_study=task(d,f['task_member_id']),boundary='仅任务级可选复习，不代表本题每个词出现或每个错误由该知识引起。此入口不是作答视图。')
def member(d,mid):
 rows=[{'task_member_id':tid,'level':t['level'],'ordinal':t['ordinal'],'fixture_ids':t['fixture_ids'],'sense_id':s['sense_id']} for tid,t in d['tasks'].items() for s in t['vocabulary'] if s['member_id']==mid]
 return {'member':d['members'][mid],'optional_task_routes':rows,'qualification':'NONE'}
def grammar(d,mid,facilitator=False):
 m=d['grammar_members'][mid]
 return dict(m,exercises=[d['grammar_exercises'][i] if facilitator else {k:v for k,v in d['grammar_exercises'][i].items() if k not in ('reference','reason','boundary')} for i in m['exercise_ids']],qualification='NONE')
def selftest():
 d=load();c=d['counts']
 assert len(d['tasks'])==52 and len(d['fixtures'])==206
 assert collections.Counter(t['level'] for t in d['tasks'].values())=={5:28,6:24}
 assert len(d['members'])==len(d['senses'])==197
 for tid,t in d['tasks'].items():
  r=task(d,tid);assert len(r['vocabulary'])==5
  for s in r['vocabulary']:
   assert s['member']['member_id']==s['member_id'] and s['sense']['sense_id']==s['sense_id']
   assert any(v['task_member_id']==tid and v['sense_id']==s['sense_id'] for v in member(d,s['member_id'])['optional_task_routes'])
  for i in t['fixture_ids']:
   f=fixture(d,i);assert f['task_member_id']==tid and f['task_study']['task_member_id']==tid
   assert not {'prompt','reference','materials','point_results'}&set(f)
   assert {x['member_id'] for x in f['surface_occurrences']}<={x['member_id'] for x in t['vocabulary']}
  for g in t['optional_grammar']:
   assert g['exercise_ids']==d['grammar_members'][g['member_id']]['exercise_ids']
   a=grammar(d,g['member_id']);b=grammar(d,g['member_id'],True)
   for x,y in zip(a['exercises'],b['exercises']):
    assert 'reference' not in x and 'reason' not in x and y['reference'] is not None
 assert sum(len(t['vocabulary']) for t in d['tasks'].values())==260
 assert sum(s['cross_level'] for t in d['tasks'].values() for s in t['vocabulary'])==97
 assert sum(len(f['surface_occurrences']) for f in d['fixtures'].values())==434
 assert sum(bool(f['surface_occurrences']) for f in d['fixtures'].values())==174
 return dict(c,status='PASS_ACTUAL_BIDIRECTIONAL_STUDY_NAVIGATION',task_routes_checked=52,fixture_routes_checked=206,reverse_member_routes_checked=197,grammar_view_checked=11,real_learner_attempts=0,qualification='NONE')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','task','fixture','member','grammar']);p.add_argument('--id');p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 d=load()
 if a.command=='selftest':out=selftest()
 elif a.command=='summary':out=d['counts']
 elif a.command=='task':out=task(d,a.id)
 elif a.command=='fixture':out=fixture(d,a.id)
 elif a.command=='member':out=member(d,a.id)
 else:out=grammar(d,a.id,a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
