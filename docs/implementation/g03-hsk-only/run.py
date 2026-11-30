"""Actual HSK-only fixed composition harness. No actual learner, normative grant, or new target adapter."""
import sys,os,json,hashlib,copy,itertools,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
pins={'v01-full-w145/fixtures.json':'b336fa15b77246bcc5b859493e8b51d24ac0c0c6bd1aabda974a170d7fda8227','v01-full-w145/execution/results.json':'1395273df615cdcedce72d28e305aac94892da21ff6ed9f818e997ad3d44722a','v01-full-w23/fixtures.json':'b32ad19b8c2d478c97814d13e58604c5106954856ecf08d587e81a70d841fa2f','v01-full-w23/execution/results.json':'1f932c5d621aca60650545b556e6db4b05d564e2f875dfd4fb3f3a9b497c2e79','v01-full-w23/run.py':'90380ad13222aa80e43f704976eb2af6d2043aebb4631eb63fb675952dc1e692','v01-full-w145/run.py':'8845c75888e957ec85c4bc1ad46ad9bfc65fc378beb37702d228aa4d1b2d7475','v01-current-projection/current-assembly-results.json':'4c1dc0367d27126c538928878d523ff356f527a96f2a80c702ea2b4371e6503c','v01-shopping-cq/run.py':'f3541f432a71aade5725ceb905f963b7b0c6d2c2dc7703aaee0c849c9733280d','v01-resource-authority/run.py':'e9411cb3aba99f58a2f131fb74fc980381a146113514d46388b85c8fea6e2a33'}
for p,h in pins.items():assert sha(D/p)==h
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
w=mod('hsk_w23',D/'v01-full-w23/run.py');shop=w.shop;dur=w.dur
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
f1={z['id']:z for z in load(D/'v01-full-w145/fixtures.json')['cases']};f2={z['id']:z for z in load(D/'v01-full-w23/fixtures.json')['cases']}
a2={z['id']:z for z in load(D/'v01-full-w23/execution/results.json')['cases']}
base=f2['W2.CQ02.joined']['input'];assert dig(base)==f2['W2.CQ02.joined']['input_sha256']
for id in ('W2.CQ02.joined','W2.CQ02.one_error','W2.CQ03.resource_missing','W2.CQ03.wrong_target','W2.CQ07.budget'):
 assert dig(f2[id]['input'])==f2[id]['input_sha256'] and a2[id]['input_sha256']==f2[id]['input_sha256']
graph=copy.deepcopy(f1['W1.goal.positive']['input']['graph'])
B=R/'knowledge/v0.1.0';state={'phase':None,'opens':[],'sql':[],'blocked':[],'effects':[]};imports=0
def audit(ev,args):
 if state['phase'] is None:return
 if ev=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]));rel=str(p.relative_to(R)) if p.is_absolute() and p.is_relative_to(R) else str(p)
  state['opens'].append(rel)
  if any(x.startswith('other-subject') for x in p.parts):state['blocked'].append(rel);raise RuntimeError('foreign open')
  if len(args)>2 and type(args[2])is int and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise RuntimeError('write')
 elif ev in ('socket.__new__','socket.connect','subprocess.Popen','os.remove','os.rename','os.mkdir'):
  state['effects'].append(ev);raise RuntimeError('external effect')
sys.addaudithook(audit)
im=None
def start(phase):state.update(phase=phase,opens=[],sql=[],blocked=[],effects=[])
def stop():
 state['phase']=None
 assert not state['blocked'] and not state['effects']
 qs=state['sql'];assert all(k[0]!='other-subject' and s.lstrip().upper().startswith(('SELECT','PRAGMA QUERY_ONLY')) for k,s in qs)
 return dict(open_count=len(set(state['opens'])),opens_sha256=dig(sorted(set(state['opens']))),selects=sum(s.lstrip().upper().startswith('SELECT') for k,s in qs),pragmas=sum(s.lstrip().upper().startswith('PRAGMA QUERY_ONLY') for k,s in qs),packages=sorted({tuple(k) for k,s in qs}),foreign_opens=0,external_effects=0)
