"""Read-only research grammar practice catalog. Exact source member identity, not automatic grading."""
import argparse,collections,hashlib,json,pathlib
P=pathlib.Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
PINS={'r5-l456-specialized-local-receipt.json':'84d3af3e9b43563f13f6815f16820c68b28ee59d330b7140acb6d71cb5f350a4','r5-l456-grammar-application02-receipt.json':'9915cf081469512fdb0a82e5447214375decede0d62987b82c79626eddb604c1','r5-l456-grammar-application03-receipt.json':'f5e3a296842f8670822c24f6e526abc76735a00516508261ae8e998366440694','r5-l456-grammar-application04-receipt.json':'4044b17390f6dd04d852635c4595ad82bcffc157dccc97a1b9ff0b41c7f4d7ff','r5-l456-grammar-application05-receipt.json':'113bfac34b63720e9313531520fb02af519ff8671b21d3ef8329579d829f4411','r5-l456-grammar-application06-receipt.json':'ce46a7bf1592e9d8439a3f7f85c262e3278d234a6c42afacb7fc1b03d9d3d545','r5-l45-grammar-application07-receipt.json':'07eca9e60443ae14fbe7f252136a22f5afddc043ba4c0dfd0741671c2fc15480'}
def load(root):
 root=P(root);files={}
 for n,h in PINS.items():
  assert sha(root/n)==h
  d=read(root/n);files.update(d.get('files',d.get('outputs',{})))
 for n,h in files.items():assert sha(root/n)==h,n
 members={};index=collections.defaultdict(list);exercises={}
 for l in (4,5,6):
  ix=read(root/f'r5-l{l}-research-member-index.json')
  source={r['member_id']:r for r in ix['members']}
  for n in (f'r5-l{l}-specialized-grammar-candidates.json',f'r5-l{l}-grammar-application02.json',f'r5-l{l}-grammar-application03.json',f'r5-l{l}-grammar-application04.json',f'r5-l{l}-grammar-application05.json',f'r5-l{l}-grammar-application06.json')+((f'r5-l{l}-grammar-application07.json',) if l in (4,5) else ()):
   for j,r in enumerate(read(root/n)['records']):
    mid=r['member_id'];assert mid not in members
    m=source[mid];assert r['source_pattern']==m['raw']['source_pattern'] and int(m['raw']['pdf_page'])==r['source_page']
    assert any(s['id']==r['construction_id'] and s['status']=='CANDIDATE' for s in m['semantic'])
    assert r['status']=='ORIGINAL_APPLICATION_CANDIDATE_NOT_QUALIFIED'
    row={'member_id':mid,'level':l,'construction_id':r['construction_id'],'source_pattern':r['source_pattern'],'source_page':r['source_page'],'scope':r.get('scope','限定辨析例'),'status':'CANDIDATE','qualification':'NONE','exercise_ids':[],'source':{'path':n,'sha256':files[n],'pointer':f'/records/{j}'}}
    members[mid]=row;index[l,row['source_pattern']].append(mid)
    if 'options' in r:
     xs=[{'mode':'CONTRAST','prompt':r['prompt'],'options':r['options'],'reference':r['reference_answer_index'],'reason':r['reason']}]
    else:xs=[dict(x,reason=r['negative_boundary']) for x in r['exercises']]
    for k,x in enumerate(xs,1):
     i=r['id']+f'.E{k}';assert i not in exercises
     e={'id':i,'member_id':mid,'level':l,'target_pattern':r['source_pattern'],'scope':row['scope'],'mode':x['mode'],'prompt':x['prompt'],'reference':x['reference'],'reason':x['reason'],'boundary':r['negative_boundary'],'qualification':'NONE'}
     if 'options' in x:e['options']=x['options']
     if e['mode']=='READ_INTERPRETATION':e['material']=r['original_example']
     if e['mode']=='CONTROLLED_CLOZE':
      e['instruction']='使用所列目标构式及限定子型完成填空；参考答案是一个候选，不自动否定语义合适的其他表达。'
      e['resolved_text']=x['resolved_text']
     exercises[i]=e;row['exercise_ids'].append(i)
 assert len(members)==172 and len(exercises)==320
 return members,index,exercises
def view(e,facilitator=False):
 return dict(e) if facilitator else {k:v for k,v in e.items() if k not in ('reference','reason','resolved_text','boundary')}
def selftest(data):
 ms,idx,es=data
 assert collections.Counter(x['level'] for x in ms.values())=={4:60,5:60,6:52}
 assert collections.Counter(x['level'] for x in es.values())=={4:112,5:112,6:96}
 assert set(i for m in ms.values() for i in m['exercise_ids'])==set(es)
 for i,e in es.items():
  assert e['member_id'] in ms and i in ms[e['member_id']]['exercise_ids']
  a=view(e);b=view(e,True)
  assert not set(a)&{'reference','reason','resolved_text','boundary'} and b['reference']==e['reference']
  if e['mode']=='CONTRAST':assert 0<=e['reference']<len(e['options'])
  if e['mode']=='READ_INTERPRETATION':assert e['material']
  if e['mode']=='CONTROLLED_CLOZE':assert '___' in e['prompt'] and '___' not in e['resolved_text']
 assert collections.Counter(e['mode'] for e in es.values())=={'CONTRAST':24,'READ_INTERPRETATION':148,'CONTROLLED_CLOZE':148}
 dup=[ids for (l,p),ids in idx.items() if len(ids)>1]
 assert any({'H04.B21B.G025.MEMBER','H04.B21F.G014.MEMBER'}<=set(ids) for ids in dup)
 return {'status':'PASS_ACTUAL_GRAMMAR_QUERY','members':172,'exercises':320,'level_members':{'4':60,'5':60,'6':52},'level_exercises':{'4':112,'5':112,'6':96},'checks':['172 source member identities and exact construction links','320 learner/facilitator projections','148 reading materials','148 target cloze exercises','24 contrast exercises','same pattern distinct source identities retained'],'actual_learner_attempts':0,'independent_qualification':0,'limitations':['按选中语法子型提供练习，不等同整个原表条目的专业验收。','只读查询，不进行自动评分；与589项任务能力候选分母分开。']}
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','list','member','pattern','exercise']);p.add_argument('--level',type=int,choices=(4,5,6));p.add_argument('--id');p.add_argument('--pattern');p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 data=load(a.root);ms,idx,es=data
 if a.command=='selftest':out=selftest(data)
 elif a.command=='list':out=[m for m in ms.values() if a.level is None or m['level']==a.level]
 elif a.command=='member':out=ms[a.id]
 elif a.command=='pattern':out=[ms[i] for (l,p),ids in idx.items() if p==a.pattern and (a.level is None or a.level==l) for i in ids]
 else:out=view(es[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
