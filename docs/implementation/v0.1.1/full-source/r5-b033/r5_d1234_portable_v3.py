"""New internal delivery snapshot: immutable V2 plus scoped reviewed semantics and L4 grammar."""
import argparse,hashlib,json,pathlib,sys
P=pathlib.Path;ROOT=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def load(root=ROOT):
 root=P(root).resolve();manifest=read(root/'snapshot-manifest.json')
 for n,h in manifest['files'].items():
  p=(root/n).resolve();assert p.is_relative_to(root) and p.is_file() and sha(p)==h,n
 base=root/'v2'
 assert sha(base/'delivery-manifest.json')=='c7db110aae3fd3536c45fc5ef50329619e551f4fef43b17d96b8507d10af5195'
 sys.path.insert(0,str(base));import r5_d1234_portable_v2 as prior
 _,d,routes,support=prior.load(base)
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 delta=read(root/'grammar-extension.json')
 assert len(delta['members'])==12 and len(delta['exercises'])==24
 for x in delta['members']:
  mid=x['member_id'];assert mid not in gm and x['level']==4
  assert m[mid]['raw']['source_pattern']==x['source_pattern']
  assert any(k['knowledge']['stable_id']==x['construction_id'] and k['knowledge']['status']=='CANDIDATE' for k in m[mid]['knowledge'])
  gm[mid]=x
 for x in delta['exercises']:
  assert x['id'] not in ge and x['id'] in gm[x['member_id']]['exercise_ids'];ge[x['id']]=x
 sem=read(root/'semantic-extension.json');assert sem['review_comment']==7657455914 and len(sem['records'])==5
 for x in sem['records']:
  mid=x['member_id'];kid=x['knowledge']['stable_id'];k=x['knowledge'];assert m[mid]['level']==4 and k['status']=='CANDIDATE'
  existing=[i for i,r in enumerate(m[mid]['knowledge']) if r['knowledge']['stable_id']==kid]
  value={'scope':'RESEARCH_ONLY_NO_FORMAL_MAPPING','knowledge':k}
  if x['operation']=='REPLACE_EXISTING':
   assert len(existing)==1 and m[mid]['knowledge'][existing[0]]['scope']==value['scope'];m[mid]['knowledge'][existing[0]]=value
  else:
   assert x['operation']=='ADD_RESEARCH_ENDPOINT' and not existing
   m[mid]['knowledge'].append(value);rev[kid].append(mid)
 assert len(gm)==95 and len(ge)==182
 assert sum(x['scope']=='RESEARCH_ONLY_NO_FORMAL_MAPPING' for r in m.values() for x in r['knowledge'])==52
 assert sum(map(len,rev.values()))==8239
 return manifest,d,routes,prior
def selftest(root=ROOT):
 root=P(root).resolve();manifest,d,routes,prior=load(root);base=root/'v2'
 base_result=prior.selftest(base)
 _,old,_,_=prior.load(base)
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 oldm,_,oldrev,oldcat,oldtasks,oldlinks,_,_,oldgm,oldge,_,_=old
 changes=read(root/'semantic-extension.json')['records'];changed={x['member_id'] for x in changes}
 assert len(changed)==5 and {i for i in m if m[i]!=oldm[i]}==changed
 assert all(m[i]==v for i,v in oldm.items() if i not in changed)
 assert all(gm[i]==v for i,v in oldgm.items()) and all(ge[i]==v for i,v in oldge.items())
 assert cat==oldcat and tasks==oldtasks and links==oldlinks
 assert len(m)==4112 and len(cat)==383 and len(tasks)==84 and sum(map(len,links.values()))==2135
 assert all(x['knowledge']['status']!='HOLD' for r in m.values() for x in r['knowledge'])
 assert all(any(x['knowledge']['stable_id']==sid for x in m[i]['knowledge']) for sid,ids in rev.items() for i in ids)
 for x in changes:
  mid=x['member_id'];kid=x['knowledge']['stable_id']
  assert mid in rev[kid] and m[mid] in q.lookup(original,m[mid]['raw']['form'],4)
  assert any(r['knowledge']==x['knowledge'] for r in m[mid]['knowledge'])
 for kid in ('H03.R4C4.SUPP.V01391.S01','H03.R4C4.SUPP.V01840.S01'):assert kid not in rev
 assert set(ge)=={i for g in gm.values() for i in g['exercise_ids']}
 assert all(ge[i]['member_id']==mid for mid,g in gm.items() for i in g['exercise_ids'])
 for mid,g in gm.items():assert routes.member_route(d,mid)['specialized_grammar_practice']==g['exercise_ids']
 assert all('reference' not in prior.grammar_view(e) and prior.grammar_view(e,True)['reference']==e['reference'] for e in ge.values())
 assert all('reference' not in q.view(original,i) for i in cat)
 return {'status':'PASS_SUCCESSOR_INTERNAL_RESEARCH_SNAPSHOT','members':len(m),'semantic_links':sum(map(len,rev.values())),'reviewed_semantic_proposals':52,'reviewed_sense':29,'reviewed_context':23,'changed_member_views':5,'new_research_endpoints':4,'unchanged_member_views':4107,'grammar_members':len(gm),'grammar_exercises':len(ge),'unchanged_grammar_exercises':len(oldge),'new_grammar_exercises':24,'ability_fixtures':len(cat),'tasks':len(tasks),'study_support_links':2135,'base_selftest':base_result['status'],'verified_files':len(manifest['files']),'qualification':'NONE','real_learner_attempts':0}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','lookup','member','reverse','task','fixture','member-route','fixture-route','grammar-list','grammar-member','grammar-exercise']);p.add_argument('--level',type=int,choices=range(1,5));p.add_argument('--form');p.add_argument('--id');p.add_argument('--task',type=int);p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 if a.command=='selftest':out=selftest()
 else:
  manifest,d,routes,prior=load();m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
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
  else:out=prior.grammar_view(ge[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
