"""Unified six-level navigation index, not a merged semantic graph or answer view."""
import pathlib,collections,json,hashlib,argparse
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='12d354ec200092819c53f26a54a078893e505ed1301e74c0408f08548bfddf1b'
def load():
 p=HERE/'unified-navigation.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
 d=json.loads(p.read_text());return d,indices(d)
def indices(d):
 form=collections.defaultdict(list);refs=collections.defaultdict(list);member=collections.defaultdict(list);target=collections.defaultdict(list);practice=collections.defaultdict(list)
 for i,m in d['members'].items():
  if m['raw'].get('form'):form[m['raw']['form']].append(i)
  for r in m['refs']:refs[r['id']].append(i)
 for x in d['support']:
  member[x['member_id']].append(x);target[x['target_type'],x['target_id']].append(x)
 for key in ('lexical_practices','context_practices'):
  for i,x in d[key].items():practice[x['member_id']].append(x)
 return form,refs,member,target,practice
def member_view(d,ix,i):
 form,refs,mem,target,practice=ix;m=d['members'][i]
 related=sorted({j for r in m['refs'] for j in refs[r['id']]}-{i})
 same=sorted(set(form.get(m['raw'].get('form'),[]))-{i}-set(related))
 return {'member':m,'shared_reference_members':related,'same_form_other_members':same,'support_routes':mem.get(i,[]),'grammar':d['grammar'].get(i),'lexical_context_practices':practice.get(i,[]),'boundary':'引用身份与同形均不证明义项等价；支持路径仅供复习。'}
def task_view(d,ix,i):
 t=d['tasks'][i];return dict(t,task_level_support=ix[3].get(('TASK',i),[]),fixture_level_support={j:ix[3].get(('FIXTURE',j),[]) for j in t['fixture_ids']})
def fixture_view(d,ix,i):
 f=d['fixtures'][i];return dict(f,fixture_level_support=ix[3].get(('FIXTURE',i),[]),task_level_support=ix[3].get(('TASK',f['task_member_id']),[]),optional_grammar=d['tasks'][f['task_member_id']]['optional_grammar'],boundary='复习导航，不作为作答提示或错误原因。')
def selftest():
 d,ix=load();c=d['counts'];form,refs,mem,target,practice=ix
 assert len(d['members'])==8833 and sum(map(len,refs.values()))==19751 and len(refs)==18920
 for i,m in d['members'].items():
  v=member_view(d,ix,i)
  assert all(i in refs[r['id']] for r in m['refs'])
  assert all(i in form[m['raw']['form']] for _ in (0,) if m['raw'].get('form'))
  assert not set(v['shared_reference_members'])&set(v['same_form_other_members'])
  assert all(i!=j for j in v['shared_reference_members']+v['same_form_other_members'])
  assert all(x['member_id']==i for x in v['support_routes']+v['lexical_context_practices'])
 for i,t in d['tasks'].items():
  v=task_view(d,ix,i);assert set(v['fixture_level_support'])==set(t['fixture_ids'])
  for j in t['fixture_ids']:
   f=fixture_view(d,ix,j);assert f['task_member_id']==i and f['task_level_support']==v['task_level_support'] and f['fixture_level_support']==v['fixture_level_support'][j]
   assert not {'prompt','reference','materials'}&set(f)
   assert not f['task_level_support'] if f['level']<=4 else not f['fixture_level_support']
  assert all(x['target_id']==i and x['target_type']=='TASK' for x in v['task_level_support'])
 for x in d['support']:
  assert x in mem[x['member_id']] and x in target[x['target_type'],x['target_id']]
 assert sum(map(len,practice.values()))==305
 assert len(d['grammar'])==217 and sum(len(x['exercise_ids']) for x in d['grammar'].values())==410
 assert sum(len({d['members'][i]['level'] for i in v})>1 for v in refs.values())==106
 assert all(not d['members'][r['member_id']]['refs'] for r in d['upper_exclusions'])
 return dict(c,status='PASS_UNIFIED_NAVIGATION',member_views_checked=8833,task_views_checked=136,fixture_views_checked=589,support_reverse_checks=2395,qualification='NONE')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','lookup','member','reverse','task','fixture']);p.add_argument('--id');p.add_argument('--form');p.add_argument('--level',choices=['1','2','3','4','5','6','1-2']);a=p.parse_args()
 d,ix=load()
 if a.command=='selftest':out=selftest()
 elif a.command=='summary':out=d['counts']
 elif a.command=='lookup':out=[member_view(d,ix,i) for i in ix[0].get(a.form,[]) if a.level is None or str(d['members'][i]['level'])==a.level]
 elif a.command=='reverse':out=[d['members'][i] for i in ix[1].get(a.id,[])]
 elif a.command=='member':out=member_view(d,ix,a.id)
 elif a.command=='task':out=task_view(d,ix,a.id)
 else:out=fixture_view(d,ix,a.id)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
