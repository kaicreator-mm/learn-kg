"""Fixed input-only tasks; no evaluator calls or oracle construction."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def seal(e):e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});return e
def main():
 sh=D/'v01-shopping-cq/results.json';li=D/'v01-current-projection/lifecycle-results.json';v=ROOT/'evidence/tasks/V01/V01-FORMAL-01.json'
 assert sha(v)=='472dec0a82d0d4f11a6ffb0059e58cd1df5f4182c9790ee3cf03b11c03573b6c'
 shop=next(c['input'] for c in load(sh)['cases'] if c['id']=='CQ15.slot.2')
 zh=next(r['events'][1] for r in load(li)['routes'] if r['domain']=='ZH')
 tm=1700000000
 def event(domain,stage,i,presentation,response):
  src=shop if domain=='SHOP' else zh
  subject='SYNTHETIC-ZH';session='G03-STRUCTURE-'+domain
  return seal(dict(id=domain+'-'+stage,domain=domain,stage=stage,subject=subject,actor=subject,session=session,task_ref=src['task_ref'],construct_ref=src['construct_ref'],observation_ref=src['observation_ref'],task_version='T1',scoring_version='S1',modality='TEXT',hint=False,generated=False,clock='G03-FIXTURE-UTC',observed_at=tm+i,recorded_at=tm+i+1,presentation=presentation,response=response))
 # Different input representation: explicit role labels vs join payment and
 # item handover by transaction ID and match an independent proposed statement.
 s1=event('SHOP','IMMEDIATE',0,dict(kind='DIRECT_ROLE',payer='顾客',giver='店员',speaker='顾客',item='伞',confirmed=True),dict(verb='买',item='伞',confirm='确认'))
 s2=event('SHOP','DELAYED',86400,dict(kind='DIRECT_ROLE',payer='旅客',giver='售货员',speaker='售货员',item='地图',confirmed=False),dict(verb='卖',item='地图',confirm='纠正'))
 s3=event('SHOP','TRANSFER',86500,dict(kind='TRANSACTION_RECORDS',target='T2',speaker='摊主',payment=[dict(id='T1',from_='游客',to='店员',amount=10),dict(id='T2',from_='学生',to='摊主',amount=5)],handover=[dict(id='T2',from_='摊主',to='学生',item='笔记本'),dict(id='T1',from_='店员',to='游客',item='水')],proposal=dict(id='T2',speaker='摊主',verb='买',item='笔记本')),dict(verb='卖',item='笔记本',confirm='纠正'))
 # Direct single proposition vs reconcile a request with the correct row in a schedule.
 z1=event('CONFIRM','IMMEDIATE',0,dict(kind='DIRECT_TIME',requested_hour=8,actual_hour=8),'CONFIRM')
 z2=event('CONFIRM','DELAYED',86400,dict(kind='DIRECT_TIME',requested_hour=9,actual_hour=10),'DISCONFIRM')
 z3=event('CONFIRM','TRANSFER',86500,dict(kind='SCHEDULE_RECORDS',target='A2',request=dict(id='A2',hour=11),schedule=[dict(id='A1',hour=9),dict(id='A2',hour=11)]),'CONFIRM')
 cases=[]
 def add(id,domain,events,**kw):
  x=dict(domain=domain,events=copy.deepcopy(events),pins={e['id']:e['sha256'] for e in events},exit=False,permission=True,**kw)
  cases.append(dict(id=id,cq=['CQ04','CQ22'],input=x,input_sha256=dig(x)))
 def patch(e,**kw):return seal(dict(e,**kw))
 for domain,ev in [('SHOP',[s1,s2,s3]),('CONFIRM',[z1,z2,z3])]:
  a,b,c=ev;add(domain+'.positive',domain,ev)
  add(domain+'.wrong_response',domain,[a,b,patch(c,response={'verb':'买','item':'笔记本','confirm':'纠正'} if domain=='SHOP' else 'DISCONFIRM')])
  add(domain+'.same_family',domain,[a,b,patch(c,presentation=b['presentation'])])
  add(domain+'.assisted',domain,[a,b,patch(c,hint=True)])
  add(domain+'.generated',domain,[a,b,patch(c,actor='AI',generated=True)])
  add(domain+'.different_subject',domain,[a,b,patch(c,subject='OTHER',actor='OTHER')])
  add(domain+'.short_delay',domain,[a,patch(b,observed_at=tm+1,recorded_at=tm+2),c])
  add(domain+'.wrong_construct',domain,[a,b,patch(c,construct_ref={})])
  add(domain+'.repeat_id',domain,[a,b,patch(c,id=b['id'])])
  p=copy.deepcopy(c['presentation'])
  if domain=='SHOP':p['payment'].append(copy.deepcopy(p['payment'][1]))
  else:p['schedule'].append(copy.deepcopy(p['schedule'][1]))
  add(domain+'.duplicate_source',domain,[a,b,patch(c,presentation=p)])
  p=copy.deepcopy(c['presentation']);p['target']='MISSING'
  add(domain+'.unresolved_target',domain,[a,b,patch(c,presentation=p)])
  add(domain+'.wrong_clock',domain,[a,b,patch(c,clock='OTHER')])
  p=copy.deepcopy(c);p['response']='TAMPER';add(domain+'.tampered',domain,[a,b,p])
  add(domain+'.missing_transfer',domain,[a,b])
 out=dict(status='INPUT_ONLY_ORACLE_NOT_SEALED',registered_head='cfe5f7b9aa17be325c46dc273b7fe45fd469f32f',source_pins={p.relative_to(ROOT).as_posix():sha(p) for p in (sh,li,v)},cases=cases)
 (HERE/'fixtures.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('INPUTS',len(cases))
if __name__=='__main__':main()
