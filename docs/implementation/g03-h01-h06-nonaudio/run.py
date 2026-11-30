"""Executable finite methods; explicit representations and source receipts, not human performance."""
import json,hashlib,unicodedata as u,copy,itertools
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
pins={
 'g03-h01-phonetics/results.json':'cb0fc9098e295fdab212c7925f44d06b2889d1992f6719708a84c7d4db8d8c4e',
 'g03-h02-norm/results.json':'5c48922063e7873eba643fb018c0525995fce0df6c6883a67ef3761b7089c52d',
 'g03-hsk-body-p-reuse/source-results.json':'cbb33c6878c0e96d8220e7a1abe3174096e1021bef540c1bd5f4f366053db3f0',
 'g03-h06-readwrite/results.json':'9fa3010d80be99c6e933f6a1a197728875cd98168ebeef24b30965377d8abfc3',
 'g03-h05-h06-views/results.json':'bae44703ad4547ecd278b8f19da51b5bc550aa427f53566123c3c37abc5ae0a6'}
for p,h in pins.items():assert sha(D/p)==h
F=load(H/'design.json');p=load(D/'g03-h01-phonetics/results.json');st=load(D/'g03-h02-norm/results.json')
tones=p['tone_marks'];assert len(tones)==11 and len(set(tones.values()))==11
reverse={v:k for k,v in tones.items()}
marks={'\u0304':'1','\u0301':'2','\u030c':'3','\u0300':'4'}
def notation(x):
 if type(x)is not dict or set(x)!= {'source','target','value','convention'} or x['convention']!='FINITE_PINYIN_ZERO_NEUTRAL':return 'HOLD'
 a,b,v=x['source'],x['target'],x['value']
 if type(v)is not str:return 'HOLD'
 if (a,b)==('PINYIN_NUMBERED','PINYIN_MARKED'):
  if v not in tones:return 'HOLD'
  stem,n=v[:-1],v[-1];i=stem.index('a')
  z=u.normalize('NFC',stem if n=='0' else stem[:i+1]+next(k for k,w in marks.items() if w==n)+stem[i+1:])
  return z if z==tones[v] else 'HOLD'
 if (a,b)==('PINYIN_MARKED','PINYIN_NUMBERED'):
  v=u.normalize('NFC',v)
  if v not in reverse:return 'HOLD'
  de=u.normalize('NFD',v);m=[marks[c] for c in de if c in marks];stem=''.join(c for c in de if c not in marks)
  z=stem+(m[0] if m else '0');return z if len(m)<=1 and z==reverse[v] else 'HOLD'
 return 'HOLD'
def stroke(x):
 if type(x)is not dict or set(x)!= {'target','mode','typed_text','stroke_classes','assisted','source_row_sha256','tool'}:return 'HOLD'
 c=x['target']
 if c not in F['stroke']['characters'] or type(x['assisted'])is not bool or x['source_row_sha256']!=st['official_rows'][c]['row_text_sha256']:return 'HOLD'
 if x['mode']=='KEYBOARD':
  if x['tool']!='KEYBOARD' or type(x['typed_text'])is not str or x['stroke_classes'] is not None:return 'HOLD'
  return dict(text_match=x['typed_text']==c,stroke_match=None,handwriting='NOT_ESTABLISHED',independent_handwriting='NOT_ESTABLISHED')
 if x['mode']!='SYNTHETIC_STROKE_CLASS_TRACE' or x['tool']!='STIPULATED_STROKE_CLASS_INPUT' or x['typed_text'] is not None:return 'HOLD'
 v=x['stroke_classes'];row=st['official_rows'][c]
 if type(v)is not list or len(v)>16 or not all(type(t)is int and 1<=t<=5 for t in v):return 'HOLD'
 return dict(text_match=None,stroke_match=v==row['stroke_classes'],count_match=len(v)==row['count'],assisted=x['assisted'],handwriting='NOT_ESTABLISHED',independent_handwriting='NOT_ESTABLISHED',geometry='NOT_MEASURED')
def relay(x):
 if type(x)is not dict or set(x)!= {'source','audience','purpose','language','message','assisted','generated'}:return 'HOLD'
 f=F['notice'];a=x['audience'];m=x['message']
 if x['source']!=f['source'] or a not in f['audiences'] or x['purpose']!=f['purpose'] or x['language']!='EN' or type(x['assisted'])is not bool or type(x['generated'])is not bool:return 'HOLD'
 if x['generated']:return 'NOT_LEARNER_EVIDENCE'
 if m is None:return dict(content=None,register=None,criterion='UNKNOWN')
 if type(m)is not str:return 'HOLD'
 # Exact controlled utterance segments, not a free-text translation grader.
 seg=m.split(' | ')
 if len(seg)!=4:return 'HOLD'
 openings={v['opening'] for v in f['forms'].values()};closings={v['closing'] for v in f['forms'].values()}
 if seg[0] not in openings or seg[3] not in closings:return 'HOLD'
 close_wrong=['The library closes at 4 pm on Friday','The library closes at 3 pm on Saturday']
 ret_wrong=['Return borrowed items on Tuesday','Return purchased items on Monday']
 if seg[1] not in f['segments']['close']+close_wrong or seg[2] not in f['segments']['return']+ret_wrong:return 'HOLD'
 facts=dict(close=seg[1] in f['segments']['close'],return_items=seg[2] in f['segments']['return'])
 content=all(facts.values());register=seg[0]==f['forms'][a]['opening'] and seg[3]==f['forms'][a]['closing']
 return dict(content=content,register=register,facts=facts,criterion='MET_FIXED_FIXTURE_ONLY' if content and register and not x['assisted'] else 'NOT_ESTABLISHED',actual_language_ability='UNKNOWN')
