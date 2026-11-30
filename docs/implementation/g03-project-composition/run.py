"""Author-only bounded composition witness over already accepted public F02/F04/F05/F06.
No new registered runtime, SC89/C1 implementation, private oracle data or learner effects."""
import copy,hashlib,importlib.util,itertools,json,os,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
P=D/'g03-four-gap-implementation'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
pins={'execute.py':'6045b7b7c6608f4b7dac7a2fe9f26b5992720b676269e7a54348c478bb2a7b80','activities.json':'5436109e4ed4cbf185df8389b81262f6c9d48c01bcf23858d8f67930d0831fcd','results.json':'81c38d7b22a3c73a53c335ad0e0bd34d4b2cc55714a976f07be141a56d945e41'}
for p,h in pins.items():assert sha(P/p)==h
sp=importlib.util.spec_from_file_location('gap',P/'execute.py');e=importlib.util.module_from_spec(sp);sp.loader.exec_module(e)
old=json.loads((P/'results.json').read_text())
fixtures={x['id']:x for x in old['cases']}
assert len(fixtures)==60 and all(x['passed'] and dig(x['input'])==x['input_sha256'] and dig(x['actual'])==x['actual_sha256'] for x in fixtures.values())
observer={'scope':None,'reads':[],'opens':[],'effects':[]}
def audit(ev,args):
 s=observer['scope']
 if s is None:return
 if ev=='open' and args and isinstance(args[0],(str,bytes)):
  p=Path(os.fsdecode(args[0]));observer['opens'].append(str(p.relative_to(R)) if p.is_absolute() and p.is_relative_to(R) else str(p))
  if len(args)>2 and type(args[2])is int and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise RuntimeError('unexpected write')
  if (s=='MATH' and any(v.startswith('chinese-') for v in p.parts)) or (s=='ZH' and 'other-subject-math-v01' in p.parts):raise RuntimeError('foreign source open')
 elif ev in ('socket.__new__','socket.connect','subprocess.Popen','os.remove','os.rename','os.mkdir'):
  observer['effects'].append(ev);raise RuntimeError('unexpected effect')
sys.addaudithook(audit)
opened=[]
original=e.open_subject
def traced_open(domain):
 im,ref,p=original(domain);opened.append(domain)
 for k,c in im.connections.items():
  c.set_trace_callback(lambda q,k=k:observer['reads'].append([list(k),q]) if observer['scope'] is not None else None)
 return im,ref,p
e.open_subject=traced_open
session=e.Session()
routes={'graph:positive':'BOTH','graph:no-order':'BOTH','graph:reversed-recommendation':'BOTH','graph:cycle':'BOTH','graph:necessary-by-order':'BOTH','resource:observed':'NONE','resource:unknown-context':'NONE','resource:wrong-hash':'NONE','experiment:all':'MATH','experiment:wrong-prediction':'MATH','experiment:generated':'MATH','role:correct':'ZH','role:wrong':'ZH','role:wrong-proposition':'ZH','contrast:multiple-patterns':'MATH','contrast:budget-stop':'MATH'}
def invoke(id,override=None):
 row=fixtures[id];x=copy.deepcopy(row['input'])
 if override:x.update(override)
 before=dig(x);scope=routes[id]
 observer.update(scope=scope,reads=[],opens=[],effects=[])
 try:a=e.evaluate(x,session)
 finally:observer['scope']=None
 assert dig(x)==before and not observer['effects']
 # Trace attaches after materialization: no general OS security claim or initial SQL coverage.
 qs=observer['reads'];assert all(q.lstrip().upper().startswith(('SELECT','PRAGMA QUERY_ONLY')) for k,q in qs),qs[:3]
 assert not any((scope=='ZH' and k[0]=='other-subject') or (scope=='MATH' and k[0]=='chinese') or scope=='NONE' for k,q in qs)
 if override is None:assert dig(a)==row['actual_sha256'],id
 if isinstance(a,dict):assert a['authority']=='UNBOUND' and a.get('mastery','UNKNOWN')=='UNKNOWN'
 else:assert isinstance(a,str)
 rec=dict(case=id,scope=scope,input_sha256=before,actual_sha256=dig(a),status=a['status'] if isinstance(a,dict) else a,sql_count=len(qs),select_count=sum(q.lstrip().upper().startswith('SELECT') for k,q in qs),pragma_count=sum(q.lstrip().upper().startswith('PRAGMA QUERY_ONLY') for k,q in qs),sql_packages=sorted({tuple(k) for k,q in qs}),open_count=len(set(observer['opens'])),open_paths_sha256=dig(sorted(set(observer['opens']))),effects=[])
 return a,rec
