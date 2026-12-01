"""Actual finite common workflow consumption of the approved local task identities.
One HSK source/dictionary context, one local package import, actual scripted endpoint.
Not a general Workflow engine, actual human assessment, or active product consumer.
"""
import argparse,hashlib,json,subprocess,sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;R=H.parents[2]
from lexical import LexicalCandidates
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def module(name,p,h):
 need(sha(p.read_bytes())==h,'PIN:'+p.name)
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def gate(x):
 if x.get('exit') is True:return 'STOP'
 if x.get('consent') is not True:return 'REFUSE'
 if x.get('subject')!='HSK' or x.get('mode')!='SCRIPTED_RESEARCH_ONLY':return 'HOLD_SCOPE'
 if type(x.get('budget')) is not int or x['budget']<32:return 'DEFER_BUDGET'
 return 'ADMIT'
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--dictionary',type=Path,required=True);p.add_argument('--review108',type=Path,required=True);p.add_argument('--review109',type=Path,required=True);a=p.parse_args()
 r109=json.loads(a.review109.read_text());need(r109['id']==7302713591 and sha(r109['body'].encode())=='a24e67e34f593f10bc55fcd43ebb48c22db98a59c686a44d141f9944d6d2b2dc' and 'SOURCE_VIEW_ADOPTION=AUTHORIZED_EXACT_PINNED_LOCAL_RESEARCH_CONSUMER_ONLY' in r109['body'],'109_AUTHORITY')
 ad=module('reviewed_adoption',D/'g03-hsk-source-consumption/adopt.py','40987774b4e0b1a78c42627084899ac04ba43638b61483f8c52c393028be0d4c')
 r108=json.loads(a.review108.read_text());need(r108['id']==ad.REVIEW_ID and sha(r108['body'].encode())==ad.REVIEW_SHA and 'EXACT_BINDING_ADOPTION=AUTHORIZED_CONDITIONAL_EXTERNALLY_PINNED_RESEARCH_CONSUMER_ONLY' in r108['body'],'108_AUTHORITY')
 for path,h in ad.FILES.items():need(sha((R/path).read_bytes())==h,'PROVENANCE_PIN')
 rows=ad.trusted_manifest((ad.B/'bindings.json').read_bytes())
 need(sha((D/'f-composition-preparation/semantic_checks.py').read_bytes())=='63cf12ae1d3d8e4ef00e741e0eb8fa9c1acaa81d3e51bad82d484727769b8b5d','F_COMP_PIN')
 F=module('reviewed_f',D/'f-a-batch/semantic_rules.py','08ff220ac9de0d2cbbcb899e75527a0a3bdf050555af423017ef825b113de90e')
 P=module('reviewed_p',D/'process-cumulative/semantic_checks.py',ad.FILES['docs/implementation/process-cumulative/semantic_checks.py'])
 control=dict(exit=False,consent=True,subject='HSK',mode='SCRIPTED_RESEARCH_ONLY',budget=40)
 negative=[]
 for case,patch,expect in [('exit',{'exit':True},'STOP'),('consent',{'consent':False},'REFUSE'),('budget',{'budget':31},'DEFER_BUDGET')]:
  actual=gate(control|patch);need(actual==expect,'GUARD');negative.append(dict(case=case,result=actual))
 need(gate(control)=='ADMIT','ADMISSION')
 old=ad.OLD;lesson_bytes=(old/'lesson.json').read_bytes();need(sha(lesson_bytes)=='757f946b70897957917a21a1338abf7cd21d2988ff48143c25119f9f0c5ef76d','LESSON_PIN')
 lesson=json.loads(lesson_bytes)
 # Actual local authorised source context. Do not send source raw/dictionary data or answer key to endpoint.
 lex=LexicalCandidates(a.stage,a.adapter,a.dictionary)
 try:
  lexical=lex.summary();context=[]
  for x in lesson['lexicon']:
   q=lex.context(x['word'])
   context.append(dict(original_lesson_word=x['word'],source_candidate_count=len(q['source_reference']),dictionary_gloss_candidate_count=len(q['dictionary_candidates']),selected_sense=None))
  goal_context=dict(lesson_sha256=sha(lesson_bytes),subject='HSK',goal=lesson['goal'],source_view_pin=lex.view.__class__.__module__,source_manifest=lexical['dictionary_sha256'],source_context_counts=context,meaning='NOT_ADJUDICATED',level='UNKNOWN')
  # Only aggregate counts for the public, project-authored lesson. No source IDs/literals or dictionary glosses.
  goal_context['source_view_pin']='06d82c470a15316e24c6c35d09fc1682a211b21508dca8e8e550d67a5a967bae'
  goal_context['dictionary_sha256']=goal_context.pop('source_manifest')
  goal_context['hsk_stage_sha256']='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668'
 finally:lex.close()
 lexical['connections_closed']=True
 (H/'lexical-results.json').write_text(json.dumps(lexical,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 sys.path.insert(0,str(ad.B));import binding as bound
 from tools.knowledge_import.importer import Importer,ManifestPin
 mpath='knowledge/v0.1.0/chinese-confirmation-text-v01/chinese.manifest.json';m=json.loads((R/mpath).read_text());key=(m['package_id'],m['version'])
 im=Importer(R,mode='research',catalog={key:ManifestPin(mpath,ad.FILES[mpath])})
 history=[];outputs={};seen={};remaining=control['budget']
 session='HSK-LOCAL-IDENTITY-WORKFLOW-TEST';version='0.1.0-process-candidate-4'
 responses={'INIT':'对','CHECK':'对','RETEST':'不对','DELAY':'对','NOVEL':'不对'}
 times={'INIT':1800000000,'CHECK':1800000060,'RETEST':1800000120,'DELAY':1800086520,'NOVEL':1800086580}
 def debit(event_id,cost,evidence):
  nonlocal remaining
  checkpoint=dict(session=session,version=version,remaining=remaining,seen=dict(seen))
  e=dict(id=event_id,version=version,session=session,type='OBSERVATION',cost=cost,evidence_id=dig(evidence))
  out=P.p10(dict(exit=False,authorized=True,resume_requested=True,checkpoint=checkpoint,checkpoint_sha256=P.dig(checkpoint),session=session,version=version,events=[e]))
  need(out['remaining']==remaining-cost and out['new_events']==1,'ACCOUNTING')
  remaining=out['remaining'];seen[event_id]=P.dig(e)
  return out
 def send(projection,response):
  raw=canon(projection);cp=subprocess.run([sys.executable,'-I',str(old/'capture.py'),response],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
  q=json.loads(cp.stdout);need(q['received_sha256']==sha(raw) and q['id']==projection['id'] and q['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT','CAPTURE')
  return q,sha(cp.stdout)
 try:
  ir=im.run(key);need(ir['packages'][0]['records']==54 and ir['packages'][0]['typed_refs']==103,'IMPORT')
  goal=dict(permission=True,exit=False,goal='CONFIRMATION',task='H06.CONFIRM.TASK',target_explicit=True,conditions_verified=True)
  obj=dict(permission=True,exit=False,task='H06.CONFIRM.TASK',skill='CONFIRMATION',object='H06.CONFIRM.OBJECT',object_identity_verified=True,target_match=True,basis='ACTUAL_TASK_OBJECT')
  outputs['A01']=F.evaluate('A01',dict(permission=True,exit=False,goal=goal,object=obj));need(outputs['A01']['level']=='UNKNOWN','GOAL')
  for item in lesson['items']:
   id=item['id'];b=rows[id];need(item['cost']<=remaining,'BUDGET')
   t=bound.verify_binding(im,b)
   projection=dict(id=id,modality='TEXT',prompt=t['prompt'],options=['对','不对'],task_version=b['task_version'])
   need(sha(canon(projection))==b['projection_sha256'],'PROJECTION')
   q,h=send(projection,responses[id])
   e=dict(binding_sha256=dig(b),task=b['local']['task']['ref'],construct=b['local']['construct']['ref'],observation=b['local']['observation']['ref'],task_version=b['task_version'],scoring_version=b['scoring_version'],projection_sha256=q['received_sha256'],response=q['response'])
   score=bound.score(im,b,e,q)
   need(score['local_task']==e['task'] and score['local_construct']==e['construct'] and score['local_observation']==e['observation'],'LOCAL_SCORE_ID')
   record=dict(id=id,phase=item['phase'],family=item['family'],event=e,receipt=q,stdout_sha256=h,local_score=score,at=times[id],simulated_clock=True,scripted_endpoint=True)
   record['checkpoint']=debit(id,item['cost'],record)
   history.append(record)
   if id=='INIT':
    need(score['score']==0,'INITIAL_ERROR')
    dx=dict(permission=True,exit=False,task=b['parent']['task']['ref']['stable_id'],observation='INCORRECT',independent=True,same_construct=True,conditions_verified=True,distinguished_gap=None,competing_explanations_checked=False)
    outputs['F06']=F.evaluate('F06',dx);need(outputs['F06']['decision']=='REQUEST_OBSERVATION','DIAGNOSIS')
    channels=dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=e['response'],task_version=e['task_version']),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=score['score'],scoring_version=e['scoring_version'],denominator=1),estimate=dict(status='NOT_RUN'))
    outputs['A03']=F.evaluate('A03',dict(permission=True,exit=False,diagnosis=dx,state_channels=channels,observation_channel='RESPONSE'));need(outputs['A03']['state']=='UNKNOWN','STATE')
    outputs['diagnosis_input_identity']=dict(local_task=e['task'],local_observation=e['observation'],local_score_sha256=dig(score),parent_rule=b['parent']['task']['ref'])
   if id=='CHECK':
    need(history[-1]['local_score']['score']==1,'DISCRIMINATOR')
    fp=dict(id='FEEDBACK',modality='TEXT',prompt=lesson['feedback'],options=['收到'],task_version='T1');f,fh=send(fp,'收到')
    fb=dict(type='NEUTRAL_RULE_REVIEW_NOT_CAUSAL_REMEDIATION',input_task_ids=[r['event']['task'] for r in history],actual_receipt=f,stdout_sha256=fh,no_next_answer=True)
    fb['checkpoint']=debit('FEEDBACK',4,fb);outputs['feedback']=fb
  need([r['local_score']['score'] for r in history]==[0,1,1,1,1] and remaining==8,'OUTCOMES')
  obs=[];ev=[]
  for r in history[2:]:
   e=r['event'];local=r['local_score'];b=rows[r['id']]
   need(e['construct']==history[0]['event']['construct'] and e['observation']==history[0]['event']['observation'],'LOCAL_CONSTRUCT')
   stage=r['phase'];novel=stage=='TRANSFER';sid=e['task']['stable_id']
   obs.append(dict(stage=stage,id=sid,learner_identity=dict(kind='LEARNER_SUBJECT',subject_id='SYNTHETIC-HSK',identity_version='V1'),time_basis='UTC_EPOCH_SECONDS',time_unit='SECOND',recording_time_basis='UTC_EPOCH_SECONDS',recording_time_unit='SECOND',clock_source_id='SIMULATED-UTC',recording_clock_source_id='SIMULATED-UTC',observed_at=r['at'],recorded_at=r['at'],goal='CONFIRMATION',scoring_version=e['scoring_version'],independent=True,construct_match=True,scoring_version_match=True,family=r['family'],criteria_met=local['score']==1,dimension='JOIN_RECORDS_TO_PROPOSITION' if novel else None,new_task_family=novel,transfer_dimension_declared=novel))
   ev.append(dict(phase='NOVEL' if novel else stage,task_instance=sid,time=r['at'],template=b['parent']['task']['ref']['stable_id'],outcome='CORRECT' if local['score'] else 'INCORRECT',independent=True,construct_match=True,conditions_verified=True,structural_novelty_verified=novel))
  outputs['P09']=P.p09(dict(goal='CONFIRMATION',scoring_version='S1',trained_family='DIRECT_TIME',transfer_dimension='JOIN_RECORDS_TO_PROPOSITION',observations=obs));need(outputs['P09']['computed_delay_seconds']==86400,'DELAY')
  outputs['A05']=F.evaluate('A05',dict(permission=True,exit=False,goal=goal,retention=dict(permission=True,exit=False,events=ev)));need(outputs['A05']['mastery']=='UNKNOWN','MASTERY')
  outputs['retention_input_identities']=dict(observations=obs,events=ev,local_score_sha256=[dig(r['local_score']) for r in history[2:]])
  outputs['P05']=P.p05(dict(unit='MINUTE',learner_opt_in=True,first_exposure=0,last_exposure=(times['RETEST']-times['INIT'])//60,test_time=(times['DELAY']-times['INIT'])//60,next_gap=1440,budget=remaining,cost=4,generated=True,independent=True,target_version='T1',test_version='T1',arrangement='BLOCKED',category_cue=False,choice_required=True));need(outputs['P05']['retention_gap']==1440,'REVIEW_WINDOW')
  outputs['P08']=P.p08(dict(exit=False,budget=remaining,goal='CONFIRMATION',authorized=True,estimate_status='UNKNOWN',options=[]));need(outputs['P08']=='REQUEST_OBSERVATION','NEXT')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSE')
 result=dict(status='ACTUAL_LOCAL_IDENTITY_COMMON_FINITE_WORKFLOW_CANDIDATE',source_context=goal_context,source_summary_sha256=sha((H/'lexical-results.json').read_bytes()),binding_manifest_sha256=ad.PIN,review108=ad.REVIEW_ID,review109=7302713591,control=control,negative=negative,observations=history,outputs=outputs,budget=dict(initial=40,remaining=remaining),actual_text_task_transports=5,actual_feedback_transports=1,local_graph_import=ir,connections_closed=True,workflow_mode='DIRECT_REUSE_OF_PINNED_FINITE_SEMANTIC_COMPANIONS_NOT_FULL_GRAPH_WORKFLOW_RUNTIME',P07='HISTORICAL_ADVICE_ONLY_NOT_REEXECUTED',actual_learner='NONE',real_delay=False,actual_learning_effect='NOT_ESTABLISHED',mastery='UNKNOWN',general_transfer='UNKNOWN',official_membership='UNKNOWN_HOLD',active_selection='UNCHANGED',release='HOLD')
 (H/'workflow-results.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('ACTUAL integrated local observations',len(history),'scores',[x['local_score']['score'] for x in history],'budget',remaining,'six transfers, source context local only')
if __name__=='__main__':main()
