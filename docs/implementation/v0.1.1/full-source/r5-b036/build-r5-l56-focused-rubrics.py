"""Bounded authored assessment-point upgrade for L5/L6 tasks 1–3."""
import pathlib,json,hashlib,sys,collections
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
dump=lambda p,x:P(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
assert sha(ROOT/'r5_learning_loop_v2.py')=='a4d9b018636169ff9e3e4ff6edab3b3425ab901d6031a71fcb85d42a5000f95c'
assert sha(ROOT/'syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
sys.path.insert(0,str(ROOT));import r5_learning_loop_v2 as old
cat,pin=old.load(ROOT);assert pin=='5e3a74d3d582d2fe67ef99051a46b4440f3a501906dd381e52418d6c4555f385'
inputs=read(HERE/'rubric-input.json');assert len(inputs)==26
expected={i for i,f in cat.items() if f['level'] in (5,6) and f['task_ordinal']<=3}
assert {r[0] for r in inputs}==expected
rows=[]
for i,points,actions in inputs:
 f=cat[i];assert len(points)==len(actions) and len(set(points))==len(points) and all(points) and all(actions)
 row={'fixture_id':i,'level':f['level'],'task_ordinal':f['task_ordinal'],'task_member_id':f['task_member_id'],'descriptor_ordinal':f['descriptor_ordinal'],'descriptor_sha256':f['descriptor_sha256'],'prior_fixture_sha256':old.core.content_hash(f),'source_path':f['source_path'],'source_sha256':f['source_sha256'],'json_pointer':f['json_pointer'],'modality':f['modality'],'points':points,'actions':actions,'qualification':'NONE'}
 if i=='R5.L5.T03.D01':
  row['material_replacement']={'prior_text':f['materials'][0]['text'],'new_text':'司机说明货物运输要先检查装载情况，原定行程因道路施工改变。绕行后预计下午到达。','reason':'原脚本没有预计到达时间；补入原创阅读情境已有的预计下午信息。','origin':'PROJECT_AUTHORED_CORRECTION_NOT_TEXTBOOK'}
 if i=='R5.L5.T01.D03':
  row['prompt_replacement']={'prior_prompt':f['prompt'],'new_prompt':'以包裹未送达、需要补充地址的虚构办理情境为例，回顾一次办理经过，说明问题、处理步骤及结果是否确认。可以自行补充合理情节，明确哪些事项尚待确认。','reason':'原题这次办理缺少独立情境；不假设已经完成其他练习。'}
 rows.append(row)
assert collections.Counter(r['modality'] for r in rows)=={'LISTEN':6,'READ':6,'SPEAK':8,'WRITE':6}
dump(HERE/'focused-rubrics.json',{'status':'AUTHORED_TASK_SPECIFIC_REVIEW_POINTS','parent_catalog_pin':pin,'syllabus_sha256':sha(ROOT/'syllabus.pdf'),'source_pages_reviewed':[32,40],'records':rows,'counts':{'fixtures':26,'tasks':6,'points':sum(len(r['points']) for r in rows),'listening_material_repairs':1,'prompt_context_repairs':1},'limits':['依据实际考纲任务与既有原创候选细化；非正式考试评分标准，未授独立专业资格。','参考点由人工或自评判断；不做自动评分。','材料更正为原创，不声称标准教材内容。']})
print('26 fixtures',sum(len(r['points']) for r in rows),'review points')
