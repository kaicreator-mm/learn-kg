"""Optional study support overlay. Does not modify canonical data."""
import argparse,json,pathlib,hashlib
import r5_d1234_study_routes as base
P=pathlib.Path
PIN='b69b442adf0ae2deeff1adef4f11c3a4c7f601ea14af6c4a72c82721ac6d011c'
def load(root):
 d=base.load(root)
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 p=P(__file__).resolve().parent/'r5-l4-study-support-candidates.json'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
 delta=json.loads(p.read_text())
 assert delta['base_manifest_sha256']==base.PIN
 missing={i for i,v in links.items() if not v}
 assert missing=={r['fixture_id'] for r in delta['records']}
 seen=set()
 for r in delta['records']:
  i,mid,sid=r['fixture_id'],r['member_id'],r['knowledge_id'];f=cat[i]
  assert (i,mid,sid) not in seen;seen.add((i,mid,sid))
  assert f['descriptor_sha256']==r['fixture_descriptor_sha256'] and f['source_sha256']==r['fixture_source_sha256']
  assert m[mid]['level']==r['source_level'] and m[mid]['raw']['form']==r['form']
  assert any(k['scope']=='RESEARCH_BASE_CANDIDATE' and k['knowledge']['stable_id']==sid and k['knowledge']['kind']=='Sense' for k in m[mid]['knowledge'])
  for w in r['witness']:
   text=f['prompt'] if w['kind']=='PROMPT' else next(x['text'] for x in f['materials'] if x['material_id']==w['material_id'])
   assert w['anchor'] in text and r['form'] in w['anchor']
  assert r['qualification']=='NONE'
  links[i].append({k:r[k] for k in ('fixture_id','member_id','knowledge_id','form','source_level','role','relation','witness','qualification')})
  bm[mid].add(i);bk[sid].add(i)
 assert len(seen)==40 and all(links.values())
 return d
def selftest(root):
 a=base.load(root);d=load(root)
 m,forms,rev,cat,tasks,links,bm,bk,gm,ge,q,original=d
 old=a[5]
 assert sum(map(len,old.values()))==2095 and sum(map(len,links.values()))==2135
 assert all(links[i]==v for i,v in old.items() if v)
 changed={i for i,v in old.items() if v!=links[i]};assert len(changed)==10 and all(len(links[i])==4 for i in changed)
 for i in cat:
  r=base.fixture_route(d,i);assert len(r['study_support'])==len(links[i])
  assert r['status']=='EXPLICIT_SUPPORT_AVAILABLE'
  for x in r['study_support']:
   assert i in bm[x['member_id']] and i in bk[x['knowledge_id']]
 for mid in m:
  r=base.member_route(d,mid)
  assert all(any(x['member_id']==mid for x in links[i]) for i in r['direct_ability_practice'])
 assert all(a[j]==d[j] for j in (0,1,2,3,4,8,9))
 return {'status':'PASS_OPTIONAL_SUPPORT_CANDIDATE_OVERLAY','members':len(m),'fixtures':len(cat),'fixtures_with_support':len(cat),'original_links_unchanged':2095,'new_candidate_links':40,'total_links':2135,'newly_linked_fixtures':10,'grammar_exercises':len(ge),'actual_learner_attempts':0,'qualification':'NONE','source_overlay_sha256':PIN,'limitations':['新增40条为实施者语境绑定候选，尚未独立专业验收。','词义复习支持不代表正式先修、知识图谱规范关系或考试评价。','教材历史来源及发音缺口保持。']}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','member','fixture']);p.add_argument('--id');a=p.parse_args()
 if a.command=='selftest':out=selftest(a.root)
 else:
  d=load(a.root);out=base.member_route(d,a.id) if a.command=='member' else base.fixture_route(d,a.id)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
