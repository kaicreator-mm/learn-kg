"""One HSK original text learning loop; actual local byte transport, graph-bound finite policies."""
import copy,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path[:0]=[str(R),str(D/'g03-registration-activation'),str(D/'process-cumulative')]
from controller import resolve,admit
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.restricted_admission import dig
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
P=mod('core_p',D/'process-cumulative/semantic_checks.py')
F=mod('core_f',D/'f-a-batch/semantic_rules.py')
C=mod('core_channels',D/'f-composition-preparation/semantic_checks.py')
# Same reviewed candidate-4 policy entry (its build import is the process build).
policy=mod('core_policy',D/'f-a-batch/policy_entry.py')
from build import check
V='0.1.0-process-candidate-4';CH='0.1.0-chinese-cumulative-candidate-2'
def ref(o,k,id):return dict(package_id='learning-process',version=V,owner=o,kind=k,stable_id=id)
def href(k,id):return dict(package_id='chinese',version=CH,owner='H06',kind=k,stable_id=id)
def guard(q):
 if q['exit'] is True:return 'STOP'
 if q['consent'] is not True:return 'REFUSE'
 if q['subject']!='HSK':return 'UNSUPPORTED_SUBJECT'
 if q['modality']!='TEXT':return 'HOLD_CONSTRUCT_NOT_TEXT'
 if q['mode']!='SYNTHETIC_TEST_ONLY':return 'REFUSE_AUTHORITY'
 if type(q['budget']) is not int or q['budget']<0:return 'HOLD_BUDGET'
 return 'ADMIT'
control=dict(exit=False,consent=True,subject='HSK',modality='TEXT',mode='SYNTHETIC_TEST_ONLY',budget=40)
negative=[]
for patch,expected in [({'exit':True},'STOP'),({'consent':False},'REFUSE'),({'subject':'UNSUPPORTED'},'UNSUPPORTED_SUBJECT'),({'modality':'AUDIO'},'HOLD_CONSTRUCT_NOT_TEXT'),({'mode':'REAL'},'REFUSE_AUTHORITY'),({'budget':-1},'HOLD_BUDGET')]:
 actual=guard(control|patch);assert actual==expected;negative.append(dict(input=patch,actual=actual))
assert guard(control)=='ADMIT'
a,tasks,pins=resolve();dispatch=admit(a,tasks,pins,'G03')
sel=D/'g03-hsk-contract-migration/selection.json';s=load(sel);assert sha(sel)=='9b5839278014ddc85d40dfc2eb7853e10b853e57696fc82b2d08c774d60e3f72'
lesson=load(H/'lesson.json');assert lesson['subject']=='HSK' and lesson['modality']=='TEXT' and lesson['level']=='UNKNOWN'
cat={tuple(z['package']):ManifestPin(z['manifest']['path'],z['manifest']['sha256']) for z in s['catalog']}
assert all(k[0] in ('learning-core','learning-process','chinese','evidence') for k in cat)
newkey=('chinese','0.1.0-confirmation-text-candidate-1');new_manifest=R/'knowledge/v0.1.0/chinese-confirmation-text-v01/chinese.manifest.json';cat[newkey]=ManifestPin(new_manifest.relative_to(R).as_posix(),sha(new_manifest))
ep=s['extension'];foreign=[]
def audit(e,args):
 if e=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]))
  if any(x.startswith('other-subject') for x in p.parts):foreign.append(str(p));raise RuntimeError('FOREIGN_PACKAGE_OPEN')
