"""Exact, read-only application catalog for the all syllabus tasks in levels 1–3.
Learner/facilitator views are presentation scopes, not security boundaries.
No automatic scoring or claims of observed learning."""
import argparse,collections,hashlib,json,pathlib,sqlite3
import r4_learning_loop as loop
P=pathlib.Path
PIN={
'r5-l1-01-application-candidates.json':'69d0a0106671627db96b057606470a82d02a20935766765197c55f8cdcfe77f1',
'r5-l2-01-application-candidates.json':'a303aa10c71850fb9bdfedd9b578d63513235b854e47b4788e2c96e64b24c6c3',
'r5-l3-01-application-candidates.json':'648661e347956ed130b61ef5ee5cf208cf6f5880ee8cb35c0ecf857567181369',
'r5-l1-02-application-candidates.json':'727b3f6e2cd33219f9944820859012981e46cbf8dc4983e92b9d853e4cc43768',
'r5-l2-02-application-candidates.json':'40dad95e9e6043e49c2f1e996aadf9dc76acdf58753e6b8e4d7abe1b2ed30eba',
'r5-l3-02-application-candidates.json':'497020b26a30b93159e07b47ad02123038a84c16734760d6498c591f1830521d',
'r5-l1-03-application-candidates.json':'b9b0f9cd399b7b42e5d0af45114d9f5e8d7979bae3ff4676b2e9ab7d7fd49a0d',
'r5-l2-03-application-candidates.json':'fa386612ccebfcb4daf2ca220545a1426aa4a18c135e0b055b8f707dbc613314',
'r5-l3-03-application-candidates.json':'8ab71f7366f9e76512e360d30cd2925559c24584dcf1e616c5517f414ca50f5f',
'r5-l3-04-application-candidates.json':'43cb96f7cf488ba2c64fa30ae89b69f923abe1ff96e8f695f311f8df3651435e'}
def need(ok,msg):loop.need(ok,msg)
def load(root):
 need(loop.sha(root/'r4_learning_loop.py')=='ecc3c56378e2f6d0cc59e439096527f94293dad9539548d09dd071381a01f656','VIEW_CONTRACT')
 dag=root/'task-dag-r5.json';need(loop.sha(dag)=='de0502789812608ba641e4b41946fe4f1247774cc714ed98f8c6dd60757b3fda','DAG_PIN')
 targets={t['member_id']:t for n in loop.read(dag)['nodes'] if n['id'] in {f'R5-L{l}-{b:02}' for l in (1,2,3) for b in (1,2,3,4)} for t in n['targets']}
 need(len(targets)==54,'TASK_COUNT')
 cat={};seen=set()
 for name,h in PIN.items():
  p=root/name;need(loop.sha(p)==h,'SOURCE_PIN')
  for j,t in enumerate(loop.read(p)['records']):
   mid=t['task_member_id'];target=targets[mid];need(mid not in seen,'DUPLICATE_TASK');seen.add(mid)
   need((t['level'],t['task_ordinal'])==(int(target['level']),target['ordinal']),'TASK_BIND')
   need(len(t['fixtures'])==target['descriptor_count'],'DESCRIPTOR_COUNT')
   for k,(f,d) in enumerate(zip(t['fixtures'],target['descriptor_locators'])):
    need(f['descriptor']==d and f['status']=='AUTHORED_CANDIDATE_NOT_EXECUTED','DESCRIPTOR_BIND')
    i=f['id'];need(i not in cat,'FIXTURE_ID')
    mode=f['exercise_modality'];mat=f['material'];materials=[{'material_id':i+'.M','genre':'LISTEN_SCRIPT' if mode=='LISTEN' else 'ORIGINAL_TEXT','text':mat['text']}] if mat else []
    notes=[]
    if i=='R5.L3.T03.D05':
     # The original prompt refers to the previous reading SMS: reuse that actual material.
     prior=t['fixtures'][3];need(prior['id']=='R5.L3.T03.D04' and prior['exercise_modality']=='READ','MESSAGE_DEP')
     materials=[{'material_id':prior['id']+'.M','genre':'ORIGINAL_TEXT','text':prior['material']['text']}]
     notes.append('复用前一题的短信正文，不能要求学习者凭空回复。')
    if i=='R5.L3.T01.D03':
     notes.append('照片介绍尚缺实际图片，只能使用虚构人物口述替代，不计图片识别资格。')
    if i=='R5.L2.T07.D04':
     notes.append('菜单仅图标文字辅助，不是正式图片题。')
    reference=f['rubric'] if f['rubric'] and f['reference_answer'] is None else ([f['reference_answer']]+(f['rubric'] or []))
    need(all(isinstance(x,str) and x for x in reference),'REFERENCE')
    cat[i]={'fixture_id':i,'task_member_id':mid,'level':t['level'],'task_ordinal':t['task_ordinal'],'descriptor_ordinal':d['ordinal'],'descriptor_sha256':d['text_sha256'],'source_candidate_modality':f['source_candidate_modality'],'modality':'WRITE' if mode=='WRITE_MESSAGE' else mode,'exercise_modality':mode,'required_response_mode':f['required_response_mode'],'title':t['title'],'prompt':f['prompt'],'reference':reference,'boundary':f['boundary'],'evaluation_type':'REVIEWED_POINTS_ONLY','materials':materials,'knowledge_links':t['knowledge_links'],'source_path':name,'source_sha256':h,'json_pointer':f'/records/{j}/fixtures/{k}','scope_notes':notes,'qualification':'NONE'}
 need(set(targets)==seen and len(cat)==244,'CATALOG_CLOSURE')
 return cat
