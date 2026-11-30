"""Finite original annotated Mandarin examples and structured context tasks; not a grammar parser."""
import json,hashlib,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
ud=D/'g03-h04-corpus2/results.json';u=load(ud)['source'];udpath=Path(sys.argv[1])
for n,h in u['files'].items():assert sha(udpath/n)==h
assert subprocess.check_output(['git','-C',str(udpath),'rev-parse','HEAD'],text=True).strip()==u['head']
act=D/'g03-h05-h06-views/results.json';a=load(act)['source'];af=Path(sys.argv[2])/'performance.html';assert sha(af)==a['sha256'] and af.stat().st_size==a['bytes']
sources={'UD':dict(url=u['url'],head=u['head'],files=u['files'],prior_artifact=dict(path=str(ud.relative_to(ROOT)),sha256=sha(ud),pointer='/source',value_sha256=dig(u)),scope='Prior accepted annotation corpus identity and limitations only; original annotated examples are not extracted from or validated by this corpus.',rights='HOLD'),
'ACTFL':dict(url=a['url'],sha256=a['sha256'],bytes=a['bytes'],prior_artifact=dict(path=str(act.relative_to(ROOT)),sha256=sha(act),pointer='/source',value_sha256=dig(a)),scope='Prior accepted contextual performance framework only; no Chinese-specific empirical pragmatic evidence.',rights='HOLD')}
design=[dict(rq=i+'.RQ01',statement=s,residual=r,source=k) for i,s,r,k in (l.split('\t') for l in (H/'design.tsv').read_text().splitlines())]
# All original authored examples, finite closed annotations, never a general string classifier.
forms={
 'STATEMENT':{'text':'图书馆周三九点开门。','proposition':{'place':'图书馆','day':'周三','hour':9}},
 'COMMAND_EXPLICIT':{'text':'小李，请关门。','addressee':'小李','subject':'OMITTED_IN_DIRECTIVE'},
 'COMMAND_OMITTED':{'text':'请关门。','addressee':None,'subject':'OMITTED_IN_DIRECTIVE'},
 'RESULT':{'text':'他写完了作业。','action':'写','result':'完成'},
 'SEQUENCE':{'text':'他写作业，然后去散步。','action':'写作业','result':None},
 'POSSIBLE':{'text':'这本书我看得完。','mode':'ATTAINABLE','completion':'UNKNOWN'},
 'IMPOSSIBLE':{'text':'这本书我看不完。','mode':'NOT_ATTAINABLE','completion':'UNKNOWN'},
 'PERMISSION':{'text':'老师允许我看这本书。','mode':'PERMITTED','completion':'UNKNOWN'},
 'COMPLETED':{'text':'这本书我看完了。','mode':'ASSERTED_COMPLETED','completion':'ASSERTED_NOT_VERIFIED'},
 'FAILED':{'text':'我看了这本书，但没看完。','mode':'ASSERTED_INCOMPLETE','completion':'ASSERTED_NOT_VERIFIED'}
}
# Use a clearer attachment ambiguity with explicit alternative bracketings, not a forced subtle gloss.
amb={'A':{'parse':'[喜欢小李的][老师]','gloss':'老师喜欢小李'},'B':{'parse':'喜欢[小李的老师]','gloss':'某人喜欢小李的老师'}}
def evaluate(x):
 k=x['kind']
 if k=='statement':
  f=forms['STATEMENT']
  if x['text']!=f['text'] or type(x['evidence'])is not dict or x['evidence_status'] not in ('STIPULATED','MISSING'):return 'HOLD'
  if x['evidence_status']=='MISSING':return dict(proposition=f['proposition'],support='UNKNOWN',real_truth='UNKNOWN')
  if set(x['evidence'])!=set(f['proposition']) or type(x['evidence']['hour']) is not int:return 'HOLD'
  return dict(proposition=f['proposition'],support='MATCHED_STIPULATED_RECORD' if x['evidence']==f['proposition'] else 'CONFLICTING_STIPULATED_RECORD',real_truth='UNKNOWN')
 if k=='command':
  z=forms.get(x['form'])
  if x['form'] not in ('COMMAND_EXPLICIT','COMMAND_OMITTED') or x['text']!=z['text'] or x['context'] not in ('VOLUNTARY_REQUEST','STIPULATED_DUTY','UNKNOWN'):return 'HOLD'
  if x['context_addressee'] not in ('小李','小王',None) or x['context']=='UNKNOWN' and x['context_addressee'] is not None:return 'HOLD'
  if z['addressee'] and x['context_addressee'] not in (None,z['addressee']):return 'HOLD'
  return dict(explicit_addressee=z['addressee'],directive_subject=z['subject'],context_addressee=z['addressee'] or x['context_addressee'],force=x['context'],politeness='UNKNOWN',actual_authority='UNBOUND')
 if k in ('result','possible','contrast'):
  allowed={'result':('RESULT','SEQUENCE'),'possible':('POSSIBLE','IMPOSSIBLE','PERMISSION'),'contrast':('POSSIBLE','IMPOSSIBLE','COMPLETED','FAILED')}[k]
  z=forms.get(x['form'])
  if x['form'] not in allowed or x['text']!=z['text']:return 'HOLD'
  if k=='result':return dict(action=z['action'],asserted_result=z['result'],real_event='UNKNOWN')
  return dict(mode=z['mode'],completion=z['completion'],real_event='UNKNOWN')
 if k=='judgment':
  if x['text']!='这本书我看得完。' or type(x['corpus_hits']) is not int or x['corpus_hits']<0 or x['judgment'] not in ('MISSING','STIPULATED_ACCEPT','STIPULATED_REJECT') or x['context'] not in ('KNOWN','UNKNOWN'):return 'HOLD'
  if x['judgment']!='MISSING' and x['context']=='UNKNOWN':return 'HOLD'
  return dict(corpus_hits=x['corpus_hits'],count_status='STIPULATED_NOT_MEASURED',context=x['context'],judgment=x['judgment'],general_grammaticality='UNKNOWN')
 if k=='context':
  if x['context'] not in ('OBJECT_IS_TOPIC','REPORT_WHOLE_EVENT','UNKNOWN') or x['alternatives']!=['这本书，小李看完了。','小李看完了这本书。']:return 'HOLD'
  return dict(candidates=x['alternatives'] if x['context']=='UNKNOWN' else [x['alternatives'][0 if x['context']=='OBJECT_IS_TOPIC' else 1]],scope='STIPULATED_TASK_CHOICE_ONLY',general_acceptability='UNKNOWN')
 if k=='ambiguity':
  if x['text']!='喜欢小李的老师' or x['evidence'] not in ('UNKNOWN','TEACHER_LIKES_XIAOLI','SOMEONE_LIKES_XIAOLIS_TEACHER'):return 'HOLD'
  ids=['A','B'] if x['evidence']=='UNKNOWN' else ['A' if x['evidence']=='TEACHER_LIKES_XIAOLI' else 'B']
  return dict(candidates=[dict(id=i,**amb[i]) for i in ids],actual_intent='UNKNOWN')
 if k=='topic':
  if x['text']!='这本书，小李看完了。' or x['topic'] not in ('这本书','小李') or x['subject'] not in ('这本书','小李'):return 'HOLD'
  return dict(topic_score=int(x['topic']=='这本书'),subject_score=int(x['subject']=='小李'),scope='FIXED_ANNOTATION_ONLY')
 if k=='focus':
  if x['answer']!='小李周三买了书。' or x['question'] not in ('谁买了书？','哪天买了书？','买了什么？',None):return 'HOLD'
  f={'谁买了书？':'小李','哪天买了书？':'周三','买了什么？':'书',None:None}
  return dict(requested_information=f[x['question']],actual_stress='UNKNOWN',actual_focus='UNKNOWN')
 if k=='deictic':
  if x['text']!='请把那本书给我。' or type(x['visible'])is not list or any(i not in ('RED_BOOK','BLUE_BOOK') for i in x['visible']) or len(set(x['visible']))!=len(x['visible']) or x['pointed'] not in ('RED_BOOK','BLUE_BOOK',None):return 'HOLD'
  if x['pointed'] is not None and x['pointed'] not in x['visible']:return 'HOLD'
  cs=x['visible'] if x['pointed'] is None else [x['pointed']]
  return dict(candidates=cs,referent=cs[0] if len(cs)==1 else None,actual_shared_knowledge='UNKNOWN')
 if k=='pronoun':
  if x['text']!='小李告诉小王，他明天要出差。' or x['evidence'] not in ('UNKNOWN','XIAOLI_TRAVELS','XIAOWANG_TRAVELS'):return 'HOLD'
  cs=['小李','小王'] if x['evidence']=='UNKNOWN' else ['小李' if x['evidence']=='XIAOLI_TRAVELS' else '小王']
  return dict(candidates=cs,referent=cs[0] if len(cs)==1 else None,actual_intent='UNKNOWN')
 if k=='ellipsis':
  if x['response']!='周三。' or x['question'] not in ('你哪天去图书馆？','你哪天去医院？',None):return 'HOLD'
  if x['question'] is None:return dict(day='周三',action=None,place=None,complete=False)
  return dict(day='周三',action='去',place='图书馆' if x['question']=='你哪天去图书馆？' else '医院',complete=True)
 return 'HOLD'
