"""Bounded typed shopping tasks and diagnostic/feedback fixture; no real learner or audio."""
import sys,json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
from build import V,DEST,sha,canon,load
KEY=('chinese',V)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def ref(o,k,id):return dict(package_id=KEY[0],version=KEY[1],owner=o,kind=k,stable_id=o+'.SHOP.'+id)
def get(im,o,k,id):return load_record(im,ref(o,k,id))
def require(x):
 if not x:raise ValueError('HOLD')
def ident(x):return type(x)is str and bool(x) and x==x.strip() and not any(ord(c)<32 for c in x)
def graph(im,rows):
 try:
  # Bind graph to actual SQL endpoints and canonical source kinds.
  byid={};edges=set();result={'necessary':[],'recommended':[],'components':[],'converse':[]}
  for r in rows:
   rid=r['stable_id'];require(rid not in byid);byid[rid]=r
   t=r['relation_type'];a=r['from_ref'];b=r['to_ref']
   require(r['direction']=='DIRECTED' and r['automatic_inverse'] is False and r['automatic_transitive'] is False)
   for z in (a,b):
    require((z['package_id'],z['version'])==KEY);load_record(im,z)
   pair=(t,a['stable_id'],b['stable_id']);require(pair not in edges and pair[1]!=pair[2]);edges.add(pair)
   labels={'necessary_prerequisite':'necessary','recommended_sequence':'recommended','component_of':'components','converse_in_context':'converse'}
   require(t in labels)
   if t in ('necessary_prerequisite','recommended_sequence'):require(a['kind']==b['kind']=='SkillType')
   if t=='component_of':require(a['kind']==b['kind']=='LearningObject')
   if t=='converse_in_context':require(a['kind']==b['kind']=='Sense')
   result[labels[t]].append([pair[1],pair[2]])
  # Exact finite contract, no inferred links, duplicate edges or unknown authorization.
  require(len(result['necessary'])==1 and result['necessary'][0]==['H06.SHOP.ROLE.SKILL','H06.SHOP.FULL.SKILL'])
  require(result['recommended']==[['H06.SHOP.FORM.SKILL','H06.SHOP.ROLE.SKILL']])
  require(len(result['components'])==3 and len(result['converse'])==1)
  combo=get(im,'H06','LearningObject','COMBO');obj=get(im,'H06','LearningObject','TASK.OBJECT')
  expected={(z['stable_id'],'H06.SHOP.COMBO') for z in combo['component_refs']}|{(z['stable_id'],'H06.SHOP.TASK.OBJECT') for z in obj['component_refs']}
  require(set(map(tuple,result['components']))==expected)
  require({z['stable_id'] for z in combo['component_refs']}=={'H06.SHOP.BUY.ATOM','H06.SHOP.SELL.ATOM'})
  for x in ('BUY','SELL'):
   atom=get(im,'H06','LearningObject',x+'.ATOM');lex=get(im,'H03','Lexeme',x+'.LEXEME');sense=get(im,'H03','Sense',x+'.SENSE')
   require(sense['lexeme_ref']==ref('H03','Lexeme',x+'.LEXEME') and lex['reading_refs']==[ref('H03','Reading',x+'.READING')])
   require(set(z['kind'] for z in atom['target_refs'])=={'Lexeme','Reading','Sense'})
   for z in atom['target_refs']:load_record(im,z)
  return result
 except (ValueError,KeyError,TypeError):return 'HOLD'
def key(im,context):
 require(isinstance(context,dict) and set(context)=={'payer','giver','speaker','item','confirmed'})
 a,b,c,d=(context[k] for k in ('payer','giver','speaker','item'))
 require(all(ident(s) for s in (a,b,c,d)) and a!=b and c in (a,b) and type(context['confirmed'])is bool)
 verb=get(im,'H03','Lexeme','BUY.LEXEME' if c==a else 'SELL.LEXEME')['lemma']
 return dict(verb=verb,item=d,confirm='确认' if context['confirmed'] else '纠正')
