"""Build fixed input-only fixtures; never call the implementation under test."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def seal(e):e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});return e
def main():
 sp=D/'v01-shopping-cq/results.json';lp=D/'v01-current-projection/lifecycle-results.json';rv=D/'v01-durable-cq/revision-results.json';work=D/'v01-resource-authority/full-suite-worklist.json'
 s=load(sp);l=load(lp);r=load(rv);w=load(work)
 assert sha(sp)=='1782fede5cc4a62693a9bfb7e98d09ef967442bbb4181b7ae15ad2c4fcb4a7e3'
 assert sha(lp)=='ed7672046e4b8ee9469d132e1b297acbe7a483a63dcd4de5a6baf56a7627e266'
 assert sha(rv)=='3c51cfa4d7eb1444f979b9c237adfe801b3d0146b819190e7cb64d0179a0bdaa'
 assert sha(work)=='5347d9c8fb30e8562221d319b0aa735a6d167b2e931672b5bde5f5d513b3ffde'
 graph=next(x['input'] for x in s['cases'] if x['id']=='CQ01.graph')
 e=copy.deepcopy(next(x['input'] for x in s['cases'] if x['id']=='CQ15.slot.2'))
 e['id']='W145.SHOP.INDEPENDENT';e['time']=500;e['context']=dict(payer='旅客',giver='店员',speaker='旅客',item='地图',confirmed=False);e['response']=dict(verb='买',item='地图',confirm='纠正');seal(e)
 role=copy.deepcopy(next(x['input']['events'][2] for x in s['cases'] if x['id']=='CQ20.bound_chain'))
 role['id']='W145.SHOP.ROLE';role['time']=490;role['response']={'PAYER':'买','GIVER':'卖'};seal(role)
 lexemes=[dict(package_id='chinese',version='0.1.0-shopping-candidate-1',kind='Lexeme',owner='H03',stable_id='H03.SHOP.'+z+'.LEXEME') for z in ('BUY','SELL')]
 base=dict(lexeme_refs=lexemes,goal='SHOPPING_WRITTEN_TRANSACTION',mode='SYNTHETIC_TEXT_FIXTURE',graph=graph,event=e,event_pin=e['sha256'],role_event=role,role_pin=role['sha256'],exit=False,permission=True)
 cases=[]
 def add(id,cq,mode,x):cases.append(dict(id=id,cq=cq,mode=mode,input=x,input_sha256=dig(x)))
 add('W1.goal.positive','CQ01','goal',base)
 add('W1.goal.level_only','CQ01','goal',dict(goal=None,level='HSK3',exit=False,permission=True))
 add('W1.goal.role_evidence_absent','CQ01','goal',dict(base,role_event=None,role_pin=None))
 add('W1.goal.bad_edge','CQ01','goal',dict(base,graph=[dict(graph[0],automatic_transitive=True)]+graph[1:]))
 add('W1.rubric.independent','CQ15','goal',base)
 for name,patch in [('wrong_role',{'response':dict(e['response'],verb='卖')}),('assisted',{'hint':True}),('missing',{'response':None}),('generated',{'generated':True,'actor':'AI'})]:
  v=seal(dict(e,**patch));add('W1.rubric.'+name,'CQ15','goal',dict(base,event=v,event_pin=v['sha256']))
 add('W1.rubric.word_list','CQ15','goal',dict(goal=None,word_list=['买','卖'],exit=False,permission=True))
 add('W1.objects.schedule','CQ16','goal',base)
 add('W1.objects.duplicate_relation','CQ16','goal',dict(base,graph=graph+[graph[0]]))
 add('W1.objects.duplicate_lexeme','CQ16','goal',dict(base,lexeme_refs=lexemes+[lexemes[0]]))
 add('W1.objects.role_wrong','CQ16','goal',dict(base,role_event=seal(dict(role,response={'PAYER':'卖','GIVER':'买'})),role_pin=seal(dict(role,response={'PAYER':'卖','GIVER':'买'}))['sha256']))
 add('W1.objects.exit','CQ16','goal',dict(base,exit=True))
 # Both subjects share a type, not task/construct/key. New independent variant
 # follows assisted response on a separate exact problem.
 routes={}
 for route in l['routes']:
  domain=route['domain'];a,b=map(copy.deepcopy,route['events'][1:3])
  a['id']='W145.'+domain+'.ASSISTED';a['hint_used']=True;seal(a)
  b['id']='W145.'+domain+'.RETEST';seal(b)
  fact=dict(relation='TASK_CONSTRUCT',from_ref=a['task_ref'],to_ref=a['construct_ref'])
  routes[domain]=dict(fact_bindings=[fact],domain=domain,strategy='INDEPENDENT_RETEST_AFTER_ASSISTANCE',events=[a,b],pins={a['id']:a['sha256'],b['id']:b['sha256']},exit=False,permission=True)
 add('W4.strategy.both','CQ11','subjects',dict(routes=list(routes.values())))
 add('W4.strategy.wrong_type','CQ11','subjects',dict(routes=[dict(routes['ZH'],strategy='AUDIO_TONE_REVIEW'),routes['MATH']]))
 add('W4.strategy.cross_subject','CQ11','subjects',dict(routes=[dict(routes['ZH'],events=routes['MATH']['events'],pins=routes['MATH']['pins']),routes['MATH']]))
 add('W4.routes.both','CQ25','subjects',dict(routes=list(routes.values())))
 add('W4.routes.duplicate_fact','CQ25','subjects',dict(routes=[dict(routes['ZH'],fact_bindings=routes['ZH']['fact_bindings']*2),routes['MATH']]))
 add('W4.routes.wrong_fact_type','CQ25','subjects',dict(routes=[dict(routes['ZH'],fact_bindings=[dict(routes['ZH']['fact_bindings'][0],to_ref=routes['ZH']['events'][0]['observation_ref'])]),routes['MATH']]))
 add('W4.routes.unknown_domain','CQ25','subjects',dict(routes=[dict(routes['ZH'],domain='EN'),routes['MATH']]))
 add('W4.routes.repeated_domain','CQ25','subjects',dict(routes=[routes['ZH'],routes['ZH']]))
 add('W4.routes.wrong_pin','CQ25','subjects',dict(routes=[dict(routes['ZH'],pins={k:'0'*64 for k in routes['ZH']['pins']}),routes['MATH']]))
 # Fixed reviewed simulation protocol and old/new candidate tuple.
 add('W5.evaluation.fixed','CQ14','evaluation',dict(protocol=r['protocol_input'],source='SYNTHETIC',measurements=[dict(group='INTERVENTION',correct=3,total=4,window='IMMEDIATE'),dict(group='COMPARATOR',correct=2,total=4,window='IMMEDIATE')],exit=False,permission=True))
 add('W5.evaluation.real_unbound','CQ14','evaluation',dict(protocol=dict(r['protocol_input'],data_kind='OBSERVED'),source='OBSERVED',measurements=[],exit=False,permission=True))
 add('W5.evaluation.wrong_plan','CQ14','evaluation',dict(protocol=dict(r['protocol_input'],analysis_plan_sha256='0'*64),source='SYNTHETIC',measurements=[],exit=False,permission=True))
 for name in ('approved_fixture','unapproved','direct_write','publication','wrong_expected','missing_stage'):add('W5.revision.'+name,'CQ24','revision',dict(operation=name,old=r['old_snapshot'],new=r['new_snapshot'],proposal=r['proposal'],approval=r['fixture_approval'],protocol=r['protocol_input']))
 for name in ('roundtrip','missing_package','wrong_version','orphan','tamper','before_replace','after_replace'):add('W5.restore.'+name,'CQ26','restore',dict(operation=name,old=r['old_snapshot'],new=r['new_snapshot']))
 ids={'CQ01','CQ15','CQ16','CQ11','CQ25','CQ14','CQ24','CQ26'}
 assert {c['cq'] for c in cases}==ids and len({c['id'] for c in cases})==len(cases)
 out=dict(status='INPUT_FIXTURES_ONLY_ORACLE_NOT_SEALED',registered_head=w['registered_head'],registered_tree=w['registered_tree'],source_pins={str(p.relative_to(ROOT)):sha(p) for p in (sp,lp,rv,work)},requirements=[x for x in w['rows'] if x['id'] in ids],cases=cases)
 (HERE/'fixtures.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('FIXTURE_INPUTS',len(cases),len(ids))
if __name__=='__main__':main()
