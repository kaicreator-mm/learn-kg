"""Pinned core successor research consumer and delivery preview; no new active authorization."""
import argparse,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
CORE=D/'g03-hsk-core-semantics-r2/core.json';PK=R/'knowledge/v0.1.0/chinese-core-semantics-v02';MF=PK/'chinese.manifest.json'
V='0.1.0-hsk-core-semantics-candidate-2'
REVIEW=7306291560
REVIEW_SHA='8cfb0750627647107df4e1b0ee61ee4501c8e40f22a1feacff15e07edf5d178c'
PINS={
'docs/implementation/g03-hsk-core-semantics-r2/core.json':'4ab79488983bec57bfe90356ddb1c5001c3e1b5f9751e2fb31b6b159c4591801',
'knowledge/v0.1.0/chinese-core-semantics-v02/chinese.manifest.json':'ba326242d90a63b10b08a94a2d6dde65972aaee7aa33d2c919185e6e91ea81f7',
'docs/implementation/g03-hsk-core-semantics-r2/results.json':'2d10590560e09ea267f20cda27880da4df8e5c56192fb9d310f91468d901b064',
'docs/implementation/process-cumulative/semantic_checks.py':'a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99',
'docs/implementation/f-composition-preparation/semantic_checks.py':'63cf12ae1d3d8e4ef00e741e0eb8fa9c1acaa81d3e51bad82d484727769b8b5d',
'docs/implementation/g03-hsk-core-text-loop/capture.py':'cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c',
'tools/knowledge_import/importer.py':'3375388b3e3eef3b7ede1c25ac25a85851a4d1ef9644fe959331d4c7fe1f9110',
'docs/implementation/db01/canonical.schema.json':'909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd',
'docs/implementation/db01/mapping-contract.json':'f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a',
'docs/implementation/if01/interface-contract.json':'2fe5d0e90f83ac81848dbbc43151a844ac15b62a2f7eff87559a7c18ad376131',
'docs/implementation/g03-hsk-local-binding/audio-task.json':'0edbce78bbbcad552fbd26a9416bc46a8e0ccdd1195efe548d86b678c39878cf',
'docs/implementation/g03-hsk-core-text-loop/audio-reference/sources.json':'b69915bcaba448c5df71c0d7c37a9084ceb29f9f2db2170780e6d0333f8a8197',
'docs/implementation/g03-hsk-core-text-loop/audio-reference/mai3.ogg':'6dc2c909aee683407e02670c0b4501fa98498f2937a80b2563a16cfb846b7427',
'docs/implementation/g03-hsk-core-text-loop/audio-reference/mai4.ogg':'0a26c57a310f8b4c34ba9a3a280dd71e849bd09b365cc0fa19bbf3f9dcc0f8b3'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p.read_bytes()))
def save(name,x):(H/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('--review112',type=Path,required=True);a=p.parse_args()
 r=read(a.review112);need(r['id']==REVIEW and sha(r['body'].encode())==REVIEW_SHA and 'VERDICT=ACCEPT_SCOPED_EXACT_SUCCESSOR_TEACHING_AND_REFERENCE_RESEARCH' in r['body'] and 'TEXT_TASK_HELD=0/72' in r['body'],'REVIEW')
 for path,h in PINS.items():need(sha((R/path).read_bytes())==h,'PIN:'+path)
 m=read(MF);need(m['version']==V and m['rights']=='HOLD' and m['status']=='CANDIDATE' and not m['qualification_receipt_refs'],'PACKAGE_SCOPE')
 core=read(CORE);old=read(D/'g03-hsk-core-semantics-r2/results.json');held=set(old['held_task_ids']);need(len(held)==9,'T2_SCOPE')
 P=module('finite_process',D/'process-cumulative/semantic_checks.py');F=module('finite_channels',D/'f-composition-preparation/semantic_checks.py')
 cap=D/'g03-hsk-core-text-loop/capture.py'
 sys.path.insert(0,str(R));from tools.knowledge_import.importer import Importer,ManifestPin,parse
 key=('chinese',V);im=Importer(R,mode='research',catalog={key:ManifestPin(MF.relative_to(R).as_posix(),PINS[MF.relative_to(R).as_posix()])})
 def sql(ref):
  need((ref['package_id'],ref['version'])==key,'TYPED_PACKAGE')
  mapping=im.mapping['record_tables'][ref['kind']];fields=list(mapping['fields'])
  v=im.connections[key].execute('SELECT '+','.join('"'+k+'"' for k in fields)+' FROM "'+mapping['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*key,ref['stable_id'],ref['kind'],ref['owner'])).fetchone()
  need(v is not None,'SQL_ID');return {k:parse(x.encode()) if mapping['fields'][k]['encoding']=='CANONICAL_JSON' else x for k,x in zip(fields,v)}
 def ref(kind,owner,id):return dict(package_id=key[0],version=key[1],kind=kind,owner=owner,stable_id=id)
 entries={}
 history=[];remaining=24;seen={};transport_count=0
 try:
  ir=im.run(key);need(ir['packages'][0]['records']==531 and ir['packages'][0]['typed_refs']==1464,'IMPORT')
  for g in core['constructions']:
   for k in ('READ','CLOZE'):
    id='H06.CORE.'+g['id']+'.'+k;tref=ref('TaskSpec','H06',id);t=sql(tref);obj=t['object_refs'][0];ob=sql(obj);obs=t['observation_refs'][0];need(sql(obs)['construct_ref']==t['construct_ref'],'OBS')
    gr=ref('Construction','H04','H04.CORE.'+g['id']);need(gr in ob['target_refs'],'GOAL')
    ptext=g['example']+'\n'+g['question'] if k=='READ' else g['cloze'];good,bad=(g['key'],g['distractor']) if k=='READ' else (g['fill'],g['wrong'])
    need(t['prompt']==ptext and good!=bad,'KEY_SCOPE')
    version='T2' if id in held else 'T1';scoring='S2' if id in held else 'S1'
    projection=dict(id=id,modality='TEXT',prompt=ptext,options=[good,bad] if int(g['id'][1:])%2 else [bad,good],task_version=version)
    binding=dict(task=tref,construct=t['construct_ref'],observation=obs,object=obj,goal=g['id'],modality=k,projection_sha256=dig(projection),scoring_version=scoring,task_version=version,target_refs=ob['target_refs'],task_projection_sha256=dig(t),object_projection_sha256=dig(ob),rubric_sha256=dig([t['scoring_spec'],good]),scope='EXACT_112_FINITE_TEXT_RESEARCH')
    entries[id]=dict(binding=binding,projection=projection,key=good)
  need(len(entries)==72 and sum(e['binding']['scoring_version']=='S2' for e in entries.values())==9,'CATALOG')
  # Catalog is controller-owned, derived from pinned accepted bytes. No caller-provided score or binding.
  catalog=dict(status='PINNED_112_LOCAL_RESEARCH_CATALOG_NOT_ACTIVE_PRODUCT',review_id=REVIEW,review_body_sha256=REVIEW_SHA,core=pin(CORE),manifest=pin(MF),scope=dict(subject='HSK',senses=80,readings=77,constructions=36,tasks=72,rights='HOLD',official_membership='UNKNOWN_HOLD'),items=[dict(id=id,**v['binding']) for id,v in sorted(entries.items())])
  save('catalog.json',catalog)
  def debit(event,cost,evidence):
   nonlocal remaining
   cp=dict(session='HSK-112-RESEARCH',version='C2',remaining=remaining,seen=dict(seen))
   e=dict(id=event,session=cp['session'],version=cp['version'],type='OBSERVATION',cost=cost,evidence_id=dig(evidence))
   out=P.p10(dict(exit=False,authorized=True,resume_requested=True,checkpoint=cp,checkpoint_sha256=P.dig(cp),session=cp['session'],version=cp['version'],events=[e]))
   need(out['remaining']==remaining-cost and out['new_events']==1,'BUDGET');remaining=out['remaining'];seen[event]=P.dig(e);return out
  def capture(projection,response):
   nonlocal transport_count
   raw=canon(projection);cp=subprocess.run([sys.executable,'-I',str(cap),response],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
   q=json.loads(cp.stdout);need(q['id']==projection['id'] and q['received_sha256']==sha(raw) and q['response']==response and q['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT','CAPTURE')
   transport_count+=1;return q,sha(cp.stdout)
  def dispatch(req,response=None):
   # Actual same entry path for guarded refusals and valid task. Controller controls synthetic authority only.
   if req.get('exit') is True:return 'STOP'
   if req.get('consent') is not True or req.get('role')!='SCRIPTED_RESEARCH_ENDPOINT':return 'REFUSE'
   if req.get('subject')!='HSK' or req.get('mode')!='LOCAL_RESEARCH_ONLY':return 'HOLD_SCOPE'
   if req.get('modality') not in ('READ','CLOZE'):return 'HOLD_CONSTRUCT'
   id=req.get('task')
   if id not in entries:return 'HOLD_UNKNOWN_TASK'
   e=entries[id];b=e['binding']
   if b['goal']!=req.get('goal') or b['modality']!=req.get('modality'):return 'HOLD_GOAL_CONSTRUCT'
   if id in [v['task']['stable_id'] for v in history]:return 'HOLD_REPEAT_NOT_INDEPENDENT'
   if remaining<4:return 'DEFER_BUDGET'
   selection=P.p08(dict(exit=False,budget=remaining,goal=b['goal'],authorized=True,estimate_status='BOUNDED',options=[dict(id=id,cost=4,goal=b['goal'],construct_preserved=True,accessible=True,authorized=True)],learner_selection=id if req.get('selected') is True else None))
   if not isinstance(selection,dict) or selection.get('status')!='CANDIDATE_SELECTED_NOT_EXECUTED':return selection
   if response is None:return 'REQUEST_OBSERVATION'
   q,h=capture(e['projection'],response)
   v=P.p06(dict(task_version=b['task_version'],observed_task_version=b['task_version'],scoring_version=b['scoring_version'],expected_scoring_version=b['scoring_version'],response_status='OBSERVED',key=e['key'],response=q['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
   need(isinstance(v,dict),'SCORE')
   channels=F.f05(dict(expected_scoring_version=b['scoring_version'],response=dict(status='OBSERVED',value=q['response'],task_version=b['task_version']),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=v['score'],scoring_version=b['scoring_version'],denominator=1),estimate=dict(status='NOT_RUN')))
   if b['scoring_version']=='S2':need(channels=='HOLD','F05_VERSION_BOUNDARY')
   else:need(channels['combined_mastery']=='NOT_INFERRED','CHANNELS')
   z=dict(task=b['task'],construct=b['construct'],observation=b['observation'],binding_sha256=dig(b),selection=selection,receipt=q,stdout_sha256=h,score=v,channels=channels,mastery='UNKNOWN',actual_learner='NONE')
   z['checkpoint']=debit(id,4,z);history.append(z);return z
  req=dict(subject='HSK',mode='LOCAL_RESEARCH_ONLY',role='SCRIPTED_RESEARCH_ENDPOINT',consent=True,exit=False,goal='G19',modality='READ',task='H06.CORE.G19.READ',selected=True)
  guards=[]
  for patch,expected in [({'exit':True},'STOP'),({'consent':False},'REFUSE'),({'role':'FACILITATOR'},'REFUSE'),({'subject':'OTHER'},'HOLD_SCOPE'),({'modality':'AUDIO'},'HOLD_CONSTRUCT'),({'goal':'G08'},'HOLD_GOAL_CONSTRUCT')]:
   n=transport_count;v=dispatch(req|patch);need(v==expected and transport_count==n,'DISPATCH_GUARD');guards.append(v)
  offer=dispatch(req|{'selected':False});need(offer['status']=='OFFER_FEASIBLE_CHOICES' and transport_count==0,'OFFER')
  first=dispatch(req,'没钱');need(first['score']['score']==0 and first['score']['update']=='REQUEST_DISCRIMINATING_OBSERVATION','FIRST')
  # Neutral feedback addresses reading procedure, not answer, unique diagnosis, or future task.
  fb=dict(id='FEEDBACK.G19',modality='TEXT',prompt='请再核对句子中明确给出的原因和结果。当前还不能判断错误的原因。',options=['收到'],task_version='T1')
  fq,fh=capture(fb,'收到');feedback=dict(type='NEUTRAL_REVIEW_NOT_CAUSAL_DIAGNOSIS',input_observation=first['observation'],input_score_sha256=dig(first['score']),receipt=fq,stdout_sha256=fh)
  feedback['checkpoint']=debit('FEEDBACK.G19',2,feedback)
  repeat=dispatch(req,'下雨');need(repeat=='HOLD_REPEAT_NOT_INDEPENDENT','REPEAT')
  # No fabricated independent same-construct retest/retention: no accepted second G19 reading item.
  retest=dict(goal='G19',status='HOLD_NO_DISTINCT_ACCEPTED_SAME_GOAL_READ_ITEM',retention='UNKNOWN',general_transfer='UNKNOWN')
  # Explicit new goal, not inferred from G19 error, not transfer or retest.
  next_req=req|dict(goal='G28',task='H06.CORE.G28.READ')
  second=dispatch(next_req,'买票');need(second['score']['score']==1,'NEXT')
  third=dispatch(req|dict(goal='G08',task='H06.CORE.G08.READ'),'是否明天八点见');need(third['score']['score']==1 and third['channels']=='HOLD','S2_BOUNDARY')
  unknown=P.p08(dict(exit=False,budget=remaining,goal='G19',authorized=True,estimate_status='UNKNOWN',options=[]));need(unknown=='REQUEST_OBSERVATION','UNKNOWN')
  # No extra low-budget matrix; actual accounting and guard path already shown.
  need(remaining==10 and transport_count==4,'TOTALS')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSE')
 preview=dict(status='G04_V02_READABLE_DELIVERY_PREVIEW_NOT_APPROVED',subject_scope='COMMON_PLUS_HSK_ONLY',review_receipt=dict(id=REVIEW,body_sha256=REVIEW_SHA),text_package=dict(manifest=pin(MF),core=pin(CORE),scope= catalog['scope'],catalog=pin(H/'catalog.json'),qualification='BOUNDED_RESEARCH_ONLY'),common_rules=[dict(path=x,sha256=PINS[x]) for x in PINS if '/process-cumulative/' in x or '/f-composition-preparation/' in x],import_contracts=[dict(path=x,sha256=PINS[x]) for x in PINS if '/db01/' in x or '/if01/' in x or x.startswith('tools/')],audio_reference=dict(status='SEPARATE_LICENSED_REFERENCE_NOT_QUALIFIED_HEARING_OR_SPEECH_TASK',pins=[dict(path=x,sha256=PINS[x]) for x in PINS if '/audio-reference/' in x or x.endswith('/audio-task.json')]),excluded=['raw HSK source and joined dictionary data','official HSK member/level claims','other concrete subjects','actual learner mastery or productive speaking/writing','active package or persistent SQLite binary'],held=['original P1-01 breadth/authority/rights','original P1-02 remaining applicable common graph/runtime, distinct independent retest/retention and S2 channel composition','original P1-03 independent hearing, distinct new speech, device/authority','original P1-04 full approved common+HSK delivery manifest and CQ/LC/Oracle closure'],formal='73/78',gates='G03/G04/V02/G05/REL01_HOLD',release='HOLD')
 save('delivery-preview.json',preview)
 result=dict(status='ACTUAL_PINNED_112_CORE_RESEARCH_CONSUMPTION',catalog_sha256=sha((H/'catalog.json').read_bytes()),delivery_preview_sha256=sha((H/'delivery-preview.json').read_bytes()),review_id=REVIEW,import_result=ir,catalog_entries=72,versions={'T1_S1':63,'T2_S2':9},actual_tasks=history,feedback=feedback,offer=offer,guard_results=guards,repeat=repeat,retest=retest,next_choice='SCRIPTED_EXPLICIT_NEW_GOAL_NOT_TRANSFER',unknown_next=unknown,actual_transports=transport_count,budget={'initial':24,'remaining':remaining},connections_closed=True,actual_human='NONE',active_selection='UNCHANGED',release='HOLD')
 save('results.json',result);print('72 pinned task catalog, 3 actual selected tasks + neutral feedback; 6 actual guards, repeat held, S2 F05 HOLD; budget 24->10')
if __name__=='__main__':main()