def translation(x):
 f=F['translation']
 if type(x)is not dict or set(x)!= {'source','direction','modality','task_version','rubric_version','elapsed','tool','generated','response'}:return 'HOLD'
 if x['source']!=f['source'] or x['direction']!=f['direction'] or x['task_version']!=f['task_version'] or x['rubric_version']!=f['rubric_version'] or type(x['generated'])is not bool:return 'HOLD'
 if x['modality']=='ORAL':return 'HOLD_NO_AUDIO_OR_ORAL_RUBRIC'
 if x['modality']!='WRITTEN' or x['tool'] not in ('NONE','DICTIONARY','MACHINE_TRANSLATION') or type(x['elapsed'])is not int or not 0<=x['elapsed']<=3600:return 'HOLD'
 if x['generated'] or x['tool']=='MACHINE_TRANSLATION':return 'NOT_LEARNER_EVIDENCE'
 if x['response'] is None:return dict(score=None,criterion='UNKNOWN')
 if x['response'] not in f['accepted']+f['wrong']:return 'HOLD_OUTSIDE_FINITE_RUBRIC'
 correct=x['response'] in f['accepted'];within=x['elapsed']<=f['time_cap_fixture_seconds']
 return dict(score=int(correct),within_fixture_budget=within,assisted=x['tool']!='NONE',criterion='MET_FIXED_FIXTURE_ONLY' if correct and within and x['tool']=='NONE' else 'NOT_ESTABLISHED',oral='NOT_ESTABLISHED',translation_ability='UNKNOWN')
rows=[]
def ck(rq,id,fn,x,want):
 a=fn(x);assert a==want,(id,a,want);rows.append(dict(rq=rq,id=id,input=x,input_sha256=dig(x),author_expected=want,actual=a,passed=True))
q='H01.05.02.RQ01';n=dict(source='PINYIN_NUMBERED',target='PINYIN_MARKED',convention='FINITE_PINYIN_ZERO_NEUTRAL')
for a,b in tones.items():
 ck(q,'forward:'+a,notation,dict(n,value=a),b)
 ck(q,'reverse:'+a,notation,dict(n,source=n['target'],target=n['source'],value=b),a)
 if u.normalize('NFD',b)!=b:ck(q,'nfd:'+a,notation,dict(n,source=n['target'],target=n['source'],value=u.normalize('NFD',b)),a)
for id,k in [('implicit-system',{'source':None}),('zhuyin',{'value':'ㄇㄚ','source':'ZHUYIN'}),('wrong-tone',{'value':'ma5'}),('outside',{'value':'shi4'}),('mixed',{'value':'mǎ3'}),('neutral-undeclared',{'value':'ma0','convention':'UNDECLARED'}),('mark-mixed',{'source':'PINYIN_MARKED','target':'PINYIN_NUMBERED','value':'mǎ3'})]:ck(q,id,notation,dict(n,value='ma3',**{} )|k,'HOLD')
q='H06.04.01.RQ01'
for c in F['stroke']['characters']:
 row=st['official_rows'][c];base=dict(target=c,mode='SYNTHETIC_STROKE_CLASS_TRACE',typed_text=None,stroke_classes=row['stroke_classes'],assisted=False,source_row_sha256=row['row_text_sha256'],tool='STIPULATED_STROKE_CLASS_INPUT')
 want=dict(text_match=None,stroke_match=True,count_match=True,assisted=False,handwriting='NOT_ESTABLISHED',independent_handwriting='NOT_ESTABLISHED',geometry='NOT_MEASURED')
 ck(q,c+':trace',stroke,base,want)
 bad=row['stroke_classes'].copy();bad[0]=bad[0]%5+1
 ck(q,c+':wrong-class',stroke,dict(base,stroke_classes=bad),dict(want,stroke_match=False))
 ck(q,c+':short',stroke,dict(base,stroke_classes=bad[:-1]),dict(want,stroke_match=False,count_match=False))
 swapped=row['stroke_classes'].copy();i=next(i for i in range(1,len(swapped)) if swapped[i]!=swapped[0]);swapped[0],swapped[i]=swapped[i],swapped[0]
 ck(q,c+':same-multiset-wrong-order',stroke,dict(base,stroke_classes=swapped),dict(want,stroke_match=False))
 ck(q,c+':typed',stroke,dict(base,mode='KEYBOARD',typed_text=c,stroke_classes=None,tool='KEYBOARD'),dict(text_match=True,stroke_match=None,handwriting='NOT_ESTABLISHED',independent_handwriting='NOT_ESTABLISHED'))
 ck(q,c+':assist',stroke,dict(base,assisted=True),dict(want,assisted=True))
 ck(q,c+':bool',stroke,dict(base,stroke_classes=[True]),'HOLD')
 ck(q,c+':wrong-pin',stroke,dict(base,source_row_sha256='0'*64),'HOLD')
