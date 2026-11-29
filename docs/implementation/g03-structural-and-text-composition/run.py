"""Supplementary fixed shopping F08/A05 and scoped offline text projection.
No change to registered companions, real authority, secure UI or listening claim."""
import sys,json,hashlib,subprocess,importlib.util,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
st=mod('structural',D/'g03-structural-transfer/run.py')
w=st.w;dur=w.dur;ra=w.ra;fa=w.fa;shop=w.shop;rp=w.rp
load=st.load;sha=st.sha;canon=st.canon;dig=st.dig;need=st.need
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.importer import Reject
old=sys.modules.get('run')
try:
 sys.modules['run']=ra
 draft=mod('g03_draft',D/'v01-resource-authority/draft.py')
finally:
 if old is None:sys.modules.pop('run',None)
 else:sys.modules['run']=old
FIX=HERE/'fixtures.json';F=load(FIX)
REG=st.REG;GR=load(HERE/'grants.json')
def check():
 st.check()
 need(F['registered_head']==REG and sha(HERE/'grants.json')==F['grant_sha256'])
 for p,h in F['source_pins'].items():need(sha(ROOT/p)==h)
 need(len(F['cases'])==37 and len({x['id'] for x in F['cases']})==37)
 need(all(c['input_sha256']==dig(c['input']) for c in F['cases']))
 need(sha(D/'g03-structural-transfer/execution/results.json')=='c803c74337a88934707a512ee98418a252174aca529289557330bd2a22ac3514')
def shopping(im,x):
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x.get('exit') is False and x.get('permission') is True and x['domain']=='SHOP' and x['goal']=='SHOPPING_WRITTEN_TRANSACTION')
  r=st.evaluate(im,{k:v for k,v in x.items() if k not in ('prerequisite','prerequisite_pin','goal')})
  if not isinstance(r,dict):return r
  e=x['events'][2];p=e['presentation'];q=x['prerequisite'];need(type(q)is dict)
  need(q['sha256']==x['prerequisite_pin']==dig({k:v for k,v in q.items() if k!='sha256'}))
  need(q['id']=='G03.JOIN.CHECK' and q['subject']==q['actor']==e['subject'] and q['session']==e['session'] and q['clock']==e['clock'])
  need(q['hint'] is False and q['generated'] is False and type(q['observed_at'])is int and type(q['recorded_at'])is int and x['events'][1]['observed_at']<q['observed_at']<=q['recorded_at']<e['observed_at'])
  need(q['source_sha256']==dig(p) and q['target']==p['target'])
  pay=next(z for z in p['payment'] if z['id']==q['target']);hand=next(z for z in p['handover'] if z['id']==q['target'])
  need((q['payment_from'],q['payment_to'],q['handover_from'],q['handover_to'],q['item'])==(pay['from_'],pay['to'],hand['from_'],hand['to'],hand['item']))
  # Explicit bounded F08 shopping implementation; actual P09 returned
  # verified criteria, not caller-supplied flags. Current F08/A05 remain inputs.
  p9=r['P09'];need(p9['status']=='THREE_TASK_OBSERVATIONS_ONLY' and p9['computed_delay_seconds']>=86400)
  need([z['family'] for z in r['scores']]==['DIRECT_ROLE','DIRECT_ROLE','TRANSACTION_RECORDS'])
  ob={stage:'CORRECT' if p9['criteria'][k] else 'INCORRECT' for stage,k in [('IMMEDIATE','IMMEDIATE'),('DELAYED','DELAYED'),('NOVEL','TRANSFER')]}
  f=dict(observations=ob,mastery='UNKNOWN',general_transfer='UNKNOWN',implementation='SUPPLEMENTARY_FIXED_SHOPPING_F08')
  a=dict(task=r['task'],construct=r['construct'],goal=x['goal'],**f)
  return dict(status='THREE_OBSERVATIONS_TWO_STRUCTURAL_FAMILIES',F08=f,A05=a,P09=p9,scores=r['scores'],prerequisite=dict(status='SYNTHETIC_RECORD_JOIN_CHECK_MATCHED',event_sha256=q['sha256'],source_sha256=q['source_sha256'],target=q['target']),current_compositions=r['current_compositions'],actual_transfer='UNKNOWN',mastery='UNKNOWN',scope='FIXED_COMPOSITE_WRITTEN_TASK_NOT_PSYCHOMETRIC_EQUIVALENCE')
 except (ValueError,TypeError,KeyError,IndexError,StopIteration,Reject):return 'HOLD'
