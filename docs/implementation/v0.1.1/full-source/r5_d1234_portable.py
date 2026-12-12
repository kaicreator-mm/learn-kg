"""Portable internal candidate query package, Python standard library only."""
import argparse,hashlib,json,pathlib
P=pathlib.Path
ROOT=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def verify():
 m=read(ROOT/'portable-manifest.json')
 for n,h in m['files'].items():
  assert P(n).name==n and sha(ROOT/n)==h,n
 return m
def load_grammar():
 g=read(ROOT/'r5-l4-portable-grammar.json')
 ms={r['member_id']:r for r in g['members']}
 es={r['id']:r for r in g['exercises']}
 assert len(ms)==60 and len(es)==112
 return ms,es
def grammar_view(e,facilitator=False):
 return dict(e) if facilitator else {k:v for k,v in e.items() if k not in ('reference','reason','resolved_text','boundary')}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('command',choices=['selftest','summary','lookup','member','reverse','task','fixture','grammar-list','grammar-member','grammar-exercise'])
 p.add_argument('--level',type=int,choices=(1,2,3,4));p.add_argument('--form');p.add_argument('--id');p.add_argument('--task',type=int);p.add_argument('--facilitator',action='store_true')
 a=p.parse_args();m=verify()
 import r5_d1234_query_v2 as q
 data=q.load(ROOT);members,_,reverse,cat,tasks,_=data
 ms,es=load_grammar()
 if a.command=='selftest':
  r=q.selftest(data);assert len(r['tests'])==13
  assert set(ms)<=set(members)
  for mid,x in ms.items():
   assert x['level']==4 and members[mid]['raw']['source_pattern']==x['source_pattern']
   assert any(k['knowledge']['stable_id']==x['construction_id'] for k in members[mid]['knowledge'])
   assert all(es[i]['member_id']==mid for i in x['exercise_ids'])
  assert set(es)=={i for x in ms.values() for i in x['exercise_ids']}
  assert all('reference' not in grammar_view(e) and grammar_view(e,True)['reference']==e['reference'] for e in es.values())
  assert q.view(data,'R5.L3.T01.D03')['materials'][0]['text'].startswith('原创人物卡')
  assert '建议周日见' in q.view(data,'R5.L3.T03.D05')['materials'][0]['text']
  out={'status':'PASS_STANDALONE_INTERNAL_RESEARCH_PACKAGE','base_tests':13,'grammar_members':len(ms),'grammar_exercises':len(es),'members':len(members),'tasks':len(tasks),'ability_fixtures':len(cat),'semantic_links':sum(map(len,reverse.values())),'verified_files':len(m['files']),'qualification':'NONE'}
 elif a.command=='summary':out=m['scope']
 elif a.command=='lookup':out=q.lookup(data,a.form,a.level)
 elif a.command=='member':out=members[a.id]
 elif a.command=='reverse':out=[members[i] for i in reverse.get(a.id,[])]
 elif a.command=='task':out=[q.view(data,i,a.facilitator) for i in tasks[a.level,a.task]]
 elif a.command=='fixture':out=q.view(data,a.id,a.facilitator)
 elif a.command=='grammar-list':out=list(ms.values())
 elif a.command=='grammar-member':out=ms[a.id]
 else:out=grammar_view(es[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
