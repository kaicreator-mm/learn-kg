"""Reusable data-driven overlay builder for bounded task slices, pinned base catalog."""
import pathlib,json,hashlib,sys,argparse
P=pathlib.Path;HERE=P(__file__).resolve().parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,x):P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def build(root,cat,pin,content_hash,inputs,config,out):
 assert sha(root/'syllabus.pdf')==config['syllabus_sha256']
 assert pin==config['parent_catalog_pin']
 expected={i for i,f in cat.items() if f['level'] in config['levels'] and f['task_ordinal'] in config['tasks']}
 assert len(inputs)==len(expected) and {r[0] for r in inputs}==expected
 assert set(config['repairs'])<=expected
 rows=[]
 for i,points,actions in inputs:
  f=cat[i];assert 'review_actions' not in f and len(points)==len(actions) and len(set(points))==len(points) and all(points) and all(actions)
  row={k:f[k] for k in ('fixture_id','level','task_ordinal','task_member_id','descriptor_ordinal','descriptor_sha256','source_path','source_sha256','json_pointer','modality')}
  row.update(prior_fixture_sha256=content_hash(f),points=points,actions=actions,qualification='NONE')
  repair=config['repairs'].get(i,{})
  if 'material' in repair:
   z=repair['material'];assert len(f['materials'])==1 and f['materials'][0]['text']==z['prior_text']
   row['material_replacement']=dict(z,origin='PROJECT_AUTHORED_CORRECTION_NOT_TEXTBOOK')
  if 'prompt' in repair:
   z=repair['prompt'];assert f['prompt']==z['prior_prompt'];row['prompt_replacement']=z
  rows.append(row)
 result={'status':'AUTHORED_TASK_SPECIFIC_REVIEW_POINTS','parent_catalog_pin':pin,'syllabus_sha256':config['syllabus_sha256'],'source_pages_reviewed':config['source_pages_reviewed'],'records':rows,'counts':{'fixtures':len(rows),'tasks':len({(r['level'],r['task_ordinal']) for r in rows}),'points':sum(len(r['points']) for r in rows),'material_repairs':sum('material_replacement' in r for r in rows),'prompt_repairs':sum('prompt_replacement' in r for r in rows)},'limits':['原创人工评价候选，非官方评分；未授独立专业、听辨或实际学习效果资格。','修订材料仅为原创候选，不声称教材原文。']}
 dump(out,result);return result
if __name__=='__main__':
 root=P(sys.argv[1]).resolve();sys.path.insert(0,str(root/'r5-b037'))
 import r5_learning_loop_v4 as prior
 assert sha(root/'r5-b037/r5_learning_loop_v4.py')=='6f8a35d0d93f4283b2929a8016e885b7a8ee6bf3d28565044e26d1a2394a8678'
 _,old,cat,pin=prior.load(root)
 print(build(root,cat,pin,old.core.content_hash,read(HERE/'rubric-input.json'),read(HERE/'overlay-config.json'),HERE/'focused-rubrics03.json')['counts'])