def seal(e):e['sha256']=dig({k:v for k,v in e.items() if k!='sha256'});return e
def event(im,e,pins):
 try:
  require(isinstance(e,dict) and ident(e.get('id')) and pins.get(e['id'])==e.get('sha256')==dig({k:v for k,v in e.items() if k!='sha256'}))
  require(e['task_ref']==ref('H06','TaskSpec','TASK') and e['observation_ref']==ref('H06','ObservationSpec','OBS') and e['construct_ref']==ref('H06','SkillType','FULL.SKILL'))
  require(e['session']=='SHOP-FIXTURE' and e['learner']=='SYNTHETIC-ZH' and e['task_version']=='T1' and e['scoring_version']=='S1')
  require(type(e['time'])is int and e['time']>=0 and type(e['hint'])is bool and type(e['generated'])is bool)
  if e['generated'] is True or e['actor']!='SYNTHETIC-ZH':return 'NOT_LEARNER_EVIDENCE'
  require(e['modality']=='TEXT')
  if e['response'] is None:return dict(score=None,independence='UNKNOWN',slots=None)
  k=key(im,e['context']);r=e['response'];require(isinstance(r,dict) and set(r)==set(k) and all(ident(z) for z in r.values()))
  slots={s:int(r[s]==k[s]) for s in k}
  return dict(score=sum(slots.values()),slots=slots,independence='ASSISTED' if e['hint'] else 'INDEPENDENT_FIXTURE',success=all(slots.values()))
 except (ValueError,KeyError,TypeError):return 'HOLD'
def diagnose(im,initial,form,role):
 # Actual paired task keys; displayed pinyin is a printed-form cue, not auditory evidence.
 try:
  require(isinstance(initial,dict) and initial.get('slots',{}).get('verb')==0 and initial.get('independence')=='INDEPENDENT_FIXTURE')
  hs=['PRINTED_FORM_MAPPING','TRANSACTION_ROLE_MAPPING','TASK_INSTRUCTION','OTHER','TONE_LISTENING_UNTESTED']
  if form is None or role is None:return dict(hypotheses=hs,decision='REQUEST_CONTRAST',cause='UNKNOWN')
  require(isinstance(form,dict) and isinstance(role,dict) and set(form)=={'mǎi','mài'} and set(role)=={'PAYER','GIVER'})
  require(all(v in ('买','卖') for v in list(form.values())+list(role.values())))
  fk={get(im,'H03','Reading',z+'.READING')['notation']:get(im,'H03','Lexeme',z+'.LEXEME')['lemma'] for z in ('BUY','SELL')}
  rk={'PAYER':fk['mǎi'],'GIVER':fk['mài']}
  fs=sum(form[k]==v for k,v in fk.items());rs=sum(role[k]==v for k,v in rk.items())
  target='PRINTED_FORM_REVIEW' if fs<2 and rs==2 else 'ROLE_REVIEW' if fs==2 and rs<2 else 'REQUEST_MORE_EVIDENCE'
  return dict(hypotheses=hs,form_score=fs,role_score=rs,decision=target,cause='UNKNOWN')
 except (ValueError,TypeError,KeyError):return 'HOLD'
def chain(im,events,pins,form,role,budget,exit=False):
 try:
  if exit is True:return 'STOP'
  require(exit is False and type(budget)is int and budget>=0 and isinstance(events,list) and len(events)==3)
  require(len({e['id'] for e in events})==3 and set(pins)=={e['id'] for e in events})
  require(all(a['time']<b['time'] for a,b in zip(events,events[1:])) and len({dig(e['context']) for e in events})==3)
  rs=[event(im,e,pins) for e in events];require(all(isinstance(x,dict) for x in rs))
  require(rs[0]['independence']=='INDEPENDENT_FIXTURE' and rs[1]['independence']=='ASSISTED' and rs[2]['independence']=='INDEPENDENT_FIXTURE')
  diagnosis=diagnose(im,rs[0],form,role)
  require(isinstance(diagnosis,dict))
  if diagnosis['decision'] not in ('PRINTED_FORM_REVIEW','ROLE_REVIEW'):return diagnosis
  # 2 contrasted tasks + one feedback/practice + one independent retest.
  if budget<4:return 'HOLD_BUDGET'
  feedback='Compare the printed pinyin/character pairs.' if diagnosis['decision']=='PRINTED_FORM_REVIEW' else 'Track who pays and who hands over the goods; use the matching role word.'
  return dict(diagnosis=diagnosis,feedback=feedback,feedback_status='SYNTHETIC_TEXT_CANDIDATE',events=rs,remaining=budget-4,retest='FIXTURE_OBSERVATION_ONLY',mastery='UNKNOWN',transfer='UNKNOWN')
 except (ValueError,TypeError,KeyError):return 'HOLD'
