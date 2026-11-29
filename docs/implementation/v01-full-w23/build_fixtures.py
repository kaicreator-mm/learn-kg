"""New input-only combined W2/W3 fixtures. No evaluator calls."""
import json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def seal(e):e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});return e
def main():
 paths=[D/'v01-resource-authority/full-suite-worklist.json',D/'v01-shopping-cq/results.json',D/'v01-resource-authority/fixture-grants.json',D/'v01-current-projection/lifecycle-results.json',D/'v01-cq-model-evidence/fixtures.json',D/'v01-resource-authority/draft-results.json',D/'v01-durable-cq/contract.json',D/'v01-resource-authority/resources.json']
 w,s,g,l,m,d,dc,res=map(load,paths)
 ev=next(c['input']['events'] for c in s['cases'] if c['id']=='CQ20.bound_chain')
 grants=g['grants'];assert len(grants)==len(ev)==6
 pins={e['id']:e['sha256'] for e in ev}
 M={c['id']:c['input'] for c in m['cases']}
 life=next(x['events'] for x in l['routes'] if x['domain']=='ZH')
 cases=[]
 def add(id,cq,mode,x):cases.append(dict(id=id,cq=cq,mode=mode,input=x,input_sha256=dig(x)))
 # Actual common shopping event identities feed both diagnosis and strategy.
 b=dict(events=ev,pins=pins,grant_ids=[z['grant_id'] for z in grants],budget=4,goal='SHOPPING_WRITTEN_TRANSACTION',state_version='W23.S1',selection='ROLE_REVIEW',resource_id='SHOP_TEXT',resource_sha256=res['original_text']['sha256'],environment='LOCAL_UTF8_FIXTURE',exit=False,permission=True)
 for cq in ('CQ02','CQ03','CQ07','CQ12','CQ20'):add('W2.'+cq+'.joined',cq,'diagnosis',b)
 add('W2.CQ02.one_error','CQ02','diagnosis',dict(b,events=ev[:1],pins={ev[0]['id']:ev[0]['sha256']},grant_ids=b['grant_ids'][:1]))
 for cq,name,patch in [('CQ03','resource_missing',{'resource_id':'MISSING'}),('CQ03','wrong_target',{'selection':'PRINTED_FORM_REVIEW'}),('CQ07','budget',{'budget':3}),('CQ07','no_goal',{'goal':None}),('CQ12','unknown_state',{'state_version':None}),('CQ20','wrong_pin',{'pins':dict(pins,**{ev[2]['id']:'0'*64})}),('CQ20','exit',{'exit':True})]:
  add('W2.'+cq+'.'+name,cq,'diagnosis',dict(b,**patch))
 # Fixed confirmation events and recorded elapsed intervals; separate self-report
 # linked to exact event, no inference from assistance or missing observation.
 def observation(e,hint=False,missing=False):
  q=copy.deepcopy(e);q['id']='W23.'+q['id']+('.ASSISTED' if hint else '.MISSING' if missing else '.INDEPENDENT')
  q['hint_used']=hint
  if missing:q['response']=None;q['response_status']='MISSING'
  seal(q)
  return dict(event=q,event_pin=q['sha256'],started_at=None if missing else q['observed_at']-12,self_report=dict(event_id=q['id'],actor=q['subject'],value='unsure') if hint else None,model=M['CQ06.BKT.C'],retention_model=M['CQ06.HLR'],recall_lag_days=12,recall_reference_at=q['observed_at']-12*86400,exit=False,permission=True)
 ob=observation(life[1]);assist=observation(life[1],hint=True);missing=observation(life[1],missing=True);incorrect=observation(life[0])
 for cq,rows in [('CQ05',[('assisted',assist),('independent',ob),('missing',missing)]),('CQ19',[('independent',ob),('missing',missing),('assisted',assist)]),('CQ06',[('correct',ob),('incorrect',incorrect),('assisted',assist),('zero_likelihood',dict(incorrect,model=dict(incorrect['model'],p=1,s=0))),('invalid_parameter',dict(ob,model=dict(ob['model'],g=1.1))),('wrong_model',dict(ob,model=dict(ob['model'],model_version='OLD'))),('wrong_lag',dict(ob,recall_reference_at=ob['event']['observed_at']+1))])]:
  for name,x in rows:add('W2.'+cq+'.'+name,cq,'observation',x)
 add('W2.CQ19.bad_clock','CQ19','observation',dict(ob,started_at=ob['event']['observed_at']+1))
 add('W2.CQ19.wrong_self_report','CQ19','observation',dict(ob,self_report={'event_id':'OTHER','actor':'SYNTHETIC-ZH','value':'unsure'}))
 for cq,name,mode,id in [('CQ09','ctt','ctt','CQ09.CTT'),('CQ09','group_only','ctt','CQ09.GROUP_ONLY'),('CQ10','confound','research','CQ10.CONFOUND'),('CQ10','correlation','research','CQ10.CORRELATION_ONLY')]:
  add('W2.'+cq+'.'+name,cq,'study',dict(model_mode=mode,design=M[id]))
 # W3 task-specific admission and resource negatives share the same exact chain.
 for cq in ('CQ18','CQ21'):add('W3.'+cq+'.admitted_fixture',cq,'admission',dict(b,supervision_required=True,supervisor_grant_id='FIXTURE-FEEDBACK',execution_mode='EXACT_SYNTHETIC_REPLAY'))
 add('W3.CQ18.generated','CQ18','admission',dict(b,events=[seal(dict(ev[0],actor='AI',generated=True))]+ev[1:],supervision_required=True,supervisor_grant_id='FIXTURE-FEEDBACK',execution_mode='EXACT_SYNTHETIC_REPLAY'))
 add('W3.CQ21.no_supervision','CQ21','admission',dict(b,supervision_required=True,supervisor_grant_id=None,execution_mode='EXACT_SYNTHETIC_REPLAY'))
 add('W3.CQ21.real_unbound','CQ21','admission',dict(b,supervision_required=True,supervisor_grant_id='FIXTURE-FEEDBACK',execution_mode='ACTUAL_LEARNER'))
 a=dict(exit=False,permission=True,publication=False,resource_id='SHOP_TEXT',resource_sha256=res['original_text']['sha256'],modality='TEXT',required_construct='LISTENING',environment='LOCAL_UTF8_FIXTURE')
 add('W3.CQ17.text_not_audio','CQ17','resource',a)
 for item in res['mirror']['items']:add('W3.CQ17.'+item['id'],'CQ17','resource',dict(a,resource_id=item['id'],resource_sha256=item['sha256'],modality='AUDIO'))
 # No actual legal audio positive. Preserve the explicit blocked route.
 add('W3.CQ17.lawful_audio_positive_unavailable','CQ17','resource',dict(a,resource_id='COMMONS_BUY',resource_sha256=None,modality='AUDIO'))
 # Retention: actual score events, delay from clocks, no manufactured structural transfer.
 for cq in ('CQ04','CQ22'):
  add('W3.'+cq+'.immediate_delayed_variant',cq,'retention',dict(events=life[1:],pins={e['id']:e['sha256'] for e in life[1:]}))
  add('W3.'+cq+'.immediate_only',cq,'retention',dict(events=life[1:2],pins={e['id']:e['sha256'] for e in life[1:2]}))
 add('W3.CQ22.same_problem', 'CQ22','retention',dict(events=[life[1],seal(dict(life[2],problem=life[1]['problem'])),life[3]],pins={e['id']:e['sha256'] for e in [life[1],seal(dict(life[2],problem=life[1]['problem'])),life[3]]}))
 # Original draft exact reviewed content; actual synthetic initial and retest
 # responses authored independently of the generated private key output.
 draft=d['drafts'][0]
 def draft_event(part,response,stamp):
  a=copy.deepcopy(life[0]);q=draft[part]
  a.update(id='W23.DRAFT.'+part,problem=q['context'],response=response,observed_at=stamp,recorded_at=stamp+1,hint_used=False,phase=part.upper())
  return seal(a)
 first=draft_event('initial','DISCONFIRM',1700000000);last=draft_event('retest','DISCONFIRM',1700000060)
 fb=seal(dict(id='W23.DRAFT.FEEDBACK',actor='SYNTHETIC-FACILITATOR',subject=first['subject'],session=first['session'],task_ref=first['task_ref'],observed_at=1700000030,recorded_at=1700000031,initial_sha256=first['sha256'],draft_sha256=dig(draft),text=draft['initial']['feedback']))
 x=dict(draft=draft,events=[first,fb,last],pins={e['id']:e['sha256'] for e in (first,fb,last)},exit=False,permission=True)
 add('W3.CQ08.reviewed_draft','CQ08','draft',x)
 z=copy.deepcopy(draft);z['initial']['hints']=['CONFIRM']
 add('W3.CQ08.leaking_hint','CQ08','draft',dict(x,draft=z))
 bad=seal(dict(last,generated=True,actor='AI'));add('W3.CQ08.generated_retest','CQ08','draft',dict(x,events=[first,fb,bad],pins={e['id']:e['sha256'] for e in (first,fb,bad)}))
 # Durable real filesystem fixture commands; no fabricated new learner record.
 commands=list(dc['commands'])
 for cq,tag,seq in [('CQ13','voluntary',['C10','C1','C2','C3','C4','C5','C6','C8']),('CQ13','decline',['C10','C2','C8']),('CQ23','replay',['C1','C2','C2','C3','C4','C5','C6','C8','C9']),('CQ23','rest',['C11','C2','C8']),('CQ23','forced',['C1','C2','C8'])]:
  add('W3.'+cq+'.'+tag,cq,'session',dict(commands=seq,forced_choice=tag=='forced',contract_sha256=sha(paths[6]),environment='LOCAL_UTF8_FIXTURE',resource_sha256=res['original_text']['sha256'],interrupt_before='C4' if tag=='replay' else None,interrupt_after='C5' if tag=='replay' else None))
 ids={r['id'] for r in w['rows'] if r['work_batch'] in ('W2','W3')}
 assert {c['cq'] for c in cases}==ids and len({c['id'] for c in cases})==len(cases)
 result=dict(status='INPUT_ONLY_ORACLE_NOT_SEALED',registered_head=w['registered_head'],registered_tree=w['registered_tree'],source_pins={p.relative_to(ROOT).as_posix():sha(p) for p in paths},requirements=[r for r in w['rows'] if r['id'] in ids],cases=cases,blocked_positive_routes={'CQ17':'EXACT_AUDIO_RIGHTS_PHONETIC_ACCESSIBILITY_UNESTABLISHED','CQ22':'STRUCTURAL_NOVELTY_NOT_ESTABLISHED_BY_FIXED_VARIANT','CQ04':'STRUCTURAL_TRANSFER_NOT_ESTABLISHED'})
 (HERE/'fixtures.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('INPUT_CASES',len(cases),'CQ',len(ids))
if __name__=='__main__':main()
