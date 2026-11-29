"""Fixed new input cases and exact synthetic grant registry; no evaluator calls."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def seal(e):e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});return e
def main():
 paths=[D/'g03-structural-transfer/fixtures.json',D/'g03-structural-transfer/execution/results.json',D/'v01-full-w23/fixtures.json',D/'v01-resource-authority/draft-results.json',ROOT/'evidence/tasks/V01/V01-FORMAL-01.json']
 st,sr,w23,dr,v=map(load,paths);assert sr['passed']==28 and sr['oracle_comment']==7253712356
 cases=[]
 def add(id,mode,x):cases.append(dict(id=id,mode=mode,input=x,input_sha256=dig(x)))
 # Separate actual prerequisite check (target lookup and record join, not
 # vocabulary); recorded prior to novel response, exact target and source.
 for name in ('positive','wrong_response'):
  x=copy.deepcopy(next(c['input'] for c in st['cases'] if c['id']=='SHOP.'+name))
  e=x['events'][2];p=e['presentation']
  q=seal(dict(id='G03.JOIN.CHECK',subject=e['subject'],actor=e['subject'],session=e['session'],clock=e['clock'],observed_at=e['observed_at']-2,recorded_at=e['observed_at']-1,source_sha256=dig(p),target='T2',payment_from='学生',payment_to='摊主',handover_from='摊主',handover_to='学生',item='笔记本',hint=False,generated=False))
  x.update(prerequisite=q,prerequisite_pin=q['sha256'],goal='SHOPPING_WRITTEN_TRANSACTION')
  add('SHOP.'+name,'shopping',x)
  if name=='positive':base=x
 for field,value in [('target','T1'),('payment_from','摊主'),('item','水'),('source_sha256','0'*64),('hint',True),('generated',True),('subject','OTHER'),('clock','OTHER'),('observed_at',base['events'][2]['observed_at'])]:
  q=seal(dict(base['prerequisite'],**{field:value}));add('SHOP.prerequisite_'+field,'shopping',dict(base,prerequisite=q,prerequisite_pin=q['sha256']))
 add('SHOP.prerequisite_missing','shopping',dict(base,prerequisite=None,prerequisite_pin=None))
 add('SHOP.wrong_goal','shopping',dict(base,goal='CONFIRMATION'))
 add('SHOP.bad_pin','shopping',dict(base,prerequisite_pin='0'*64))
 x=copy.deepcopy(base);x['events'][2]['hint']=True;seal(x['events'][2]);x['pins'][x['events'][2]['id']]=x['events'][2]['sha256'];add('SHOP.assisted','shopping',x)
 # Exact previously reviewed private original draft and offline response chain.
 z=copy.deepcopy(next(c['input'] for c in w23['cases'] if c['id']=='W3.CQ08.reviewed_draft'))
 assert any(canon(q)==canon(z['draft']) for q in dr['drafts'])
 a,f,b=z['events'];draft_hash=dig(z['draft'])
 grants=[]
 for e,stage,role in zip((a,f,b),('INITIAL','FEEDBACK','RETEST'),('LEARNER','FACILITATOR','LEARNER')):
  grants.append(dict(id='G03.TEXT.'+stage,stage=stage,role=role,actor=e['actor'],subject=e['subject'],session=e['session'],task_ref=e['task_ref'],task_version='T1',draft_sha256=draft_hash,event_sha256=e['sha256'],purpose='OFFLINE_SYNTHETIC_TEXT_ONLY',issued_at=e['observed_at']-1,expires_at=e['observed_at']+1))
 reg=dict(status='EXACT_SYNTHETIC_GRANTS_NOT_REAL_AUTHORITY',draft_sha256=draft_hash,grants=grants)
 (HERE/'grants.json').write_text(json.dumps(reg,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 profile=dict(id='G03.LOCAL.TEXT',task_ref=a['task_ref'],task_version='T1',device='LOCAL_UTF8_FILE',audio_device=False,requested_construct='READING',draft_sha256=draft_hash,tested_at=a['observed_at']-1,valid_until=b['observed_at']+1)
 reg['environment']=profile
 (HERE/'grants.json').write_text(json.dumps(reg,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 req=[dict(grant_id=g['id'],actor=g['actor'],role=g['role'],subject=g['subject'],session=g['session'],task_ref=g['task_ref'],task_version=g['task_version'],draft_sha256=draft_hash,purpose=g['purpose'],now=e['observed_at']) for e,g in zip((a,f,b),grants)]
 base=dict(z,requests=req,environment=profile,environment_pin=dig(profile),mode='OFFLINE_SYNTHETIC_TEXT_ONLY',original_goal='LISTENING',selected_goal='READING',selection='ADJUST_CHALLENGE',opt_in=True,budget=2,publication=False,exit=False,permission=True)
 add('TEXT.adapt_and_project','text',base)
 add('TEXT.no_opt_in','text',dict(base,opt_in=False))
 add('TEXT.no_audio_substitution','text',dict(base,selected_goal='LISTENING'))
 add('TEXT.real_authority','text',dict(base,mode='ACTUAL_LEARNER'))
 add('TEXT.publication','text',dict(base,publication=True))
 add('TEXT.exit','text',dict(base,exit=True))
 add('TEXT.denied','text',dict(base,permission=False))
 add('TEXT.budget','text',dict(base,budget=1))
 add('TEXT.forced_choice','text',dict(base,selection='FORCED_STREAK'))
 for field,value in [('task_ref',{}),('device','UNKNOWN'),('valid_until',a['observed_at']),('audio_device',True),('draft_sha256','0'*64)]:
  p=dict(profile,**{field:value});add('TEXT.env_'+field,'text',dict(base,environment=p,environment_pin=dig(p)))
 for field,value in [('grant_id','OTHER'),('role','REVIEWER'),('actor','AI'),('now',grants[1]['expires_at']),('task_version','T2'),('purpose','ACTUAL_DELIVERY')]:
  rr=copy.deepcopy(req);rr[1][field]=value;add('TEXT.grant_'+field,'text',dict(base,requests=rr))
 x=copy.deepcopy(base);x['draft']['initial']['hints']=['CONFIRM'];add('TEXT.unreviewed_draft','text',x)
 x=copy.deepcopy(base);x['events'][2]['generated']=True;seal(x['events'][2]);x['pins'][x['events'][2]['id']]=x['events'][2]['sha256'];add('TEXT.generated_retest','text',x)
 out=dict(status='INPUT_ONLY_ORACLE_NOT_SEALED',registered_head='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f',source_pins={p.relative_to(ROOT).as_posix():sha(p) for p in paths},grant_sha256=sha(HERE/'grants.json'),cases=cases)
 (HERE/'fixtures.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('INPUTS',len(cases))
if __name__=='__main__':main()
