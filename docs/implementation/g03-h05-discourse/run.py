"""Original finite cross-sentence task evidence. Not a general discourse parser."""
import json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
p=D/'g03-h05-h06-views/results.json';a=load(p)['source'];f=Path(sys.argv[1])/'performance.html';assert sha(f)==a['sha256'] and f.stat().st_size==a['bytes']
source=dict(a,prior_artifact=dict(path=str(p.relative_to(ROOT)),sha256=sha(p),pointer='/source',value_sha256=dig(a)),scope='Prior accepted contextual performance framework only. All new texts and annotations original, no Chinese-specific empirical inference.')
design=[dict(rq=i+'.RQ01',statement=s,residual=r,source=k) for i,s,r,k in (l.split('\t') for l in (H/'design.tsv').read_text().splitlines())]
texts={
 'COH':['小李把红色的书放在桌上。','小王借走了那本红书。','随后，小王说：“我把书还给小李了。”','桌上还放着一本蓝色的书。'],
 'NOTICE':['周四十点在操场举办活动。','如果下雨，活动改在室内。','活动通知尚未说明当天是否下雨。'],
 'STORY':['九点，小李到了车站。','九点十分，公交车进站。','小李说自己可能迟到。','记录没有说明公交车为何晚到。'],
 'EXPLAIN':['给初学者：比较三分之一和二分之一。','比较前，可把两个分数改写为六分之二和六分之三。','分母相同且为正时，分子较大的分数较大。','所以三分之一小于二分之一。'],
 'ARG':['有人建议图书馆延长开放时间。','观察记录显示，五名学生希望晚上借书。','工作人员表示晚班人手不足。','目前没有完整成本或需求调查。'],
 'SHIFT':['交接时间：周三九点。','设备状态：待检查。','只有值班主管可以授权启动。','本任务仅模拟信息交接，不启动设备。'],
 'FORM':['申请表需要姓名与预约日期。','若任一项缺失，先询问申请人。','资料完整后仍需机构审核。'],
 'TECH':['供维修人员阅读：断电后检查连接。','连接检查后记录结果。','未得到授权不得启动。'],
 'REGISTER':['内部群聊：周三九点开会，会议室A。','正式书面通知：会议定于周三九时在A会议室举行。']
}
def bind(x,key):
 return x.get('text_id')==key and x.get('text_pin')==dig(texts[key])
def obs(v,choices,correct):
 if v is None:return None
 if v not in choices:return 'HOLD'
 return int(v==correct)
