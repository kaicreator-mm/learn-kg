"""Second bounded assessment-point upgrade. Source scripts remain immutable."""
import pathlib,json,hashlib,sys,collections
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,x):P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert sha(ROOT/'r5-b036/r5_learning_loop_v3.py')=='c2c9b93577ba5d2d5879201a9aebe9fa118f468cf962a36a02eadcf300e3d772'
assert sha(ROOT/'syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
sys.path.insert(0,str(ROOT/'r5-b036'));import r5_learning_loop_v3 as prior
old,cat,pin=prior.load(ROOT);assert pin=='c64d3709b65979acb77adf493a30bb9d906f9e09acd230ad6902f621c74c990d'
inputs=read(HERE/'rubric-input.json')
assert len(inputs)==32 and {r[0] for r in inputs}=={i for i,f in cat.items() if f['level'] in (5,6) and 4<=f['task_ordinal']<=7}
repairs={'R5.L5.T07.D01':('居民询问装修时间，物业介绍公共设施维护安排，说明维护时间尚待确认，并请居民留意新公告。','原脚本未明确维护时间待确认。'),'R5.L6.T07.D01':('宣讲会上老师介绍招生条件，提醒大家以正式公告为准。学生介绍已确认的公益活动和尚在策划的学术交流。','原脚本缺招生核实渠道，活动状态也不够明确。')}
rows=[]
for i,points,actions in inputs:
 f=cat[i];assert 'review_actions' not in f and len(points)==len(actions) and len(set(points))==len(points) and all(points) and all(actions)
 row={'fixture_id':i,'level':f['level'],'task_ordinal':f['task_ordinal'],'task_member_id':f['task_member_id'],'descriptor_ordinal':f['descriptor_ordinal'],'descriptor_sha256':f['descriptor_sha256'],'prior_fixture_sha256':old.core.content_hash(f),'source_path':f['source_path'],'source_sha256':f['source_sha256'],'json_pointer':f['json_pointer'],'modality':f['modality'],'points':points,'actions':actions,'qualification':'NONE'}
 if i in repairs:
  text,reason=repairs[i];row['material_replacement']={'prior_text':f['materials'][0]['text'],'new_text':text,'reason':reason,'origin':'PROJECT_AUTHORED_CORRECTION_NOT_TEXTBOOK'}
 if i=='R5.L5.T04.D01':
  row['prompt_replacement']={'prior_prompt':f['prompt'],'new_prompt':'两款商品的优惠情况有什么区别？售后怎样确认？','reason':'原问题泛问区别，限定为听力材料实际给出的优惠差异。'}
 rows.append(row)
assert collections.Counter(r['modality'] for r in rows)=={m:8 for m in ('LISTEN','READ','SPEAK','WRITE')}
dump(HERE/'focused-rubrics02.json',{'status':'AUTHORED_TASK_SPECIFIC_REVIEW_POINTS','parent_catalog_pin':pin,'syllabus_sha256':sha(ROOT/'syllabus.pdf'),'source_pages_reviewed':[33,34,40,41,42],'records':rows,'counts':{'fixtures':32,'tasks':8,'points':sum(len(r['points']) for r in rows),'listening_material_repairs':2,'prompt_repairs':1},'limits':['依据实际考纲任务和原创候选细化，非官方评分或独立专业资格。','听力更正是原创材料，不声称真实音频或教材原文。','实际评价由人工或自评输入。']})
print('32 fixtures',sum(len(r['points']) for r in rows),'points')