sys.addaudithook(audit)
im=Importer(R,mode='research',catalog=cat,extension=ManifestPin(ep['path'],ep['sha256']))
outputs={};readlog={};sql=[];transports=[];observations=[];budget=control['budget'];seen={}
try:
 # Only confirmation closure (18 packages); no shopping or foreign-subject import.
 im._load(('learning-process',V),set());im._load(newkey,set())
 links={k:im._validate_refs(k) for k in im.packages}
 for k,v in links.items():im._materialize(k,v)
 assert len(im.connections)==19 and all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
 for c in im.connections.values():c.set_trace_callback(sql.append)
 # Verify every newly authored record is actually represented by the importer.
 for rr in im.packages[newkey][3].values():
  r=dict(package_id=newkey[0],version=newkey[1],owner=rr['owner'],kind=rr['kind'],stable_id=rr['stable_id'])
  fields=im.mapping['record_tables'][rr['kind']]['fields'];assert dig(load_record(im,r))==dig({k:rr[k] for k in fields})
  assert im.connections[newkey].execute('SELECT status FROM local_registry WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*newkey,rr['stable_id'],rr['kind'],rr['owner'])).fetchone()==(rr['status'],)
 def read(r):
  z=load_record(im,r);readlog[dig(r)]=dict(ref=r,sql_sha256=dig(z));return z
 def proc(o,x):
  f=read(ref(o,'FlowSpec',o+'.FLOW'));return P.evaluate(im,f,x,o,lambda im_,r:read(r))
 def comp(o,x):
  c=read(ref(o,'CompositionSpec',o+'.COMPOSITION'));assert c['effect']=='CANDIDATE_DECISION_ONLY'
  for rr in c['input_refs']+c['output_refs']+c['condition_refs']+c['claim_refs']:read(rr)
  for rr in c['condition_refs']:assert check(im,rr,dict(permission=True,exit=False)),(o,rr)
  return F.evaluate(o,x)
 # Bind current task and exact original context; no level or official norm inference.
 t=read(href('TaskSpec',lesson['task']));assert t['construct_ref']==href('SkillType',lesson['construct']) and href('ObservationSpec',lesson['observation']) in t['observation_refs']
 for rr in t['object_refs']+t['observation_refs']+t['claim_refs']+[t['construct_ref']]:read(rr)
 goal=dict(permission=True,exit=False,goal='CONFIRMATION',task=lesson['task'],target_explicit=True,conditions_verified=True)
 obj=dict(permission=True,exit=False,task=lesson['task'],skill='CONFIRMATION',object='H06.CONFIRM.OBJECT',object_identity_verified=True,target_match=True,basis='ACTUAL_TASK_OBJECT')
 outputs['A01']=comp('A01',dict(permission=True,exit=False,goal=goal,object=obj));assert outputs['A01']['level']=='UNKNOWN'
 # Candidate-4 P07 user choice is stipulated, never actual consent/authority.
 pp=dict(exit=False,declined=False,paused=False,resume_requested=False,goal_confirmed=True,authorized=True,selected='ADJUST_CHALLENGE',accessible=True,target_match=True,budget=budget,cost=0)
 outputs['P07_start']=policy.policy_eval(im,ref('P07','PolicySpec','P07.POLICY'),pp,expected_version=V);assert outputs['P07_start']=='SUGGEST_ADJUST_CHALLENGE'
 outputs['P04_start_guard']=check(im,ref('P04','ConditionSpec','P04.GUARD.START'),dict(mode_match=True,resource_ready=True));assert outputs['P04_start_guard']
 def projection(item):
  tr=dict(package_id=newkey[0],version=newkey[1],owner='H06',kind='TaskSpec',stable_id='H06.TEXT.TASK.'+item['id']);task=read(tr)
  for r in [task['construct_ref'],*task['object_refs'],*task['observation_refs'],*task['claim_refs']]:read(r)
  return dict(id=item['id'],modality='TEXT',prompt=task['prompt'],options=['对','不对'],task_version='T1')
 def debit(id,cost,evidence):
  global budget
  cp=dict(session='HSK-ORIGINAL-TEXT-TEST',version=V,remaining=budget,seen=copy.deepcopy(seen))
  ev=dict(id=id,version=V,session=cp['session'],type='OBSERVATION',cost=cost,evidence_id=evidence)
  z=proc('P10',dict(exit=False,checkpoint=cp,checkpoint_sha256=dig(cp),resume_requested=True,authorized=True,session=cp['session'],version=V,events=[ev]))
  assert z['new_events']==1 and z['remaining']==budget-cost
  budget=z['remaining'];seen[id]=dig(ev);return z
 responses={'INIT':'对','CHECK':'对','RETEST':'不对','DELAY':'对','NOVEL':'不对'};codes={'对':'CONFIRM','不对':'DISCONFIRM'}
 times={'INIT':1800000000,'CHECK':1800000060,'RETEST':1800000120,'DELAY':1800086520,'NOVEL':1800086580}
 for item in lesson['items']:
  id=item['id'];assert item['cost']<=budget
  p=projection(item);raw=canon(p);assert 'actual' not in p and 'key' not in p and 'feedback' not in p
  child=subprocess.run([sys.executable,'-I',str(H/'capture.py'),responses[id]],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=True)
  z=json.loads(child.stdout);assert z['received_sha256']==hashlib.sha256(raw).hexdigest() and z['id']==id and z['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT'
  actual_key='CONFIRM' if item['actual']==item['requested'] else 'DISCONFIRM'
  v=proc('P06',dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=actual_key,response=codes[z['response']],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
  assert isinstance(v,dict) and v['score']==int(codes[z['response']]==actual_key)
  channels=C.f05(dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=z['response'],task_version='T1'),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=v['score'],scoring_version='S1',denominator=1),estimate=dict(status='NOT_RUN')))
  assert channels['combined_mastery']=='NOT_INFERRED'
  e=dict(id=id,phase=item['phase'],at=times[id],family=item['family'],task=href('TaskSpec',lesson['task']),instance_ref=dict(package_id=newkey[0],version=newkey[1],owner='H06',kind='TaskSpec',stable_id='H06.TEXT.TASK.'+id),construct=t['construct_ref'],observation=href('ObservationSpec',lesson['observation']),projection_sha256=z['received_sha256'],response=z['response'],score=v['score'],P06=v,channels=channels,synthetic=True,hint_used=False,answer_exposed=False)
  observations.append(e);transports.append(dict(projection=p,received=z,actual_stdout_sha256=hashlib.sha256(child.stdout).hexdigest(),checkpoint=debit(id,item['cost'],dig(e))))
  if id=='INIT':
   dx=dict(exit=False,permission=True,task=lesson['task'],observation='INCORRECT',independent=True,same_construct=True,conditions_verified=True,distinguished_gap=None,competing_explanations_checked=False)
   outputs['F06']=comp('F06',dx);assert outputs['F06']['decision']=='REQUEST_OBSERVATION'
   outputs['A03']=comp('A03',dict(exit=False,permission=True,diagnosis=dx,state_channels=dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=z['response'],task_version='T1'),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=0,scoring_version='S1',denominator=1),estimate=dict(status='NOT_RUN')),observation_channel='RESPONSE'));assert outputs['A03']['state']=='UNKNOWN'
  if id=='CHECK':
   # Correct second item does not identify cause. General feedback only, not a causal diagnosis.
   fb=dict(id='FEEDBACK',text=lesson['feedback'],target='TASK_INSTRUCTION_REVIEW_NOT_DIAGNOSIS',after='CHECK',before='RETEST',next_answer_exposed=False,cost=4)
   fp=canon(dict(id='FEEDBACK',modality='TEXT',prompt=fb['text'],options=['收到'],task_version='T1'));cp=subprocess.run([sys.executable,'-I',str(H/'capture.py'),'收到'],input=fp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=True);receipt=json.loads(cp.stdout);assert receipt['received_sha256']==hashlib.sha256(fp).hexdigest() and receipt['id']=='FEEDBACK';fb['actual_transport_receipt']=receipt;outputs['feedback']=fb;outputs['feedback_checkpoint']=debit('FEEDBACK',4,dig(fb))
 assert [o['score'] for o in observations]==[0,1,1,1,1]
 # Distinct later same-family and representation-change results, clock simulated.
 obs=[];ev=[]
 for o in observations[2:]:
  stage=o['phase'];novel=stage=='TRANSFER'
  obs.append(dict(stage=stage,id=o['id'],learner_identity=dict(kind='LEARNER_SUBJECT',subject_id='SYNTHETIC-HSK',identity_version='V1'),time_basis='UTC_EPOCH_SECONDS',time_unit='SECOND',recording_time_basis='UTC_EPOCH_SECONDS',recording_time_unit='SECOND',clock_source_id='SIMULATED-UTC',recording_clock_source_id='SIMULATED-UTC',observed_at=o['at'],recorded_at=o['at'],goal='CONFIRMATION',scoring_version='S1',independent=True,construct_match=True,scoring_version_match=True,family=o['family'],criteria_met=o['score']==1,dimension='JOIN_RECORDS_TO_PROPOSITION' if novel else None,new_task_family=novel,transfer_dimension_declared=novel))
  ev.append(dict(phase='NOVEL' if novel else stage,task_instance=o['id'],time=o['at'],template=lesson['task'],outcome='CORRECT' if o['score'] else 'INCORRECT',independent=True,construct_match=True,conditions_verified=True,structural_novelty_verified=novel))
 outputs['P09']=proc('P09',dict(goal='CONFIRMATION',scoring_version='S1',trained_family='DIRECT_TIME',transfer_dimension='JOIN_RECORDS_TO_PROPOSITION',observations=obs));assert outputs['P09']['computed_delay_seconds']==86400
 ret=dict(exit=False,permission=True,events=ev)
 outputs['A05']=comp('A05',dict(exit=False,permission=True,goal=goal,retention=ret));assert outputs['A05']['mastery']=='UNKNOWN'
 outputs['P05']=proc('P05',dict(unit='MINUTE',learner_opt_in=True,first_exposure=0,last_exposure=(times['RETEST']-times['INIT'])//60,test_time=(times['DELAY']-times['INIT'])//60,next_gap=1440,budget=budget,cost=4,generated=True,independent=True,target_version='T1',test_version='T1',arrangement='BLOCKED',category_cue=False,choice_required=True));assert outputs['P05']['retention_gap']==1440
 outputs['P08']=proc('P08',dict(exit=False,budget=budget,goal='CONFIRMATION',authorized=True,estimate_status='UNKNOWN',options=[]));assert outputs['P08']=='REQUEST_OBSERVATION'
 outputs['P07_end']=policy.policy_eval(im,ref('P07','PolicySpec','P07.POLICY'),pp|dict(selected='REST',budget=budget),expected_version=V);assert outputs['P07_end']=='SUGGEST_REST'
 outputs['P04_pass_guard']=check(im,ref('P04','ConditionSpec','P04.GUARD.PASS'),dict(independent=True,task_criteria_met=observations[2]['score']==1));assert outputs['P04_pass_guard']
 # Prior unresolved research claims are metadata of historical flow refs only;
 # no calculations or decisions from their statements. No new admission.
 blocked={'K01.01.04.D4.04','K01.01.04.D4.06'}
 assert not blocked & {z['ref']['stable_id'] for z in readlog.values()}
 assert budget==8 and len(seen)==6 and not foreign
 assert sql and all(q.lstrip().upper().startswith('SELECT') for q in sql)
 result=dict(status='ACTUAL_BOUNDED_TEXT_TRANSPORT_AND_SCRIPTED_LEARNING_LOOP_CANDIDATE',dispatch=dispatch,lesson=pin(H/'lesson.json'),selection=pin(sel),actual_sql_reads=len(sql),typed_record_reads=list(readlog.values()),scope='HSK_TEXT_ONLY_ORIGINAL_CONTENT',outputs=outputs,transport=transports,observations=observations,budget=dict(initial=40,spent=32,remaining=budget),negative=negative,packages=len(im.connections),new_candidate_manifest=pin(new_manifest),new_candidate_records=len(im.packages[newkey][3]),new_candidate_typed_refs=len(links[newkey]),foreign_opens=len(foreign),persistent_sqlite=False,clock='SIMULATED_NOT_ELAPSED_REAL_TIME',actual_learner='NONE_SCRIPTED_ENDPOINT',mastery='UNKNOWN',learning_effect='NOT_ESTABLISHED',actual_transfer='UNKNOWN',source_rights='NO_EXTERNAL_RAW_REPRODUCTION_NO_OFFICIAL_MEMBERSHIP_OR_RELEASE',audio='HOLD_NOT_IMPLEMENTED',release='NOT_GRANTED')
finally:im.close()
result['connections_closed']=not im.connections
assert result['connections_closed']
save(H/'results.json',result)
print('HSK CORE',len(observations),'actual text byte transports',len(transports),'SQL',len(sql),'budget',budget,'19 packages incl original candidate; no human/real delay/audio/qualification')
