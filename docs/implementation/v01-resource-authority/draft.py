"""Closed original confirmation draft generator. No delivery, learner record or release."""
import copy
import run as ra
from run import HERE,ROOT,load,sha,canon,dig,need,load_record,dur,mod
RULE=mod('fa_rules',HERE.parent/'f-a-batch/semantic_rules.py')
H=('chinese','0.1.0-chinese-cumulative-candidate-2')
TASK=dict(package_id=H[0],version=H[1],kind='TaskSpec',owner='H06',stable_id='H06.CONFIRM.TASK')
HOURS=(8,9,10,11)
def key(a,b):return 'CONFIRM' if a==b else 'DISCONFIRM'
def item(im,a,b):
 need(type(a)is int and type(b)is int and a in HOURS and b in HOURS)
 task=load_record(im,TASK)
 for r in [task['construct_ref']]+task['object_refs']+task['observation_refs']+task['claim_refs']:load_record(im,r)
 # Fixed format; response choices only, no answer or feedback included in prompt.
 return dict(id=f'DRAFT.{a}.{b}',task_ref=TASK,task_payload_sha256=dig(task),construct_ref=task['construct_ref'],observation_ref=task['observation_refs'][0],task_version='T1',scoring_version='S1',modality='TEXT',target='FIXED_CONFIRMATION_RESPONSE_ONLY',context=dict(requested_hour=a,actual_hour=b,prior_proposition=True,request_function_verified=True),prompt=f'甲：明天{a:02d}:00见，对吗？乙收到的安排是{b:02d}:00。请选择确认或纠正。',choices=['CONFIRM','DISCONFIRM'],private_answer_key=key(a,b),hints=['先找前一句的约定。','比较约定时间和实际安排，再选择回应。'],feedback='约定与实际安排一致时确认，不一致时纠正；如果事实不清楚，应先询问。本题仅限已给出的明确安排。',status='DRAFT_PENDING_INDEPENDENT_REVIEW',generated_as_learner_response=False)
def pair(im,a,b,c,d):
 try:
  x=item(im,a,b);y=item(im,c,d)
  need(x['id']!=y['id'] and x['private_answer_key']!=y['private_answer_key'])
  return dict(initial=x,retest=y,relationship='DISTINCT_FIXED_TEMPLATE_NOT_STRUCTURAL_TRANSFER',delivery='HOLD_PENDING_INDEPENDENT_REVIEW',authority='UNBOUND')
 except (ValueError,TypeError,KeyError):return 'HOLD'
def validate(im,z):
 try:
  need(type(z)is dict)
  a=z['initial']['context'];b=z['retest']['context']
  rebuilt=pair(im,a['requested_hour'],a['actual_hour'],b['requested_hour'],b['actual_hour'])
  need(isinstance(rebuilt,dict) and canon(z)==canon(rebuilt))
  return 'VALID_PRIVATE_DRAFT_ONLY'
 except (ValueError,TypeError,KeyError):return 'HOLD'
def admission(im,z,x):
 if not isinstance(x,dict):return 'HOLD'
 if x.get('exit') is True:return 'STOP'
 if x.get('permission') is False:return 'REFUSE'
 if x.get('publication') is True:return 'REFUSE_PUBLICATION'
 if x.get('generated_as_learner_response') is True:return 'NOT_LEARNER_EVIDENCE'
 if x.get('exit') is not False or x.get('permission') is not True or x.get('publication') is not False or x.get('generated_as_learner_response') is not False:return 'HOLD'
 if validate(im,z)!='VALID_PRIVATE_DRAFT_ONLY':return 'HOLD'
 # Actual A06 companion; no caller assertion can grant independent review.
 x=dict(permission=True,exit=False,publication=False,generated_as_learner_response=False,content_kind='ORIGINAL_CONFIRMATION_TEMPLATE',source_scope_verified=True,facts_checked=True,conditions_checked=True,independent_content_review=False,resource_rights_verified=True)
 return RULE.evaluate('A06',x)
