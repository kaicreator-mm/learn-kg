"""Exact local task/observation binding for the #107 finite binary text path.
Candidate only: no general construct equivalence, normative membership or activation.
"""
import copy, hashlib, json, re, subprocess, sys
from pathlib import Path
H=Path(__file__).resolve().parent; R=H.parents[2]; D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin,parse
sys.path.insert(0,str(D/'process-cumulative'))
from semantic_checks import p06
BASE='0b90f3991d7e694ab0d5c53586aa34465f00e6e4'
OLD=D/'g03-hsk-core-text-loop'; B=R/'knowledge/v0.1.0/chinese-confirmation-text-v01'
P=R/'knowledge/v0.1.0/chinese-cumulative-r2'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def require(v,msg):
 if not v:raise ValueError(msg)
def read_sql(im,r):
 k=r['package_id'],r['version'];s=im.mapping['record_tables'][r['kind']]
 names=list(s['fields']);c=im.connections[k]
 row=c.execute('SELECT '+','.join('"'+n+'"' for n in names)+' FROM "'+s['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*k,r['stable_id'],r['kind'],r['owner'])).fetchone()
 require(row is not None,'MISSING_RECORD')
 return {n:parse(v.encode()) if s['fields'][n]['encoding']=='CANONICAL_JSON' else v for n,v in zip(names,row)}
def verify_binding(im,b):
 require(b['scope']=='FINITE_BINARY_CONFIRMATION_PARENT_RULE_ONLY','SCOPE')
 for role in ('task','construct','observation','object'):
  t=b['local'][role];require(dig(read_sql(im,t['ref']))==t['projection_sha256'],'LOCAL_IDENTITY_OR_CONTENT')
 t=read_sql(im,b['local']['task']['ref']);o=read_sql(im,b['local']['observation']['ref'])
 require(t['construct_ref']==o['construct_ref']==b['local']['construct']['ref'] and t['observation_refs']==[b['local']['observation']['ref']] and t['object_refs']==[b['local']['object']['ref']],'LOCAL_EDGE')
 require(dig(t['scoring_spec'])==b['rubric_sha256'],'RUBRIC')
 return t
def score(im,b,event,received):
 t=verify_binding(im,b)
 require(event['binding_sha256']==dig(b),'BINDING')
 require(all(event[k]==b['local'][k]['ref'] for k in ('task','construct','observation')),'OBSERVATION_IDENTITY')
 require(event['task_version']==b['task_version'] and event['scoring_version']==b['scoring_version'],'VERSION')
 require(event['projection_sha256']==b['projection_sha256']==received['received_sha256'] and received['id']==b['id'],'PROJECTION')
 require(received['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT' and event['response']==received['response'],'RESPONSE')
 require(event['response'] in ('对','不对'),'NO_OBSERVATION')
 v=p06(dict(task_version=b['task_version'],observed_task_version=event['task_version'],scoring_version=event['scoring_version'],expected_scoring_version=b['scoring_version'],response_status='OBSERVED',key=b['key'],response={'对':'CONFIRM','不对':'DISCONFIRM'}[event['response']],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
 require(isinstance(v,dict),'SCORING')
 return dict(local_task=event['task'],local_construct=event['construct'],local_observation=event['observation'],binding_sha256=dig(b),score=v['score'],parent_rule='P06_FINITE_BINARY_ONLY',mastery='UNKNOWN')
def main():
 mf=B/'chinese.manifest.json';require(sha(mf)=='cbc0cb9074add99a062eefa54d3a790abf0e3ac7a25010bdfe770b4843677847','LOCAL_MANIFEST')
 prior=OLD/'results.json';require(sha(prior)=='f2db8b1c6da3d70171b8584256435dfd4e54bf7b1b6a863290b33297fd0c06b6','PRIOR')
 hist=load(prior);oldpins={r['ref']['stable_id']:r for r in hist['typed_record_reads']}
 source=P/'H06.jsonl';require(sha(source)=='452c1ba5366083f8ba0312aca65fd77fc478405f9a90d0aec1c07b8cc4c67e89','PARENT_FILE')
 parent={r['stable_id']:r for r in map(json.loads,source.open())}
 lesson=load(OLD/'lesson.json');m=load(mf);k=(m['package_id'],m['version'])
 im=Importer(R,mode='research',catalog={k:ManifestPin(mf.relative_to(R).as_posix(),sha(mf))})
 rows=[];out=[];negative=[]
 try:
  ir=im.run(k);require(ir['packages'][0]['records']==54 and ir['packages'][0]['typed_refs']==103,'IMPORT')
  par={}
  for role,id in [('task','H06.CONFIRM.TASK'),('construct','H06.CONFIRM.SKILL'),('observation','H06.CONFIRM.OBS'),('object','H06.CONFIRM.OBJECT')]:
   r=parent[id];p=oldpins[id];fields=im.mapping['record_tables'][r['kind']]['fields'];require(dig({f:r[f] for f in fields})==p['sql_sha256'],'PARENT_PROJECTION')
   par[role]=dict(ref=p['ref'],projection_sha256=p['sql_sha256'],raw_record_sha256=dig(r))
  pt=parent['H06.CONFIRM.TASK'];po=parent['H06.CONFIRM.OBS'];require(pt['construct_ref']==po['construct_ref']==par['construct']['ref'] and pt['observation_refs']==[par['observation']['ref']] and pt['object_refs']==[par['object']['ref']],'PARENT_EDGES')
  require('确认或否认' in pt['scoring_spec'],'PARENT_RULE')
  hours={'六':6,'七':7,'八':8,'九':9,'十':10}
  ans={'INIT':'对','CHECK':'对','RETEST':'不对','DELAY':'对','NOVEL':'不对'}
  for item in lesson['items']:
   id=item['id'];ids={'task':'H06.TEXT.TASK.'+id,'construct':'H06.TEXT.SKILL','observation':'H06.TEXT.OBS','object':'H06.TEXT.OBJECT'}
   loc={role:dict(ref=oldpins[z]['ref'],projection_sha256=oldpins[z]['sql_sha256']) for role,z in ids.items()}
   t=read_sql(im,loc['task']['ref']);prompt=t['prompt']
   if item['family']=='DIRECT_TIME':
    match=re.fullmatch(r'安排：明天([六七八九十])点在[^。]+见。\n问：明天([六七八九十])点见，对吗？',prompt)
    require(match is not None,'PROMPT_FAMILY');actual,requested=map(hours.get,match.groups())
   else:
    match=re.fullmatch(r'明天预约表：甲：([六七八九十])点；乙：([六七八九十])点。\n甲问：我明天([六七八九十])点见，对吗？',prompt)
    require(match is not None,'PROMPT_FAMILY');actual,distractor,requested=map(hours.get,match.groups());require(distractor==item['distractor'],'DISTRACTOR')
   require((actual,requested)==(item['actual'],item['requested']),'ITEM_FACTS')
   projection=dict(id=id,modality='TEXT',prompt=prompt,options=['对','不对'],task_version='T1')
   b=dict(id=id,scope='FINITE_BINARY_CONFIRMATION_PARENT_RULE_ONLY',status='CANDIDATE_PENDING_INDEPENDENT_REVIEW',local=loc,parent=par,task_version='T1',scoring_version='S1',rubric_sha256=dig(t['scoring_spec']),projection_sha256=dig(projection),family=item['family'],key='CONFIRM' if actual==requested else 'DISCONFIRM',limits='No general equivalence, productive correction scoring, learner, mastery, level or active selection')
   verify_binding(im,b);rows.append(b)
   # Actual separate endpoint; no answer field supplied in presentation.
   cp=subprocess.run([sys.executable,'-I',str(OLD/'capture.py'),ans[id]],input=canon(projection),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
   received=json.loads(cp.stdout);event=dict(binding_sha256=dig(b),task=loc['task']['ref'],construct=loc['construct']['ref'],observation=loc['observation']['ref'],task_version='T1',scoring_version='S1',projection_sha256=dig(projection),response=received['response'])
   result=score(im,b,event,received);out.append(dict(event=event,actual_received=received,stdout_sha256=hashlib.sha256(cp.stdout).hexdigest(),result=result))
  require([r['result']['score'] for r in out]==[0,1,1,1,1],'SCORES')
  e=out[0]['event'];recv=out[0]['actual_received']
  for label,patch in [('wrong_task',{'task':rows[1]['local']['task']['ref']}),('wrong_observation',{'observation':par['observation']['ref']}),('stale_rubric_version',{'scoring_version':'S0'}),('foreign_projection',{'projection_sha256':rows[1]['projection_sha256']})]:
   try:score(im,rows[0],e|patch,recv)
   except ValueError as exc:negative.append(dict(case=label,result='REFUSED',reason=str(exc)))
   else:raise AssertionError(label)
  require(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 require(not im.connections,'CLOSE')
 save(H/'bindings.json',dict(status='CANDIDATE_NOT_ACTIVE',review=7293163352,base=BASE,prior=pin(prior),local_manifest=pin(mf),parent_source=pin(source),rows=rows))
 save(H/'results.json',dict(status='ACTUAL_LOCAL_IDENTITY_SCORE_ADAPTER_CANDIDATE',binding_manifest=pin(H/'bindings.json'),actual=out,negative=negative,import_result=ir,connections_closed=True,prior_parent_sql='REUSE_EXACT_107_WITNESS_NOT_REIMPORT',actual_learner='NONE',release='HOLD'))
 print('5 exact local bindings / 5 actual local score transports / 4 targeted refusals; prior parent witness reused')
if __name__=='__main__':main()
