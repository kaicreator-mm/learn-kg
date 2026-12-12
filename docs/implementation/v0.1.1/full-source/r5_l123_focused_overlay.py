"""Exact immutable candidate correction; keep original evidence and descriptor identity."""
import pathlib,json
import r4_learning_loop as core
P=pathlib.Path
PIN='77cce04c87b18928dcf553541f7966e14ce2ffc813451658e0eade188a2bdc63'
def apply(cat):
 p=P(__file__).resolve().parent/'r5-l123-focused-correction.json'
 core.need(core.sha(p)==PIN,'CORRECTION_PIN')
 delta=core.read(p);out=dict(cat);seen=set()
 for r in delta['records']:
  i=r['fixture_id'];core.need(i not in seen,'DUPLICATE_CORRECTION');seen.add(i)
  f=cat[i]
  core.need(core.content_hash(f)==r['prior_fixture_sha256'] and f['descriptor_sha256']==r['descriptor_sha256'] and f['task_member_id']==r['task_member_id'],'CORRECTION_BASE')
  core.need(set(r['updates'])<= {'prompt','reference','scope_notes','materials'},'CORRECTION_SCOPE')
  g=dict(f,**r['updates'])
  core.need(core.content_hash(g)==r['revised_fixture_sha256'] and g['qualification']=='NONE','CORRECTION_RESULT')
  out[i]=g
 core.need(len(seen)==10 and set(out)==set(cat),'CORRECTION_COVERAGE')
 return out