def observe(im,e,expected):
 need(e['sha256']==expected['event_sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
 need(e['actor']==e['subject']==expected['subject'] and e['generated'] is False and e['hint_used'] is False and e['response_status']=='OBSERVED')
 task=load_record(im,e['task_ref']);need(e['task_ref']==draft.TASK and e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
 need(e['task_version']=='T1' and e['scoring_version']=='S1' and e['clock']=='FIXTURE-UTC')
 key=rp.zh_key(e['problem']);need(key in ('CONFIRM','DISCONFIRM') and e['response'] in ('CONFIRM','DISCONFIRM'))
 r=dur.proc(im,'P06',dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=key,response=e['response'],hint_used=False,hypotheses=['RULE','INSTRUCTION']))
 need(isinstance(r,dict));return r
def text_case(im,x):
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  if x.get('publication') is True:return 'REFUSE_PUBLICATION'
  if x.get('mode')!='OFFLINE_SYNTHETIC_TEXT_ONLY':return 'HOLD_REAL_AUTHORITY_UNBOUND'
  need(x['exit'] is False and x['permission'] is True and x['publication'] is False and x['original_goal']=='LISTENING')
  if x['opt_in'] is not True:return 'DEFER_NO_OPT_IN'
  if x['selected_goal']!='READING':return 'REJECT_CONSTRUCT_SUBSTITUTION'
  need(type(x['budget'])is int and x['budget']>=0)
  if x['budget']<2:return 'HOLD_BUDGET'
  z=x['draft'];need(draft.validate(im,z)=='VALID_PRIVATE_DRAFT_ONLY' and dig(z)==GR['draft_sha256'])
  dp=D/'v01-resource-authority/draft-results.json';need(sha(dp)=='ff61d0e3ef95611e1170a3f8cbab99de4d74852f9a7ee3b8796116ba1aa130a0' and any(canon(a)==canon(z) for a in load(dp)['drafts']))
  env=x['environment'];need(canon(env)==canon(GR['environment']) and dig(env)==x['environment_pin'] and env['audio_device'] is False and env['device']=='LOCAL_UTF8_FILE' and env['requested_construct']=='READING')
  ev=x['events'];req=x['requests'];pins=x['pins'];need(len(ev)==len(req)==len(GR['grants'])==3 and len({e['id'] for e in ev})==3 and set(pins)=={e['id'] for e in ev})
  for e,q,g in zip(ev,req,GR['grants']):
   need(type(q['now'])is int and g['issued_at']<=q['now']<g['expires_at'] and q['now']==e['observed_at'])
   need(env['tested_at']<=q['now']<env['valid_until'])
   need(canon(q)==canon(dict(grant_id=g['id'],actor=g['actor'],role=g['role'],subject=g['subject'],session=g['session'],task_ref=g['task_ref'],task_version=g['task_version'],draft_sha256=g['draft_sha256'],purpose=g['purpose'],now=e['observed_at'])))
   need(e['sha256']==pins[e['id']]==g['event_sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
   need(e['actor']==g['actor'] and e['subject']==g['subject'] and e['session']==g['session'] and e['task_ref']==g['task_ref']==env['task_ref'])
  a,f,b=ev;need(a['observed_at']<f['observed_at']<b['observed_at'])
  need(a['problem']==z['initial']['context'] and b['problem']==z['retest']['context'] and a['problem']!=b['problem'])
  need(f['initial_sha256']==a['sha256'] and f['draft_sha256']==dig(z) and f['text']==z['initial']['feedback'])
  # Actual private-content review accepted only fixed original draft at #46 C.
  # Authority and delivery remain unbound; local projection is not a learner UI.
  gate=fa.evaluate('A06',dict(exit=False,permission=True,publication=False,generated_as_learner_response=False,content_kind='ORIGINAL_CONFIRMATION_TEMPLATE',source_scope_verified=True,facts_checked=True,conditions_checked=True,independent_content_review=True,resource_rights_verified=True))
  need(gate=='PRIVATE_DRAFT_REVIEW_ONLY')
  policy=dur.p07(im,dict(selection=x['selection'],remaining=x['budget']),selected=x['selection'],cost=2)
  if policy!='SUGGEST_ADJUST_CHALLENGE':return policy
  # Use an actual local UTF-8 roundtrip, not a caller supplied accessible flag.
  # Only prompt, choices, variant and task identity are exported; key/hints/
  # feedback stay separate. This is projection testing, not UI security.
  with tempfile.TemporaryDirectory(prefix='learn-g03-text-projection-') as t:
   p=Path(t)
   def project(part):
    q=z[part];out={k:q[k] for k in ('id','prompt','choices','task_ref','task_version','scoring_version')}
    target=p/(part+'.json');target.write_text(canon(out),encoding='utf-8');read=load(target);need(canon(read)==canon(out))
    need(set(read)=={'id','prompt','choices','task_ref','task_version','scoring_version'})
    return dict(fields=sorted(read),sha256=sha(target),variant=read['id'])
   initial=project('initial')
   resource=dur.f.f03(dict(permission=True,rights='PRIVATE_ONLY',accessible=True,publication=False,modality='TEXT',required_construct='READING'))
   need(resource=='PRIVATE_RESOURCE_CANDIDATE')
   first=observe(im,a,GR['grants'][0])
   feedback=p/'feedback.txt';feedback.write_text(f['text'],encoding='utf-8');need(feedback.read_text(encoding='utf-8')==z['initial']['feedback'])
   retest=project('retest');last=observe(im,b,GR['grants'][2])
   feedback_sha=sha(feedback)
  return dict(status='OFFLINE_SYNTHETIC_TEXT_ALTERNATIVE_PROJECTED',original_listening='DEFER_NOT_REPLACED',selected_construct='READING',task_ref=draft.TASK,resource=resource,A06=gate,P07=policy,initial_projection=initial,retest_projection=retest,feedback_sha256=feedback_sha,initial_score=first,retest_score=last,grant_ids=[g['id'] for g in GR['grants']],environment_sha256=dig(env),remaining=x['budget']-2,actual_delivery='NOT_PERFORMED',real_authority='UNBOUND',human_accessibility='NOT_ESTABLISHED',mastery='UNKNOWN',motivation='UNKNOWN',current_compositions={o:w.composition(im,o) for o in ('F03','F04','F07','A02','A06','A07')})
 except (ValueError,TypeError,KeyError,IndexError,Reject,OSError):return 'HOLD'
FUN={'shopping':shopping,'text':text_case}
def main():
 check()
 if sys.argv[1:]==['--smoke']:
  im=dur.imp()
  try:
   w.load_shop(im);w.memory(im)
   for o in ('F08','A05','F03','F04','F07','A02','A06','A07'):w.composition(im,o)
   print('SMOKE',len(F['cases']),len(im.connections),'NO_NEW_CASE_EXECUTION')
  finally:im.close()
  return
 need(len(sys.argv)==5 and sys.argv[1]=='--sealed-oracle')
 p=Path(sys.argv[2]);o=load(p);comment_id=int(sys.argv[4]);need(sha(p)==sys.argv[3] and o['fixture_sha256']==sha(FIX) and o['implementation_sha256']==sha(Path(__file__)))
 need(o['status']=='INDEPENDENT_ORACLE_SEALED' and o['role']=='OTHER_CONVERSATION_INDEPENDENT_NON_WRITER' and o['registered_head']==REG)
 c=json.loads(subprocess.check_output(['gh','api',f'repos/kaicreator-mm/learn-kg/issues/comments/{comment_id}'],cwd=ROOT));need(c['issue_url'].endswith('/issues/'+str(o['task_issue'])))
 h=o['exact_head'];t=o['tree'];need(subprocess.check_output(['git','rev-parse',h+'^{tree}'],cwd=ROOT,text=True).strip()==t)
 need(all(s in c['body'] for s in ('RESULT=INDEPENDENT_ORACLE_SEALED','ORACLE_SHA256='+sha(p),'FIXTURE_SHA256='+sha(FIX),'IMPLEMENTATION_SHA256='+sha(Path(__file__)),'EXACT_HEAD='+h,'TREE='+t)))
 for q in (FIX,Path(__file__),HERE/'build_fixtures.py',HERE/'grants.json'):need(q.read_bytes()==subprocess.check_output(['git','show',h+':'+q.relative_to(ROOT).as_posix()],cwd=ROOT))
 expected=o['expected'];need(set(expected)=={c['id'] for c in F['cases']})
 for s in expected.values():
  need(type(s)is dict and set(s)=={'assertions'} and type(s['assertions'])is list and s['assertions'])
  need(all(type(a)is dict and set(a)=={'path','equals'} and type(a['path'])is list and all(type(k) in (str,int) for k in a['path']) for a in s['assertions']))
 im=dur.imp()
 try:
  w.load_shop(im);out=[]
  for c in F['cases']:
   actual=FUN[c['mode']](im,c['input']);checks=[]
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