def contrast_event(im,e,pins,kind):
 try:
  require(kind in ('FORM','ROLE') and isinstance(e,dict) and ident(e.get('id')))
  require(pins.get(e['id'])==e.get('sha256')==dig({k:v for k,v in e.items() if k!='sha256'}))
  task=get(im,'H06','TaskSpec',kind+'.TASK')
  require(e['task_ref']==ref('H06','TaskSpec',kind+'.TASK') and e['observation_ref'] in task['observation_refs'] and e['construct_ref']==task['construct_ref'])
  require(e['session']=='SHOP-FIXTURE' and e['learner']==e['actor']=='SYNTHETIC-ZH' and e['task_version']=='T1' and e['scoring_version']=='S1')
  require(type(e['time'])is int and e['time']>=0 and e['hint'] is False and e['generated'] is False and e['modality']=='TEXT')
  require(isinstance(e['response'],dict) and set(e['response'])==({'mǎi','mài'} if kind=='FORM' else {'PAYER','GIVER'}))
  return e['response']
 except (ValueError,KeyError,TypeError):return 'HOLD'
def bound_chain(im,events,pins,budget,exit=False):
 try:
  if exit is True:return 'STOP'
  require(exit is False and type(budget)is int and budget>=0 and isinstance(events,list) and len(events)==6 and isinstance(pins,dict))
  require(all(isinstance(e,dict) and ident(e.get('id')) and type(e.get('time'))is int for e in events))
  require(len({e['id'] for e in events})==6 and set(pins)=={e['id'] for e in events})
  require(all(a['time']<b['time'] for a,b in zip(events,events[1:])))
  if budget<4:return 'HOLD_BUDGET'
  initial,form,role,feedback,practice,retest=events
  f=contrast_event(im,form,pins,'FORM');r=contrast_event(im,role,pins,'ROLE')
  require(isinstance(f,dict) and isinstance(r,dict))
  d=diagnose(im,event(im,initial,pins),f,r)
  require(isinstance(d,dict))
  if d['decision'] not in ('ROLE_REVIEW','PRINTED_FORM_REVIEW'):return d
  out=chain(im,[initial,practice,retest],{z['id']:pins[z['id']] for z in (initial,practice,retest)},f,r,budget)
  require(isinstance(out,dict) and 'feedback' in out)
  require(feedback['sha256']==pins[feedback['id']]==dig({k:v for k,v in feedback.items() if k!='sha256'}))
  require(feedback['actor']=='SYNTHETIC-FACILITATOR' and feedback['session']=='SHOP-FIXTURE' and feedback['learner']=='SYNTHETIC-ZH')
  require(feedback['task_ref']==initial['task_ref'] and feedback['text']==out['feedback'] and feedback['basis']==[initial['sha256'],form['sha256'],role['sha256']])
  require(practice['feedback_ref']==feedback['sha256'] and retest.get('feedback_ref') is None)
  return dict(out,contrast_events=[form['sha256'],role['sha256']],feedback_event=feedback['sha256'],practice_event=practice['sha256'],retest_event=retest['sha256'])
 except (ValueError,KeyError,TypeError):return 'HOLD'
