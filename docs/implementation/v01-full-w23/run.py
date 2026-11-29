"""W2/W3 integrated finite execution, sealed external oracle only."""
import sys,json,hashlib,copy,tempfile,subprocess,platform,importlib.util
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
w=mod('w145',D/'v01-full-w145/run.py')
ra=w.ra;dur=w.dur;shop=w.shop;rp=w.rp;fa=w.fa
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.importer import Reject
model=mod('w23_models',D/'v01-cq-model-evidence/run.py')
old=sys.modules.get('run')
try:
 sys.modules['run']=ra
 draft=mod('w23_draft',D/'v01-resource-authority/draft.py')
finally:
 if old is None:sys.modules.pop('run',None)
 else:sys.modules['run']=old
load=w.load;sha=w.sha;canon=w.canon;dig=w.dig;need=w.need
F=load(HERE/'fixtures.json');FIX=HERE/'fixtures.json'
# Exact input paths, requirement routes and receipt check shared with W145.
def receipt_check():
 prev=w.F
 try:w.F=F;w.receipt_check()
 finally:w.F=prev
def cbind(im,owners):return {o:w.composition(im,o) for o in owners}
def rgate(im,x,construct='READING'):
 return ra.resource(im,dict(exit=False,permission=True,publication=False,resource_id=x['resource_id'],resource_sha256=x['resource_sha256'],modality='TEXT',required_construct=construct,environment=x['environment']),None)
def exact_event(e,pins):
 need(type(e)is dict and type(e['id'])is str and pins[e['id']]==e['sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
def admit(im,x):
 ev=x['events'];ids=x['grant_ids'];pins=x['pins']
 need(type(ev)is list and type(ids)is list and len(ev)==len(ids) and len(ev) in (1,3,6) and len({e['id'] for e in ev})==len(ev) and set(pins)=={e['id'] for e in ev})
 for e,id,stage in zip(ev,ids,ra.STAGES):
  exact_event(e,pins);need(id in ra.GRANTS)
  req=ra.request(ra.GRANTS[id],e);need(ra.authority(im,req,e,stage)=='ADMIT_EXACT_FIXTURE_EVENT_ONLY')
 return ev
def diagnosis(im,x):
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x['exit'] is False and x['permission'] is True and x['goal']=='SHOPPING_WRITTEN_TRANSACTION' and x['state_version']=='W23.S1' and type(x['budget'])is int and x['budget']>=0)
  ev=admit(im,x);first=shop.event(im,ev[0],x['pins']);need(isinstance(first,dict))
  bindings=cbind(im,('F05','F06','A03','A04'))
  if len(ev)==1:
   diag=shop.diagnose(im,first,None,None);need(isinstance(diag,dict))
   return dict(status='REQUEST_DISTINGUISHING_OBSERVATION',diagnosis=diag,initial_sha256=ev[0]['sha256'],mastery='UNKNOWN',current_compositions=bindings)
  form=shop.contrast_event(im,ev[1],x['pins'],'FORM');role=shop.contrast_event(im,ev[2],x['pins'],'ROLE')
  d=shop.diagnose(im,first,form,role);need(isinstance(d,dict))
  if d['decision'] not in ('ROLE_REVIEW','PRINTED_FORM_REVIEW'):return dict(status='REQUEST_MORE_EVIDENCE',diagnosis=d,mastery='UNKNOWN')
  # Three slots constitute one observed task; never count partial scores as mastery.
  ch=dur.f.f05(dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=canon(ev[0]['response']),task_version='T1'),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=first['score'],scoring_version='S1',denominator=3),estimate=dict(status='NOT_RUN')))
  need(isinstance(ch,dict) and ch['combined_mastery']=='NOT_INFERRED')
  res=rgate(im,x);ok=res=='PRIVATE_RESOURCE_CANDIDATE'
  options=[dict(id=i,goal=x['goal'],cost=4 if i==d['decision'] else 2,construct_preserved=i==d['decision'],accessible=ok,authorized=True) for i in ('ROLE_REVIEW','PRINTED_FORM_REVIEW')]
  reasons={o['id']:('TARGET_MISMATCH' if not o['construct_preserved'] else 'RESOURCE_NOT_ADMITTED' if not o['accessible'] else 'OVER_BUDGET' if o['cost']>x['budget'] else 'ELIGIBLE') for o in options}
  flow=load_record(im,dur.ref('P08','FlowSpec','P08.FLOW'))
  # BOUNDED refers only to the observed local contrast, not a fitted estimate.
  p=dur.p.evaluate(im,flow,dict(exit=False,budget=x['budget'],goal=x['goal'],authorized=True,estimate_status='BOUNDED',learner_selection=x['selection'],options=options),'P08',load_record)
  trace=dict(diagnosis=d,basis=[e['sha256'] for e in ev[:3]],state_version=x['state_version'],state_channels=ch,resource_disposition=res,alternatives=reasons,plan=p,mastery='UNKNOWN',current_compositions=bindings,P08_flow_sha256=dig(flow))
  if p!={'status':'CANDIDATE_SELECTED_NOT_EXECUTED','id':d['decision']} or x['selection']!=d['decision']:
   return dict(status='NO_REMEDIATION_EXECUTION',**trace)
  need(len(ev)==6)
  joined=shop.bound_chain(im,ev,x['pins'],x['budget']);need(isinstance(joined,dict) and joined['diagnosis']==d)
  return dict(status='SYNTHETIC_TARGETED_FEEDBACK_AND_RETEST',**trace,feedback_chain=joined,cost=4,remaining=x['budget']-4,actual_cause='UNKNOWN',actual_effect='UNKNOWN')
 except (ValueError,TypeError,KeyError,IndexError,Reject):return 'HOLD'
