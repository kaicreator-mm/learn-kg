"""Actual changed graph-bound S2 and distinct G19 observation, scripted research only."""
import argparse,copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
from build import R,H,OLD,NEW,COMMON,V0,V1,FV,walk
D=H.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def load(p):return json.loads(p.read_text())
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('--review114',type=Path,required=True);a=p.parse_args()
 review=load(a.review114);need(review['id']==7307111609 and sha(review['body'].encode())=='891995ca1449163fd231a3d803ceec355dfdd6728e19c8aa52fb84d80196bcba' and 'VERDICT=ACCEPT_SCOPED_EXACT_S2_RECEIPT_COMPOSITION_AND_DELIVERY_CLOSURE_INPUTS' in review['body'],'REVIEW')
 pins={'docs/implementation/g03-hsk-delivery-closure/s2-composition.json':'b7ea1362aa3db084632ef908f3922775d228e624da1d2807b96bdbe8db86a1c8','docs/implementation/g03-hsk-core-delivery-preview/catalog.json':'7ce7e77abae00402ee02fa285bb883f40c0502e81993b9ec8d4eda4d9a77b599','docs/implementation/g03-hsk-core-semantics-r2/core.json':'4ab79488983bec57bfe90356ddb1c5001c3e1b5f9751e2fb31b6b159c4591801','knowledge/v0.1.0/chinese-core-semantics-v02/chinese.manifest.json':'ba326242d90a63b10b08a94a2d6dde65972aaee7aa33d2c919185e6e91ea81f7','docs/implementation/process-cumulative/semantic_checks.py':'a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99','docs/implementation/f-composition-preparation/semantic_checks.py':'63cf12ae1d3d8e4ef00e741e0eb8fa9c1acaa81d3e51bad82d484727769b8b5d','docs/implementation/g03-hsk-core-text-loop/capture.py':'cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c','tools/knowledge_import/importer.py':'3375388b3e3eef3b7ede1c25ac25a85851a4d1ef9644fe959331d4c7fe1f9110','docs/implementation/db01/canonical.schema.json':'909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd','docs/implementation/db01/mapping-contract.json':'f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a','docs/implementation/if01/interface-contract.json':'2fe5d0e90f83ac81848dbbc43151a844ac15b62a2f7eff87559a7c18ad376131'}
 for path,h in pins.items():need(sha((R/path).read_bytes())==h,'PIN:'+path)
 P=module('finite_process',D/'process-cumulative/semantic_checks.py');legacy=module('legacy',D/'f-composition-preparation/semantic_checks.py')
 def raw(folder,pkg):
  m=load(folder/(pkg+'.manifest.json'));d={}
  for f in m['files']:
   b=(folder/f['path']).read_bytes();need(sha(b)==f['sha256'],'SHARD')
   for row in map(json.loads,b.splitlines()):need(row['stable_id'] not in d,'DUP');d[row['stable_id']]=row
  return d
 old=raw(OLD,'chinese');new=raw(NEW,'chinese');need(len(old)==531 and len(new)==533 and set(new)-set(old)=={'H06.CORE.G19.READ.RETEST','H06.CORE.G19.READ.RETEST.OBJECT'},'DELTA')
 need(all(walk(copy.deepcopy(new[id]),'chinese',V1,V0)==row for id,row in old.items()),'MECHANICAL_REBIND')
 design=load(H/'design.json');core=load(D/'g03-hsk-core-semantics-r2/core.json');gs={g['id']:g for g in core['constructions']}
 cat=load(D/'g03-hsk-core-delivery-preview/catalog.json');bindings={b['id']:{k:v for k,v in b.items() if k!='id'} for b in cat['items']}
 plan=load(D/'g03-hsk-delivery-closure/s2-composition.json');need(set(design['s2']['task_ids'])==set(plan['permitted_task_bindings']) and all(dig(bindings[id])==h for id,h in plan['permitted_task_bindings'].items()),'APPROVED_NINE')
 sys.path.insert(0,str(R));from tools.knowledge_import.importer import Importer,ManifestPin,parse
 manifests={};pins2={}
 for folder,pkg in [(NEW,'chinese'),(COMMON,'learning-process')]:
  p=folder/(pkg+'.manifest.json');m=load(p);key=(pkg,m['version']);h=sha(p.read_bytes());manifests[key]=ManifestPin(p.relative_to(R).as_posix(),h);pins2[p.relative_to(R).as_posix()]=h
 key=('chinese',V1);fk=('learning-process',FV);im=Importer(R,mode='research',catalog=manifests)
 def ref(pkg,ver,owner,kind,id):return dict(package_id=pkg,version=ver,owner=owner,kind=kind,stable_id=id)
 def sql(ref):
  k=(ref['package_id'],ref['version']);mapping=im.mapping['record_tables'][ref['kind']];fields=list(mapping['fields'])
  v=im.connections[k].execute('SELECT '+','.join('"'+x+'"' for x in fields)+' FROM "'+mapping['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*k,ref['stable_id'],ref['kind'],ref['owner'])).fetchone()
  need(v is not None,'SQL_ID');return {f:parse(x.encode()) if mapping['fields'][f]['encoding']=='CANONICAL_JSON' else x for f,x in zip(fields,v)}
 cap=D/'g03-hsk-core-text-loop/capture.py';count=0;trusted={};remaining=20;seen={}
 def capture(projection,response):
  nonlocal count
  b=canon(projection);cp=subprocess.run([sys.executable,'-I',str(cap),response],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
  q=json.loads(cp.stdout);need(q['id']==projection['id'] and q['received_sha256']==sha(b) and q['response']==response and q['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT','CAPTURE');count+=1
  return q,sha(cp.stdout)
 def task(id):
  tr=ref('chinese',V1,'H06','TaskSpec',id);t=sql(tr);ob=t['object_refs'][0];obj=sql(ob);obs=t['observation_refs'][0];need(sql(obs)['construct_ref']==t['construct_ref'],'OBS')
  if id.endswith('.RETEST'):
   g=design['retest'];goal=g['goal'];good=g['key'];opts=g['options'];prompt=g['prompt'];v='T1';s='S1'
  else:
   oldb=bindings[id];goal=oldb['goal'];g=gs[goal];k=oldb['modality'];good,bad=(g['key'],g['distractor']) if k=='READ' else (g['fill'],g['wrong']);opts=[good,bad] if int(goal[1:])%2 else [bad,good];prompt=g['example']+'\n'+g['question'] if k=='READ' else g['cloze'];v=oldb['task_version'];s=oldb['scoring_version']
   nt=walk(copy.deepcopy(t),'chinese',V1,V0);no=walk(copy.deepcopy(obj),'chinese',V1,V0)
   need(dig(nt)==oldb['task_projection_sha256'] and dig(no)==oldb['object_projection_sha256'] and dig([t['scoring_spec'],good])==oldb['rubric_sha256'],'OLD_EXACT_BINDING')
  need(prompt==t['prompt'] and ref('chinese',V1,'H04','Construction','H04.CORE.'+goal) in obj['target_refs'],'GOAL')
  projection=dict(id=id,modality='TEXT',prompt=prompt,options=opts,task_version=v)
  if id in bindings:need(dig(projection)==bindings[id]['projection_sha256'],'OLD_PROJECTION')
  return dict(task=tr,object=ob,construct=t['construct_ref'],observation=obs,goal=goal,task_version=v,scoring_version=s,projection=projection,key=good,rubric_sha256=dig([t['scoring_spec'],good]),targets=obj['target_refs'])
 def debit(id,cost,evidence):
  nonlocal remaining
  cp=dict(session='HSK-115-SCRIPTED',version='V1',remaining=remaining,seen=dict(seen));e=dict(id=id,session=cp['session'],version='V1',type='OBSERVATION',cost=cost,evidence_id=dig(evidence))
  out=P.p10(dict(exit=False,authorized=True,resume_requested=True,checkpoint=cp,checkpoint_sha256=P.dig(cp),session=cp['session'],version='V1',events=[e]));need(out['remaining']==remaining-cost and out['new_events']==1,'BUDGET');remaining=out['remaining'];seen[id]=P.dig(e);return out
 try:
  report=im.run(fk);need([(x['records'],x['typed_refs']) for x in report['packages']]==[(533,1475),(14,46)],'IMPORT')
  fref=ref('learning-process',FV,'F05','CompositionSpec','F05.S2.COMPOSITION');comp=sql(fref);guard=sql(comp['condition_refs'][0]);allowed={r['stable_id']:r for r in comp['input_refs'] if r['kind']=='TaskSpec'}
  need(set(allowed)==set(plan['permitted_task_bindings']) and guard['combination']=='ALL' and guard['unknown']=='HOLD','GRAPH')
  need(len(comp['output_refs'])==4 and all(sql(r)['effect']=='DEFINITION_ONLY' for r in comp['output_refs']),'GRAPH_OUTPUT')
  # All nine successor binding projections reconciled, only one new S2 transport.
  tasks={id:task(id) for id in allowed}
  def run(b,response):
   sel=P.p08(dict(exit=False,budget=remaining,goal=b['goal'],authorized=True,estimate_status='BOUNDED',options=[dict(id=b['task']['stable_id'],cost=4,goal=b['goal'],construct_preserved=True,accessible=True,authorized=True)],learner_selection=b['task']['stable_id']));need(sel['status']=='CANDIDATE_SELECTED_NOT_EXECUTED','SELECT')
   q,h=capture(b['projection'],response)
   score=P.p06(dict(task_version=b['task_version'],observed_task_version=b['projection']['task_version'],scoring_version=b['scoring_version'],expected_scoring_version=b['scoring_version'],response_status='OBSERVED',key=b['key'],response=q['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
   need(isinstance(score,dict),'SCORE');z=dict(task=b['task'],construct=b['construct'],observation=b['observation'],binding_sha256=dig(b),receipt=q,stdout_sha256=h,score=score,selection=sel)
   z['checkpoint']=debit(b['task']['stable_id'],4,z);trusted[dig(z)]=copy.deepcopy(z);return z
  def make_wire(b,z):return dict(expected_scoring_version=b['scoring_version'],response=dict(status='OBSERVED',value=z['receipt']['response'],task_version=b['task_version']),score=dict(status='OBSERVED',value=z['score']['score'],scoring_version=b['scoring_version'],denominator=1),self_report=dict(status='MISSING'),estimate=dict(status='NOT_RUN'))
  def channel(b,z,w):
   id=b['task']['stable_id']
   if id not in allowed or allowed[id]!=b['task'] or tasks[id]!=b:return 'HOLD'
   if trusted.get(dig(z))!=z or z['binding_sha256']!=dig(b):return 'HOLD'
   for c in guard['clauses']:
    val=w
    for part in c['field'].split('.'):val=val.get(part) if isinstance(val,dict) else None
    if c['op']!='EQ' or type(val)!=type(c['value']) or val!=c['value']:return 'HOLD'
   if w!=make_wire(b,z):return 'HOLD'
   return dict(channels=dict(response=dict(status='OBSERVED',value=w['response']['value'],task_version='T2'),score=dict(status='SCORED',value=w['score']['value'],scoring_version='S2',denominator=1),self_report=dict(status='UNKNOWN',reason='MISSING'),estimate=dict(status='NOT_ESTIMATED')),combined_mastery='NOT_INFERRED',composition=fref,guard=comp['condition_refs'][0])
  b=tasks['H06.CORE.G08.READ'];z=run(b,'是否明天八点见');wire=make_wire(b,z);actual=channel(b,z,wire);need(actual['channels']['score']['value']==1 and legacy.f05(wire)=='HOLD','CHANNEL')
  mismatch=channel(b,z,wire|{'score':wire['score']|{'scoring_version':'S1'}});need(mismatch=='HOLD','MISMATCH')
  x=task('H06.CORE.G19.READ');y=task('H06.CORE.G19.READ.RETEST')
  need(x['task']!=y['task'] and x['object']!=y['object'] and x['construct']==y['construct'] and x['observation']==y['observation'] and x['goal']==y['goal']=='G19' and x['targets']==y['targets'] and x['projection']['prompt']!=y['projection']['prompt'],'DISTINCT')
  first=run(x,'没钱');need(first['score']['score']==0 and first['score']['update']=='REQUEST_DISCRIMINATING_OBSERVATION','ERROR')
  fp=dict(id='FEEDBACK.G19',modality='TEXT',prompt='请核对句子中明确说明的原因。尚不能确定错误原因。',options=['收到'],task_version='T1');q,h=capture(fp,'收到');fb=dict(receipt=q,stdout_sha256=h,input_task=first['task'],input_score_sha256=dig(first['score']),no_answer=True);fb['checkpoint']=debit('FEEDBACK.G19',2,fb)
  last=run(y,'公交车停运');need(last['score']['score']==1 and last['score']['category']=='INDEPENDENT_TASK_ONLY','RETEST_SCORE')
  ch=legacy.f05(make_wire(y,last));need(ch['combined_mastery']=='NOT_INFERRED','S1')
  need(count==4 and remaining==6,'TOTAL')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) and not c.execute('PRAGMA foreign_key_check').fetchall() for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSE')
 out=dict(status='ACTUAL_CANDIDATE_GRAPH_BOUND_S2_AND_DISTINCT_G19_RETEST',review114=7307111609,manifest_pins=pins2,import_result=report,old_semantic_records_unchanged=531,added_core_records=2,common_records=14,exact_s2_binding_reconciliations=9,s2=dict(observation=z,channels=actual,legacy='HOLD',mismatch=mismatch),retest=dict(initial=first,feedback=fb,distinct=last,channels=ch,goal='G19',same_construct=True,independent_item='SCRIPTED_NO_HINT_NOT_REAL_LEARNER',retention='UNKNOWN',transfer='UNKNOWN',mastery='UNKNOWN'),actual_transports=count,budget=dict(initial=20,remaining=remaining),connections_closed=True,active_registration='UNCHANGED',qualification='PENDING_INDEPENDENT_DELTA_REVIEW',release='HOLD')
 (H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print('547 records / 1521 refs; 531 unchanged, 9 binding reconciliations, 4 new captures, S2 mismatch HOLD; G19 distinct score 0->1, budget20->6')
if __name__=='__main__':main()