def main():
 mp=DEST/'chinese.manifest.json';im=Importer(ROOT,mode='research',catalog={KEY:ManifestPin(mp.relative_to(ROOT).as_posix(),sha(mp))})
 try:
  report=im.run(KEY);rs=im.packages[KEY][3]
  relations=[]
  for r in rs.values():
   if r['kind']=='Relation':
    sql=load_record(im,ref(r['owner'],'Relation',r['stable_id'].split('.SHOP.')[1]))
    for k in ('automatic_inverse','automatic_transitive'):
     if isinstance(sql[k],str):sql[k]=json.loads(sql[k])
    relations.append(dict(sql,stable_id=r['stable_id']))
  g=graph(im,relations);assert isinstance(g,dict),g
  expected=dict(necessary=[['H06.SHOP.ROLE.SKILL','H06.SHOP.FULL.SKILL']],recommended=[['H06.SHOP.FORM.SKILL','H06.SHOP.ROLE.SKILL']],components=[['H06.SHOP.BUY.ATOM','H06.SHOP.COMBO'],['H06.SHOP.SELL.ATOM','H06.SHOP.COMBO'],['H06.SHOP.COMBO','H06.SHOP.TASK.OBJECT']],converse=[['H03.SHOP.BUY.SENSE','H03.SHOP.SELL.SENSE']])
  assert g==expected,(g,expected)
  task=get(im,'H06','TaskSpec','TASK');assert task['observation_refs']==[ref('H06','ObservationSpec','OBS')] and task['object_refs']==[ref('H06','LearningObject','TASK.OBJECT')]
  for z in task['claim_refs']+task['object_refs']+task['observation_refs']+[task['construct_ref']]:load_record(im,z)
  cases=[]
  def check(id,x,want,got):
   assert want==got,(id,got,want);cases.append(dict(id=id,input=x,expected=want,actual=got))
  check('CQ01.graph',relations,expected,g)
  check('CQ01.level_only',[], 'HOLD',graph(im,[]))
  check('CQ16.duplicate_edge',relations+[dict(relations[0],stable_id='DUPLICATE')],'HOLD',graph(im,relations+[dict(relations[0],stable_id='DUPLICATE')]))
  check('CQ16.repeated_id',relations+[relations[0]],'HOLD',graph(im,relations+[relations[0]]))
  z=copy.deepcopy(relations);z[1]['automatic_transitive']=True;check('CQ16.transitive',z,'HOLD',graph(im,z))
  # Original controlled written contexts; synthetic events, no actual person.
  contexts=[dict(payer='甲',giver='乙',speaker='乙',item='书',confirmed=True),dict(payer='丙',giver='丁',speaker='丁',item='茶',confirmed=True),dict(payer='顾客',giver='店员',speaker='顾客',item='伞',confirmed=False)]
  responses=[dict(verb='买',item='书',confirm='确认'),dict(verb='卖',item='茶',confirm='确认'),dict(verb='买',item='伞',confirm='纠正')]
  ev=[]
  for i,(ctx,r) in enumerate(zip(contexts,responses)):
   ev.append(seal(dict(id='SHOP-E'+str(i),task_ref=ref('H06','TaskSpec','TASK'),construct_ref=ref('H06','SkillType','FULL.SKILL'),observation_ref=ref('H06','ObservationSpec','OBS'),session='SHOP-FIXTURE',learner='SYNTHETIC-ZH',actor='SYNTHETIC-ZH',task_version='T1',scoring_version='S1',time=100+i*10,hint=i==1,generated=False,modality='TEXT',context=ctx,response=r)))
  pins={e['id']:e['sha256'] for e in ev};initial=dict(score=2,slots=dict(verb=0,item=1,confirm=1),independence='INDEPENDENT_FIXTURE',success=False)
  assisted=dict(score=3,slots=dict(verb=1,item=1,confirm=1),independence='ASSISTED',success=True);independent=dict(assisted,independence='INDEPENDENT_FIXTURE')
  for i,w in enumerate((initial,assisted,independent)):check('CQ15.slot.'+str(i),ev[i],w,event(im,ev[i],pins))
  form={'mǎi':'买','mài':'卖'};role={'PAYER':'卖','GIVER':'买'}
  hs=['PRINTED_FORM_MAPPING','TRANSACTION_ROLE_MAPPING','TASK_INSTRUCTION','OTHER','TONE_LISTENING_UNTESTED']
  dr=dict(hypotheses=hs,form_score=2,role_score=0,decision='ROLE_REVIEW',cause='UNKNOWN')
  check('CQ02.no_contrast',initial,dict(hypotheses=hs,decision='REQUEST_CONTRAST',cause='UNKNOWN'),diagnose(im,initial,None,None))
  check('CQ02.role',dict(form=form,role=role),dr,diagnose(im,initial,form,role))
  check('CQ02.form',dict(form={'mǎi':'卖','mài':'买'},role={'PAYER':'买','GIVER':'卖'}),dict(dr,form_score=0,role_score=2,decision='PRINTED_FORM_REVIEW'),diagnose(im,initial,{'mǎi':'卖','mài':'买'},{'PAYER':'买','GIVER':'卖'}))
  check('CQ02.both_correct',dict(form=form,role={'PAYER':'买','GIVER':'卖'}),dict(dr,role_score=2,decision='REQUEST_MORE_EVIDENCE'),diagnose(im,initial,form,{'PAYER':'买','GIVER':'卖'}))
  ex=dict(diagnosis=dr,feedback='Track who pays and who hands over the goods; use the matching role word.',feedback_status='SYNTHETIC_TEXT_CANDIDATE',events=[initial,assisted,independent],remaining=0,retest='FIXTURE_OBSERVATION_ONLY',mastery='UNKNOWN',transfer='UNKNOWN')
  check('CQ20.chain',dict(events=ev,pins=pins,form=form,role=role,budget=4),ex,chain(im,ev,pins,form,role,4))
  check('CQ20.budget',3,'HOLD_BUDGET',chain(im,ev,pins,form,role,3))
  check('CQ20.exit',True,'STOP',chain(im,ev,pins,form,role,4,True))
  for n,i,patch,w in [('ai',2,{'generated':True},'NOT_LEARNER_EVIDENCE'),('actor',2,{'actor':'AI'},'NOT_LEARNER_EVIDENCE'),('wrong_version',2,{'task_version':'OLD'},'HOLD'),('wrong_scoring',2,{'scoring_version':'OLD'},'HOLD'),('wrong_task',2,{'task_ref':{}},'HOLD'),('wrong_obs',2,{'observation_ref':{}},'HOLD'),('wrong_construct',2,{'construct_ref':{}},'HOLD'),('audio_unavailable',2,{'modality':'AUDIO'},'HOLD'),('invalid_time',2,{'time':True},'HOLD'),('invalid_hint',2,{'hint':None},'HOLD'),('blank_id',2,{'id':' '},'HOLD'),('missing',2,{'response':None},dict(score=None,independence='UNKNOWN',slots=None))]:
   e=seal(dict(ev[i],**patch));p={e['id']:e['sha256']};check('CQ18.'+n,e,w,event(im,e,p))
  e=dict(ev[2],response=dict(verb='卖',item='伞',confirm='确认'));check('CQ18.tamper',e,'HOLD',event(im,e,pins))
  for n,patch in [('assisted_retest',{'hint':True}),('same_context',{'context':ev[0]['context']}),('time_order',{'time':100}),('duplicate_id',{'id':ev[0]['id']})]:
   es=copy.deepcopy(ev);es[2]=seal(dict(es[2],**patch));ps={e['id']:e['sha256'] for e in es};check('CQ20.'+n,es,'HOLD',chain(im,es,ps,form,role,4))
  # Full synthetic evidence chain: exact two contrast task events and explicit feedback event.
  def ce(kind,id,time,response):
   return seal(dict(id=id,time=time,task_ref=ref('H06','TaskSpec',kind+'.TASK'),observation_ref=ref('H06','ObservationSpec',kind+'.OBS'),construct_ref=ref('H06','SkillType',kind+'.SKILL'),session='SHOP-FIXTURE',learner='SYNTHETIC-ZH',actor='SYNTHETIC-ZH',task_version='T1',scoring_version='S1',hint=False,generated=False,modality='TEXT',response=response))
  fe=ce('FORM','SHOP-FORM',102,form);re=ce('ROLE','SHOP-ROLE',104,role)
  fb=seal(dict(id='SHOP-FEEDBACK',time=106,actor='SYNTHETIC-FACILITATOR',learner='SYNTHETIC-ZH',session='SHOP-FIXTURE',task_ref=ev[0]['task_ref'],basis=[ev[0]['sha256'],fe['sha256'],re['sha256']],text=ex['feedback']))
  practice=seal(dict(ev[1],feedback_ref=fb['sha256']))
  six=[ev[0],fe,re,fb,practice,ev[2]];sp={e['id']:e['sha256'] for e in six}
  want=dict(ex,contrast_events=[fe['sha256'],re['sha256']],feedback_event=fb['sha256'],practice_event=practice['sha256'],retest_event=ev[2]['sha256'])
  check('CQ20.bound_chain',dict(events=six,pins=sp,budget=4),want,bound_chain(im,six,sp,4))
  for n,i,patch in [('wrong_contrast_task',1,{'task_ref':re['task_ref']}),('hinted_contrast',1,{'hint':True}),('generated_contrast',2,{'generated':True}),('wrong_contrast_actor',2,{'actor':'AI'}),('contrast_wrong_obs',1,{'observation_ref':{}}),('wrong_feedback_basis',3,{'basis':[]}),('wrong_feedback_text',3,{'text':'Unbound'}),('wrong_feedback_actor',3,{'actor':'OTHER'}),('wrong_practice_ref',4,{'feedback_ref':'0'*64}),('hinted_retest',5,{'hint':True}),('retest_feedback_ref',5,{'feedback_ref':fb['sha256']}),('reversed_clock',2,{'time':101})]:
   es=copy.deepcopy(six);es[i]=seal(dict(es[i],**patch));ps={e['id']:e['sha256'] for e in es}
   check('CQ20.bound.'+n,es,'HOLD',bound_chain(im,es,ps,4))
  check('CQ20.bound.budget',3,'HOLD_BUDGET',bound_chain(im,six,sp,3))
  check('CQ20.bound.exit',True,'STOP',bound_chain(im,six,sp,4,True))
  # No text substitute for audio, no score attributed to a real learner.
  assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not r[2] for r in c.execute('PRAGMA database_list')) for c in im.connections.values())
  out=dict(status='RESEARCH_ONLY_PENDING_INDEPENDENT_REVIEW',manifest_sha256=sha(mp),design_sha256=sha(HERE/'design.json'),record_count=len(rs),case_count=len(cases),import_report=report,cases=cases,full_CQ_LC='NOT_RUN',private_sources_used=False,actual_audio='NOT_AVAILABLE',real_authority='UNBOUND',persistent_sqlite=False)
 finally:im.close()
 (HERE/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('SHOP_CASES',len(cases),'RECORDS',len(rs))
if __name__=='__main__':main()
