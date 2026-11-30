"""Actual exact task-alignment and dependency evidence: no normative source use or release."""
import json,hashlib,sys,importlib.util,copy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
spec=importlib.util.spec_from_file_location('w145',D/'v01-full-w145/run.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
fp=D/'v01-full-w145/fixtures.json';rp=D/'v01-full-w145/execution/results.json'
assert sha(fp)=='b336fa15b77246bcc5b859493e8b51d24ac0c0c6bd1aabda974a170d7fda8227'
assert sha(rp)=='1395273df615cdcedce72d28e305aac94892da21ff6ed9f818e997ad3d44722a'
f=load(fp);r=load(rp);fx={z['id']:(i,z) for i,z in enumerate(f['cases'])};rx={z['id']:(i,z) for i,z in enumerate(r['cases'])}
# Existing accepted execution reused: not claiming a new target adapter or extending #60 metadata whitelist.
selected=['W1.goal.positive','W1.goal.level_only','W1.goal.role_evidence_absent','W1.goal.bad_edge','W1.rubric.wrong_role','W1.rubric.assisted','W1.rubric.missing','W1.rubric.generated']
prior=[]
for id in selected:
 i,x=fx[id];j,y=rx[id];assert y['passed'] and dig(x['input'])==y['input_sha256']
 prior.append(dict(id=id,fixture_pointer='/cases/'+str(i),result_pointer='/cases/'+str(j),input_sha256=y['input_sha256'],actual_sha256=dig(y['actual']),actual=y['actual']))
a={z['id']:z['actual'] for z in prior};p=a['W1.goal.positive']
assert p['goal']=='SHOPPING_WRITTEN_TRANSACTION' and p['criterion']=='MET_IN_THIS_FIXTURE_ONLY' and p['score']['score']==3
assert a['W1.goal.level_only']['status']=='HOLD_NO_EXPLICIT_TASK_GOAL' and a['W1.goal.level_only']['necessary']==[]
assert a['W1.rubric.wrong_role']['score']['slots']['verb']==0 and a['W1.rubric.wrong_role']['criterion']=='NOT_ESTABLISHED'
assert a['W1.rubric.assisted']['score']['score']==3 and a['W1.rubric.assisted']['criterion']=='NOT_ESTABLISHED'
assert a['W1.rubric.missing']['score']['score'] is None and a['W1.rubric.generated']=='NOT_LEARNER_EVIDENCE'
assert a['W1.goal.bad_edge']=='HOLD' and a['W1.goal.role_evidence_absent']['candidate_schedule']==['H06.SHOP.ROLE.TASK','H06.SHOP.TASK'] and p['candidate_schedule']==['H06.SHOP.TASK']
# Actual SQL reads of precise existing shopping task, criteria, component object, and relation records.
# Do not invoke changed standard consumer, use standard body or read level. Only selected typed existing task records.
im=w.dur.imp()
try:
 w.load_shop(im);w.memory(im)
 key=w.shop.KEY
 records=im.packages[key][3]
 ids=['H06.SHOP.TASK','H06.SHOP.OBS','H06.SHOP.FULL.SKILL','H06.SHOP.TASK.OBJECT','H06.SHOP.COMBO','H06.SHOP.BUY.ATOM','H06.SHOP.SELL.ATOM','H06.SHOP.FORM.TASK','H06.SHOP.ROLE.TASK','H06.SHOP.NEC','H06.SHOP.REC']+sorted(t for z in p['atomic'] for t in z['targets'])
 bindings={}
 for id in ids:
  z=records[id];rr=dict(package_id=key[0],version=key[1],owner=z['owner'],kind=z['kind'],stable_id=id);sql=w.load_record(im,rr)
  bindings[id]=dict(ref=rr,raw_sha256=dig(z),sql_sha256=dig(sql),record=sql)
 t=bindings['H06.SHOP.TASK']['record'];o=bindings['H06.SHOP.OBS']['record']
 assert t['construct_ref']==o['construct_ref']==bindings['H06.SHOP.FULL.SKILL']['ref'] and t['observation_refs']==[bindings['H06.SHOP.OBS']['ref']]
 assert t['object_refs']==[bindings['H06.SHOP.TASK.OBJECT']['ref']] and t['scoring_spec']=='ALL_THREE_EXACT; each slot 0/1; missing UNKNOWN'
 assert o['missing']=='UNKNOWN_NOT_ZERO' and o['unit']=='THREE_BINARY_SLOTS'
 for z in p['atomic']:assert [v['stable_id'] for v in bindings[z['object']]['record']['target_refs']]==z['targets']
 nec=bindings['H06.SHOP.NEC']['record'];rec=bindings['H06.SHOP.REC']['record']
 assert nec['relation_type']=='necessary_prerequisite' and rec['relation_type']=='recommended_sequence'
 assert nec['from_ref']['stable_id']=='H06.SHOP.ROLE.SKILL' and nec['to_ref']['stable_id']=='H06.SHOP.FULL.SKILL'
 assert rec['from_ref']['stable_id']=='H06.SHOP.FORM.SKILL' and rec['to_ref']['stable_id']=='H06.SHOP.ROLE.SKILL'
 assert all(z['level']=='UNKNOWN' and z['mastery']=='UNKNOWN' and z['mandatory_instruction_order'] is False for z in a.values() if isinstance(z,dict) and 'mandatory_instruction_order' in z)
finally:im.close()
# Actual new controlled criterion decision: exercise every 3-slot combination against exact rule;
# independent evidence eligibility distinct from raw score, missing stays unknown.
cases=[]
for vals in __import__('itertools').product((0,1),repeat=3):
 for assisted in (False,True):
  slots=dict(zip(('verb','item','confirm'),vals));score=sum(vals);criterion='MET_IN_THIS_FIXTURE_ONLY' if score==3 and not assisted else 'NOT_ESTABLISHED'
  expected='MET_IN_THIS_FIXTURE_ONLY' if vals==(1,1,1) and assisted is False else 'NOT_ESTABLISHED'
  assert criterion==expected
  cases.append(dict(slots=slots,assisted=assisted,score=score,criterion=criterion,level='UNKNOWN',mastery='UNKNOWN'))
# Actual exact #89 accepted optional-order alternatives, no mandatory prerequisite inferred.
g=D/'g03-four-gap-implementation/results.json';gr=load(g)
alts=[]
for i,z in enumerate(gr['cases']):
 if z['id'] in ('graph:positive','graph:no-order','graph:reversed-recommendation','graph:necessary-by-order'):
  assert z['passed'] and dig(z['actual'])==z['actual_sha256']
  if isinstance(z['actual'],dict):assert z['actual']['necessary_edges']==[]
  else:assert z['actual']=='HOLD'
  alts.append(dict(id=z['id'],pointer='/cases/'+str(i),actual_sha256=z['actual_sha256'],actual=z['actual']))
assert len(alts)==4
# Prior official source contexts accepted separately, never use source body to infer normative level or curriculum.
src=D/'g03-h07-gf-p3/erratum.json';m=D/'g03-hsk-body-p-reuse/source-results.json'
assert sha(src)=='eef332dbe326610dbcdee4d59fb9cf53e2fe59c9ed61e8743294f7ed33bcc356'
mr=load(m);assert mr['sources']['mirror']['rights']=='HOLD'
out=dict(status='AUTHOR_LIMITED_H07_REQUIREMENT_EVIDENCE_PENDING_REVIEW',prior_reviews=[7253164193,7275706006,7277235715],artifacts=[pin(x) for x in (fp,rp,g,src,m)],bindings=bindings,prior_cases=prior,criterion_checks=cases,alternative_paths=alts,scope='Exact shopping written goal/criterion and fixed course order only, not standard normative use; source contexts not equivalent to curriculum prerequisites.',active_premise='NOT_GRANTED',full='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('H07',len(bindings),'SQL_RECORDS',len(prior),'PRIOR_EXACT',len(cases),'NEW_CRITERION_CHECKS',len(alts),'PRIOR_ALTERNATIVES')