cases=[]
def check(r,v,i,x,y):
 a=evaluate(x);assert canon(a)==canon(y),(r,i,a,y)
 cases.append(dict(rq=r+'.RQ01',view=v,id=r+':'+i,input=x,input_sha256=dig(x),author_expected=y,actual=a,passed=True,evidence='NEW_AUTHOR_EXECUTION'))
def vs(r,b,items):
 for v,i,p,y in items:check(r,v,i,dict(b,**p),y)
F='FORWARD';N='COUNTEREXAMPLE';B='REVERSE'
p=forms['STATEMENT']['proposition']
def ST(s):return dict(proposition=p,support=s,real_truth='UNKNOWN')
vs('H04.02.01',dict(kind='statement',text=forms['STATEMENT']['text'],evidence=p,evidence_status='STIPULATED'),[(F,'matched',{},ST('MATCHED_STIPULATED_RECORD')),(N,'conflict',dict(evidence=dict(p,hour=10)),ST('CONFLICTING_STIPULATED_RECORD')),(N,'missing',dict(evidence={},evidence_status='MISSING'),ST('UNKNOWN')),(N,'type',dict(evidence=dict(p,hour=9.0)),'HOLD')])
def CD(e,c,f):return dict(explicit_addressee=e,directive_subject='OMITTED_IN_DIRECTIVE',context_addressee=c,force=f,politeness='UNKNOWN',actual_authority='UNBOUND')
vs('H04.02.04',dict(kind='command',form='COMMAND_OMITTED',text='请关门。',context='VOLUNTARY_REQUEST',context_addressee='小李'),[(F,'context',{},CD(None,'小李','VOLUNTARY_REQUEST')),(N,'unknown',dict(context='UNKNOWN',context_addressee=None),CD(None,None,'UNKNOWN')),(F,'duty',dict(context='STIPULATED_DUTY'),CD(None,'小李','STIPULATED_DUTY')),(F,'explicit',dict(form='COMMAND_EXPLICIT',text='小李，请关门。'),CD('小李','小李','VOLUNTARY_REQUEST')),(N,'conflict',dict(form='COMMAND_EXPLICIT',text='小李，请关门。',context_addressee='小王'),'HOLD')])
def R(a,r):return dict(action=a,asserted_result=r,real_event='UNKNOWN')
vs('H04.05.03',dict(kind='result',form='RESULT',text=forms['RESULT']['text']),[(F,'result',{},R('写','完成')),(N,'sequence',dict(form='SEQUENCE',text=forms['SEQUENCE']['text']),R('写作业',None)),(N,'wrong-label',dict(text=forms['SEQUENCE']['text']),'HOLD')])
def M(m,c='UNKNOWN'):return dict(mode=m,completion=c,real_event='UNKNOWN')
for id,m in [('POSSIBLE','ATTAINABLE'),('IMPOSSIBLE','NOT_ATTAINABLE'),('PERMISSION','PERMITTED')]:check('H04.05.06',F,id,dict(kind='possible',form=id,text=forms[id]['text']),M(m))
check('H04.05.06',N,'foreign',dict(kind='possible',form='POSSIBLE',text=forms['PERMISSION']['text']),'HOLD')
def J(n,c,j):return dict(corpus_hits=n,count_status='STIPULATED_NOT_MEASURED',context=c,judgment=j,general_grammaticality='UNKNOWN')
vs('H04.07.01',dict(kind='judgment',text=forms['POSSIBLE']['text'],corpus_hits=0,context='KNOWN',judgment='MISSING'),[(F,'zero',{},J(0,'KNOWN','MISSING')),(N,'many',dict(corpus_hits=100),J(100,'KNOWN','MISSING')),(F,'stipulated',dict(judgment='STIPULATED_ACCEPT'),J(0,'KNOWN','STIPULATED_ACCEPT')),(N,'no-context',dict(judgment='STIPULATED_REJECT',context='UNKNOWN'),'HOLD'),(N,'bool',dict(corpus_hits=True),'HOLD')])
alts=['这本书，小李看完了。','小李看完了这本书。']
def C(a):return dict(candidates=a,scope='STIPULATED_TASK_CHOICE_ONLY',general_acceptability='UNKNOWN')
vs('H04.07.02',dict(kind='context',context='OBJECT_IS_TOPIC',alternatives=alts),[(F,'topic',{},C(alts[:1])),(F,'event',dict(context='REPORT_WHOLE_EVENT'),C(alts[1:])),(N,'unknown',dict(context='UNKNOWN'),C(alts)),(N,'foreign',dict(alternatives=alts[:1]),'HOLD')])
def A(ids):return dict(candidates=[dict(id=i,**amb[i]) for i in ids],actual_intent='UNKNOWN')
vs('H04.07.03',dict(kind='ambiguity',text='喜欢小李的老师',evidence='UNKNOWN'),[(B,'multiple',{},A(['A','B'])),(B,'teacher',dict(evidence='TEACHER_LIKES_XIAOLI'),A(['A'])),(B,'someone',dict(evidence='SOMEONE_LIKES_XIAOLIS_TEACHER'),A(['B'])),(N,'unsupported',dict(evidence='NEAREST_NOUN'),'HOLD')])
for id,m,c in [('POSSIBLE','ATTAINABLE','UNKNOWN'),('IMPOSSIBLE','NOT_ATTAINABLE','UNKNOWN'),('COMPLETED','ASSERTED_COMPLETED','ASSERTED_NOT_VERIFIED'),('FAILED','ASSERTED_INCOMPLETE','ASSERTED_NOT_VERIFIED')]:check('H04.07.04',F,id,dict(kind='contrast',form=id,text=forms[id]['text']),M(m,c))
check('H04.07.04',N,'foreign',dict(kind='contrast',form='COMPLETED',text=forms['POSSIBLE']['text']),'HOLD')
def T(t,s):return dict(topic_score=t,subject_score=s,scope='FIXED_ANNOTATION_ONLY')
vs('H05.02.01',dict(kind='topic',text=alts[0],topic='这本书',subject='小李'),[(F,'correct',{},T(1,1)),(N,'merge',dict(subject='这本书'),T(1,0)),(N,'reverse',dict(topic='小李',subject='这本书'),T(0,0)),(N,'other',dict(text=alts[1]),'HOLD')])
def FO(f):return dict(requested_information=f,actual_stress='UNKNOWN',actual_focus='UNKNOWN')
vs('H05.02.02',dict(kind='focus',answer='小李周三买了书。',question='谁买了书？'),[(F,'person',{},FO('小李')),(F,'time',dict(question='哪天买了书？'),FO('周三')),(F,'object',dict(question='买了什么？'),FO('书')),(N,'no-context',dict(question=None),FO(None))])
def DE(cs,r):return dict(candidates=cs,referent=r,actual_shared_knowledge='UNKNOWN')
vs('H05.02.03',dict(kind='deictic',text='请把那本书给我。',visible=['RED_BOOK','BLUE_BOOK'],pointed=None),[(B,'multiple',{},DE(['RED_BOOK','BLUE_BOOK'],None)),(B,'red',dict(pointed='RED_BOOK'),DE(['RED_BOOK'],'RED_BOOK')),(B,'blue',dict(pointed='BLUE_BOOK'),DE(['BLUE_BOOK'],'BLUE_BOOK')),(N,'not-visible',dict(visible=['RED_BOOK'],pointed='BLUE_BOOK'),'HOLD'),(N,'none',dict(visible=[]),DE([],None))])
def PR(cs,r):return dict(candidates=cs,referent=r,actual_intent='UNKNOWN')
vs('H05.02.04',dict(kind='pronoun',text='小李告诉小王，他明天要出差。',evidence='UNKNOWN'),[(B,'multiple',{},PR(['小李','小王'],None)),(B,'first',dict(evidence='XIAOLI_TRAVELS'),PR(['小李'],'小李')),(B,'second',dict(evidence='XIAOWANG_TRAVELS'),PR(['小王'],'小王')),(N,'nearest',dict(evidence='NEAREST_NOUN'),'HOLD')])
def EL(p):return dict(day='周三',action='去' if p else None,place=p,complete=p is not None)
vs('H05.02.05',dict(kind='ellipsis',response='周三。',question='你哪天去图书馆？'),[(F,'library',{},EL('图书馆')),(F,'hospital',dict(question='你哪天去医院？'),EL('医院')),(N,'missing',dict(question=None),EL(None)),(N,'foreign',dict(response='周四。'),'HOLD')])
assert len(cases)==55 and len({c['id'] for c in cases})==len(cases)
save('results.json',dict(status='AUTHOR_FINITE_ANNOTATED_CONTEXT_PENDING_INDEPENDENT_REVIEW',sources=sources,design=design,forms=forms,ambiguity_annotations=amb,cases=cases,real_learner=False,full_RQ=0))
print('CLAIMS',len(design),'CASES',len(cases))