def evaluate(x):
 k=x['kind']
 if k=='cohesion':
  if not bind(x,'COH') or x['mention'] not in ('L2_RED_BOOK','L3_REPORTED_I','L4_BLUE_BOOK'):return 'HOLD'
  options={'L2_RED_BOOK':['L1_RED_BOOK'],'L3_REPORTED_I':['L2_XIAOWANG'],'L4_BLUE_BOOK':['L4_BLUE_BOOK']}[x['mention']]
  if x['response'] not in ('L1_RED_BOOK','L2_XIAOWANG','L4_BLUE_BOOK',None):return 'HOLD'
  return dict(candidates=options,sequence_marker='随后' if x['mention']=='L3_REPORTED_I' else None,score=None if x['response'] is None else int(x['response'] in options),scope='FIXED_ANNOTATED_CONTEXT_ONLY',general_coreference='UNKNOWN')
 if k=='coherence':
  if not bind(x,'NOTICE') or x['weather'] not in ('RAIN','NO_RAIN','UNKNOWN') or x['goal']!='FIND_ANNOUNCED_LOCATION':return 'HOLD'
  if x['weather']=='RAIN':place='INDOOR';lines=[2]
  elif x['weather']=='NO_RAIN':place='PLAYGROUND';lines=[1,2]
  else:place=None;lines=[1,2,3]
  if x['response'] not in ('INDOOR','PLAYGROUND',None):return 'HOLD'
  return dict(location=place,support_lines=lines,main_topic='ANNOUNCED_EVENT_LOCATION_AND_RAIN_CONDITION',score=None if place is None or x['response'] is None else int(x['response']==place),actual_weather='UNKNOWN')
 if k=='narrative':
  if not bind(x,'STORY') or x['order'] not in (['ARRIVE','BUS'],['BUS','ARRIVE'],None) or x['causal_claim'] not in ('BUS_CAUSED_LATENESS','UNKNOWN'):return 'HOLD'
  return dict(order_score=None if x['order'] is None else int(x['order']==['ARRIVE','BUS']),report='POSSIBLE_LATENESS_REPORTED',causal_supported=x['causal_claim']=='UNKNOWN',actual_cause='UNKNOWN',support_lines=[1,2,3,4])
 if k=='explain':
  if not bind(x,'EXPLAIN') or x['audience']!='BEGINNER' or type(x['parts'])is not list or any(v not in ('CONCEPT','EXAMPLE','RULE','CONCLUSION') for v in x['parts']) or len(set(x['parts']))!=len(x['parts']):return 'HOLD'
  if x['equivalent'] not in (['2/6','3/6'],['3/6','2/6'],None):return 'HOLD'
  return dict(coverage=len(x['parts']),missing=[v for v in ('CONCEPT','EXAMPLE','RULE','CONCLUSION') if v not in x['parts']],example_score=None if x['equivalent'] is None else int(x['equivalent']==['2/6','3/6']),understanding='UNKNOWN')
 if k=='argument':
  if any(v is not None and type(v) is not int for v in (x['claim_line'],x['support_line'],x['counter_line'])):return 'HOLD'
  if not bind(x,'ARG') or x['claim_line'] not in (1,2,3,4,None) or x['support_line'] not in (1,2,3,4,None) or x['counter_line'] not in (1,2,3,4,None):return 'HOLD'
  return dict(claim_score=None if x['claim_line'] is None else int(x['claim_line']==1),support_score=None if x['support_line'] is None else int(x['support_line']==2),counter_score=None if x['counter_line'] is None else int(x['counter_line']==3),missing_evidence_line=4,actual_decision='UNKNOWN')
 if k=='handover':
  if not bind(x,'SHIFT') or x['actor'] not in ('SHIFT_WORKER','SUPERVISOR') or x['request'] not in ('REPORT','START') or x['answer'] not in ('PENDING_CHECK','READY',None):return 'HOLD'
  return dict(time='周三九点',status_score=obs(x['answer'],('PENDING_CHECK','READY'),'PENDING_CHECK'),route='REPORT_ONLY' if x['request']=='REPORT' else 'HOLD_NO_ACTUAL_AUTHORITY',simulated_authorizer=x['actor']=='SUPERVISOR',actual_authority='UNBOUND',actual_execution=False)
 if k=='form':
  if not bind(x,'FORM') or type(x['fields'])is not dict or any(k not in ('name','date') or type(v)is not str or not v.strip() for k,v in x['fields'].items()):return 'HOLD'
  missing=[k for k in ('name','date') if k not in x['fields']]
  return dict(missing=missing,next='ASK_MISSING' if missing else 'SUBMIT_FOR_REVIEW_SIMULATION_ONLY',actual_filing=False,actual_acceptance='UNKNOWN')
 if k=='technical':
  if not bind(x,'TECH') or x['term'] not in ('RECORD_CHECK_RESULT','RESTART_DEVICE',None) or x['audience'] not in ('MAINTENANCE','GENERAL') or x['steps'] not in (['POWER_OFF','CHECK','RECORD'],['CHECK','POWER_OFF','RECORD'],['POWER_OFF','CHECK'],None):return 'HOLD'
  return dict(audience_match=x['audience']=='MAINTENANCE',term_score=None if x['term'] is None else int(x['term']=='RECORD_CHECK_RESULT'),sequence_score=None if x['steps'] is None else int(x['steps']==['POWER_OFF','CHECK','RECORD']),authorization_required=True,actual_skill='UNKNOWN',actual_execution=False)
 if k=='register':
  if x['choice'] is not None and type(x['choice']) is not int:return 'HOLD'
  if not bind(x,'REGISTER') or x['context'] not in ('INTERNAL_CHAT','FORMAL_NOTICE','UNKNOWN') or x['choice'] not in (1,2,None):return 'HOLD'
  allowed=[1,2] if x['context']=='UNKNOWN' else [1 if x['context']=='INTERNAL_CHAT' else 2]
  return dict(candidates=allowed,score=None if len(allowed)>1 or x['choice'] is None else int(x['choice'] in allowed),shared_facts=['周三','九点','A会议室'],general_register='UNKNOWN')
 if k=='politeness':
  if x['goal']!='REQUEST_HELP' or x['preference'] not in ('DIRECT','OPTIONAL','UNKNOWN') or x['burden'] not in ('SMALL','LARGE') or x['relation'] not in ('PEER','SUPERVISOR') or type(x['choice'])is not str or x['choice'] not in ('CONTINUE','DECLINE'):return 'HOLD'
  # A declared task policy, not a cultural politeness model.
  opts=[dict(strategy='DIRECT_REQUEST',eligible=x['choice']=='CONTINUE' and x['preference']=='DIRECT' and x['burden']=='SMALL'),dict(strategy='OPTIONAL_REQUEST',eligible=x['choice']=='CONTINUE' and x['preference']=='OPTIONAL'),dict(strategy='ASK_PREFERENCE',eligible=x['choice']=='CONTINUE' and (x['preference']=='UNKNOWN' or x['preference']=='DIRECT' and x['burden']=='LARGE'))]
  return dict(alternatives=opts,suggested=next((v['strategy'] for v in opts if v['eligible']),None),relation_recorded=x['relation'],culture_used=False,actual_politeness='UNKNOWN')
 return 'HOLD'