# Fixed test harness only: an actual graph result gates task identity and dispatch;
# a real resource read gates the chosen fixture; independent subject scores never combine.
def project(c):
 required={'order','graph','resource','math','zh','contrast_opt_in','contrast_budget','stop_before'}
 assert set(c)==required
 order=c['order'];assert order in (['MATH','ZH'],['ZH','MATH'])
 trace=[];scores={};bindings={};candidate=None
 def call(id,override=None):
  a,r=invoke(id,override);trace.append(r);return a
 def done(status):
  return dict(status=status,trace=trace,scores=scores,contrast=candidate,mastery='UNKNOWN',transfer='NOT_ESTABLISHED',authority='UNBOUND',actual_delivery='NOT_PERFORMED',full='NOT_GRANTED')
 def stop(stage):return c['stop_before']==stage
 if stop('GRAPH'):return done('STOP')
 g=call(c['graph'])
 if not isinstance(g,dict):return done('HOLD_GRAPH')
 assert g['necessary_edges']==[]
 for z in g['task_bindings']:
  d={'U_COMPARE':'MATH','U_CONFIRM':'ZH'}[z['unit']]
  assert z['task']==z['bindings'][0]['ref']
  bindings[d]=z['bindings']
 if stop('RESOURCE'):return done('STOP')
 a=call(c['resource'])
 if not isinstance(a,dict):return done('HOLD_RESOURCE')
 assert a['resource']['sha256']==pins['activities.json'] and a['resource']['readable'] is True and a['accessibility']=='NOT_CERTIFIED'
 for d in order:
  if stop(d):return done('STOP')
  a=call(c['math'] if d=='MATH' else c['zh'])
  if not isinstance(a,dict):return done('HOLD_TASK')
  assert a['bindings']==bindings[d]
  ob=a['outcomes'] if d=='MATH' else [a['observation']]
  assert all(z['mastery']=='UNKNOWN' for z in ob)
  scores[d]=[dict(event=z['id'],event_sha256=z['event_sha256'],key=z['key'],score=z['observation']['score'],category=z['observation']['category']) for z in ob]
 # Separate contrast decision on same math task binding, not evidence of cause,
 # not a retest of the experiment, and never driven by Chinese scores.
 if any(z['score']==0 for z in scores['MATH']):
  if stop('CONTRAST'):return done('STOP')
  if not c['contrast_opt_in']:return done('CONTRAST_DECLINED')
  if c['contrast_budget']<4:return done('CONTRAST_DEFER_BUDGET')
  a=call('contrast:multiple-patterns')
  assert a['bindings']==bindings['MATH'] and a['cause']=='UNKNOWN' and a['remaining_budget']==0
  candidate=dict(patterns=a['patterns'],cause=a['cause'],next=a['next'],observations=a['observations'],scope='SEPARATE_FIXED_CONTRAST_NOT_EXPERIMENT_RETEST')
 return done('PROJECT_FIXTURE_COMPLETE')
def config(**kw):
 b=dict(order=['MATH','ZH'],graph='graph:positive',resource='resource:observed',math='experiment:all',zh='role:correct',contrast_opt_in=True,contrast_budget=4,stop_before=None);b.update(kw);return b
def check(id,c,want,paths,ms=None,zs=None,contrast=False):
 a=project(c);assert a['status']==want and [z['case'] for z in a['trace']]==paths,(id,a)
 assert (a['contrast'] is not None)==contrast
 if ms is not None:assert [z['score'] for z in a['scores']['MATH']]==ms
 else:assert 'MATH' not in a['scores']
 if zs is not None:assert [z['score'] for z in a['scores']['ZH']]==zs
 else:assert 'ZH' not in a['scores']
 return dict(id=id,input=c,input_sha256=dig(c),expected_status=want,expected_route=paths,actual=a,actual_sha256=dig(a))
