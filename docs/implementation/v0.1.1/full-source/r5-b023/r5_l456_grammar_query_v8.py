"""B023 isolation recovery projection; V7 historical catalog byte-preserved."""
import argparse,collections,hashlib,json,pathlib,sys
P=pathlib.Path;here=P(__file__).resolve().parent
PIN='2497dff39f259b613673e82223332b2b7d52c50663dc1705b820190403ba0ad5'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def load(root):
 root=P(root).resolve()
 sys.path.insert(0,str(root/'r5-b029'));sys.path.insert(0,str(root))
 import r5_l456_grammar_query_v7 as old
 ms,idx,es=old.load(root)
 f=here/'r5-l45-grammar-application08.json';assert sha(f)==PIN
 src={l:{r['member_id']:r for r in read(root/f'r5-l{l}-research-member-index.json')['members']} for l in (4,5)}
 for j,r in enumerate(read(f)['records']):
  level=int(next(p for p in r['id'].split('.') if p.startswith('L') and p[1:].isdigit())[1:]);mid=r['member_id'];assert mid not in ms
  m=src[level][mid]
  assert r['source_pattern']==m['raw']['source_pattern'] and r['source_page']==int(m['raw']['pdf_page'])
  assert any(s['id']==r['construction_id'] and s['status']=='CANDIDATE' for s in m['semantic'])
  row={'member_id':mid,'level':level,'construction_id':r['construction_id'],'source_pattern':r['source_pattern'],'source_page':r['source_page'],'scope':r['scope'],'status':'CANDIDATE','qualification':'NONE','exercise_ids':[],'source':{'path':'r5-b023/'+f.name,'sha256':PIN,'pointer':f'/records/{j}'}}
  ms[mid]=row;idx[level,row['source_pattern']].append(mid)
  for k,x in enumerate(r['exercises'],1):
   i=r['id']+f'.E{k}';assert i not in es
   e={'id':i,'member_id':mid,'level':level,'target_pattern':r['source_pattern'],'scope':row['scope'],'mode':x['mode'],'prompt':x['prompt'],'reference':x['reference'],'reason':r['negative_boundary'],'boundary':r['negative_boundary'],'qualification':'NONE'}
   if e['mode']=='READ_INTERPRETATION':e['material']=r['original_example']
   else:
    assert e['mode']=='CONTROLLED_CLOZE'
    e['instruction']='使用所列目标构式及限定子型完成填空；参考答案是一个候选，不自动否定语义合适的其他表达。'
    e['resolved_text']=x['resolved_text']
   es[i]=e;row['exercise_ids'].append(i)
 return ms,idx,es
def view(e,facilitator=False):return dict(e) if facilitator else {k:v for k,v in e.items() if k not in ('reference','reason','resolved_text','boundary')}
def selftest(root):
 ms,idx,es=load(root)
 import r5_l456_grammar_query_v7 as old
 a=old.load(P(root))
 assert len(ms)==217 and len(es)==410
 assert all(ms[i]==r for i,r in a[0].items()) and all(es[i]==r for i,r in a[2].items())
 assert len(set(ms)-set(a[0]))==22 and len(set(es)-set(a[2]))==44
 assert collections.Counter(x['level'] for x in ms.values())=={4:95,5:70,6:52}
 assert set(i for m in ms.values() for i in m['exercise_ids'])==set(es)
 for i,e in es.items():
  assert i in ms[e['member_id']]['exercise_ids'] and not set(view(e))&{'reference','reason','resolved_text','boundary'} and view(e,True)['reference']==e['reference']
  if e['mode']=='READ_INTERPRETATION':assert e['material']
  elif e['mode']=='CONTROLLED_CLOZE':assert '___' in e['prompt'] and '___' not in e['resolved_text']
  else:assert e['mode']=='CONTRAST' and 0<=e['reference']<len(e['options'])
 shared=read(here/'r5-l45-grammar-application08.json')['shared_existing_construction_member_ids']
 assert len(shared)==2
 for mid in shared:
  x=ms[mid];others=[m for m in a[0].values() if m['construction_id']==x['construction_id']]
  assert others and all(m['member_id']!=mid and not set(m['exercise_ids'])&set(x['exercise_ids']) for m in others)
 return {'status':'PASS_MEMBER_KEYED_INCREMENTAL_QUERY','members':217,'exercises':410,'level_members':{'4':95,'5':70,'6':52},'level_exercises':{'4':182,'5':132,'6':96},'unchanged_members':195,'unchanged_exercises':366,'new_members':22,'new_exercises':44,'shared_construction_member_tests':len(shared),'qualification':'NONE','actual_learner_attempts':0}
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','list','member','pattern','exercise']);p.add_argument('--level',type=int,choices=(4,5,6));p.add_argument('--id');p.add_argument('--pattern');p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 if a.command=='selftest':out=selftest(a.root)
 else:
  ms,idx,es=load(a.root)
  if a.command=='list':out=[m for m in ms.values() if a.level is None or m['level']==a.level]
  elif a.command=='member':out=ms[a.id]
  elif a.command=='pattern':out=[ms[i] for (l,p),ids in idx.items() if p==a.pattern and (a.level is None or a.level==l) for i in ids]
  else:out=view(es[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