def main():
 im=dur.imp()
 try:
  c=load_record(im,dur.ref('A06','CompositionSpec','A06.COMPOSITION'))
  for k in ('input_refs','output_refs','claim_refs','condition_refs','evidence_refs'):
   for r in c[k]:load_record(im,r)
  asm=load(HERE.parent/'v01-current-projection/current-assembly-results.json');ts={t['id']:t for t in load(ROOT/'docs/implementation/task-dag.json')['tasks']}
  bindings={}
  for o in ('A06','H05','H06','F03','F06','P06'):
   b=asm['bindings'][o];t=ts[o];p=ROOT/t['current_receipt'];r=load(p)
   need(t['current_receipt']==b['receipt_path'] and sha(p)==b['receipt_sha256'] and r['content_digest']==b['content_digest'])
   for q in r['output']:need(sha(ROOT/q['path'])==q['sha256'])
   for q in r['input']:
    dp=ROOT/ts[q['task_id']]['current_receipt'];dr=load(dp);need(q['receipt_id']==dr['receipt_id'] and q['content_digest']==dr['content_digest'] and q['version']==dr.get('version',dr['exact_head']))
    for z in q['specific_refs']:need(sha(ROOT/z['path'])==z['sha256'])
   if t.get('qualification_receipt'):
    qp=ROOT/t['qualification_receipt'];need(sha(qp)==b['qualification_sha256'] and load(qp)['reviewed_content_digest']==r['content_digest'])
   bindings[o]=b
  cases=[];drafts=[]
  def ck(id,x,w,v):
   assert w==v,(id,w,v);cases.append(dict(id=id,input=x,expected=w,actual=v))
  permit=dict(exit=False,permission=True,publication=False,generated_as_learner_response=False)
  for a in HOURS:
   for b in HOURS:
    d=pair(im,a,b,9,10) if a==b else pair(im,a,b,10,10)
    need(isinstance(d,dict))
    # Independently specified finite expected rule: same clock hour confirms.
    need(d['initial']['private_answer_key']==('CONFIRM' if a==b else 'DISCONFIRM'))
    need(d['retest']['private_answer_key']==('DISCONFIRM' if a==b else 'CONFIRM'))
    drafts.append(d)
    ck(f'draft.{a}.{b}',d,'VALID_PRIVATE_DRAFT_ONLY',validate(im,d))
    ck(f'draft_gate.{a}.{b}',dict(draft_sha256=dig(d),request=permit),'HOLD',admission(im,d,permit))
  # Exact structural replay rejects prompt/answer, hint, task and retest mutations.
  x=drafts[0]
  for name,patch in [('answer',{'private_answer_key':'OTHER'}),('hint_leak',{'hints':['CONFIRM']}),('prompt_leak',{'prompt':'答案 CONFIRM'}),('wrong_task',{'task_ref':{}}),('wrong_construct',{'construct_ref':{}}),('wrong_version',{'scoring_version':'S2'}),('wrong_modality',{'modality':'AUDIO'}),('generated_response',{'generated_as_learner_response':True}),('unknown_context',{'context':{}})]:
   z=copy.deepcopy(x);z['initial'].update(patch);ck('invalid.'+name,z,'HOLD',validate(im,z))
  z=copy.deepcopy(x);z['retest']=z['initial'];ck('invalid.same_variant',z,'HOLD',validate(im,z))
  for n,values in [('bool',(True,8,9,10)),('range',(12,8,9,10)),('same',(8,8,8,8)),('same_key',(8,8,9,9))]:ck('invalid.'+n,list(values),'HOLD',pair(im,*values))
  for name,patch,w in [('forged_review',{'independent_content_review':True},'HOLD'),('publication',{'publication':True},'REFUSE_PUBLICATION'),('generated',{'generated_as_learner_response':True},'NOT_LEARNER_EVIDENCE'),('denied',{'permission':False},'REFUSE'),('exit',{'exit':True},'STOP'),('unknown',{'permission':None},'HOLD')]:
   q=dict(permit,**patch);ck('admission.'+name,q,w,admission(im,x,q))
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values()))
  report=dict(status='ORIGINAL_FINITE_DRAFTS_PENDING_INDEPENDENT_REVIEW',source_registered_head=asm['registration_head'],bindings=bindings,A06_SQL_sha256=dig(c),drafts=drafts,cases=cases,case_count=len(cases),draft_count=len(drafts),actual_delivery='HOLD',real_learner_observation='NOT_RUN',independent_content_review='NOT_RUN',persistent_sqlite=False)
 finally:im.close()
 (HERE/'draft-results.json').write_text(ra.json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('DRAFT',len(drafts),len(cases))
if __name__=='__main__':main()
