"""Finite evidence-planning examples, no empirical or causal learner inference."""
import json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
rows=[]
for line in (H/'finite-design.tsv').read_text().splitlines():
 i,obs,hs,es,goal,alts,boundary=line.split('\t')
 hypotheses=hs.split('|');probes=[dict(observation=v,candidate=h) for v,h in (e.split(':') for e in es.split(';'))]
 strategies=[dict(name=n,cost_seconds=int(c),requires=p) for n,c,p in (v.split(':') for v in alts.split(';'))]
 assert len(hypotheses)>=2 and {p['candidate'] for p in probes}==set(hypotheses) and len(strategies)>=2
 rows.append(dict(id=i+'.RQ01',observed=obs,hypotheses=hypotheses,discriminators=probes,goal=goal,strategies=strategies,boundary=boundary))
assert len(rows)==14
rules={r['id']:r for r in rows}
def reverse(x):
 r=rules[x['rq']]
 if x['observation']!=r['observed']:return {'status':'HOLD_OBSERVATION','candidates':[],'next_evidence':[],'actual_cause':'UNKNOWN'}
 probes=r['discriminators'];match=[p['candidate'] for p in probes if p['observation']==x['additional_evidence']]
 if x['additional_evidence'] is None:return dict(status='MULTIPLE_CANDIDATES',candidates=r['hypotheses'],next_evidence=[p['observation'] for p in probes],actual_cause='UNKNOWN')
 if len(match)!=1:return dict(status='HOLD_UNSUPPORTED_EVIDENCE',candidates=[],next_evidence=[p['observation'] for p in probes],actual_cause='UNKNOWN')
 return dict(status='CONDITIONAL_FIXTURE_CANDIDATE',candidates=match,next_evidence=[],actual_cause='UNKNOWN')
def intervention(x):
 r=rules[x['rq']]
 if x['goal']!=r['goal'] or type(x['budget_seconds']) is not int or x['budget_seconds']<0 or x['choice']!='CONTINUE':return dict(status='HOLD_OR_STOP',alternatives=[],suggested=None,effect='NOT_ESTABLISHED')
 options=[]
 for s in r['strategies']:
  reason='CONDITION_MISSING' if s['requires'] not in x['available_conditions'] else 'BUDGET_EXCEEDED' if s['cost_seconds']>x['budget_seconds'] else 'ELIGIBLE'
  options.append(dict(s,eligibility=reason))
 feasible=[o for o in options if o['eligibility']=='ELIGIBLE'];best=min(feasible,key=lambda s:s['cost_seconds'])['name'] if feasible else None
 return dict(status='SUGGEST_LOWEST_DECLARED_COST_FIXTURE' if best else 'HOLD_NO_FEASIBLE_STRATEGY',alternatives=options,suggested=best,effect='NOT_ESTABLISHED')