def view(f,facilitator=False):
 out=loop.fixture_view(f,facilitator)
 out.update(level=f['level'],task_member_id=f['task_member_id'],exercise_modality=f['exercise_modality'],required_response_mode=f['required_response_mode'],scope_notes=f['scope_notes'],qualification='NONE')
 if f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND' and not facilitator:
  out['note']='由施测者实际朗读或播放材料，学习者听后口头回应；不只评文字复述。'
 return out
def selftest(cat):
 db=sqlite3.connect(':memory:');db.execute('pragma foreign_keys=on')
 db.executescript('create table task(id text primary key,level int,ordinal int,unique(level,ordinal));create table exercise(id text primary key,task text references task(id),ordinal int,modality text,hash text,unique(task,ordinal));')
 tasks={(f['task_member_id'],f['level'],f['task_ordinal']) for f in cat.values()}
 db.executemany('insert into task values(?,?,?)',sorted(tasks))
 db.executemany('insert into exercise values(?,?,?,?,?)',[(i,f['task_member_id'],f['descriptor_ordinal'],f['exercise_modality'],f['descriptor_sha256']) for i,f in cat.items()])
 tests=[]
 def ck(n,x):need(x,n);tests.append(n)
 ck('all_54_task_routes',len(tasks)==54 and all(db.execute('select count(*) from exercise where task=?',(t,)).fetchone()[0] for t,_,_ in tasks))
 ck('all_244_exact_identities',db.execute('select count(*) from exercise').fetchone()==(244,))
 for i,f in cat.items():
  a=view(f);b=view(f,True)
  need('reference' not in a and 'knowledge_links' not in a and 'source_path' not in a,'REFERENCE_LEAK')
  need(f['modality']!='LISTEN' or a['materials']==[],'LISTEN_SCRIPT_LEAK')
  need(b['reference']==f['reference'],'FACILITATOR_REFERENCE')
  need(db.execute('select hash from exercise where id=?',(i,)).fetchone()==(f['descriptor_sha256'],),'REVERSE_QUERY')
 tests+=['all_244_learner_reference_isolation','all_244_facilitator_reference','all_244_reverse_hash_lookup']
 ck('all_8_mixed_listen_respond',sum(f['required_response_mode']=='COMPREHEND_AND_ORAL_RESPOND' for f in cat.values())==8)
 m=cat['R5.L3.T03.D05'];ck('message_dependency_and_written_mode',m['exercise_modality']=='WRITE_MESSAGE' and m['modality']=='WRITE' and view(m)['materials']==cat['R5.L3.T03.D04']['materials'])
 ck('scope_limitations',bool(cat['R5.L3.T01.D03']['scope_notes']) and bool(cat['R5.L2.T07.D04']['scope_notes']))
 ck('sqlite_integrity',not db.execute('pragma foreign_key_check').fetchall() and db.execute('pragma integrity_check').fetchone()==('ok',))
 counts={}
 for l,expected in [(1,59),(2,76),(3,109)]:
  rows=[f for f in cat.values() if f['level']==l];ck(f'level_{l}_coverage',len(rows)==expected)
  counts[str(l)]={'tasks':len({f['task_member_id'] for f in rows}),'descriptors':len(rows),'modalities':dict(collections.Counter(f['exercise_modality'] for f in rows))}
 db.close()
 return {'status':'PASS_READ_ONLY_APPLICATION_QUERY','counts':counts,'tests':tests,'source_pins':PIN,'catalog_count':244,'unique_tasks':54,'actual_learner_executions':0,'new_canonical_records':0,'qualification':'NONE','methodology':'M09.5: 复用既有学习者视图合同，按级别和任务成员查询；混合听说及短信响应模式明确，材料依赖显式。','limitations':['仅展示和查询适配，不实现自动评分、实际音频或学习者记录；角色视图不是访问控制。','照片及正式图片题证据仍缺；不得据此授完整能力资格。']}
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','list','fixture']);p.add_argument('--level',type=int,choices=[1,2,3]);p.add_argument('--task',type=int);p.add_argument('--mode');p.add_argument('--id');p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 cat=load(a.root)
 if a.command=='selftest':out=selftest(cat)
 elif a.command=='fixture':out=view(cat[a.id],a.facilitator)
 else:out=[view(f,a.facilitator) for f in cat.values() if (a.level is None or f['level']==a.level) and (a.task is None or f['task_ordinal']==a.task) and (a.mode is None or f['exercise_modality']==a.mode)]
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
