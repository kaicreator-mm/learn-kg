"""Unified offline internal research package; immutable base plus scoped extensions."""
import argparse,hashlib,json,pathlib,sys
P=pathlib.Path;ROOT=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def verify(root=ROOT):
 root=P(root).resolve();m=read(root/'delivery-manifest.json')
 for n,h in m['files'].items():
  p=(root/n).resolve();assert p.is_relative_to(root) and p.is_file() and sha(p)==h,n
 assert sha(root/'base/portable-manifest.json')=='1406832ead90832d7bc82ca73dcad6cf8f5da19a41f55c0f6a875e680dbd4f26'
 return m
def load(root=ROOT):
 root=P(root).resolve();manifest=verify(root)
 import r5_d1234_study_routes_v2 as support
 import r5_d1234_study_routes as routes
 d=support.load(root/'base')
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 delta=read(root/'grammar-delta.json')
 assert len(delta['members'])==23 and len(delta['exercises'])==46
 for x in delta['members']:
  mid=x['member_id'];assert mid not in gm and x['level']==4
  assert m[mid]['raw']['source_pattern']==x['source_pattern'] and int(m[mid]['raw']['pdf_page'])==x['source_page']
  assert any(k['knowledge']['stable_id']==x['construction_id'] and k['knowledge']['status']=='CANDIDATE' for k in m[mid]['knowledge'])
  gm[mid]=x
 for e in delta['exercises']:
  i=e['id'];assert i not in ge and e['level']==4 and i in gm[e['member_id']]['exercise_ids'];ge[i]=e
 assert len(gm)==83 and len(ge)==158
 assert set(ge)=={i for x in gm.values() for i in x['exercise_ids']}
 assert all(ge[i]['member_id']==mid for mid,x in gm.items() for i in x['exercise_ids'])
 return manifest,d,routes,support
def grammar_view(e,facilitator=False):
 return dict(e) if facilitator else {k:v for k,v in e.items() if k not in ('reference','reason','resolved_text','boundary')}
def selftest(root=ROOT):
 manifest,d,routes,support=load(root)
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 assert len(q.selftest(original)['tests'])==13
 before=read(P(root)/'base/r5-l4-portable-grammar.json')
 assert all(gm[x['member_id']]==x for x in before['members'])
 assert all(ge[e['id']]==e for e in before['exercises'])
 r=support.selftest(P(root)/'base');assert r['total_links']==2135 and r['fixtures_with_support']==383
 for mid,x in gm.items():assert routes.member_route(d,mid)['specialized_grammar_practice']==x['exercise_ids']
 for i,e in ge.items():
  assert 'reference' not in grammar_view(e) and grammar_view(e,True)['reference']==e['reference']
 assert len(m)==4112 and len(cat)==383 and len(tasks)==84 and sum(map(len,rev.values()))==8235
 assert all(links.values()) and sum(map(len,links.values()))==2135
 assert all('reference' not in q.view(original,i) for i in cat)
 return {'status':'PASS_UNIFIED_STANDALONE_INTERNAL_PACKAGE','members':len(m),'semantic_links':sum(map(len,rev.values())),'tasks':len(tasks),'ability_fixtures':len(cat),'study_support_links':sum(map(len,links.values())),'fixtures_with_support':len(cat),'grammar_members':len(gm),'grammar_exercises':len(ge),'base_grammar_unchanged':112,'new_grammar_exercises':46,'base_query_tests':13,'verified_files':len(manifest['files']),'qualification':'NONE','real_learner_attempts':0}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','lookup','member','reverse','task','fixture','member-route','fixture-route','grammar-list','grammar-member','grammar-exercise'])
 p.add_argument('--level',type=int,choices=(1,2,3,4));p.add_argument('--form');p.add_argument('--id');p.add_argument('--task',type=int);p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 if a.command=='selftest':out=selftest()
 else:
  manifest,d,routes,support=load();m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
  if a.command=='summary':out=manifest['scope']
  elif a.command=='lookup':out=q.lookup(original,a.form,a.level)
  elif a.command=='member':out=m[a.id]
  elif a.command=='reverse':out=[m[i] for i in rev.get(a.id,[])]
  elif a.command=='task':out=[q.view(original,i,a.facilitator) for i in tasks[a.level,a.task]]
  elif a.command=='fixture':out=q.view(original,a.id,a.facilitator)
  elif a.command=='member-route':out=routes.member_route(d,a.id)
  elif a.command=='fixture-route':out=routes.fixture_route(d,a.id)
  elif a.command=='grammar-list':out=list(gm.values())
  elif a.command=='grammar-member':out=gm[a.id]
  else:out=grammar_view(ge[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