def observe_event(im,e,pin):
 exact_event(e,{e['id']:pin})
 need(e['domain']=='ZH' and e['actor']==e['subject']=='SYNTHETIC-ZH' and e['session']=='FIXTURE-ZH' and e['generated'] is False and type(e['hint_used'])is bool)
 need(e['task_version']=='T1' and e['scoring_version']=='S1' and e['clock']=='FIXTURE-UTC')
 need(type(e['observed_at'])is int and type(e['recorded_at'])is int and 0<e['observed_at']<=e['recorded_at'])
 task=load_record(im,e['task_ref']);need(e['task_ref']==draft.TASK and e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
 for rr in task['object_refs']+task['observation_refs']+task['claim_refs']+[task['construct_ref']]:load_record(im,rr)
 key=rp.zh_key(e['problem']);need(key is not None)
 if e['response_status']=='MISSING':need(e['response'] is None)
 else:need(e['response_status']=='OBSERVED' and e['response'] in ('CONFIRM','DISCONFIRM'))
 inp=dict(task_version=e['task_version'],observed_task_version=e['task_version'],scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status=e['response_status'],key=key,response=e['response'],hint_used=e['hint_used'],hypotheses=['RULE','INSTRUCTION'])
 r=dur.proc(im,'P06',inp);need(isinstance(r,dict))
 return key,r
def observation(im,x):
 try:
  if x['exit'] is True:return 'STOP'
  if x['permission'] is False:return 'REFUSE'
  need(x['exit'] is False and x['permission'] is True)
  e=x['event'];key,p=observe_event(im,e,x['event_pin']);score=p['score']
  start=x['started_at'];need(start is None if score is None else type(start)is int and 0<=start<=e['observed_at'])
  sr=x['self_report']
  if sr is not None:need(sr['event_id']==e['id'] and sr['actor']==e['subject'] and type(sr['value'])is str and bool(sr['value']))
  used={};models={}
  # Same observed task result is the only input to conditional BKT; no caller
  # supplied correctness, hint or construct flags used to drive the update.
  eligibility=score is not None and e['hint_used'] is False
  bkt='NOT_ESTIMATED';hlr='NOT_ESTIMATED'
  if eligibility:
   q=dict(x['model'],correct=score==1,independent=True,construct_match=True)
   bkt=model.evaluate(im,'bkt',q,used,models)
   ref=x['recall_reference_at'];lag=x['recall_lag_days']
   need(type(ref)is int and type(lag)is int and lag>=0 and e['observed_at']-ref==lag*86400)
   h=dict(x['retention_model'],lag=lag)
   hlr=model.evaluate(im,'hlr',h,used,models)
  inp=dict(expected_scoring_version='S1',response=dict(status='MISSING') if score is None else dict(status='OBSERVED',value=e['response'],task_version=e['task_version']),self_report=dict(status='MISSING') if sr is None else dict(status='OBSERVED',value=sr['value'],respondent='LEARNER'),score=dict(status='MISSING') if score is None else dict(status='OBSERVED',value=score,scoring_version=e['scoring_version'],denominator=1),estimate=dict(status='NOT_RUN'))
  ch=dur.f.f05(inp);need(isinstance(ch,dict) and ch['combined_mastery']=='NOT_INFERRED')
  # The conditional math outputs are kept separate; F05 observed learner
  # estimate remains NOT_ESTIMATED because no model fitting is established.
  return dict(status='OBSERVATION_AND_CONDITIONAL_MODEL_SEPARATE',event_sha256=e['sha256'],derived_key=key,P06=p,channels=ch,elapsed=None if start is None else e['observed_at']-start,clock=e['clock'],observed_at=e['observed_at'],task_version=e['task_version'],scoring_version=e['scoring_version'],self_report=sr,conditional_bkt=bkt,conditional_hlr=hlr,model_bindings=models,claim_bindings=used,mastery='UNKNOWN',model_fit='NOT_ESTABLISHED',current_compositions=cbind(im,('A03','F05','F06')))
 except (ValueError,TypeError,KeyError,IndexError,Reject):return 'HOLD'
def study(im,x):
 try:
  mode=x['model_mode'];need(mode in ('ctt','research'));used={};models={}
  v=model.evaluate(im,mode,x['design'],used,models)
  if not isinstance(v,dict):return v
  ref=None
  if mode=='ctt':
   cat,ep=w.subject_catalog();sim=rp.SubjectImporter(ROOT,mode='research',catalog=cat,extension=ep)
   try:
    sim.run(rp.MATH_KEY);r=rp.ref(rp.MATH_KEY,'M01','TaskSpec','M01.TASK.COMPARE');t=load_record(sim,r)
    ob=load_record(sim,t['observation_refs'][0]);need(ob['construct_ref']==t['construct_ref'])
    ref=dict(task=r,construct=t['construct_ref'],observation=t['observation_refs'][0],rubric=t['scoring_spec'])
    w.memory(sim)
   finally:sim.close()
  return dict(status='CONDITIONAL_RESEARCH_INTERPRETATION_ONLY',design_sha256=dig(x['design']),task_binding=ref,result=v,claims=used,models=models,current_compositions=cbind(im,('A08','E01')),actual_causal_effect='UNKNOWN',actual_bias_or_ability='UNKNOWN')
 except (ValueError,KeyError,TypeError,Reject):return 'HOLD'
def admission(im,x):
 try:
  if x['execution_mode']!='EXACT_SYNTHETIC_REPLAY':return 'HOLD_REAL_AUTHORITY_UNBOUND'
  if x['supervision_required'] is not True or x['supervisor_grant_id']!='FIXTURE-FEEDBACK':return 'HOLD_REQUIRED_SUPERVISION'
  ev=admit(im,x);need(len(ev)==6 and ev[3]['actor']=='SYNTHETIC-FACILITATOR')
  need(rgate(im,x)=='PRIVATE_RESOURCE_CANDIDATE')
  q=[ra.request(ra.GRANTS[id],e) for id,e in zip(x['grant_ids'],ev)]
  r=ra.chain(im,ev,q,x['budget']);need(isinstance(r,dict))
  return dict(status='EXACT_SUPERVISED_SYNTHETIC_REPLAY_ONLY',task_grants=x['grant_ids'],supervisor_event=ev[3]['sha256'],chain=r,real_authority='UNBOUND',current_compositions=cbind(im,('F04','F07','A02','A07')))
 except (ValueError,KeyError,TypeError,Reject):return 'HOLD'
def resource(im,x):
 # No external fetch in sealed replay; #47 exact media files only.
 directory=Path('/tmp/learn-v01-resource-audio')
 v=ra.resource(im,x,directory)
 return dict(status=v,actual_audio_delivery='NOT_PERFORMED',phonetic_review='NOT_ESTABLISHED',rights='HOLD',current_compositions=cbind(im,('F03','A06')))
def retention(im,x):
 try:
  ev=x['events'];pins=x['pins'];need(type(ev)is list and len(ev) in (1,3) and len({e['id'] for e in ev})==len(ev) and set(pins)=={e['id'] for e in ev})
  scores=[]
  for e in ev:
   key,r=observe_event(im,e,pins[e['id']]);need(r['category']=='INDEPENDENT_TASK_ONLY');scores.append(dict(event_sha256=e['sha256'],key=key,score=r['score'],observed_at=e['observed_at'],phase=e['phase']))
  need(ev[0]['phase']=='IMMEDIATE')
  delay=None
  if len(ev)==3:
   need([e['phase'] for e in ev]==['IMMEDIATE','DELAYED','VARIANT'])
   need(len({canon(e['problem']) for e in ev})==3 and ev[0]['observed_at']<ev[1]['observed_at']<ev[2]['observed_at'])
   delay=ev[1]['observed_at']-ev[0]['observed_at'];need(delay>=86400)
  # The current F08/A05 companions consume the verified immediate/delayed
  # observation subset. A same-template variant never supplies the NOVEL flag.
  fr=[dict(phase=z['phase'],task_instance=e['id'],time=z['observed_at'],template='H06.CONFIRM.TASK',outcome='CORRECT' if z['score']==1 else 'INCORRECT',independent=True,construct_match=True,conditions_verified=True) for z,e in zip(scores[:2],ev[:2])]
  ret=dict(exit=False,permission=True,events=fr)
  gg=dict(exit=False,permission=True,goal='CONFIRMATION',task='H06.CONFIRM.TASK',target_explicit=True,conditions_verified=True)
  f8=fa.evaluate('F08',ret);a5=fa.evaluate('A05',dict(exit=False,permission=True,goal=gg,retention=ret))
  need(isinstance(f8,dict) and isinstance(a5,dict) and f8['observations']['NOVEL']=='UNKNOWN')
  # P09's full three-stage transfer gate may not be satisfied by this subset.
  pp=[]
  for e,z in zip(ev,scores):
   pp.append(dict(stage='TRANSFER' if e['phase']=='VARIANT' else e['phase'],id=e['id'],learner_identity=dict(kind='LEARNER_SUBJECT',subject_id=e['subject'],identity_version='V1'),time_basis='UTC_EPOCH_SECONDS',time_unit='SECOND',recording_time_basis='UTC_EPOCH_SECONDS',recording_time_unit='SECOND',clock_source_id=e['clock'],recording_clock_source_id=e['clock'],observed_at=e['observed_at'],recorded_at=e['recorded_at'],goal='CONFIRMATION',scoring_version=e['scoring_version'],independent=True,construct_match=True,scoring_version_match=True,family=e['family'],criteria_met=z['score']==1,dimension='STRUCTURAL_CHANGE' if e['phase']=='VARIANT' else None,new_task_family=False,transfer_dimension_declared=False))
  p9=dur.proc(im,'P09',dict(goal='CONFIRMATION',scoring_version='S1',trained_family='TRAINED_FIXTURE',transfer_dimension='STRUCTURAL_CHANGE',observations=pp))
  need(p9=='HOLD')
  return dict(status='SYNTHETIC_TASK_OBSERVATIONS_ONLY',observations=scores,delay_seconds=delay,immediate=scores[0]['score'],delayed=scores[1]['score'] if delay is not None else 'UNKNOWN',variant=scores[2]['score'] if delay is not None else 'UNKNOWN',F08=f8,A05=a5,P09=p9,structural_transfer='UNKNOWN',mastery='UNKNOWN',current_compositions=cbind(im,('F08','A05')))
 except (ValueError,TypeError,KeyError,IndexError,Reject):return 'HOLD'
def draft_case(im,x):
 try:
  if x['exit'] is True:return 'STOP'
  if x['permission'] is False:return 'REFUSE'
  need(x['exit'] is False and x['permission'] is True)
  z=x['draft'];need(draft.validate(im,z)=='VALID_PRIVATE_DRAFT_ONLY')
  # #46 C content review exact scope; immutable original draft must be in reviewed report.
  p=D/'v01-resource-authority/draft-results.json';need(sha(p)=='ff61d0e3ef95611e1170a3f8cbab99de4d74852f9a7ee3b8796116ba1aa130a0')
  need(any(canon(v)==canon(z) for v in load(p)['drafts']))
  # This remains a local private draft fixture, not actual production authorization.
  gate=fa.evaluate('A06',dict(exit=False,permission=True,publication=False,generated_as_learner_response=False,content_kind='ORIGINAL_CONFIRMATION_TEMPLATE',source_scope_verified=True,facts_checked=True,conditions_checked=True,independent_content_review=False,resource_rights_verified=True))
  need(gate=='HOLD')
  a,f,b=x['events'];pins=x['pins'];need(len({e['id'] for e in (a,f,b)})==3 and set(pins)=={e['id'] for e in (a,f,b)})
  for e in (a,f,b):exact_event(e,pins)
  need(a['problem']==z['initial']['context'] and b['problem']==z['retest']['context'] and a['problem']!=b['problem'])
  need(f['actor']=='SYNTHETIC-FACILITATOR' and f['session']==a['session']==b['session'] and f['subject']==a['subject']==b['subject'] and f['task_ref']==a['task_ref']==b['task_ref'])
  need(f['initial_sha256']==a['sha256'] and f['draft_sha256']==dig(z) and f['text']==z['initial']['feedback'] and a['observed_at']<f['observed_at']<b['observed_at'])
  ka,sa=observe_event(im,a,pins[a['id']]);kb,sb=observe_event(im,b,pins[b['id']]);need(sa['category']=='ERROR' and sb['category']=='INDEPENDENT_TASK_ONLY')
  need(ka==z['initial']['private_answer_key'] and kb==z['retest']['private_answer_key'])
  return dict(status='REVIEWED_PRIVATE_DRAFT_OFFLINE_SYNTHETIC_FEEDBACK_RETEST',gate=gate,initial=sa,retest=sb,initial_sha256=a['sha256'],feedback_sha256=f['sha256'],retest_sha256=b['sha256'],draft_sha256=dig(z),actual_delivery='NOT_PERFORMED',mastery='UNKNOWN',structural_transfer='UNKNOWN',current_compositions=cbind(im,('A06','F03','F06')))
 except (ValueError,KeyError,TypeError,IndexError,Reject):return 'HOLD'
def session(im,x):
 try:
  need(x['contract_sha256']==dur.C_HASH and x['environment']=='LOCAL_UTF8_FIXTURE')
  need(rgate(im,dict(resource_id='SHOP_TEXT',resource_sha256=x['resource_sha256'],environment=x['environment']))=='PRIVATE_RESOURCE_CANDIDATE')
  seq=x['commands'];need(type(seq)is list and 0<len(seq)<=16 and all(type(id)is str and id in dur.CONTRACT['commands'] for id in seq))
  with tempfile.TemporaryDirectory(prefix='learn-w23-session-') as t:
   d=Path(t);s=dur.initial();rows=[]
   for id in seq:
    before=copy.deepcopy(s);cmd=dur.CONTRACT['commands'][id]
    if x['forced_choice'] is True and id=='C1':cmd=dict(op='CHOOSE',selection='FORCED_STREAK')
    crash='before' if id==x['interrupt_before'] else 'after' if id==x['interrupt_after'] else None
    v=dur.transition(im,d,id,cmd,dig(s),crash)
    s=dur.read_state(im,d)
    rows.append(dict(command=id,status=v,phase=s['phase'],remaining=s['remaining'],observation_count=len(s['observations'])))
    if crash=='before':
     need(s==before)
     v=dur.transition(im,d,id,cmd,dig(s));s=dur.read_state(im,d)
     rows.append(dict(command=id,status=v,phase=s['phase'],remaining=s['remaining'],observation_count=len(s['observations'])))
    if crash=='after':
     reloaded=json.loads(subprocess.check_output([sys.executable,str(D/'v01-durable-cq/run.py'),'--read-restarted',str(d)],text=True))
     need(canon(reloaded)==canon(s))
     rows.append(dict(command='FRESH_PROCESS_READ',status='EXACT_STATE_RECONSTRUCTED',phase=s['phase'],remaining=s['remaining'],observation_count=len(s['observations'])))
   return dict(status='SYNTHETIC_VOLUNTARY_SESSION_ONLY',transitions=rows,phase=s['phase'],remaining=s['remaining'],observation_count=len(s['observations']),progress=s['progress'],mastery='UNKNOWN',motivation='UNKNOWN',actual_authority='UNBOUND',current_compositions=cbind(im,('A04','A07','F05','F07')))
 except (ValueError,KeyError,TypeError,IndexError,Reject):return 'HOLD'
FUN={'diagnosis':diagnosis,'observation':observation,'study':study,'admission':admission,'resource':resource,'retention':retention,'draft':draft_case,'session':session}
def smoke():
 receipt_check();need(len(F['requirements'])==18 and len(F['cases'])==54)
 need(all(c['mode'] in FUN and c['input_sha256']==dig(c['input']) for c in F['cases']))
 need(len({c['id'] for c in F['cases']})==54)
 im=dur.imp()
 try:
  w.load_shop(im);w.memory(im)
  for o in ('F03','F04','F05','F06','F07','F08','A02','A03','A04','A05','A06','A07','A08','E01'):w.composition(im,o)
  print('SMOKE_INPUT_PINS_OK',len(F['cases']),len(im.connections),'FULL_REPLAY_NOT_RUN')
 finally:im.close()
def main():
 if sys.argv[1:]==['--smoke']:smoke();return
 need(len(sys.argv)==5 and sys.argv[1]=='--sealed-oracle')
 path=Path(sys.argv[2]).resolve();o=load(path);comment_id=int(sys.argv[4])
 need(sha(path)==sys.argv[3] and o['fixture_sha256']==sha(FIX) and o['implementation_sha256']==sha(Path(__file__)))
 need(o['status']=='INDEPENDENT_ORACLE_SEALED' and o['role']=='OTHER_CONVERSATION_INDEPENDENT_NON_WRITER' and o['registered_head']==F['registered_head'])
 comment=json.loads(subprocess.check_output(['gh','api',f'repos/kaicreator-mm/learn-kg/issues/comments/{comment_id}'],cwd=ROOT))
 need(comment['issue_url']==f'https://api.github.com/repos/kaicreator-mm/learn-kg/issues/{o["task_issue"]}')
 body=comment['body'];head=o['exact_head'];tree=o['tree']
 need(all(v in body for v in ('RESULT=INDEPENDENT_ORACLE_SEALED','ORACLE_SHA256='+sha(path),'FIXTURE_SHA256='+sha(FIX),'IMPLEMENTATION_SHA256='+sha(Path(__file__)),'EXACT_HEAD='+head,'TREE='+tree)))
 need(subprocess.check_output(['git','rev-parse',head+'^{tree}'],cwd=ROOT).decode().strip()==tree)
 for p in (FIX,Path(__file__),HERE/'build_fixtures.py'):need(p.read_bytes()==subprocess.check_output(['git','show',head+':'+p.relative_to(ROOT).as_posix()],cwd=ROOT))
 expected=o['expected'];need(set(expected)=={c['id'] for c in F['cases']})
 for s in expected.values():need(type(s)is dict and set(s)=={'assertions'} and type(s['assertions'])is list and s['assertions'] and all(type(a)is dict and set(a)=={'path','equals'} and type(a['path'])is list and all(type(k) in (str,int) for k in a['path']) for a in s['assertions']))
 receipt_check();im=dur.imp()
 try:
  w.load_shop(im);rows=[]
  for c in F['cases']:
   actual=FUN[c['mode']](im,c['input']);checks=[]
   for a in expected[c['id']]['assertions']:
    try:
     v=actual
     for k in a['path']:v=v[k]
     ok=canon(v)==canon(a['equals'])
    except (KeyError,TypeError,IndexError):v=None;ok=False
    checks.append(dict(path=a['path'],expected=a['equals'],actual=v,pass_=ok))
   rows.append(dict(id=c['id'],cq=c['cq'],input_sha256=c['input_sha256'],actual=actual,checks=checks,passed=all(z['pass_'] for z in checks)))
  w.memory(im)
 finally:im.close()
 out=dict(status='SCOPED_REPLAY_PENDING_ACCEPTANCE',fixture_sha256=sha(FIX),oracle_sha256=sha(path),implementation_sha256=sha(Path(__file__)),oracle_review_comment=comment_id,reviewed_head=head,reviewed_tree=tree,registered_head=F['registered_head'],blocked_positive_routes=F['blocked_positive_routes'],cases=rows,passed=sum(c['passed'] for c in rows),total=len(rows),environment=dict(python=platform.python_version(),system=platform.system()),full_V01='NOT_GRANTED')
 print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
 if out['passed']!=out['total']:sys.exit(2)
if __name__=='__main__':main()
