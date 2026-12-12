"""Exact knowledge-to-practice navigation for the B024 portable internal package.
Study/revision only: not a prerequisite inference engine or an automatic assessment."""
import argparse,collections,hashlib,json,pathlib
P=pathlib.Path
PIN='1406832ead90832d7bc82ca73dcad6cf8f5da19a41f55c0f6a875e680dbd4f26'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def load(root):
 root=P(root).resolve()
 assert sha(root/'portable-manifest.json')==PIN
 manifest=read(root/'portable-manifest.json')
 for n,h in manifest['files'].items():
  assert P(n).name==n and sha(root/n)==h,n
 import sys
 sys.path.insert(0,str(root))
 import r5_d1234_query_v2 as q
 base=q.load(root)
 members,forms,reverse,cat,tasks,_=base
 g=read(root/'r5-l4-portable-grammar.json')
 gm={m['member_id']:m for m in g['members']}
 ge={e['id']:e for e in g['exercises']}
 links={};by_member=collections.defaultdict(set);by_knowledge=collections.defaultdict(set)
 for fid,f in cat.items():
  entries=f.get('knowledge_links',f.get('optional_vocabulary',[]))
  route=[]
  for x in entries:
   mid,sid=x['member_id'],x['sense_id']
   m=members[mid]
   k=next(k for k in m['knowledge'] if k['knowledge']['stable_id']==sid)
   assert k['knowledge']['kind']=='Sense' and k['knowledge']['status']=='CANDIDATE'
   assert x['form']==m['raw']['form']
   route.append({'member_id':mid,'knowledge_id':sid,'form':x['form'],'source_level':m['level'],'role':'OPTIONAL_STUDY_SUPPORT','relation':'EXPLICIT_EXISTING_FIXTURE_SENSE_LINK','fixture_id':fid})
   by_member[mid].add(fid);by_knowledge[sid].add(fid)
  assert len({(r['member_id'],r['knowledge_id']) for r in route})==len(route)
  links[fid]=route
 for mid,grow in gm.items():
  assert any(k['knowledge']['stable_id']==grow['construction_id'] for k in members[mid]['knowledge'])
  assert all(ge[i]['member_id']==mid for i in grow['exercise_ids'])
 assert len(links)==383 and sum(map(len,links.values()))==2095
 return members,forms,reverse,cat,tasks,links,by_member,by_knowledge,gm,ge,q,base
def member_route(d,mid):
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,base=d
 row=m[mid];ids={k['knowledge']['stable_id'] for k in row['knowledge']}
 exact={other for sid in ids for other in rev[sid] if other!=mid}
 # Identity is semantic-reference identity, NOT asserted equivalence of every sense.
 shared=[{'member_id':i,'level':m[i]['level'],'section':m[i]['section'],'shared_knowledge_ids':sorted(ids & {k['knowledge']['stable_id'] for k in m[i]['knowledge']})} for i in sorted(exact)]
 surface=set(forms.get(row['raw'].get('form',''),[]))-{mid}-exact
 same=[{'member_id':i,'level':m[i]['level'],'section':m[i]['section'],'relation':'SAME_SURFACE_FORM_ONLY_NOT_EQUIVALENT'} for i in sorted(surface)]
 direct=sorted(bm.get(mid,()))
 via=sorted({fid for sid in ids for fid in bk.get(sid,())}-set(direct))
 return {'member':row,'shared_knowledge_members':shared,'same_form_distinct_members':same,'direct_ability_practice':direct,'shared_knowledge_practice':via,'specialized_grammar_practice':gm.get(mid,{}).get('exercise_ids',[]),'boundary':'共享知识ID或同形仅作复习导航；不自动推断义项等价、先修关系或掌握程度。'}
def fixture_route(d,fid):
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,base=d
 f=cat[fid]
 entries=links[fid]
 support=[]
 for a in entries:
  k=next(k['knowledge'] for k in m[a['member_id']]['knowledge'] if k['knowledge']['stable_id']==a['knowledge_id'])
  support.append(dict(a,knowledge=k))
 related=collections.Counter()
 for sid in {a['knowledge_id'] for a in entries}:
  related.update(bk[sid]-{fid})
 return {'fixture_id':fid,'level':f['level'],'study_support':support,'related_practice':[{'fixture_id':i,'level':cat[i]['level'],'shared_sense_count':n} for i,n in sorted(related.items(),key=lambda a:(-a[1],a[0]))[:10]],'status':'EXPLICIT_SUPPORT_AVAILABLE' if support else 'NO_EXPLICIT_SUPPORT_LINKS','boundary':'仅用于完成练习后的复习或独立预习；可选词汇不是先修或逐评价点因果证据；没有关联时不自动生成。'}
def selftest(d):
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,base=d
 missing=[i for i,v in links.items() if not v]
 assert len(missing)==10 and all(cat[i]['level']==4 for i in missing)
 for fid in cat:
  r=fixture_route(d,fid)
  assert len(r['study_support'])==len(links[fid])
  assert all(x['fixture_id']!=fid for x in r['related_practice'])
  for a in r['study_support']:
   assert fid in bm[a['member_id']] and fid in bk[a['knowledge_id']]
  assert bool(r['study_support'])==(r['status']=='EXPLICIT_SUPPORT_AVAILABLE')
 for mid in m:
  r=member_route(d,mid)
  assert all(mid!=a['member_id'] and a['shared_knowledge_ids'] for a in r['shared_knowledge_members'])
  assert all(a['member_id'] not in {b['member_id'] for b in r['shared_knowledge_members']} for a in r['same_form_distinct_members'])
  assert all(any(x['member_id']==mid for x in links[i]) for i in r['direct_ability_practice'])
  assert all(ge[i]['member_id']==mid for i in r['specialized_grammar_practice'])
 shared=[sid for sid,ids in rev.items() if len({m[i]['level'] for i in ids if isinstance(m[i]['level'],int)})>1]
 assert len(shared)==4
 assert sum(map(len,bm.values()))<=2095
 return {'status':'PASS_ACTUAL_EXACT_STUDY_NAVIGATION','members':len(m),'ability_fixtures':len(cat),'explicit_support_links':sum(map(len,links.values())),'fixtures_with_support':len(cat)-len(missing),'fixtures_without_support':missing,'lower_links':sum(len(v) for i,v in links.items() if cat[i]['level']<4),'level4_links':sum(len(v) for i,v in links.items() if cat[i]['level']==4),'cross_grade_exact_knowledge_ids':sorted(shared),'grammar_members':len(gm),'grammar_exercises':len(ge),'real_learner_attempts':0,'qualification':'NONE','limitations':['10条四级练习未有显式词义支持链接，不自动推测。','同形、共享知识及可选支持不代表先修、技能掌握或评价点归因。','仅内部研究复习导航；独立专业验收及历史来源HOLD保持。']}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','member','fixture'])
 p.add_argument('--id');a=p.parse_args();d=load(a.root)
 out=selftest(d) if a.command=='selftest' else member_route(d,a.id) if a.command=='member' else fixture_route(d,a.id)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
