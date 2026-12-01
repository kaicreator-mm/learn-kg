"""Owner A exact scope registration record and bounded HSK process reference delta."""
import argparse,hashlib,importlib.util,json,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def save(name,x):(H/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipts',type=Path,required=True);a=p.parse_args()
 reviews={118:(7309878492,'9782dcea284c75e77c46a3c33d879e436a9684fbb053410ed7797a8a085f8a50','OWNER_SCOPE_DECISION=A','owner118.json'),119:(7310486819,'f1c968581acc4e7c760d216bba848d3951736b6b78d3f4a7c9519adf48b86e16','SCOPE_REGISTRATION=AUTHORIZED_CONDITIONAL_EXACT_CONTROLLER_ADOPTION_NOT_ACTIVE_POINTER','review119.json'),89:(7277235715,'fd59c2e9269a87bcb17dbc603240183e5562114a7ba17414e57290416defcf87','TASK_B=ACCEPT_FOUR_BOUNDED_PROCESS_PREDICATE_WITNESSES','review89.json')}
 for n,(i,h,marker,file) in reviews.items():
  q=load(a.receipts/file);need(q['id']==i and hashlib.sha256(q['body'].encode()).hexdigest()==h and marker in q['body'],'RECEIPT')
 pins={'active-registration.json':'8414b89a1676075002562998228d36266744ff787d62e4fe376780eabfdd02e5','g03-registration-activation/controller.py':'12253f5a99e77950b3266675219aad533b6ddc24d0c7e86dce801c2e07df806f','g03-hsk-registration-delta/successor-task-dag.json':'2e5bfbcb2b297965fefe216a1a09a0e4505f1c96bf8a118301dd093cb6b5a056','g03-hsk-contract-migration/cq-contract.json':'f6f43bf4bdf647cefd086d22c638ef044df8d220dc19fdffab25bbd894217479','g03-hsk-registration-delta/g03-scope-screening.json':'7a521f465736c7a98ec38e4f7049802000b02295e6af9782f6f1b17077da05b8','g03-delivery-replan/process-worklist.json':'91a18ded98a0152bb0bd77c53e97c6231b2c20d10f6f49690d605cf53823e168','g03-four-gap-implementation/results.json':'81c38d7b22a3c73a53c335ad0e0bd34d4b2cc55714a976f07be141a56d945e41','g03-hsk-live-s2-retest/results.json':'263a9f7393b7c174bbc96b52eb8e35c97e7c2fd276c481bf6a2468db49d4f02d','g03-hsk-core-delivery-preview/catalog.json':'7ce7e77abae00402ee02fa285bb883f40c0502e81993b9ec8d4eda4d9a77b599','g03-hsk-core-semantics-r2/core.json':'4ab79488983bec57bfe90356ddb1c5001c3e1b5f9751e2fb31b6b159c4591801','g03-hsk-core-text-loop/capture.py':'cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c','process-cumulative/semantic_checks.py':'a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99','g03-restricted-delivery-reader/delivery-results.json':'e20a00a1eeffd0e26b46a6c614a841798c69ded209a8e3c4abedddb6596c2424','g03-original-reference-selection/results.json':'9a2e350a5d34b0c1a16a59d4e8927352343b2cdfd9951a5708742f71a4694465'}
 for f,h in pins.items():need(sha(D/f)==h,'PIN:'+f)
 C=mod('controller',D/'g03-registration-activation/controller.py');active,tasks,current=C.resolve();ad=C.admit(active,tasks,current,'G03')
 need(len(tasks)==78 and len(current)==73 and len(ad['checked'])==22 and not ad['gate_accepted'],'ACTIVE')
 h=['H01.01.01.RQ01']+[f'H06.0{i}.0{j}.RQ01' for i in (1,2) for j in range(1,6)]+['H06.06.02.RQ01','H06.06.03.RQ01','H06.06.04.RQ01']
 pp=['P05.RQ04','P06.RQ04','P09.RQ01','P09.RQ02','P09.RQ03','P10.RQ03','F03.RQ04','F04.RQ02','F05.RQ04','F07.RQ04','F08.RQ03','F08.RQ04','A05.RQ02','A05.RQ03','A05.RQ04','A08.RQ03','E01.RQ02','E01.RQ03']
 cq=['CQ04','CQ09','CQ13','CQ14','CQ15','CQ17','CQ18','CQ19','CQ21','CQ22','CQ23']
 screen=load(D/'g03-hsk-registration-delta/g03-scope-screening.json')['rows'];proc=load(D/'g03-delivery-replan/process-worklist.json')['process'];contracts=load(D/'g03-hsk-contract-migration/cq-contract.json')['items']
 need(len({x['id'] for x in screen})==648 and len({x['id'] for x in proc})==108 and len(contracts)==26 and sum(bool(x['lc_id']) for x in contracts)==12,'DENOM')
 need(set(h)<={x['id'] for x in screen} and set(pp)<={x['id'] for x in proc},'SCOPE')
 reg=dict(status='CONTROLLER_ADOPTED_EXACT_OWNER_A_SCOPE_FOR_CANDIDATE_WORK_ONLY',owner=7309878492,review=dict(comment=7310486819,head='6e36d5014d648a7166fed521de251a5c575c4cf1',tree='beb1baeb31a2cbeb210b87386bee753c0d21cc1c',body_sha256=reviews[119][1]),receipt_pins={str(n):dict(comment=i,body_sha256=d) for n,(i,d,_,_) in reviews.items()},base_active_pin=pins['active-registration.json'],original_scope=active['owner_scope'],original_dag=active['authoritative_dag'],denominators=dict(gap=208,complement=440,professional=648,process=108,cq=26,lc=12,tasks=78),witness_only=dict(H=h,process=pp,CQ=[dict(id=x['id'],lc=x['lc_id'],original_contract_sha256=dig(x)) for x in contracts if x['id'] in cq],deferred=['actual independent human Mandarin hearing/new voluntary speech and human device/consent/rubric positives','new real learner retention/transfer/proficiency/effect and production assessment authority'],retained='all original applicable knowledge/method/finite engineering/rights/UNKNOWN/no-equivalence/identity/version/budget/exit/refusal and independent expectation predicates',status='DEFERRED_DOWNSTREAM_NOT_PASS'),previous_second_subject_deferral=['CQ11','CQ25','LC11'],gates=[dict(id=k,contract_sha256=dig(tasks[k]),depends_on=tasks[k]['depends_on']) for k in ['G03','G04','V02','G05','REL01']],actual_current_receipt_tuples=ad['checked'],scope_reference='exact #119 sections A/C/D, no whole-RQ or CQ waiver',active_pointer_unchanged=True,formal='73/78',original_p1='4_OPEN',full_cq='0/26',full_lc='0/12',release='HOLD')
 save('registration.json',reg)
 # Only a new finite HSK binding, no historical matrix replay.
 mpath=R/'knowledge/v0.1.0/chinese-core-semantics-v03/chinese.manifest.json';mh='4f6360901177cf9dc40ee3504ed51e869905912bcd01749acef030f9da2d16f2';need(sha(mpath)==mh,'MANIFEST');m=load(mpath);key=(m['package_id'],m['version'])
 im=Importer(R,mode='research',catalog={key:ManifestPin(mpath.relative_to(R).as_posix(),mh)})
 core={g['id']:g for g in load(D/'g03-hsk-core-semantics-r2/core.json')['constructions']};catalog={x['id']:x for x in load(D/'g03-hsk-core-delivery-preview/catalog.json')['items']};old=load(D/'g03-hsk-live-s2-retest/results.json')['retest']
 idx={x['ref']['stable_id']:x for x in load(D/'g03-restricted-delivery-reader/delivery-results.json')['task_index']}
 P=mod('process',D/'process-cumulative/semantic_checks.py')
 def bind(id):
  t=dict(package_id=key[0],version=key[1],kind='TaskSpec',owner='H06',stable_id=id);q=load_record(im,t);o=load_record(im,q['object_refs'][0]);ob=load_record(im,q['observation_refs'][0]);need(ob['construct_ref']==q['construct_ref'] and idx[id]['ref']==t,'BIND')
  return dict(task=t,object=q['object_refs'][0],construct=q['construct_ref'],observation=q['observation_refs'][0],targets=o['target_refs'],prompt=q['prompt'],goal=idx[id]['goal'],projection_sha256=idx[id]['presentation_sha256'])
 try:
  imp=im.run(key);need(imp['packages'][0]['records']==533,'IMPORT')
  ids=['H06.CORE.G19.READ','H06.CORE.G19.READ.RETEST','H06.CORE.G20.READ'];b={i:bind(i) for i in ids}
  # Explicit unit/course/project graph. Recommendation is not prerequisite.
  graph=dict(units={'U_CAUSE':ids[:2],'U_CONCESSION':ids[2:]},courses={'C_CONTEXT':['U_CAUSE','U_CONCESSION']},projects={'P_RELATION':['C_CONTEXT']},recommended=[['U_CAUSE','U_CONCESSION']],necessary=[])
  def read_graph(g):
   u=g['units'];c=g['courses'];p=g['projects'];flat=[i for v in u.values() for i in v];cu=[i for v in c.values() for i in v];pc=[i for v in p.values() for i in v]
   if len(flat)!=len(set(flat)) or set(flat)!=set(b) or sorted(cu)!=sorted(u) or sorted(pc)!=sorted(c) or g['necessary'] or any(len(e)!=2 or e[0]==e[1] or not set(e)<=set(u) for e in g['recommended']):return 'HOLD'
   return dict(status='FINITE_HSK_UNIT_COURSE_PROJECT_REFERENCE',graph=g,bindings=[b[i] for i in flat],mastery='UNKNOWN')
  f02=read_graph(graph);need(isinstance(f02,dict) and read_graph(graph|{'units':{'U_CAUSE':ids[:2]+[ids[0]],'U_CONCESSION':ids[2:]}})=='HOLD','GRAPH')
  # Contrast/creation are fixed authored reference activities, not new open-ended assessments.
  activity=dict(exploration=dict(input_tasks=[b[ids[0]]['task'],b[ids[2]]['task']],examples=[core['G19']['example'],core['G20']['example']],criterion='identify explicit cause vs concession from the supplied pair, no inference from 下雨 alone',options=['前句因果，后句转折','两句都表示因果'],answer='前句因果，后句转折'),creation=dict(goal='G19',target_ref=next(x for x in b[ids[0]]['targets'] if x['stable_id']=='H04.CORE.G19'),allowed_cause=['天很冷','下雨'],allowed_result=['我没出门','我留在家里'],template='因为{cause}，所以{result}。',criterion='two declared clause slots and exact cause/result markers only; not free writing quality or learner evidence'),resource=dict(id='HSK-CORE-ORIGINAL-TEXT',path='docs/implementation/g03-hsk-core-semantics-r2/core.json',sha256=pins['g03-hsk-core-semantics-r2/core.json']),context=dict(preferred_text_language='ZH',requested_support=None))
  save('activities.json',activity)
  def capture(proj,response):
   cp=subprocess.run([sys.executable,'-I',str(D/'g03-hsk-core-text-loop/capture.py'),response],input=canon(proj),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=True)
   q=json.loads(cp.stdout);need(q['id']==proj['id'] and q['received_sha256']==dig(proj) and q['response']==response and q['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT','CAPTURE')
   return dict(receipt=q,stdout_sha256=hashlib.sha256(cp.stdout).hexdigest(),presentation=proj)
  e=activity['exploration'];q=capture(dict(id='HSK.F04.CONTRAST',modality='TEXT',prompt='\n'.join(e['examples'])+'\n判断两句关系。',options=e['options'],task_version='ACTIVITY-T1'),e['answer'])
  q['finite_criterion_met']=q['receipt']['response']==e['answer'];need(q['finite_criterion_met'],'EXPLORE')
  def creation(artifact):
   a=activity['creation'];ok=set(artifact)=={'cause','result'} and artifact['cause'] in a['allowed_cause'] and artifact['result'] in a['allowed_result']
   return dict(status='FIXED_SLOT_CRITERION_ONLY',artifact=artifact,sentence=a['template'].format(**artifact) if ok else None,met=ok,learner_evidence='NOT_ESTABLISHED')
  positive=creation(dict(cause='天很冷',result='我没出门'));negative=creation(dict(cause='天很冷',result=''));need(positive['met'] and not negative['met'],'CREATION')
  prior=load(D/'g03-four-gap-implementation/results.json');rr={x['id']:x for x in prior['cases']};need(len(rr)==60 and all(x['passed'] for x in rr.values()),'PRIOR89')
  role=rr['role:correct'];need(dig(role['actual'])==role['actual_sha256'],'ROLE')
  f04=dict(exploration=q,creation=[positive,negative],role_inherited=dict(review=7277235715,case=role['id'],actual_sha256=role['actual_sha256']),mastery='UNKNOWN')
  resource=activity['resource'];raw=(R/resource['path']).read_bytes();need(hashlib.sha256(raw).hexdigest()==resource['sha256'] and len(json.loads(raw)['constructions'])==36,'RESOURCE')
  f05=dict(resource=dict(id=resource['id'],sha256=resource['sha256'],bytes=len(raw),readable=True,status='OBSERVED_LOCAL_BYTES'),context={k:dict(status='UNKNOWN' if v is None else 'SYNTHETIC_SELF_REPORT',value=v) for k,v in activity['context'].items()},development='UNKNOWN',accessibility='NOT_CERTIFIED',authority='UNBOUND',inherited_case_sha256=rr['resource:observed']['actual_sha256'])
  # Same item assisted observation distinct from accepted #115 actual independent observations.
  # Separate scripted fixture, NOT chronological human contrast or observed causal discrimination.
  g=core['G19'];initial=b[ids[0]];ret=b[ids[1]];need(initial['construct']==ret['construct'] and initial['observation']==ret['observation'] and initial['task']!=ret['task'] and old['initial']['task']==initial['task'] and old['distinct']['task']==ret['task'],'RETEST')
  need(old['initial']['receipt']['received_sha256']==initial['projection_sha256'] and old['distinct']['receipt']['received_sha256']==ret['projection_sha256'],'OLD_CAPTURE')
  cue='提示：找出“因为”后面给出的原因。';proj=dict(id='HSK.F06.G19.ASSISTED',modality='TEXT',prompt=initial['prompt']+'\n'+cue,options=[g['key'],g['distractor']],task_version='ASSISTED-T1')
  z=capture(proj,g['key']);score=P.p06(dict(task_version='ASSISTED-T1',observed_task_version='ASSISTED-T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=g['key'],response=z['receipt']['response'],hint_used=True))
  need(score=={'score':1,'category':'ASSISTED','update':'REQUEST_INDEPENDENT_RETEST'},'ASSISTED')
  f06=dict(initial_accepted=old['initial'],distinct_accepted=old['distinct'],assisted_new=z|{'score':score,'base_task':initial['task'],'cue':cue},hypotheses=['SKILL_BOTTLENECK','RETRIEVAL_DIFFICULTY','COGNITIVE_LOAD','OTHER_TASK_OR_CONTEXT'],cause='UNKNOWN',next='REQUEST_DISCRIMINATING_OBSERVATION',scope='SEPARATE_SCRIPTED_FIXTURES_NOT_CAUSAL_SEQUENCE',simpler_item='NOT_OBSERVED',measured_load='NOT_OBSERVED',mastery='UNKNOWN')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSED')
 save('results.json',dict(status='ACTUAL_BOUNDED_HSK_PROCESS_DELTA_PENDING_INDEPENDENT_ADJUDICATION',registration_sha256=sha(H/'registration.json'),activities_sha256=sha(H/'activities.json'),input_pins=pins,import_report=imp,F02=f02,F04=f04,F05=f05,F06=f06,actual_new_transports=2,prior_89_cases_replayed=0,core_records_added=0,rights='HOLD',formal='73/78',release='HOLD'))
 print('owner A registered candidate scope; 22 exact G03 predecessor checks, 533 core records imported, 3 typed tasks, 2 new scripted transports, 4 bounded process dispositions, no human cause or full requirement PASS')
if __name__=='__main__':main()