def open_hsk():
 global im,imports
 if im is not None:return
 # Explicit HSK/common manifest directories only. No global glob or math manifest lookup.
 start('IMPORT')
 try:
  cat={}
  for name in ('foundation-r3','measurement-r4','practice-teaching-r10','social-research-r2','technology-inclusion-governance-r1','trace-adaptation-resources-r1','domain-development-r2','chinese-cumulative-r2','learning-process-p01','learning-process-cumulative-r4','chinese-shopping-v01'):
   for p in sorted((B/name).glob('*manifest.json')):
    m=load(p);k=(m['package_id'],m['version']);assert k[0]!='other-subject' and k not in cat
    cat[k]=ManifestPin(p.relative_to(R).as_posix(),sha(p))
  asm=load(D/'v01-current-projection/current-assembly-results.json')
  assert all(cat[tuple(z['package'])].sha256==z['manifest_sha256'] for z in asm['bindings'].values())
  assert cat[dur.KEY].sha256=='7e2c3cfdc29f70d715e009fdb06b987c30e2a7432b418b95efa0a04a861f51b3'
  assert cat[shop.KEY].sha256=='a52ef83b2a98065883c0833137e2413719f6a813e044e0326943a361be1b63de'
  ep=B/'foundation-r3/relation-types.json';assert sha(ep)=='967a0154abf902678dd789f12fd03a40daf0fbe3fe3deb9b444459b8730b8029'
  im=Importer(R,mode='research',catalog=cat,extension=ManifestPin(ep.relative_to(R).as_posix(),sha(ep)))
  im.run(dur.KEY);im._load(shop.KEY,set());im._materialize(shop.KEY,im._validate_refs(shop.KEY))
  assert not any(k[0]=='other-subject' for k in im.connections)
  for k,c in im.connections.items():
   assert c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(t[2] for t in c.execute('PRAGMA database_list'))
   c.set_trace_callback(lambda sql,k=k:state['sql'].append([list(k),sql]) if state['phase'] is not None else None)
  imports+=1
 finally:
  obs=stop()
 return dict(observed=obs,packages=len(im.connections),records=sum(len(x[3]) for x in im.packages.values()),catalog_entries=len(cat))
def call(name,fn,trace):
 start(name)
 try:a=fn()
 finally:o=stop()
 trace.append(dict(stage=name,actual_sha256=dig(a),observed=o));return a
def config(**kw):
 d=dict(subject='HSK',goal='SHOPPING_WRITTEN_TRANSACTION',graph='EXACT',permission='SYNTHETIC',choice='ROLE_REVIEW',budget=4,resource='EXACT',observations=3,stop_before=None);d.update(kw);return d
def prefix(n,budget,resource,choice):
 x=copy.deepcopy(base);x['events']=x['events'][:n];x['grant_ids']=x['grant_ids'][:n];x['pins']={e['id']:base['pins'][e['id']] for e in x['events']};x['budget']=budget;x['selection']=choice
 if resource=='MISSING':x['resource_id']='ABSENT'
 return x
