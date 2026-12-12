"""Read-only CLI for the bounded 1–4 research package.
No official assessment, no public release, no model or GPU dependency."""
import r5_l123_focused_overlay as correction
import argparse,collections,hashlib,json,pathlib,sys
P=pathlib.Path
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
MANIFEST='279a8a0c0f40826717d336d462f29faccafaa338eb64e8275be2fe38580ac516'
def load(root):
 root=P(root);m=root/'r5-d1234-research-manifest.json';assert sha(m)==MANIFEST,'MANIFEST_PIN'
 manifest=read(m)
 for n,h in manifest['files'].items():assert sha(root/n)==h,n
 sys.path.insert(0,str(root.resolve()))
 import r4_learning_loop as core
 import r5_l123_application_query_full as lower
 cat=correction.apply(lower.load(root))
 for i,f in core.load_catalog(root,root/'r4-c4-task25-26-route-delta.json',root/'r4-c4-learning-fixtures-closure.json').items():
  assert i not in cat;cat[i]=dict(f,level=4)
 semantics={r['stable_id']:r for r in map(json.loads,(root/'r5-l4-semantic-content-index.jsonl').open())}
 members={};byform=collections.defaultdict(list);reverse=collections.defaultdict(list);tasks=collections.defaultdict(list)
 for l in (1,2,3,4,0):
  n='r5-l12-shared-writing-candidates.json' if l==0 else f'r5-l{l}-research-query-package.json' if l<4 else 'r5-l4-research-member-index.json'
  for r in read(root/n)['members']:
   mid=r['member_id'];assert mid not in members and r['status']=='CANDIDATE'
   refs=[]
   for s in r['semantic']:
    sid=s.get('stable_id',s.get('id'));x=semantics[sid] if l==4 else s
    assert x['kind']==s['kind'] and x['status']==s['status']=='CANDIDATE'
    refs.append(dict(scope='RESEARCH_BASE_CANDIDATE',knowledge=x));reverse[sid].append(mid)
   for s in r.get('supplemental_research_refs',[]):
    assert s['scope']=='RESEARCH_ONLY_NO_FORMAL_MAPPING' and semantics[s['id']]['status']!='HOLD'
    refs.append(dict(scope=s['scope'],knowledge=semantics[s['id']]));reverse[s['id']].append(mid)
   members[mid]=dict(level=l if l else '1-2',member_id=mid,section=r['section'],raw=r['raw'],knowledge=refs,source_provenance=r.get('source_provenance'),qualification='NONE')
   for k in ('form','source_pattern','task_title'):
    if k in r['raw']:byform[r['raw'][k]].append(mid)
 for i,f in cat.items():
  assert f['task_member_id'] in members;tasks[f['level'],f['task_ordinal']].append(i)
 assert len(members)==4112 and len(cat)==383 and len(tasks)==84 and sum(len(v) for v in reverse.values())==8235
 return members,byform,reverse,cat,tasks,core
def lookup(data,form,level=None):
 members,index,*_=data
 return [members[i] for i in index.get(form,[]) if level is None or members[i]['level']==level or (members[i]['level']=='1-2' and level in (1,2))]
def view(data,i,facilitator=False):
 *_,cat,tasks,core=data
 f=cat[i];v=core.fixture_view(f,facilitator)
 v.update(level=f['level'],task_member_id=f['task_member_id'],qualification='NONE')
 if 'required_response_mode' in f:v['required_response_mode']=f['required_response_mode']
 return v
def selftest(data):
 members,index,reverse,cat,tasks,core=data;tests=[]
 def ck(n,b):assert b,n;tests.append(n)
 ck('4112_member_queries',all(members[mid]['member_id']==mid for mid in members))
 ck('8235_reverse_routes',all(any(x['knowledge']['stable_id']==sid for x in members[mid]['knowledge']) for sid,ids in reverse.items() for mid in ids))
 ck('cross_level_same_form', {r['level'] for r in lookup(data,'啊') if r['section']=='HSK词汇大纲'}=={2,4})
 ck('level_filter',all(r['level']==4 for r in lookup(data,'啊',4)))
 ck('shared_writing_single_identity',len([r for r in lookup(data,'爱') if r['level']=='1-2'])==1)
 ck('grammar_content',any(x['knowledge'].get('pattern')=='A不如B' for r in lookup(data,'（1）A不如B（+形容词）',4) for x in r['knowledge']))
 ck('scoped_content_not_formal_mapping',sum(x['scope']=='RESEARCH_ONLY_NO_FORMAL_MAPPING' for r in members.values() for x in r['knowledge'])==48)
 ck('no_hold_content',all(x['knowledge']['status']!='HOLD' for r in members.values() for x in r['knowledge']))
 ck('84_tasks_383_fixtures',len(tasks)==84 and sum(map(len,tasks.values()))==383)
 ck('learner_answer_isolation',all('reference' not in view(data,i) for i in cat))
 ck('listening_script_isolation',all(not view(data,i)['materials'] for i,f in cat.items() if f['modality']=='LISTEN'))
 ck('facilitator_reference',all(view(data,i,True)['reference']==f['reference'] for i,f in cat.items()))
 ck('unknown_form_empty',not lookup(data,'__NOT_A_SOURCE_MEMBER__'))
 return {'status':'PASS_ACTUAL_READ_ONLY_CONSUMER','tests':tests,'members':4112,'semantic_links':8235,'tasks':84,'fixtures':383,'manifest_sha256':MANIFEST,'real_learner_attempts':0,'qualification':'NONE','methodology':'M09.5: 独立分级查询入口保持原词形及等级歧义；共享认写不重复，反向链接及限定增补作用域可消费，学习者视图与参考答案分离。','limitations':['内部研究查询，不自动评价能力或授予专业资格。','依赖固定29文件的1–4研究重建包，未解除历史来源或权利HOLD。']}
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','lookup','member','reverse','task','fixture']);p.add_argument('--form');p.add_argument('--level',type=int,choices=range(1,5));p.add_argument('--id');p.add_argument('--task',type=int);p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 data=load(a.root);members,_,reverse,cat,tasks,_=data
 if a.command=='selftest':out=selftest(data)
 elif a.command=='lookup':out=lookup(data,a.form,a.level)
 elif a.command=='member':out=members[a.id]
 elif a.command=='reverse':out=[members[i] for i in reverse.get(a.id,[])]
 elif a.command=='task':out=[view(data,i,a.facilitator) for i in tasks[a.level,a.task]]
 else:out=view(data,a.id,a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
