"""Finite original K08 methods using fixed synthetic observations; no diagnosis."""
import json,hashlib,sys,importlib.util,copy
from pathlib import Path
from fractions import Fraction
from html.parser import HTMLParser
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
w=mod('w23_k08',D/'v01-full-w23/run.py');dur=w.dur
class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.v=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,x):
  if not self.skip:self.v.append(x)
def main():
 src=Path(sys.argv[1]);sources=[]
 for id,file,url,pin,terms in [
 ('SRL','panadero.html','https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2017.00422/full','bc00efd3d1f382ce2102ee9a1f3a6253bae12fbd8f684278d7e582611530b779',['judgments of learning','self-efficacy','emotion regulation','motivation regulation','context']),
 ('SDT','sdt.html','https://selfdeterminationtheory.org/the-theory/','12edc19a02fda82894e6c315a930c4adfc1e9dbf9d2af3e484c8ae4688d1157d',['autonomy, competence, and relatedness','intrinsic motivation','extrinsic'])]:
  p=src/file;assert sha(p)==pin;t=Text();t.feed(p.read_text());s=' '.join(' '.join(t.v).split());assert all(x.lower() in s.lower() for x in terms)
  sources.append(dict(id=id,url=url,sha256=pin,body_sha256=hashlib.sha256(s.encode()).hexdigest(),anchors=[hashlib.sha256(x.encode()).hexdigest() for x in terms],scope='Framework/review background only; not validation of exact original measurement and support methods.',rights='HOLD'))
 fp=D/'v01-full-w23/fixtures.json';rp=D/'v01-full-w23/execution/results.json'
 assert sha(fp)=='b32ad19b8c2d478c97814d13e58604c5106954856ecf08d587e81a70d841fa2f'
 assert sha(rp)=='1f932c5d621aca60650545b556e6db4b05d564e2f875dfd4fb3f3a9b497c2e79'
 f={c['id']:c for c in load(fp)['cases']};old={c['id']:c['actual'] for c in load(rp)['cases']}
 im=dur.imp()
 try:
  obs={}
  for tag,id in [('CORRECT','W2.CQ06.correct'),('INCORRECT','W2.CQ06.incorrect'),('ASSISTED','W2.CQ05.assisted'),('MISSING','W2.CQ05.missing')]:
   x=f[id]['input'];e=x['event'];key,p=w.observe_event(im,e,x['event_pin']);assert p==old[id]['P06']
   obs[tag]=dict(event=e,case=id,pin=x['event_pin'],derived_key=key,P06=p)
  assert obs['CORRECT']['P06']['score']==1 and obs['INCORRECT']['P06']['score']==0
  cases=[]
  def run(rq,view,fn,x,y):
   z=fn(x);assert canon(z)==canon(y),(rq,view,z,y);cases.append(dict(rq='K08.'+rq+'.RQ01',view=view,input=x,input_sha256=dig(x),actual=z,author_expected=y,passed=True))
  def four(rq,fn,inputs,expected):
   for v,x,y in zip(('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'),inputs,expected):run(rq,v,fn,x,y)
  def event(tag,pin):
   r=obs.get(tag);return r if r and r['pin']==pin else None
  def bind(tag):return dict(tag=tag,pin=obs[tag]['pin'])
  c,i,a,m=map(bind,('CORRECT','INCORRECT','ASSISTED','MISSING'))
  # Explicit self-report event reference and respondent; actual F05 + P06.
  def channels(x):
   if set(x)!={'observation','report','context'}:return 'HOLD'
   if x['context'] not in ('TIMED','UNTIMED','UNKNOWN'):return 'HOLD'
   r=event(**x['observation'])
   if not r:return 'HOLD'
   e,p=r['event'],r['P06'];sr=x['report']
   if sr is not None and (type(sr)is not dict or set(sr)!={'event_id','actor','value'} or sr['event_id']!=e['id'] or sr['actor']!=e['subject'] or sr['value'] not in ('WORRIED','NOT_WORRIED')):return 'HOLD'
   q=dict(expected_scoring_version='S1',response=dict(status='MISSING') if p['score'] is None else dict(status='OBSERVED',value=e['response'],task_version='T1'),self_report=dict(status='MISSING') if sr is None else dict(status='OBSERVED',value=sr['value'],respondent='LEARNER'),score=dict(status='MISSING') if p['score'] is None else dict(status='OBSERVED',value=p['score'],scoring_version='S1',denominator=1),estimate=dict(status='NOT_RUN'))
   z=dur.f.f05(q);assert isinstance(z,dict) and z['combined_mastery']=='NOT_INFERRED'
   return dict(context=x['context'],report=z['channels']['self_report'],score=z['channels']['score'],support=p['category'],diagnosis='NOT_PERFORMED',cause='UNKNOWN')
  def report(tag,v):
   e=obs[tag]['event'];return dict(event_id=e['id'],actor=e['subject'],value=v)
  xc=dict(observation=c,report=report('CORRECT','WORRIED'),context='TIMED')
  xi=dict(observation=i,report=None,context='UNTIMED')
  def ch_exp(ctx,sr,score,support):
   return dict(context=ctx,report=dict(status='UNKNOWN',reason='MISSING') if sr is None else dict(status='SELF_REPORTED',value=sr),score=dict(status='SCORED',value=score,scoring_version='S1',denominator=1) if score is not None else dict(status='UNKNOWN',reason='MISSING'),support=support,diagnosis='NOT_PERFORMED',cause='UNKNOWN')
  ec=ch_exp('TIMED','WORRIED',1,'INDEPENDENT_TASK_ONLY');ei=ch_exp('UNTIMED',None,0,'ERROR')
  def chview(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(channels(v),dict) and channels(v)['report'].get('value')=='WORRIED']
   return channels(x)
  four('02.02',chview,[xc,dict(candidates=[xc,xi]),xi,dict(xc,report=report('INCORRECT','WORRIED'))],[ec,[0],ei,'HOLD'])
  run('02.02','MISSING',channels,dict(observation=m,report=None,context='UNKNOWN'),ch_exp('UNKNOWN',None,None,'MISSING'))
  # Recovery and regulation: actual typed P07 advice; not an emotion detector.
  def recovery(x):
   if set(x)!={'observation','chosen','exit','decline','paused','accessible','cost','report','goal'}:return 'HOLD'
   r=event(**x['observation'])
   if not r or type(x['exit'])is not bool or type(x['decline'])is not bool or type(x['paused'])is not bool or type(x['accessible'])is not bool or x['report'] not in ('FRUSTRATED','WORRIED','UNKNOWN') or x['goal']!='CONFIRMATION':return 'HOLD'
   state=dur.initial()
   y=dur.p07(im,state,exit=x['exit'],declined=x['decline'],paused=x['paused'],selected=x['chosen'],accessible=x['accessible'],cost=x['cost'])
   return dict(feedback=r['P06']['update'],task_score=r['P06']['score'],report=x['report'],decision=y,execution='NOT_PERFORMED',emotion_change='UNKNOWN')
  rx=dict(observation=i,chosen='ADJUST_CHALLENGE',exit=False,decline=False,paused=False,accessible=True,cost=1,report='FRUSTRATED',goal='CONFIRMATION')
  def rex(decision,report='FRUSTRATED'):return dict(feedback='REQUEST_DISCRIMINATING_OBSERVATION',task_score=0,report=report,decision=decision,execution='NOT_PERFORMED',emotion_change='UNKNOWN')
  def rv(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(recovery(v),dict) and recovery(v)['decision']=='SUGGEST_ADJUST_CHALLENGE']
   return recovery(x)
  four('02.03',rv,[rx,dict(candidates=[rx,dict(rx,decline=True)]),dict(rx,paused=True),dict(rx,exit=True)],[rex('SUGGEST_ADJUST_CHALLENGE'),[0],rex('PAUSE'),rex('STOP')])
  run('02.03','DECLINE',rv,dict(rx,decline=True),rex('DEFER'))
  rest=dict(rx,chosen='REST',report='WORRIED',cost=0)
  def reg(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(recovery(v),dict) and recovery(v)['decision']=='SUGGEST_REST']
   return recovery(x)
  four('02.05',reg,[rest,dict(candidates=[rest,dict(rest,decline=True)]),dict(rest,chosen='ADJUST_CHALLENGE',accessible=False),dict(rest,cost=3)],[rex('SUGGEST_REST','WORRIED'),[0],rex('HOLD','WORRIED'),rex('HOLD','WORRIED')])
  # Finite low-response competing explanation evidence. These are stipulated
  # context observations, not inferred affect or a classifier.
  def reasons(x):
   if set(x)!={'observation','value','challenge','environment'} or x['value'] not in ('LOW_SELF_REPORT','HIGH_SELF_REPORT','UNKNOWN') or x['challenge'] not in ('EASY_SELF_REPORT','HARD_SELF_REPORT','MATCHED_SELF_REPORT','UNKNOWN') or x['environment'] not in ('BLOCKED','AVAILABLE','UNKNOWN'):return 'HOLD'
   r=event(**x['observation'])
   if not r:return 'HOLD'
   ev=[]
   if x['value']=='LOW_SELF_REPORT':ev.append('LOW_VALUE_SELF_REPORT')
   if x['challenge'] in ('EASY_SELF_REPORT','HARD_SELF_REPORT'):ev.append('CHALLENGE_MISMATCH_SELF_REPORT')
   if x['environment']=='BLOCKED':ev.append('ENVIRONMENT_OBSTRUCTION_STIPULATED')
   return dict(response_status=r['event']['response_status'],evidence=ev,unresolved=['VALUE','CHALLENGE','ENVIRONMENT','OTHER'],boredom='UNKNOWN',causal_attribution='UNKNOWN')
  br=dict(observation=m,value='UNKNOWN',challenge='UNKNOWN',environment='BLOCKED')
  er=lambda ev:dict(response_status='MISSING',evidence=ev,unresolved=['VALUE','CHALLENGE','ENVIRONMENT','OTHER'],boredom='UNKNOWN',causal_attribution='UNKNOWN')
  def bv(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(reasons(v),dict) and 'ENVIRONMENT_OBSTRUCTION_STIPULATED' in reasons(v)['evidence']]
   return reasons(x)
  br2=dict(br,value='LOW_SELF_REPORT',challenge='EASY_SELF_REPORT',environment='AVAILABLE')
  four('02.04',bv,[br,dict(candidates=[br,br2]),br2,dict(br,environment='UNKNOWN')],[er(['ENVIRONMENT_OBSTRUCTION_STIPULATED']),[0],er(['LOW_VALUE_SELF_REPORT','CHALLENGE_MISMATCH_SELF_REPORT']),er([])])
  # Predictions attached to fixed actual task evidence (synthetic reports).
  def pred(tag,p):
   r=obs[tag];e=r['event'];return dict(observation=bind(tag),event_id=e['id'],actor=e['subject'],session=e['session'],task=e['task_ref'],construct=e['construct_ref'],task_version='T1',score_version='S1',clock=e['clock'],target_at=e['observed_at'],reported_at=e['observed_at']-1,target='THIS_TASK_CORRECTNESS',scale='PROBABILITY_PERCENT',probability_percent=p)
  def pair(x):
   if type(x)is not dict or set(x)!=set(pred('CORRECT',25)):return 'HOLD'
   r=event(**x['observation'])
   if not r:return 'HOLD'
   e,p=r['event'],r['P06']
   if any(x[k]!=v for k,v in dict(event_id=e['id'],actor=e['subject'],session=e['session'],task=e['task_ref'],construct=e['construct_ref'],task_version='T1',score_version='S1',clock=e['clock'],target_at=e['observed_at'],target='THIS_TASK_CORRECTNESS',scale='PROBABILITY_PERCENT').items()):return 'HOLD'
   if type(x['probability_percent'])is not int or not 0<=x['probability_percent']<=100 or type(x['reported_at'])is not int or not 0<=x['reported_at']<x['target_at'] or e['hint_used'] or p['score'] is None:return 'HOLD'
   d=Fraction(x['probability_percent'],100)-p['score']
   return dict(event_id=e['id'],prediction=str(Fraction(x['probability_percent'],100)),actual=p['score'],signed_error=str(d),absolute_error=str(abs(d)),mastery='UNKNOWN')
  pc,pi=pred('CORRECT',25),pred('INCORRECT',75)
  pe=lambda z,p,y,d:dict(event_id=z['event_id'],prediction=p,actual=y,signed_error=d,absolute_error=str(abs(Fraction(d))),mastery='UNKNOWN')
  epc=pe(pc,'1/4',1,'-3/4');epi=pe(pi,'3/4',0,'3/4')
  def pair_view(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(pair(v),dict) and Fraction(pair(v)['signed_error'])<0]
   return pair(x)
  four('03.02',pair_view,[pc,dict(candidates=[pc,pi]),pi,dict(pc,reported_at=pc['target_at'])],[epc,[0],epi,'HOLD'])
  for tag in ('ASSISTED','MISSING'):run('03.02','NEG_'+tag,pair,pred(tag,80),'HOLD')
  run('03.02','NEG_WRONG_TARGET',pair,dict(pc,target='DELAYED_RETENTION'),'HOLD')
  def aggregate(xs):
   if type(xs)is not list or not xs or len(xs)>10:return 'HOLD'
   ys=[pair(x) for x in xs]
   if any(not isinstance(y,dict) for y in ys) or len({y['event_id'] for y in ys})!=len(ys):return 'HOLD'
   if len({(canon(x['task']),canon(x['construct']),x['score_version'],x['target'],x['actor'],x['session']) for x in xs})!=1:return 'HOLD'
   n=len(ys);return dict(n=n,mean_signed=str(sum(Fraction(y['signed_error']) for y in ys)/n),mean_absolute=str(sum(Fraction(y['absolute_error']) for y in ys)/n),trait='UNKNOWN')
  def av(x):
   if type(x)is dict and 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(aggregate(v),dict) and aggregate(v)['mean_signed']=='0' and aggregate(v)['mean_absolute']!='0']
   return aggregate(x)
  agg=dict(n=2,mean_signed='0',mean_absolute='3/4',trait='UNKNOWN')
  four('03.04',av,[[pc,pi],dict(candidates=[[pc,pi],[pc]]),[pc,dict(pi,probability_percent=25)],[pc,pc]],[agg,[0],dict(n=2,mean_signed='-1/4',mean_absolute='1/2',trait='UNKNOWN'),'HOLD'])
  run('03.04','NEG_MISSING_PAIR',aggregate,[pc,pred('MISSING',0)],'HOLD')
  # Task-start timing is fixed synthetic telemetry, not actual procrastination.
  def timing(x):
   if set(x)!={'task','clock','planned','started','cost_seconds','environment','support','choice'} or x['task']!=obs['CORRECT']['event']['task_ref'] or x['clock']!='FIXTURE-UTC' or type(x['planned'])is not int or x['planned']<0 or x['started'] is not None and (type(x['started'])is not int or x['started']<0) or type(x['cost_seconds'])is not int or x['cost_seconds']<0 or x['environment'] not in ('BLOCKED','AVAILABLE','UNKNOWN') or x['support'] not in ('AVAILABLE','NOT_AVAILABLE','UNKNOWN') or x['choice'] not in ('RESCHEDULED_SELF_REPORT','DELAYED_SELF_REPORT','UNKNOWN'):return 'HOLD'
   return dict(delay=None if x['started'] is None else x['started']-x['planned'],cost_seconds=x['cost_seconds'],environment=x['environment'],support=x['support'],choice=x['choice'],procrastination='UNKNOWN',cause='UNKNOWN')
  tx=dict(task=obs['CORRECT']['event']['task_ref'],clock='FIXTURE-UTC',planned=100,started=130,cost_seconds=60,environment='BLOCKED',support='NOT_AVAILABLE',choice='UNKNOWN')
  te=dict(delay=30,cost_seconds=60,environment='BLOCKED',support='NOT_AVAILABLE',choice='UNKNOWN',procrastination='UNKNOWN',cause='UNKNOWN')
  def tv(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(timing(v),dict) and timing(v)['delay'] is not None and timing(v)['delay']>0]
   return timing(x)
  four('05.01',tv,[tx,dict(candidates=[tx,dict(tx,started=90)]),dict(tx,environment='AVAILABLE',support='AVAILABLE',choice='RESCHEDULED_SELF_REPORT'),dict(tx,started=None)],[te,[0],dict(te,environment='AVAILABLE',support='AVAILABLE',choice='RESCHEDULED_SELF_REPORT'),dict(te,delay=None)])
  run('05.01','NEG_WRONG_CLOCK',timing,dict(tx,clock='OTHER'),'HOLD')
  # Explicit synthetic help interaction tied to actual accepted W4 ZH two-event route.
  cr=load(H/'cross-results.json');edge=next(z for z in cr['edges'] if z['domain']=='ZH')
  cf=load(D/'v01-full-w145/fixtures.json')
  route=next(z for z in next(c for c in cf['cases'] if c['id']=='W4.routes.both')['input']['routes'] if z['domain']=='ZH')
  first,last=route['events'];assert edge['event_pins']==route['pins']
  def help_view(x):
   if 'candidates' in x:return [j for j,v in enumerate(x['candidates']) if isinstance(help_view(v),dict) and help_view(v)['help_type']=='HINT']
   if set(x)!={'task','session','actor','recipient','choice','help_type','request_at','delivered_at','first_pin','retest_pin'} or (x['task'],x['session'],x['actor'],x['recipient'],x['choice'])!=(first['task_ref'],first['session'],first['subject'],'SYNTHETIC_FACILITATOR','LEARNER_SELECTED') or x['first_pin']!=first['sha256'] or x['retest_pin']!=last['sha256'] or type(x['request_at'])is not int or type(x['delivered_at'])is not int or not 0<=x['request_at']<=x['delivered_at']<first['observed_at']<last['observed_at']:return 'HOLD'
   if x['help_type']=='ANSWER_OR_SUBSTITUTION':return 'HOLD_NO_INDEPENDENT_EVIDENCE_FROM_HELP'
   if x['help_type']!='HINT':return 'HOLD'
   return dict(help_type='HINT',first=edge['observed_outputs'][0],retest=edge['observed_outputs'][1],distinct_problem=first['problem']!=last['problem'],actual_authority='UNBOUND',mastery='UNKNOWN')
  hx=dict(task=first['task_ref'],session=first['session'],actor=first['subject'],recipient='SYNTHETIC_FACILITATOR',choice='LEARNER_SELECTED',help_type='HINT',request_at=first['observed_at']-20,delivered_at=first['observed_at']-10,first_pin=first['sha256'],retest_pin=last['sha256'])
  he=dict(help_type='HINT',first=dict(category='ASSISTED',score=1,update='REQUEST_INDEPENDENT_RETEST'),retest=dict(category='INDEPENDENT_TASK_ONLY',score=1,update='NONE'),distinct_problem=True,actual_authority='UNBOUND',mastery='UNKNOWN')
  four('05.03',help_view,[hx,dict(candidates=[hx,dict(hx,choice='FORCED')]),dict(hx,request_at=hx['request_at']-5),dict(hx,help_type='ANSWER_OR_SUBSTITUTION')],[he,[0],he,'HOLD_NO_INDEPENDENT_EVIDENCE_FROM_HELP'])
  run('05.03','NEG_LATE',help_view,dict(hx,delivered_at=first['observed_at']),'HOLD')
  design=load(H/'design.json');assert len(design)==15 and {d['rq'] for d in design if d['complete']}=={c['rq'] for c in cases}
  out=dict(status='AUTHOR_K08_FINITE_METHODS_PENDING_INDEPENDENT_REVIEW',sources=sources,prior_fixture_sha256=sha(fp),prior_results_sha256=sha(rp),cross_results_sha256=sha(H/'cross-results.json'),observations=obs,cases=cases,proposed_full=8,independent_full=0,scope='Finite synthetic self-report, context, timing and help observations; actual P06/F05/P07 methods, no real psychological diagnosis, effect, authority, or learner.')
  (H/'k08-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('K08',len(design),'CHECKS',len(cases),'ACTUAL_P06_OBSERVATIONS',len(obs))
 finally:im.close()
if __name__=='__main__':main()
