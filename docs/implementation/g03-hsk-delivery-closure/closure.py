"""Narrow S2 channel successor and consolidated delivery input reconciliation.
Research only. No active registration, no historical full import or test replay.
"""
import argparse,hashlib,importlib.util,json,copy
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
PINS={
'docs/implementation/g03-hsk-core-delivery-preview/catalog.json':'7ce7e77abae00402ee02fa285bb883f40c0502e81993b9ec8d4eda4d9a77b599',
'docs/implementation/g03-hsk-core-delivery-preview/results.json':'e28a96203d1eb66361291d4d96422141fd205029ed7260b2780563a96842b319',
'docs/implementation/g03-hsk-core-delivery-preview/delivery-preview.json':'bb98b07e802029b7a5b272e0cd8ef99a075ce93ee6acdea0c81e74429db26458',
'docs/implementation/g03-hsk-core-delivery-preview/audio-witness-contract.json':'540fe694a674f953edf2abc7aff4c8382614d0e39beb999da4e48d979d0c0c5d',
'docs/implementation/g03-hsk-core-semantics-r2/results.json':'2d10590560e09ea267f20cda27880da4df8e5c56192fb9d310f91468d901b064',
'docs/implementation/g03-hsk-core-semantics-r2/core.json':'4ab79488983bec57bfe90356ddb1c5001c3e1b5f9751e2fb31b6b159c4591801',
'knowledge/v0.1.0/chinese-core-semantics-v02/chinese.manifest.json':'ba326242d90a63b10b08a94a2d6dde65972aaee7aa33d2c919185e6e91ea81f7',
'docs/implementation/process-cumulative/semantic_checks.py':'a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99',
'docs/implementation/f-composition-preparation/semantic_checks.py':'63cf12ae1d3d8e4ef00e741e0eb8fa9c1acaa81d3e51bad82d484727769b8b5d',
'knowledge/v0.1.0/learning-process-cumulative-r4/learning-process.manifest.json':'7e2c3cfdc29f70d715e009fdb06b987c30e2a7432b418b95efa0a04a861f51b3',
'knowledge/v0.1.0/learning-process-cumulative-r4/F05.jsonl':'1d53a170fab9ade60c967ab0df91b70e641dce5a85dd9d81d8a9d2ee00cf50c9',
'docs/implementation/g03-hsk-applicability-closeout/complement-reconciliation.json':'787442ffcccbc5b3ff2660fbca59de9677456c491f28086cf8f1c1dbb3a5793b',
'docs/implementation/g03-hsk-applicability-closeout/original-gap-adoption.json':'973031559b069fd93ed8bed0b47349961140f8affb9907fbbe0e183edb5d8c39',
'docs/implementation/g03-hsk-contract-migration/cq-contract.json':'f6f43bf4bdf647cefd086d22c638ef044df8d220dc19fdffab25bbd894217479',
'docs/implementation/g03-hsk-contract-migration/coverage-ledger.json':'d4f60def8a23537563f254abf363bd561b12334859f5ac118a8e6bca1470692e',
'docs/implementation/g03-hsk-contract-migration/selection.json':'9b5839278014ddc85d40dfc2eb7853e10b853e57696fc82b2d08c774d60e3f72',
'docs/implementation/active-registration.json':'8414b89a1676075002562998228d36266744ff787d62e4fe376780eabfdd02e5',
'docs/implementation/g03-hsk-semantic-consumption/workflow-results.json':'641fd2e182c06a595e36082a4628b43c4fdefe17878bdd00155326a54c1e9579'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def load(path):return json.loads((R/path).read_text())
def save(name,x):(H/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def verify_review(path,id,h,marker):
 x=json.loads(path.read_text());need(x['id']==id and sha(x['body'].encode())==h and marker in x['body'],'REVIEW:'+str(id))
 return dict(id=id,body_sha256=h)
def main():
 p=argparse.ArgumentParser();p.add_argument('--review106',type=Path,required=True);p.add_argument('--review113',type=Path,required=True);p.add_argument('--review112',type=Path,required=True);a=p.parse_args()
 r106=verify_review(a.review106,7292602989,'ed09886c9087090f8e7484ae58b6b4e512b6070b9aeed780ba50255560b2c11c','COMPLEMENT_SCOPE_EVIDENCE_REVIEW=440/440')
 r113=verify_review(a.review113,7306617273,'b93dba95d6855457b28f8aa9af1fb0f53b4d93db582623126f12766a976da544','VERDICT=ACCEPT_SCOPED_EXACT_RESEARCH_CONSUMER_AND_DELIVERY_AUDIO_PREPARATION')
 r112=verify_review(a.review112,7306291560,'8cfb0750627647107df4e1b0ee61ee4501c8e40f22a1feacff15e07edf5d178c','TEXT_TASK_HELD=0/72')
 for path,h in PINS.items():need(sha((R/path).read_bytes())==h,'PIN:'+path)
 cat=load('docs/implementation/g03-hsk-core-delivery-preview/catalog.json');old=load('docs/implementation/g03-hsk-core-delivery-preview/results.json');core=load('docs/implementation/g03-hsk-core-semantics-r2/core.json')
 B={x['id']:{k:v for k,v in x.items() if k!='id'} for x in cat['items']}
 ids=sorted(i for i,b in B.items() if (b['task_version'],b['scoring_version'])==('T2','S2'))
 need(len(B)==72 and len(ids)==9,'CATALOG')
 # Actual historic F05 graph records, not a new general graph execution or S1 guard modification.
 path='knowledge/v0.1.0/learning-process-cumulative-r4/F05.jsonl'
 F={x['stable_id']:x for x in map(json.loads,(R/path).read_text().splitlines())}
 comp=F['F05.COMPOSITION'];guard=F['F05.GUARD.VERSION'];need(guard['clauses']==[{'field':'expected_scoring_version','op':'EQ','value':'S1'},{'field':'score.scoring_version','op':'EQ','value':'S1'}] and guard['unknown']=='HOLD','OLD_GUARD')
 need(comp['condition_refs'][0]['stable_id']=='F05.GUARD.VERSION' and {r['stable_id'] for r in comp['output_refs']}=={'F05.STATE.'+s for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')},'COMPOSITION')
 records={i:dig(F[i]) for i in ['F05.COMPOSITION','F05.GUARD.VERSION',*['F05.OBS.'+s for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')],*['F05.STATE.'+s for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')]]}
 plan=dict(status='SCOPED_S2_COMPOSITION_CANDIDATE_NOT_REGISTERED',historical_graph_manifest=PINS['knowledge/v0.1.0/learning-process-cumulative-r4/learning-process.manifest.json'],historical_graph_records=records,prior_guard_unchanged=True,review113=r113,review112=r112,exact_catalog_sha256=PINS['docs/implementation/g03-hsk-core-delivery-preview/catalog.json'],permitted_task_bindings={i:dig(B[i]) for i in ids},guard={'task_version':'T2','expected_scoring_version':'S2','score.scoring_version':'S2','denominator':1,'observation':'EXACT_APPROVED_CAPTURE','unknown':'HOLD'},effect='SEPARATE_CHANNELS_ONLY_NOT_MASTERY',scope='CONTROLLER_OWNED_EXACT_NINE_FINITE_TASKS_RESEARCH_ONLY')
 save('s2-composition.json',plan)
 P=module('process','docs/implementation/process-cumulative/semantic_checks.py');legacy=module('legacy','docs/implementation/f-composition-preparation/semantic_checks.py')
 # Trust only the sealed actual controller capture accepted in #113. Derive fresh channel composition from it.
 g={x['id']:x for x in core['constructions']}['G08'];o=old['actual_tasks'][-1];i='H06.CORE.G08.READ';b=B[i]
 need(o['binding_sha256']==dig(b) and o['task']==b['task'] and o['construct']==b['construct'] and o['observation']==b['observation'] and o['channels']=='HOLD','ACTUAL_BINDING')
 projection=dict(id=i,modality='TEXT',prompt=g['example']+'\n'+g['question'],options=[g['distractor'],g['key']],task_version='T2')
 need(dig(projection)==b['projection_sha256']==o['receipt']['received_sha256'] and o['receipt']['response'] in projection['options'],'ACTUAL_CAPTURE')
 score=P.p06(dict(task_version='T2',observed_task_version='T2',scoring_version='S2',expected_scoring_version='S2',response_status='OBSERVED',key=g['key'],response=o['receipt']['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
 need(score==o['score'] and score['score']==1,'SCORE')
 # Trusted receipt index is constructed exclusively from exact sealed #112 and #113 results.
 trusted={};cases=[]
 def register(binding,receipt,result,stdout,projection,review):
  id=binding['task']['stable_id'];need(id in ids and projection['id']==id and projection['task_version']=='T2','SEALED_TASK')
  need(receipt['id']==id and receipt['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT' and receipt['received_sha256']==dig(projection)==binding['projection_sha256'],'SEALED_PROJECTION')
  need(sha(canon(receipt)+b'\n')==stdout,'SEALED_STDOUT')
  gg=next(g for g in core['constructions'] if g['id']==binding['goal']);good=gg['key'] if binding['modality']=='READ' else gg['fill']
  need(receipt['response'] in projection['options'],'SEALED_RESPONSE')
  sv=P.p06(dict(task_version='T2',observed_task_version='T2',scoring_version='S2',expected_scoring_version='S2',response_status='OBSERVED',key=good,response=receipt['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
  need(sv==result,'SEALED_SCORE')
  z=dict(task=binding['task'],construct=binding['construct'],observation=binding['observation'],binding_sha256=dig(binding),receipt=receipt,score=sv,stdout_sha256=stdout,review=review);k=dig(z);need(k not in trusted,'DUPLICATE');trusted[k]=z
  return z
 previous=load('docs/implementation/g03-hsk-core-semantics-r2/results.json');need(len(previous['actual_affected_tasks'])==9,'SEALED_NINE')
 for row in previous['actual_affected_tasks']:
  binding=B[row['task']['stable_id']];need(all(row[x]==binding[x] for x in ('task','construct','observation')),'SEALED_IDENTITY')
  for c in row['captures']:cases.append(register(binding,c['receipt'],c['result'],c['stdout_sha256'],row['projection'],7306291560))
 actual_observation=register(b,o['receipt'],score,o['stdout_sha256'],projection,7306617273)
 def compose(binding,observation,wire):
  id=binding['task']['stable_id']
  if id not in plan['permitted_task_bindings'] or dig(binding)!=plan['permitted_task_bindings'][id]:return 'HOLD'
  if trusted.get(dig(observation))!=observation or observation['binding_sha256']!=dig(binding):return 'HOLD'
  if wire!=make_wire(observation):return 'HOLD'
  return dict(channels=dict(response=dict(status='OBSERVED',value=wire['response']['value'],task_version='T2'),score=dict(status='SCORED',value=wire['score']['value'],scoring_version='S2',denominator=1),self_report=dict(status='UNKNOWN',reason='MISSING'),estimate=dict(status='NOT_ESTIMATED')),combined_mastery='NOT_INFERRED')
 def make_wire(observation):
  return dict(expected_scoring_version='S2',response=dict(status='OBSERVED',value=observation['receipt']['response'],task_version='T2'),score=dict(status='OBSERVED',value=observation['score']['score'],scoring_version='S2',denominator=1),self_report=dict(status='MISSING'),estimate=dict(status='NOT_RUN'))
 wire=make_wire(actual_observation);need(legacy.f05(wire)=='HOLD','LEGACY')
 actual=compose(b,actual_observation,wire);need(actual['channels']['score']['scoring_version']=='S2' and actual['combined_mastery']=='NOT_INFERRED','NEW')
 composed=[]
 for ob in cases:
  binding=B[ob['task']['stable_id']];v=compose(binding,ob,make_wire(ob));need(v['channels']['score']['value']==ob['score']['score'] and v['combined_mastery']=='NOT_INFERRED','CUMULATIVE_CHANNEL');composed.append(dict(observation=ob,channels=v))
 need(len(composed)==18 and Counter(x['observation']['score']['score'] for x in composed)=={0:9,1:9},'CUMULATIVE_COUNTS')
 negative=[]
 for name,v in [('score_version',wire|{'score':wire['score']|{'scoring_version':'S1'}}),('expected_version',wire|{'expected_scoring_version':'S1'}),('task_version',wire|{'response':wire['response']|{'task_version':'T1'}})]:
  z=compose(b,actual_observation,v);need(z=='HOLD','MISMATCH');negative.append(dict(case=name,result=z))
 # Prior actual distinct confirmation observations are applicable ONLY to their exact confirmed scope, not G19.
 wf=load('docs/implementation/g03-hsk-semantic-consumption/workflow-results.json');obs=wf['observations'];need(len(obs)==5 and len({x['event']['task']['stable_id'] for x in obs})==5 and wf['outputs']['P09']['computed_delay_seconds']==86400,'RETEST')
 retest=dict(accepted_prior_review=7303123211,prior_results_sha256=PINS['docs/implementation/g03-hsk-semantic-consumption/workflow-results.json'],goal='CONFIRMATION',actual_distinct_observation_refs=[x['event']['task'] for x in obs],simulated_delay_seconds=86400,scope='EXACT_107_108_110_FINITE_CONFIRMATION_ONLY',G19='HOLD_NO_DISTINCT_ACCEPTED_SAME_GOAL_READ_ITEM',mastery='UNKNOWN',transfer='UNKNOWN',not_new_run=True)
 save('results.json',dict(status='ACTUAL_S2_COMPOSITION_FROM_PRIOR_ACCEPTED_CAPTURE',composition_sha256=sha((H/'s2-composition.json').read_bytes()),actual_task=b['task'],actual_observation=b['observation'],prior_receipt=o['receipt'],prior_result_sha256=PINS['docs/implementation/g03-hsk-core-delivery-preview/results.json'],scoring=score,legacy='HOLD',actual=actual,prior_112_compositions=composed,negative=negative,retest=retest,actual_new_transports=0,actual_human='NONE',release='HOLD'))
 # Delivery inputs: exact existing materialized 19 package identities, no full graph import claim.
 sel=load('docs/implementation/g03-hsk-contract-migration/selection.json');materialized={tuple(x) for x in sel['materialized']};need(len(materialized)==19,'HISTORIC_COUNT')
 bykey={tuple(v['package']):v for v in sel['catalog']};need(len(bykey)==20,'CATALOG_COUNT')
 selected=[]
 for k in sorted(materialized):
  q=bykey[k];mp=q['manifest'];need(sha((R/mp['path']).read_bytes())==mp['sha256'],'HISTORIC_MANIFEST');m=load(mp['path']);need((m['package_id'],m['version'])==k and m['rights']=='HOLD' and m['status']=='CANDIDATE','RIGHTS_SCOPE')
  for dep in m['dependencies']:
   dk=(dep['package_id'],dep['version']);need(dk in materialized and bykey[dk]['manifest']['sha256']==dep['manifest_sha256'],'DEPENDENCY')
  selected.append(dict(package=list(k),manifest=mp,rights='HOLD',scope='PRIOR_106_RESTRICTED_REFERENCE_OR_METHOD_ONLY_NOT_FULL_PACKAGE_APPROVAL'))
 c=load('docs/implementation/g03-hsk-applicability-closeout/complement-reconciliation.json');orig=load('docs/implementation/g03-hsk-applicability-closeout/original-gap-adoption.json');need(len({r['id'] for r in c['rows']})==440 and len({r['id'] for r in orig['rows']})==208 and orig['counts']=={'FULL_FINITE':22,'PARTIAL':186},'HISTORIC_COUNTS')
 cq=load('docs/implementation/g03-hsk-contract-migration/cq-contract.json');ledger=load('docs/implementation/g03-hsk-contract-migration/coverage-ledger.json');need(len(cq['items'])==26 and len([x for x in cq['items'] if x['lc_id']])==12 and {x['id'] for x in cq['items']}=={x['id'] for x in ledger['items']},'CQ')
 # Exact CQ route ledger preserved; only independently granted restricted evidence links are proposed, never full credit.
 links={'CQ09':(7290764696,'SCOPED_CTT_SEM_AND_GROUP_ONLY'), 'CQ11':(7290764696,'SCOPED_SHOP_CONFIRM_OBSERVATION'), 'CQ25':(7290764696,'SCOPED_HSK_COMPOSITE_LC11'), 'CQ19':(7306617273,'S1_SCOPED_CHANNELS_S2_DELTA_PENDING'), 'CQ20':(7303123211,'FINITE_CONFIRMATION_DIAGNOSIS'), 'CQ22':(7303123211,'FINITE_CONFIRMATION_RETENTION_SIMULATED'), 'CQ23':(7306617273,'FINITE_RESEARCH_BUDGET')}
 rows=[]
 for x in cq['items']:
  link=links.get(x['id']);rows.append(dict(id=x['id'],lc_id=x['lc_id'],owner=x['owner'],route=x['route'],historical_scope=x['scope'],full_result='NOT_GRANTED',restricted_evidence_pointer=dict(review=link[0],scope=link[1]) if link else None,disposition='REUSE_LINK_REQUIRES_EXACT_APPLICABILITY' if link else 'PENDING_EXACT_APPLICABILITY_NOT_AUTOMATIC_NA'))
 preview=load('docs/implementation/g03-hsk-core-delivery-preview/delivery-preview.json')
 save('delivery-inputs.json',dict(status='EXACT_CONSOLIDATED_RESEARCH_DELIVERY_INPUTS_NOT_APPROVED',authority=[r106,r113],historic_materialized=selected,historic_counts=c['actual_closure'],unselected_catalog_packages=[list(k) for k in sorted(set(bykey)-materialized)],new_core=preview['text_package'],common_rules=preview['common_rules'],import_contracts=preview['import_contracts'],audio_reference=preview['audio_reference'],scope='COMMON_PLUS_HSK_ONLY',rights='ALL_CANDIDATE_PACKAGE_RIGHTS_HOLD_NO_RELEASE',exact_historical_inputs={p:h for p,h in PINS.items() if 'applicability-closeout' in p or 'hsk-contract-migration' in p or p.endswith('active-registration.json')},original208=orig['counts'],complement440={'full_finite':3,'prior_partial':83,'new_restricted':351,'unresolved':3},cq_lc=rows,full_cq='0/26',full_lc='0/12',retention=retest,original_P1=[dict(id='P1-01',state='OPEN',remaining='Owner exact limited essential scope and rights/authority disposition or complete material missing HSK predicates'),dict(id='P1-02',state='OPEN',remaining='S2 exact delta independent admission, applicable common workflow/graph conditions and G19 same-goal retest if delivered'),dict(id='P1-03',state='OPEN',remaining='Actual independent audio hearing and distinct new consented speech/device/authority or explicit owner exclusion preserving HOLD'),dict(id='P1-04',state='OPEN',remaining='Approved readable deliverable and per-route applicable CQ/LC/Oracle closure, rights and formal gates')],excluded=preview['excluded'],formal='73/78',gates='G03/G04/V02/G05/REL01_HOLD',release='HOLD'))
 print('S2 19 exact accepted captures composed (nine corrected tasks); 3 version mismatches HOLD; 19 existing manifest pins + 208/440 +26/12 denominators preserved; no new full credit')
if __name__=='__main__':main()
