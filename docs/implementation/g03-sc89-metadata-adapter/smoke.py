"""Representative actual positive and high-value negative paths, author smoke."""
import sys,copy,json
from pathlib import Path
from adapter import evaluate,dig,BINDING
from broker import Broker
H=Path(__file__).resolve().parent;p=Broker(sys.argv[1]);b=p.binding;rows=[]
def ref(id):return copy.deepcopy(b['records'][id]['ref'])
def request(op):
 route=b['routes'][op]
 q=dict(operation=op,binding_sha256=BINDING,mode='RESTRICTED_RESEARCH',purpose='METADATA_ONLY',consent=True,exit=False,route_id=route['route_id'],consumer=ref(route['consumer']),edge_path=[copy.deepcopy(b['edges'][k]) for k in route['path']],goal=dict(construct=ref('H06.CONFIRM.SKILL'),goal='CONFIRMATION',task=ref('H06.CONFIRM.TASK'),task_version='T1',target_explicit=True))
 if op=='A01_GOAL_OBJECT':q['object']=ref('H06.CONFIRM.OBJECT')
 if op=='A05_RETENTION':
  q.update(clock=copy.deepcopy(b['clock']),scoring_version='S1',observation=ref('H06.CONFIRM.OBS'),events=[])
  for i,k in enumerate(('IMMEDIATE','DELAYED','NOVEL')):
   q['events'].append(dict(actor='SYNTHETIC-ZH',assisted=False,clock_id=b['clock']['id'],construct=ref('H06.CONFIRM.SKILL'),generated=False,id='E'+str(i),independent=True,instance='T'+str(i),novelty_verified=i==2,observation=ref('H06.CONFIRM.OBS'),observed_at=100*(i+1),phase=k,problem=dict(actual_hour=10 if i!=1 else 9,requested_hour=9,prior_proposition=True,request_function_verified=True),recorded_at=100*(i+1)+1,response='DISCONFIRM',scoring_version='S1',session='SC89-SESSION',task=ref('H06.CONFIRM.TASK'),task_version='T1'))
 return q
def ck(id,q,status,n,config=b):
 before=dig(q);p.log.clear();p.sql.clear();a=evaluate(q,config,p)
 assert dig(q)==before and a['status']==status and a['trace']==p.log and len(p.sql)==n and all(s.startswith('SELECT ') for _,s in p.sql) and not a['effects'],(id,a,p.sql)
 rows.append(dict(id=id,status=status,reason=a['reason'],sql_count=n,observed=copy.deepcopy(p.log),output_sha256=dig(a)))
 return a
try:
 for op,n in [('F01_GOAL',4),('A01_GOAL_OBJECT',5),('A05_RETENTION',5)]:
  q=request(op);a=ck(op,q,'RESTRICTED_METADATA_CANDIDATE',n);a['result']['goal']['goal']='MUTATED';assert ck(op+'-repeat',q,'RESTRICTED_METADATA_CANDIDATE',n)['result']['goal']['goal']=='CONFIRMATION'
 q=request('A05_RETENTION');a=ck('retention-prefix',dict(q,events=q['events'][:1]),'RESTRICTED_METADATA_CANDIDATE',5);assert a['result']['observations']['DELAYED']['score'] is None
 a=ck('retention-wrong',q,'RESTRICTED_METADATA_CANDIDATE',5);assert [a['result']['observations'][k]['score'] for k in ('IMMEDIATE','DELAYED','NOVEL')]==[1,0,1]
 for id,q,s in [('stop',dict(q,exit=True),'STOP'),('refuse',dict(q,consent=False),'REFUSE'),('normative',dict(q,purpose='STANDARD_NORMATIVE_REQUIRED'),'HOLD'),('wrong-goal',dict(q,goal=dict(q['goal'],goal='OTHER')),'HOLD'),('wrong-route',dict(q,route_id='OTHER'),'HOLD'),('wrong-path',dict(q,edge_path=[]),'HOLD')]:ck(id,q,s,0)
 x=copy.deepcopy(q);x['events'][1]['assisted']=True;ck('assisted',x,'HOLD',0)
 x=copy.deepcopy(q);x['events'][1]['instance']=x['events'][0]['instance'];ck('duplicate',x,'HOLD',0)
 x=copy.deepcopy(q);x['events'][1]['observed_at']=1;ck('time',x,'HOLD',0)
 ck('missing-binding',q,'HOLD',0,None);p.observed='0'*64;ck('observed-mismatch',q,'HOLD',0);p.observed=BINDING
finally:p.close()
out=dict(status='AUTHOR_SMOKE_NOT_INDEPENDENT',cases=rows,verified_files=p.verified_file_count,actual_selects=sum(z['sql_count'] for z in rows),full='NOT_GRANTED')
(H/'smoke-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('SC89',len(rows),'SELECT',out['actual_selects'],'FILES',p.verified_file_count)