def execute(c):
 trace=[];observed=None;diag=None;plan=None;final=None
 def done(status):
  return dict(status=status,trace=trace,initial=observed,diagnosis=diag,plan=plan,final=final,actual_authority='UNBOUND',mastery='UNKNOWN',level='UNKNOWN',actual_listening='NOT_PERFORMED',actual_delivery='NOT_PERFORMED')
 if c['subject']!='HSK':return done('HOLD_SUBJECT')
 if c['permission']!='SYNTHETIC':return done('REFUSE')
 if c['stop_before']=='IMPORT':return done('STOP')
 if c['goal']!='SHOPPING_WRITTEN_TRANSACTION':return done('HOLD_GOAL')
 open_hsk()
 g=copy.deepcopy(graph)
 if c['graph']=='DUPLICATE':g[-1]=copy.deepcopy(g[0])
 v=call('GRAPH',lambda:shop.graph(im,g),trace)
 if not isinstance(v,dict):return done('HOLD_GRAPH')
 # Actual task/construct/observation identities join same first event and graph, no H07 Standard reads/admission.
 def initial():
  t=shop.get(im,'H06','TaskSpec','TASK');e=base['events'][0]
  assert e['task_ref']==shop.ref('H06','TaskSpec','TASK') and e['construct_ref']==t['construct_ref'] and e['observation_ref'] in t['observation_refs']
  assert t['scoring_spec']=='ALL_THREE_EXACT; each slot 0/1; missing UNKNOWN'
  for rr in t['object_refs']+t['observation_refs']+[t['construct_ref']]:load_record(im,rr)
  x=prefix(1,c['budget'],c['resource'],None)
  a=w.diagnosis(im,x);assert a['initial_sha256']==e['sha256'] and a['diagnosis']['cause']=='UNKNOWN'
  return dict(event_sha256=e['sha256'],task_sha256=dig(t),score=shop.event(im,e,x['pins']),diagnosis=a)
 if c['stop_before']=='INITIAL':return done('STOP')
 observed=call('INITIAL',initial,trace);assert observed['score']['score']==2 and observed['diagnosis']['status']=='REQUEST_DISTINGUISHING_OBSERVATION'
 if c['observations']==1:return done('REQUEST_CONTRAST')
 if c['stop_before']=='CONTRAST':return done('STOP')
 # Use only first three exact authorized fixture events to evaluate alternatives; no feedback/retest tail in this call.
 a=call('CONTRAST_PLAN',lambda:w.diagnosis(im,prefix(3,c['budget'],c['resource'],None)),trace)
 assert a['status']=='NO_REMEDIATION_EXECUTION' and 'feedback_chain' not in a and a['basis'][0]==observed['event_sha256']
 diag=a['diagnosis'];plan=dict(disposition=a['plan'],alternatives=a['alternatives'],resource=a['resource_disposition'],basis=a['basis'])
 assert diag['decision']=='ROLE_REVIEW' and diag['cause']=='UNKNOWN'
 if c['stop_before']=='FEEDBACK':return done('STOP')
 if c['choice']!='ROLE_REVIEW':return done('DECLINE_OR_OTHER_CHOICE')
 if plan['alternatives']['ROLE_REVIEW']!='ELIGIBLE':return done('DEFER')
 x=prefix(6,c['budget'],c['resource'],c['choice'])
 a=call('FEEDBACK_RETEST',lambda:w.diagnosis(im,x),trace)
 assert a['status']=='SYNTHETIC_TARGETED_FEEDBACK_AND_RETEST' and a['basis']==plan['basis'] and a['diagnosis']==diag
 assert a['cost']==4 and a['remaining']==c['budget']-4 and a['actual_effect']=='UNKNOWN'
 b=a['feedback_chain'];assert [e['score'] for e in b['events']]==[2,3,3] and [e['independence'] for e in b['events']]==['INDEPENDENT_FIXTURE','ASSISTED','INDEPENDENT_FIXTURE']
 def score_chain():
  joined=[]
  for e,s in zip((x['events'][0],x['events'][4],x['events'][5]),b['events']):
   key=shop.key(im,e['context']);v=dur.proc(im,'P06',dict(task_version=e['task_version'],observed_task_version=e['task_version'],scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status='OBSERVED',response=e['response']['verb'],key=key['verb'],hint_used=e['hint'],hypotheses=diag['hypotheses']))
   assert v['score']==s['slots']['verb'];joined.append(dict(event_sha256=e['sha256'],verb=v,three_slot=s))
  assert [j['verb']['update'] for j in joined]==['REQUEST_DISCRIMINATING_OBSERVATION','REQUEST_INDEPENDENT_RETEST','NONE']
  return joined
 joined=call('P06_SCORING',score_chain,trace)
 final=dict(chain=a,joined=joined)
 return done('SYNTHETIC_HSK_CHAIN_COMPLETE')
rows=[];initial_import=None;cold_guards=[]
def check(id,c,status,stages):
 a=execute(c);assert a['status']==status and [v['stage'] for v in a['trace']]==stages,(id,a)
 assert (a['final'] is not None)==(status=='SYNTHETIC_HSK_CHAIN_COMPLETE')
 return dict(id=id,input=c,input_sha256=dig(c),expected_status=status,expected_stages=stages,actual=a,actual_sha256=dig(a))