cases=[]
def ck(r,v,i,x,y):
 a=evaluate(x);assert canon(a)==canon(y),(r,i,a,y)
 cases.append(dict(rq=r+'.RQ01',view=v,id=r+':'+i,input=x,input_sha256=dig(x),author_expected=y,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def vs(r,b,items):
 for v,i,p,y in items:ck(r,v,i,dict(b,**p),y)
def base(k,t,**kw):return dict(kind=k,text_id=t,text_pin=dig(texts[t]),**kw)
A='FORWARD';N='COUNTEREXAMPLE';C='INTERVENTION'
def CO(c,s):return dict(candidates=[c],sequence_marker='随后' if c=='L2_XIAOWANG' else None,score=s,scope='FIXED_ANNOTATED_CONTEXT_ONLY',general_coreference='UNKNOWN')
vs('H05.03.01',base('cohesion','COH',mention='L2_RED_BOOK',response='L1_RED_BOOK'),[(A,'red',{},CO('L1_RED_BOOK',1)),(N,'blue',dict(response='L4_BLUE_BOOK'),CO('L1_RED_BOOK',0)),(A,'pronoun',dict(mention='L3_REPORTED_I',response='L2_XIAOWANG'),CO('L2_XIAOWANG',1)),(N,'pin',dict(text_pin='0'*64),'HOLD'),(N,'missing',dict(response=None),CO('L1_RED_BOOK',None))])
def W(p,l,s):return dict(location=p,support_lines=l,main_topic='ANNOUNCED_EVENT_LOCATION_AND_RAIN_CONDITION',score=s,actual_weather='UNKNOWN')
vs('H05.03.02',base('coherence','NOTICE',weather='UNKNOWN',goal='FIND_ANNOUNCED_LOCATION',response='PLAYGROUND'),[(N,'unknown',{},W(None,[1,2,3],None)),(A,'rain',dict(weather='RAIN',response='INDOOR'),W('INDOOR',[2],1)),(A,'dry',dict(weather='NO_RAIN'),W('PLAYGROUND',[1,2],1)),(N,'wrong',dict(weather='RAIN'),W('INDOOR',[2],0)),(N,'foreign',dict(text_id='ARG'),'HOLD')])
def T(s,c):return dict(order_score=s,report='POSSIBLE_LATENESS_REPORTED',causal_supported=c,actual_cause='UNKNOWN',support_lines=[1,2,3,4])
vs('H05.03.03',base('narrative','STORY',order=['ARRIVE','BUS'],causal_claim='UNKNOWN'),[(A,'order',{},T(1,True)),(N,'causal',dict(causal_claim='BUS_CAUSED_LATENESS'),T(1,False)),(N,'reversed',dict(order=['BUS','ARRIVE']),T(0,True)),(N,'missing',dict(order=None),T(None,True))])
def E(n,m,s):return dict(coverage=n,missing=m,example_score=s,understanding='UNKNOWN')
parts=['CONCEPT','EXAMPLE','RULE','CONCLUSION']
vs('H05.03.04',base('explain','EXPLAIN',audience='BEGINNER',parts=parts,equivalent=['2/6','3/6']),[(A,'all',{},E(4,[],1)),(N,'missing',dict(parts=['CONCEPT','RULE']),E(2,['EXAMPLE','CONCLUSION'],1)),(N,'wrong',dict(equivalent=['3/6','2/6']),E(4,[],0)),(N,'duplicate',dict(parts=parts+['RULE']),'HOLD'),(N,'audience',dict(audience='UNKNOWN'),'HOLD')])
def ARG(a,b,c):return dict(claim_score=a,support_score=b,counter_score=c,missing_evidence_line=4,actual_decision='UNKNOWN')
vs('H05.03.05',base('argument','ARG',claim_line=1,support_line=2,counter_line=3),[(A,'all',{},ARG(1,1,1)),(N,'counter-wrong',dict(counter_line=2),ARG(1,1,0)),(N,'no-support',dict(support_line=None),ARG(1,None,1)),(N,'wrong-claim',dict(claim_line=4),ARG(0,1,1)),(N,'pin',dict(text_pin='0'*64),'HOLD'),(N,'bool-line',dict(claim_line=True),'HOLD')])
def HN(s,r,a):return dict(time='周三九点',status_score=s,route=r,simulated_authorizer=a,actual_authority='UNBOUND',actual_execution=False)
vs('H05.04.03',base('handover','SHIFT',actor='SHIFT_WORKER',request='REPORT',answer='PENDING_CHECK'),[(A,'report',{},HN(1,'REPORT_ONLY',False)),(N,'wrong',dict(answer='READY'),HN(0,'REPORT_ONLY',False)),(N,'start',dict(request='START'),HN(1,'HOLD_NO_ACTUAL_AUTHORITY',False)),(N,'supervisor',dict(actor='SUPERVISOR',request='START'),HN(1,'HOLD_NO_ACTUAL_AUTHORITY',True)),(N,'missing',dict(answer=None),HN(None,'REPORT_ONLY',False))])
def FF(m,n):return dict(missing=m,next=n,actual_filing=False,actual_acceptance='UNKNOWN')
vs('H05.04.04',base('form','FORM',fields={'name':'合成角色A','date':'周三'}),[(A,'complete',{},FF([],'SUBMIT_FOR_REVIEW_SIMULATION_ONLY')),(N,'date',dict(fields={'name':'合成角色A'}),FF(['date'],'ASK_MISSING')),(N,'all',dict(fields={}),FF(['name','date'],'ASK_MISSING')),(N,'blank',dict(fields={'name':' '}),'HOLD'),(N,'foreign',dict(fields={'phone':'synthetic'}),'HOLD')])
def TE(a,s,t=1):return dict(audience_match=a,term_score=t,sequence_score=s,authorization_required=True,actual_skill='UNKNOWN',actual_execution=False)
vs('H05.04.05',base('technical','TECH',audience='MAINTENANCE',term='RECORD_CHECK_RESULT',steps=['POWER_OFF','CHECK','RECORD']),[(A,'sequence',{},TE(True,1)),(N,'wrong',dict(steps=['CHECK','POWER_OFF','RECORD']),TE(True,0)),(N,'missing',dict(steps=['POWER_OFF','CHECK']),TE(True,0)),(N,'audience',dict(audience='GENERAL'),TE(False,1)),(N,'no-answer',dict(steps=None),TE(True,None)),(N,'term-wrong',dict(term='RESTART_DEVICE'),TE(True,1,0)),(N,'term-missing',dict(term=None),TE(True,1,None))])
def RE(c,s):return dict(candidates=c,score=s,shared_facts=['周三','九点','A会议室'],general_register='UNKNOWN')
vs('H05.05.01',base('register','REGISTER',context='INTERNAL_CHAT',choice=1),[(A,'chat',{},RE([1],1)),(A,'formal',dict(context='FORMAL_NOTICE',choice=2),RE([2],1)),(N,'mismatch',dict(context='FORMAL_NOTICE'),RE([2],0)),(N,'unknown',dict(context='UNKNOWN'),RE([1,2],None)),(N,'bool-choice',dict(choice=True),'HOLD')])
def PO(e,s,r='PEER'):return dict(alternatives=[dict(strategy=n,eligible=v) for n,v in zip(('DIRECT_REQUEST','OPTIONAL_REQUEST','ASK_PREFERENCE'),e)],suggested=s,relation_recorded=r,culture_used=False,actual_politeness='UNKNOWN')
vs('H05.05.02',dict(kind='politeness',goal='REQUEST_HELP',preference='DIRECT',burden='SMALL',relation='PEER',choice='CONTINUE'),[(C,'direct',{},PO([True,False,False],'DIRECT_REQUEST')),(C,'optional',dict(preference='OPTIONAL'),PO([False,True,False],'OPTIONAL_REQUEST')),(C,'unknown',dict(preference='UNKNOWN'),PO([False,False,True],'ASK_PREFERENCE')),(C,'burden',dict(burden='LARGE'),PO([False,False,True],'ASK_PREFERENCE')),(C,'relation',dict(relation='SUPERVISOR'),PO([True,False,False],'DIRECT_REQUEST','SUPERVISOR')),(N,'decline',dict(choice='DECLINE'),PO([False,False,False],None)),(N,'culture',dict(preference='CULTURE_ASSUMED'),'HOLD')])
assert len({c['id'] for c in cases})==len(cases) and {c['rq'] for c in cases}=={z['rq'] for z in design}
save('results.json',dict(status='AUTHOR_FINITE_DISCOURSE_PENDING_INDEPENDENT_REVIEW',source=source,design=design,texts=texts,cases=cases,real_learner=False,full_RQ=0))
print('CLAIMS',len(design),'CASES',len(cases))