rows=[]
try:
 for idx,(order,m,z,opt,budget) in enumerate(itertools.product((['MATH','ZH'],['ZH','MATH']),(True,False),(True,False),(True,False),(3,4))):
  c=config(order=order,math='experiment:all' if m else 'experiment:wrong-prediction',zh='role:correct' if z else 'role:wrong',contrast_opt_in=opt,contrast_budget=budget)
  path=['graph:positive','resource:observed']+[c['math'] if d=='MATH' else c['zh'] for d in order]
  con=not m and opt and budget==4
  status='PROJECT_FIXTURE_COMPLETE' if m or con else 'CONTRAST_DECLINED' if not opt else 'CONTRAST_DEFER_BUDGET'
  rows.append(check('factorial:'+str(idx),c,status,path+(['contrast:multiple-patterns'] if con else []),[1,1,1] if m else [1,0,1],[int(z)],con))
 for g in ('graph:no-order','graph:reversed-recommendation'):
  rows.append(check(g,config(graph=g,resource='resource:unknown-context'),'PROJECT_FIXTURE_COMPLETE',[g,'resource:unknown-context','experiment:all','role:correct'],[1,1,1],[1]))
 for g in ('graph:cycle','graph:necessary-by-order'):
  rows.append(check(g,config(graph=g),'HOLD_GRAPH',[g]))
 rows.append(check('resource-pin',config(resource='resource:wrong-hash'),'HOLD_RESOURCE',['graph:positive','resource:wrong-hash']))
 rows.append(check('math-generated',config(math='experiment:generated'),'HOLD_TASK',['graph:positive','resource:observed','experiment:generated']))
 rows.append(check('zh-wrong-proposition',config(zh='role:wrong-proposition'),'HOLD_TASK',['graph:positive','resource:observed','experiment:all','role:wrong-proposition'],[1,1,1]))
 for stage,path,ms,zs in [('GRAPH',[],None,None),('RESOURCE',['graph:positive'],None,None),('MATH',['graph:positive','resource:observed'],None,None),('ZH',['graph:positive','resource:observed','experiment:wrong-prediction'],[1,0,1],None),('CONTRAST',['graph:positive','resource:observed','experiment:wrong-prediction','role:correct'],[1,0,1],[1])]:
  rows.append(check('stop:'+stage,config(math='experiment:wrong-prediction',stop_before=stage),'STOP',path,ms,zs))
 # Cache identities are stable, query-only, private and separate. No full DB persisted.
 assert sorted(opened)==['MATH','ZH'] and len(opened)==2
 for d,(im,_,_) in session._stores.items():
  assert (e.rp.MATH_KEY if d=='ZH' else e.rp.H) not in im.connections
  assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:session.close()
# Cache counters/first-load paths are deterministic in this same environment; report hashes rather than private paths.
out=dict(status='AUTHOR_ACTUAL_FIXED_COMPOSITION_PENDING_INDEPENDENT_REVIEW',prior_review=7277235715,pins=pins,cases=rows,subject_imports=opened,actual_calls=sum(len(z['actual']['trace']) for z in rows),actual_traced_sql=sum(v['sql_count'] for z in rows for v in z['actual']['trace']),actual_selects=sum(v['select_count'] for z in rows for v in z['actual']['trace']),actual_readonly_pragmas=sum(v['pragma_count'] for z in rows for v in z['actual']['trace']),actual_effects_observed=0,full_cq='NOT_GRANTED',full_lc='NOT_GRANTED',scope='Test harness over previously accepted unchanged operations; not generic project engine or new registered consumption',new_seal=False)
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('PROJECTS',len(rows),'CALLS',out['actual_calls'],'TRACED_SQL',out['actual_traced_sql'],'SELECTS',out['actual_selects'],'PRAGMAS',out['actual_readonly_pragmas'],'IMPORTS',opened)