try:
 # Cold forbidden subject and exit: no import at all.
 for id,c,s in [('foreign',config(subject='MATH'),'HOLD_SUBJECT'),('unknown',config(subject='UNKNOWN'),'HOLD_SUBJECT'),('no-authority',config(permission='REAL'),'REFUSE'),('level-only',config(goal=None),'HOLD_GOAL'),('cold-stop',config(stop_before='IMPORT'),'STOP')]:
  start('COLD_GUARD')
  try:row=check(id,c,s,[])
  finally:obs=stop()
  assert imports==0 and im is None and obs['open_count']==obs['selects']==obs['pragmas']==0
  rows.append(row);cold_guards.append(dict(id=id,observed=obs))
 initial_import=open_hsk();assert imports==1
 for i,(budget,resource,choice,n) in enumerate(itertools.product((3,4,5),('EXACT','MISSING'),('ROLE_REVIEW','PRINTED_FORM_REVIEW',None),(1,3))):
  c=config(budget=budget,resource=resource,choice=choice,observations=n)
  stages=['GRAPH','INITIAL']
  if n==1:s='REQUEST_CONTRAST'
  else:
   stages+=['CONTRAST_PLAN']
   if choice!='ROLE_REVIEW':s='DECLINE_OR_OTHER_CHOICE'
   elif resource!='EXACT' or budget<4:s='DEFER'
   else:s='SYNTHETIC_HSK_CHAIN_COMPLETE';stages+=['FEEDBACK_RETEST','P06_SCORING']
  rows.append(check('matrix:'+str(i),c,s,stages))
 for id,c,s,p in [('bad-graph',config(graph='DUPLICATE'),'HOLD_GRAPH',['GRAPH']),('stop-initial',config(stop_before='INITIAL'),'STOP',['GRAPH']),('stop-contrast',config(stop_before='CONTRAST'),'STOP',['GRAPH','INITIAL']),('stop-feedback',config(stop_before='FEEDBACK'),'STOP',['GRAPH','INITIAL','CONTRAST_PLAN'])]:
  rows.append(check(id,c,s,p))
 # A separate actual confirmation task uses the same P06 type, but a distinct task and rubric.
 other=[]
 for id in ('W2.CQ05.independent','W2.CQ05.assisted','W2.CQ05.missing','W2.CQ06.incorrect'):
  x=f2[id]['input'];ev=x['event'];tr=[]
  a=call('CONFIRMATION_P06',lambda:w.observe_event(im,ev,x['event_pin']),tr)
  assert ev['task_ref']!=base['events'][0]['task_ref'] and ev['construct_ref']!=base['events'][0]['construct_ref']
  assert a[1]==a2[id]['actual']['P06']
  other.append(dict(id=id,task=ev['task_ref'],construct=ev['construct_ref'],event_sha256=ev['sha256'],actual=a,trace=tr))
 assert all(k[0]!='other-subject' and c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for k,c in im.connections.items())
finally:
 if im is not None:im.close()
traces=[v for z in rows for v in z['actual']['trace']]+[v for z in other for v in z['trace']]
out=dict(status='AUTHOR_HSK_ONLY_ACTUAL_COMPOSITION_PENDING_REVIEW',pins=pins,scope_sha256=sha(H/'scope-results.json'),cases=rows,cold_guards=cold_guards,confirmation=other,import_observation=initial_import,imports=imports,actual_calls=len(traces),selects=sum(t['observed']['selects'] for t in traces),pragmas=sum(t['observed']['pragmas'] for t in traces),actual_foreign_opens=0,actual_external_effects=0,full_cq='NOT_GRANTED',full_lc='NOT_GRANTED',actual_learner=False,actual_authority='UNBOUND',active_premise='NOT_GRANTED',release='NOT_GRANTED')
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('HSK',len(rows),'CONFIRMATION',len(other),'CALLS',len(traces),'SELECT',out['selects'],'PRAGMA',out['pragmas'],'IMPORT',initial_import)