q='H06.05.02.RQ01';f=F['notice'];base=dict(source=f['source'],audience='ADULT_VISITOR',purpose='RELAY_NOTICE',language='EN',message=None,assisted=False,generated=False)
def msg(a,c,r):return ' | '.join([f['forms'][a]['opening'],c,r,f['forms'][a]['closing']])
for audience,form in itertools.product(f['audiences'],f['audiences']):
 for i,c in enumerate(f['segments']['close']):
  r=f['segments']['return'][i];good=audience==form
  ck(q,audience+':'+form+':'+str(i),relay,dict(base,audience=audience,message=msg(form,c,r)),dict(content=True,register=good,facts=dict(close=True,return_items=True),criterion='MET_FIXED_FIXTURE_ONLY' if good else 'NOT_ESTABLISHED',actual_language_ability='UNKNOWN'))
m=msg('ADULT_VISITOR',f['segments']['close'][0],f['segments']['return'][0]);w=dict(content=True,register=True,facts=dict(close=True,return_items=True),criterion='NOT_ESTABLISHED',actual_language_ability='UNKNOWN')
ck(q,'wrong-time',relay,dict(base,message=m.replace('3 pm','4 pm')),dict(w,content=False,facts=dict(close=False,return_items=True)))
ck(q,'wrong-return',relay,dict(base,message=m.replace('Monday','Tuesday')),dict(w,content=False,facts=dict(close=True,return_items=False)))
ck(q,'assisted',relay,dict(base,message=m,assisted=True),w)
ck(q,'generated',relay,dict(base,message=m,generated=True),'NOT_LEARNER_EVIDENCE')
ck(q,'missing',relay,base,dict(content=None,register=None,criterion='UNKNOWN'))
for id,k in [('wrong-purpose',dict(purpose='PERSUADE')),('wrong-language',dict(language='ZH')),('outside',dict(message=m+' | extra')),('wrong-source',dict(source='其他'))]:ck(q,id,relay,dict(base,message=m)|k,'HOLD')
q='H06.05.03.RQ01';f=F['translation'];b=dict(source=f['source'],direction=f['direction'],modality='WRITTEN',task_version='T1',rubric_version='R1',elapsed=60,tool='NONE',generated=False,response=f['accepted'][0])
for i,v in enumerate(f['accepted']+f['wrong']):
 for tool in ('NONE','DICTIONARY'):
  for sec in (60,61):
   good=i<2;ok=good and sec==60 and tool=='NONE'
   ck(q,str(i)+':'+tool+':'+str(sec),translation,dict(b,response=v,tool=tool,elapsed=sec),dict(score=int(good),within_fixture_budget=sec==60,assisted=tool!='NONE',criterion='MET_FIXED_FIXTURE_ONLY' if ok else 'NOT_ESTABLISHED',oral='NOT_ESTABLISHED',translation_ability='UNKNOWN'))
for id,k,w in [('oral',dict(modality='ORAL'),'HOLD_NO_AUDIO_OR_ORAL_RUBRIC'),('mt',dict(tool='MACHINE_TRANSLATION'),'NOT_LEARNER_EVIDENCE'),('generated',dict(generated=True),'NOT_LEARNER_EVIDENCE'),('missing',dict(response=None),dict(score=None,criterion='UNKNOWN')),('foreign',dict(direction='EN_ZH'),'HOLD'),('stale',dict(rubric_version='R2'),'HOLD'),('bool-time',dict(elapsed=True),'HOLD'),('out-of-rubric',dict(response='Hand over the chart.'),'HOLD_OUTSIDE_FINITE_RUBRIC')]:ck(q,id,translation,dict(b,**k),w)
out=dict(status='AUTHOR_FINITE_NONAUDIO_PREDICATES_PENDING_REVIEW',source_pins=pins,design_sha256=sha(H/'design.json'),cases=rows,counts={q:sum(z['rq']==q for z in rows) for q in sorted({z['rq'] for z in rows})},real_learner=False,actual_audio=False,source_rights='HOLD',full=0)
(H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('NONAUDIO',len(rows),out['counts'])