cases=[]
def check(r,view,name,x,expected,fn):
 a=fn(x);assert canon(a)==canon(expected),(r['id'],name,a,expected)
 cases.append(dict(rq=r['id'],view=view,id=r['id']+':'+name,input=x,input_sha256=dig(x),author_expected=expected,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
for r in rows:
 # These are original stipulated alternatives, not empirically established causal hypotheses.
 rx=dict(rq=r['id'],observation=r['observed'],additional_evidence=None)
 p=r['discriminators'];expected=dict(status='MULTIPLE_CANDIDATES',candidates=r['hypotheses'],next_evidence=[v['observation'] for v in p],actual_cause='UNKNOWN')
 check(r,'REVERSE','B-multiple',rx,expected,reverse)
 for i,v in enumerate(p):
  check(r,'REVERSE','B-discriminator-'+str(i),dict(rx,additional_evidence=v['observation']),dict(status='CONDITIONAL_FIXTURE_CANDIDATE',candidates=[v['candidate']],next_evidence=[],actual_cause='UNKNOWN'),reverse)
 check(r,'COUNTEREXAMPLE','D-unsupported-evidence',dict(rx,additional_evidence='未核验的额外陈述'),dict(status='HOLD_UNSUPPORTED_EVIDENCE',candidates=[],next_evidence=[v['observation'] for v in p],actual_cause='UNKNOWN'),reverse)
 ss=r['strategies'];ix=dict(rq=r['id'],goal=r['goal'],choice='CONTINUE',available_conditions=[s['requires'] for s in ss],budget_seconds=max(s['cost_seconds'] for s in ss))
 check(r,'INTERVENTION','C-compare',ix,dict(status='SUGGEST_LOWEST_DECLARED_COST_FIXTURE',alternatives=[dict(s,eligibility='ELIGIBLE') for s in ss],suggested=min(ss,key=lambda s:s['cost_seconds'])['name'],effect='NOT_ESTABLISHED'),intervention)
 # Remove first strategy condition, retain second; show conditional alternative rather than fixed best.
 check(r,'INTERVENTION','C-condition',dict(ix,available_conditions=[ss[1]['requires']]),dict(status='SUGGEST_LOWEST_DECLARED_COST_FIXTURE',alternatives=[dict(s,eligibility='ELIGIBLE' if s['requires']==ss[1]['requires'] else 'CONDITION_MISSING') for s in ss],suggested=ss[1]['name'],effect='NOT_ESTABLISHED'),intervention)
 check(r,'COUNTEREXAMPLE','D-no-budget',dict(ix,budget_seconds=0),dict(status='HOLD_NO_FEASIBLE_STRATEGY',alternatives=[dict(s,eligibility='BUDGET_EXCEEDED') for s in ss],suggested=None,effect='NOT_ESTABLISHED'),intervention)
 check(r,'COUNTEREXAMPLE','D-decline',dict(ix,choice='DECLINE'),dict(status='HOLD_OR_STOP',alternatives=[],suggested=None,effect='NOT_ESTABLISHED'),intervention)
# Original H05 forward finite annotated dialogue evidence, distinct observation and pragmatic inference.
dialogues=[
 ('H05.01.02.RQ01','周六有空吗？我想请你来参加生日会，可以拒绝。','好，我参加。','INVITATION','ACCEPT','邀约活动明确','接受邀约不证明关系或情绪。'),
 ('H05.01.03.RQ01','周六来参加生日会吧。','谢谢，这次我不能参加。','INVITATION','DECLINE','明确不参加','拒绝表达不证明礼貌效果。'),
 ('H05.01.04.RQ01','对不起，我迟到了。','我知道了，请先说明如何补救。','APOLOGY','ACKNOWLEDGE','责任明示但补救未观察','接收道歉不证明修复。'),
 ('H05.01.05.RQ01','谢谢你帮我借书。','不客气。','THANKS','ACKNOWLEDGE','帮助对象和事项明示','不推断实际情绪。'),
 ('H05.01.06.RQ01','请明天来。这是可选择的建议，不是规定，也不是共同活动邀请。','我明白了，我再决定。','SUGGESTION','ACKNOWLEDGE','无强制及共同活动条件','同形不证明真实权限。')]
def forward(x):
 matches=[z for z in dialogues if z[0]==x['rq'] and z[1]==x['turn1'] and z[2]==x['turn2']]
 if len(matches)!=1 or x['speaker_role']!='SYNTHETIC_A' or x['response_role']!='SYNTHETIC_B' or x['assisted'] is not False:return dict(status='HOLD_CONTEXT',function=None,response=None,real_intent='UNKNOWN')
 q,t,u,f,a,e,b=matches[0];return dict(status='FIXED_ANNOTATED_CONTEXT',function=f,response=a,evidence=e,real_intent='UNKNOWN')
for q,t,u,f,a,e,b in dialogues:
 r=rules[q];x=dict(rq=q,turn1=t,turn2=u,speaker_role='SYNTHETIC_A',response_role='SYNTHETIC_B',assisted=False)
 check(r,'FORWARD','A-context',x,dict(status='FIXED_ANNOTATED_CONTEXT',function=f,response=a,evidence=e,real_intent='UNKNOWN'),forward)
 check(r,'COUNTEREXAMPLE','D-form-only',dict(x,turn2=None),dict(status='HOLD_CONTEXT',function=None,response=None,real_intent='UNKNOWN'),forward)
# Accepted H06 old artifact: exact overlay never changes historical bytes or labels.
old=D/'g03-h06-readwrite';raw=ROOT/'knowledge/v0.1.0/g03-h06-readwrite-chinese/records.jsonl';records={r['stable_id']:(i,r) for i,r in enumerate(map(json.loads,raw.read_text().splitlines()))}
oldresults=load(old/'results.json');scope=[]
for i,r in enumerate(load(old/'design.json')):
 q=r['rq'];cid=q.removesuffix('.RQ01')+'.RW.C01';j,claim=records[cid]
 hist=[]
 for k,c in enumerate(oldresults['cases']):
  if c['rq']!=q:continue
  n,z=records[cid+'.'+c['view']];assert z['view']==c['view']
  hist.append(dict(case_id=z['stable_id'],line=n+1,record_sha256=dig(z),result_pointer='/cases/'+str(k),result_sha256=dig(c),historical_view=c['view'],effective_evidence_role={'FORWARD':'FINITE_FORWARD','REVERSE':'CONTRAST_OR_GUARD_ONLY','INTERVENTION':'CONTRAST_OR_GUARD_ONLY','COUNTEREXAMPLE':'FINITE_NEGATIVE_CONTROL'}[c['view']]))
 statement=r['statement']
 if q=='H06.03.05.RQ01':statement='固定文本的主张和相反观察分别定位与评分；立场不参与评分。理由未另立响应或评分字段，来源可信度与竞争解释保持未完成。'
 if q=='H06.04.04.RQ01':statement='固定草稿与修订的摘要、规定作者身份和协助条件分别核验；仅区分独立固定修订与外部协助。独立新任务及真实反馈史未实施。'
 if q=='H06.06.01.RQ01':statement='固定书面读取的提示条件与听力未交付分开记录；书面产出仅是构念边界，未执行WRITING路由。'
 scope.append(dict(rq=q,claim_id=cid,line=j+1,raw_claim_sha256=dig(claim),historical_statement=claim['statement'],effective_statement=statement,historical_cases=hist,new_B_C_case_ids=[c['id'] for c in cases if c['rq']==q and c['view'] in ('REVERSE','INTERVENTION')],old_B_C_credit='WITHHELD_CONTRAST_ONLY',new_B_C_credit='PENDING_INDEPENDENT_REVIEW_FINITE_PLANNING_ONLY',full_RQ='NOT_GRANTED',residual=r['residual']))
assert len(scope)==9 and sum(len(s['historical_cases']) for s in scope)==36
save('h06-role-overlay.json',dict(status='APPEND_ONLY_EVIDENCE_ROLE_AND_CLAIM_SCOPE_CORRECTION_PENDING_REVIEW',review_comment=7270049011,raw_path=str(raw.relative_to(ROOT)),raw_sha256=sha(raw),old_results_sha256=sha(old/'results.json'),old_design_sha256=sha(old/'design.json'),rows=scope,old_reverse_intervention_count=18,old_reverse_intervention_credit=0))
# Actual preserved source, previously unused performance page; exact block index and bytes.
f=Path(sys.argv[1])/'performance.html';assert sha(f)=='5f4a103cd2685afce7feca148ed23d0158619794255ddf6dfb1e7c2d5a02e6d3'
from html.parser import HTMLParser
class Blocks(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.skip=0;self.buf=[];self.rows=[]
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  if t in ('p','li','h1','h2','h3','h4','div','br'):self.flush()
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
  if t in ('p','li','h1','h2','h3','h4','div'):self.flush()
 def handle_data(self,s):
  if not self.skip:self.buf.append(s)
 def flush(self):
  x=' '.join(''.join(self.buf).split());self.buf=[]
  if x:self.rows.append(x)
p=Blocks();p.feed(f.read_bytes().decode('utf-8',errors='replace'));p.flush();assert 'explicit instruction' in p.rows[163] and 'Interpersonal' in p.rows[173] and 'Contexts' in p.rows[177]
source=dict(url='https://www.actfl.org/educator-resources/actfl-performance-descriptors',sha256=sha(f),bytes=f.stat().st_size,anchors=[dict(index=i,sha256=hashlib.sha256(p.rows[i].encode()).hexdigest(),length=len(p.rows[i])) for i in [163,173,176,177,179,180]],scope='Instructional performance framework and communication context only; no evidence of Chinese specific pragmatic inference or effect.',rights='HOLD')
save('results.json',dict(status='AUTHOR_FINITE_PLANNING_ONLY_PENDING_INDEPENDENT_REVIEW',source=source,design=rows,dialogues=dialogues,cases=cases,counts=dict(H06=sum(c['rq'].startswith('H06') for c in cases),H05=sum(c['rq'].startswith('H05') for c in cases)),real_learner=False,full_RQ=0))
print('CHECKS',len(cases),'H06',sum(c['rq'].startswith('H06') for c in cases),'H05',sum(c['rq'].startswith('H05') for c in cases),'OVERLAY',len(scope))
