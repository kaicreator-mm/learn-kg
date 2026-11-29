"""Structural presentation discrimination, actual P09 and confirmation F08/A05.
Fixed synthetic fixture scope; no real transfer or learner state."""
import sys,json,hashlib,subprocess,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
spec=importlib.util.spec_from_file_location('w145',D/'v01-full-w145/run.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
dur=w.dur;shop=w.shop;fa=w.fa;rp=w.rp
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.importer import Reject
load=w.load;sha=w.sha;canon=w.canon;dig=w.dig;need=w.need
FIX=HERE/'fixtures.json';F=load(FIX)
REG='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f'
TREE='e8f559997a1465177f87908d76407d0912de6a3a'
def check():
 need(F['registered_head']==REG and subprocess.check_output(['git','rev-parse',REG+'^{tree}'],cwd=ROOT,text=True).strip()==TREE)
 for p,h in F['source_pins'].items():need(sha(ROOT/p)==h)
 ts={t['id']:t for t in load(D/'task-dag.json')['tasks']}
 need(ts['V01']['status']=='CANDIDATE_READY' and ts['G03']['status']=='READY')
 p=ROOT/ts['V01']['current_receipt'];need(sha(p)=='472dec0a82d0d4f11a6ffb0059e58cd1df5f4182c9790ee3cf03b11c03573b6c')
 r=load(p);need(r['content_digest']==dig(dict(input=r['input'],output=r['output'])))
 for z in r['output']:need(sha(ROOT/z['path'])==z['sha256'])
 for z in r['input']:
  t=ts[z['task_id']];q=load(ROOT/t['current_receipt']);need(z['receipt_id']==q['receipt_id'] and z['content_digest']==q['content_digest'] and z['version']==q.get('version',q['exact_head']))
  for s in z['specific_refs']:need(sha(ROOT/s['path'])==s['sha256'])
 need(len(F['cases'])==28 and len({c['id'] for c in F['cases']})==28)
 need(all(c['input_sha256']==dig(c['input']) for c in F['cases']))
def ident(x):return type(x)is str and bool(x) and x==x.strip() and not any(ord(c)<32 for c in x)
def rows(x,fields):
 need(type(x)is list and 2<=len(x)<=4)
 for r in x:need(type(r)is dict and set(r)==set(fields) and ident(r['id']))
 need(len({r['id'] for r in x})==len(x))
 return {r['id']:r for r in x}
def hour(x):return type(x)is int and 0<=x<=23
def presentation(im,domain,p):
 need(type(p)is dict)
 k=p['kind']
 if domain=='SHOP':
  if k=='DIRECT_ROLE':
   need(set(p)=={'kind','payer','giver','speaker','item','confirmed'})
   return k,shop.key(im,{z:v for z,v in p.items() if z!='kind'}),None
  need(k=='TRANSACTION_RECORDS' and set(p)=={'kind','target','speaker','payment','handover','proposal'})
  pay=rows(p['payment'],('id','from_','to','amount'));hand=rows(p['handover'],('id','from_','to','item'))
  need(set(pay)==set(hand) and ident(p['target']) and p['target'] in pay)
  for i,a in pay.items():
   b=hand[i]
   need(all(ident(z) for z in (a['from_'],a['to'],b['from_'],b['to'],b['item'])) and a['from_']!=a['to'] and type(a['amount'])is int and a['amount']>0 and (a['from_'],a['to'])==(b['to'],b['from_']))
  a=pay[p['target']];b=hand[p['target']]
  q=p['proposal'];need(type(q)is dict and set(q)=={'id','speaker','verb','item'} and q['id']==p['target'] and q['speaker']==p['speaker'] and q['verb'] in ('买','卖') and ident(q['item']))
  ctx=dict(payer=a['from_'],giver=a['to'],speaker=p['speaker'],item=b['item'],confirmed=False)
  key=shop.key(im,ctx);ctx['confirmed']=q['verb']==key['verb'] and q['item']==key['item']
  return k,shop.key(im,ctx),dict(target=p['target'],payer=a['from_'],giver=a['to'],item=b['item'],proposal_matches=ctx['confirmed'])
 need(domain=='CONFIRM')
 if k=='DIRECT_TIME':
  need(set(p)=={'kind','requested_hour','actual_hour'} and hour(p['requested_hour']) and hour(p['actual_hour']))
  a,b=p['requested_hour'],p['actual_hour'];trace=None
 else:
  need(k=='SCHEDULE_RECORDS' and set(p)=={'kind','target','request','schedule'})
  rr=rows(p['schedule'],('id','hour'));q=p['request']
  need(all(hour(r['hour']) for r in rr.values()) and type(q)is dict and set(q)=={'id','hour'} and q['id']==p['target'] and p['target'] in rr and hour(q['hour']))
  a,b=q['hour'],rr[p['target']]['hour'];trace=dict(target=p['target'],requested_hour=a,actual_hour=b)
 key=rp.zh_key(dict(requested_hour=a,actual_hour=b,prior_proposition=True,request_function_verified=True));need(key in ('CONFIRM','DISCONFIRM'))
 return k,key,trace
def evaluate(im,x):
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x.get('exit') is False and x.get('permission') is True)
  domain=x['domain'];need(domain in ('SHOP','CONFIRM'))
  ev=x['events'];pins=x['pins']
  need(type(ev)is list and len(ev)==3 and len({e['id'] for e in ev})==3 and set(pins)=={e['id'] for e in ev})
  taskref=shop.ref('H06','TaskSpec','TASK') if domain=='SHOP' else rp.ref(rp.H,'H06','TaskSpec','H06.CONFIRM.TASK')
  task=load_record(im,taskref)
  for rr in task['object_refs']+task['observation_refs']+task['claim_refs']+[task['construct_ref']]:load_record(im,rr)
  goal='SHOPPING_WRITTEN_TRANSACTION' if domain=='SHOP' else 'CONFIRMATION'
  direct,novel=('DIRECT_ROLE','TRANSACTION_RECORDS') if domain=='SHOP' else ('DIRECT_TIME','SCHEDULE_RECORDS')
  obs=[];f08=[];scores=[]
  for stage,e in zip(('IMMEDIATE','DELAYED','TRANSFER'),ev):
   need(e['stage']==stage and e['domain']==domain and e['subject']==e['actor']=='SYNTHETIC-ZH' and e['session']=='G03-STRUCTURE-'+domain)
   need(e['hint'] is False and e['generated'] is False and e['modality']=='TEXT' and e['task_version']=='T1' and e['scoring_version']=='S1')
   need(e['task_ref']==taskref and e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
   need(e['clock']=='G03-FIXTURE-UTC' and type(e['observed_at'])is int and type(e['recorded_at'])is int and 0<e['observed_at']<=e['recorded_at'])
   need(pins[e['id']]==e['sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
   k,key,trace=presentation(im,domain,e['presentation']);need(k==(novel if stage=='TRANSFER' else direct))
   response=e['response']
   if domain=='SHOP':
    need(type(response)is dict and set(response)==set(key) and all(ident(z) for z in response.values()))
    slots={s:int(response[s]==key[s]) for s in key};score=sum(slots.values());correct=score==3
   else:
    need(response in ('CONFIRM','DISCONFIRM'))
    v=dur.proc(im,'P06',dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=key,response=response,hint_used=False,hypotheses=['RULE','INSTRUCTION']))
    need(isinstance(v,dict));score=v['score'];slots=None;correct=score==1
   obs.append(dict(stage=stage,id=e['id'],learner_identity=dict(kind='LEARNER_SUBJECT',subject_id=e['subject'],identity_version='V1'),time_basis='UTC_EPOCH_SECONDS',time_unit='SECOND',recording_time_basis='UTC_EPOCH_SECONDS',recording_time_unit='SECOND',clock_source_id=e['clock'],recording_clock_source_id=e['clock'],observed_at=e['observed_at'],recorded_at=e['recorded_at'],goal=goal,scoring_version=e['scoring_version'],independent=True,construct_match=True,scoring_version_match=True,family=k,criteria_met=correct,dimension='JOIN_RECORDS_TO_PROPOSITION' if stage=='TRANSFER' else None,new_task_family=stage=='TRANSFER',transfer_dimension_declared=stage=='TRANSFER'))
   f08.append(dict(phase='NOVEL' if stage=='TRANSFER' else stage,task_instance=e['id'],time=e['observed_at'],template=taskref['stable_id'],outcome='CORRECT' if correct else 'INCORRECT',independent=True,construct_match=True,conditions_verified=True,structural_novelty_verified=stage=='TRANSFER'))
   scores.append(dict(stage=stage,event_sha256=e['sha256'],family=k,key=key,response=response,score=score,slots=slots,derived_record_join=trace,criterion_met=correct))
  need(len({canon(e['presentation']) for e in ev})==3)
  p9=dur.proc(im,'P09',dict(goal=goal,scoring_version='S1',trained_family=direct,transfer_dimension='JOIN_RECORDS_TO_PROPOSITION',observations=obs))
  if not isinstance(p9,dict):return p9
  f,a='HOLD_SHOPPING_TEMPLATE_NOT_SUPPORTED','HOLD_SHOPPING_TEMPLATE_NOT_SUPPORTED'
  if domain=='CONFIRM':
   r=dict(exit=False,permission=True,events=f08)
   f=fa.evaluate('F08',r);a=fa.evaluate('A05',dict(exit=False,permission=True,goal=dict(exit=False,permission=True,goal='CONFIRMATION',task=taskref['stable_id'],target_explicit=True,conditions_verified=True),retention=r))
   need(isinstance(f,dict) and isinstance(a,dict))
  return dict(status='THREE_STRUCTURALLY_DISTINCT_SYNTHETIC_TASK_OBSERVATIONS',domain=domain,task=taskref,construct=task['construct_ref'],scores=scores,P09=p9,F08=f,A05=a,actual_transfer='UNKNOWN',mastery='UNKNOWN',scope='FIXED_TEXT_REPRESENTATION_CHANGE_ONLY',current_compositions={o:w.composition(im,o) for o in ('F08','A05')})
 except (ValueError,TypeError,KeyError,IndexError,Reject):return 'HOLD'
def main():
 check()
 if sys.argv[1:]==['--smoke']:
  im=dur.imp()
  try:
   w.load_shop(im);w.memory(im)
   for o in ('F08','A05'):w.composition(im,o)
   load_record(im,dur.ref('P09','FlowSpec','P09.FLOW'))
   print('SMOKE',len(F['cases']),len(im.connections),'NO_NEW_CASE_EXECUTION')
  finally:im.close()
  return
 need(len(sys.argv)==5 and sys.argv[1]=='--sealed-oracle')
 p=Path(sys.argv[2]);o=load(p);comment_id=int(sys.argv[4]);need(sha(p)==sys.argv[3] and o['fixture_sha256']==sha(FIX) and o['implementation_sha256']==sha(Path(__file__)))
 need(o['status']=='INDEPENDENT_ORACLE_SEALED' and o['role']=='OTHER_CONVERSATION_INDEPENDENT_NON_WRITER' and o['registered_head']==REG)
 c=json.loads(subprocess.check_output(['gh','api',f'repos/kaicreator-mm/learn-kg/issues/comments/{comment_id}'],cwd=ROOT));need(c['issue_url'].endswith('/issues/'+str(o['task_issue'])))
 h=o['exact_head'];t=o['tree'];need(subprocess.check_output(['git','rev-parse',h+'^{tree}'],cwd=ROOT,text=True).strip()==t)
 need(all(s in c['body'] for s in ('RESULT=INDEPENDENT_ORACLE_SEALED','ORACLE_SHA256='+sha(p),'FIXTURE_SHA256='+sha(FIX),'IMPLEMENTATION_SHA256='+sha(Path(__file__)),'EXACT_HEAD='+h,'TREE='+t)))
 for q in (FIX,Path(__file__),HERE/'build_fixtures.py'):need(q.read_bytes()==subprocess.check_output(['git','show',h+':'+q.relative_to(ROOT).as_posix()],cwd=ROOT))
 expected=o['expected'];need(set(expected)=={c['id'] for c in F['cases']})
 for s in expected.values():
  need(type(s)is dict and set(s)=={'assertions'} and type(s['assertions'])is list and s['assertions'])
  need(all(type(a)is dict and set(a)=={'path','equals'} and type(a['path'])is list and all(type(k) in (str,int) for k in a['path']) for a in s['assertions']))
 im=dur.imp()
 try:
  w.load_shop(im);out=[]
  for c in F['cases']:
   actual=evaluate(im,c['input']);checks=[]
   for a in expected[c['id']]['assertions']:
    try:
     v=actual
     for k in a['path']:v=v[k]
     ok=canon(v)==canon(a['equals'])
    except (KeyError,TypeError,IndexError):v=None;ok=False
    checks.append(dict(path=a['path'],expected=a['equals'],actual=v,pass_=ok))
   out.append(dict(id=c['id'],input_sha256=c['input_sha256'],actual=actual,checks=checks,passed=all(a['pass_'] for a in checks)))
  w.memory(im)
 finally:im.close()
 result=dict(status='SCOPED_EXECUTION_PENDING_INDEPENDENT_ACCEPTANCE',registered_head=REG,tested_head=h,tested_tree=t,fixture_sha256=sha(FIX),oracle_sha256=sha(p),oracle_comment=comment_id,implementation_sha256=sha(Path(__file__)),cases=out,passed=sum(a['passed'] for a in out),total=len(out),G03='NOT_GRANTED')
 print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
 if result['passed']!=result['total']:sys.exit(2)
if __name__=='__main__':main()
