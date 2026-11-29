"""Exact Unihan 17 and CC-CEDICT source predicates; fixed written synthetic tasks."""
import gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from html.parser import HTMLParser
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
class Text(HTMLParser):
 def __init__(self):super().__init__();self.v=[]
 def handle_data(self,s):self.v.append(s)
PINS={'tr38.html':'c860013dbd725652888296afe688ac5db9352d234e0741ad44e6cba6ab56852e','Unihan.zip':'f7a48b2b545acfaa77b2d607ae28747404ce02baefee16396c5d2d7a8ef34b5e','UnicodeData.txt':'2e1efc1dcb59c575eedf5ccae60f95229f706ee6d031835247d843c11d96470c'}
def cp(c):return 'U+'+format(ord(c),'04X')
def main():
 src=Path(sys.argv[1]);dictpath=Path(sys.argv[2]);assert sha(dictpath)=='62acf9c12741c663265943b055ce5268de5417dbd06b63f9e91508ccf88ef27d'
 for f,p in PINS.items():assert sha(src/f)==p
 t=Text();t.feed((src/'tr38.html').read_text());body=' '.join(' '.join(t.v).split())
 anchors=['Version Unicode 17.0.0','Revision 39','Unicode encodes characters, not glyphs','context may need to be evaluated','the radical is arbitrary','The most customary','targeted specifically for use by CLDR collation and transliteration','have a common phonetic element','Some ideographs are assigned multiple classes','kHanyuPinyin Status Provisional']
 assert all(a in body for a in anchors)
 chars='发發髮后後台臺买買卖賣青清情睛水永行'
 wanted={cp(c):c for c in chars};props={'kTraditionalVariant','kSimplifiedVariant','kRSUnicode','kTotalStrokes','kMandarin','kHanyuPinyin','kPhonetic'}
 data={c:{} for c in chars};loc=[]
 with zipfile.ZipFile(src/'Unihan.zip') as z:
  for f in ['Unihan_Variants.txt','Unihan_Readings.txt','Unihan_IRGSources.txt','Unihan_DictionaryLikeData.txt']:
   raw=z.read(f);fp=hashlib.sha256(raw).hexdigest()
   for n,line in enumerate(raw.decode().splitlines(),1):
    a=line.split('\t')
    if len(a)==3 and a[0] in wanted and a[1] in props:
     c=wanted[a[0]];assert a[1] not in data[c];data[c][a[1]]=a[2]
     loc.append(dict(char=c,codepoint=a[0],field=a[1],value=a[2],file=f,line=n,line_sha256=hashlib.sha256(line.encode()).hexdigest(),member_sha256=fp))
 for c in chars:assert 'kRSUnicode' in data[c] and 'kMandarin' in data[c]
 pairs=[('發','发','fa1'),('髮','发','fa4'),('后','后','hou4'),('後','后','hou4'),('銀行','银行','yin2 hang2'),('行走','行走','xing2 zou3'),('水','水','shui3'),('水果','水果','shui3 guo3'),('清水','清水','qing1 shui3'),('清','清','qing1'),('情','情','qing2'),('睛','睛','jing1'),('買','买','mai3'),('賣','卖','mai4'),('發展','发展','fa1 zhan3'),('頭髮','头发','tou2 fa5')]
 words={};rows=[];gloss_checks=[]
 gloss_anchors={('發','发','fa1'):'to develop',('髮','发','fa4'):'hair',('后','后','hou4'):'empress',('後','后','hou4'):'behind',('銀行','银行','yin2 hang2'):'bank',('行走','行走','xing2 zou3'):'to walk',('水','水','shui3'):'water',('水果','水果','shui3 guo3'):'fruit',('清水','清水','qing1 shui3'):'clear water',('買','买','mai3'):'to buy',('賣','卖','mai4'):'to sell',('發展','发展','fa1 zhan3'):'development',('頭髮','头发','tou2 fa5'):'hair (on the head)'}
 with gzip.open(dictpath,'rt') as f:
  for n,line in enumerate(f,1):
   line=line.rstrip('\r\n');m=re.match(r'^(\S+) (\S+) \[([^\]]+)\] /(.+)/$',line)
   if not m:continue
   a,b,p,gloss=m.groups()
   if (a,b,p) in pairs:
    key=a+'|'+b+'|'+p;assert key not in words
    words[key]=dict(traditional=a,simplified=b,reading=p,entry_sha256=hashlib.sha256(line.encode()).hexdigest(),line=n)
    rows.append(words[key])
    if (a,b,p) in gloss_anchors:
     anchor=gloss_anchors[a,b,p];assert anchor in gloss
     gloss_checks.append(dict(key=key,anchor_sha256=hashlib.sha256(anchor.encode()).hexdigest(),entry_sha256=words[key]['entry_sha256']))
 assert len(words)==len(pairs) and len(gloss_checks)==len(gloss_anchors)
 def select(x,fields):
  if type(x)is not dict or set(x)!=set(fields):return False
  return True
 def variants(x):
  if not select(x,['char','direction','word']) or type(x['char'])is not str or x['char'] not in data or x['direction'] not in ('TO_TRAD','TO_SIMP'):return 'HOLD'
  c=x['char'];field='kTraditionalVariant' if x['direction']=='TO_TRAD' else 'kSimplifiedVariant'
  if field not in data[c]:return dict(status='NO_RECORDED_FIELD',candidates=[],selected=None)
  cand=[chr(int(v[2:],16)) for v in data[c][field].split()]
  if x['word'] is None:return dict(status='CANDIDATE_ONLY',candidates=cand,selected=None)
  w=words.get(x['word']) if type(x['word'])is str else None
  if not w:return 'HOLD'
  old,new=('simplified','traditional') if field=='kTraditionalVariant' else ('traditional','simplified')
  a,b=w[old],w[new]
  # Only exact one occurrence and position-preserving finite dictionary rows.
  if len(a)!=len(b) or a.count(c)!=1:return 'HOLD'
  j=a.index(c)
  if b[j] not in cand:return 'HOLD'
  return dict(status='EXACT_WORD_WITNESS',candidates=cand,selected=b[j])
 def radical(x):
  if not select(x,['char','query']) or x['query'] not in ('INDEX','REVERSE'):return 'HOLD'
  c=x['char']
  if type(c)is not str:return 'HOLD'
  if x['query']=='INDEX':
   if c not in data:return 'HOLD'
   return dict(codepoint=cp(c),index=data[c]['kRSUnicode'],total=data[c].get('kTotalStrokes'),component_tree='UNKNOWN',stroke_order='UNKNOWN')
  return sorted(k for k,v in data.items() if c in v['kRSUnicode'].split())
 def phonetic(x):
  if not select(x,['char','other']) or any(type(x[k])is not str or x[k] not in data for k in ('char','other')):return 'HOLD'
  a,b=(data[x[k]] for k in ('char','other'))
  if 'kPhonetic' not in a or 'kPhonetic' not in b:return 'HOLD'
  return dict(shared_class=sorted(set(a['kPhonetic'].split())&set(b['kPhonetic'].split())),default_readings=[a['kMandarin'],b['kMandarin']],exact_component_position='UNKNOWN',historical_origin='UNKNOWN',same_sound='NOT_INFERRED')
 def lexical(x):
  if not select(x,['key','char','claim']) or type(x['key'])is not str or x['key'] not in words or type(x['char'])is not str or x['char'] not in data:return 'HOLD'
  w=words[x['key']];c=x['char']
  if c not in w['simplified'] and c not in w['traditional']:return 'HOLD'
  if x['claim'] not in ('IDENTITY','READING','MEANING'):return 'HOLD'
  return dict(char_codepoint=cp(c),char_default=data[c]['kMandarin'],word_identity=x['key'],word_reading=w['reading'],word_entry_sha256=w['entry_sha256'],character_gloss_is_word_sense=False,component_meaning='UNKNOWN',word_sense_validation='EXACT_DICTIONARY_ENTRY_ONLY')
 def recognition(x):
  if not select(x,['target','mode','response','hint','actor','task_version']) or x['target'] not in ('买','卖') or x['mode'] not in ('VISUAL','READING_TEXT','MEANING_TEXT') or type(x['hint'])is not bool or x['actor']!='SYNTHETIC' or x['task_version']!='H02-FIXTURE-1':return 'HOLD'
  key={'买':{'VISUAL':'买','READING_TEXT':'mai3','MEANING_TEXT':'BUY'},'卖':{'VISUAL':'卖','READING_TEXT':'mai4','MEANING_TEXT':'SELL'}}[x['target']][x['mode']]
  if x['response'] is not None and type(x['response'])is not str:return 'HOLD'
  if x['response'] is not None and x['response'] not in {'VISUAL':['买','卖'],'READING_TEXT':['mai3','mai4'],'MEANING_TEXT':['BUY','SELL']}[x['mode']]:return 'HOLD'
  return dict(mode=x['mode'],score=None if x['response'] is None else int(x['response']==key),independence='MISSING' if x['response'] is None else 'ASSISTED' if x['hint'] else 'FIXED_INDEPENDENT_TEXT_TASK_ONLY',other_channels='UNKNOWN',diagnosis='NOT_INFERRED')
 cases=[]
 def check(q,v,fn,x,y):
  a=fn(x);assert canon(a)==canon(y),(q,v,a,y)
  cases.append(dict(id=q+'.'+v,rq=q,view=v,input=x,input_sha256=dig(x),actual=a,author_expected=y,passed=True))
 def four(q,fn,x,y):
  views=['FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'] if q in ('01.03','02.03') else ['FORWARD','CONTRAST','INTERVENTION','COUNTEREXAMPLE']
  for v,a,b in zip(views,x,y):check('H02.'+q+'.RQ01',v,fn,a,b)
 def va(c,d,w=None):return dict(char=c,direction=d,word=w)
 def ve(c,s=None):return dict(status='CANDIDATE_ONLY' if s is None else 'EXACT_WORD_WITNESS',candidates=c,selected=s)
 four('01.03',variants,[va('发','TO_TRAD','發展|发展|fa1 zhan3'),va('髮','TO_SIMP','髮|发|fa4'),va('发','TO_TRAD','頭髮|头发|tou2 fa5'),va('发','TO_TRAD')],[ve(['發','髮'],'發'),ve(['发'],'发'),ve(['發','髮'],'髮'),ve(['發','髮'])])
 q='H02.01.03.RQ01'
 check(q,'SELF_OR_OTHER',variants,va('后','TO_TRAD'),ve(['后','後']))
 check(q,'WRONG_WORD',variants,va('发','TO_TRAD','銀行|银行|yin2 hang2'),'HOLD')
 def rexp(c,rs,total):return dict(codepoint=cp(c),index=rs,total=total,component_tree='UNKNOWN',stroke_order='UNKNOWN')
 four('02.03',radical,[dict(char='清',query='INDEX'),dict(char='85.8',query='REVERSE'),dict(char='情',query='INDEX'),dict(char='水',query='INDEX')],[rexp('清','85.8','11'),['清'],rexp('情','61.8','11'),rexp('水','85.0','4')])
 def pe(c,read):return dict(shared_class=c,default_readings=read,exact_component_position='UNKNOWN',historical_origin='UNKNOWN',same_sound='NOT_INFERRED')
 four('02.05',phonetic,[dict(char='青',other='清'),dict(char='情',other='青'),dict(char='清',other='睛'),dict(char='水',other='永')],[pe(['203'],['qīng','qīng']),pe(['203'],['qíng','qīng']),pe(['203'],['qīng','jīng']),pe([],['shuǐ','yǒng'])])
 check('H02.02.05.RQ01','DENY',phonetic,dict(char='青',other='木'),'HOLD')
 def lx(k,c,claim):return dict(key=k,char=c,claim=claim)
 def le(k,c,read,default):return dict(char_codepoint=cp(c),char_default=default,word_identity=k,word_reading=read,word_entry_sha256=words[k]['entry_sha256'],character_gloss_is_word_sense=False,component_meaning='UNKNOWN',word_sense_validation='EXACT_DICTIONARY_ENTRY_ONLY')
 s='水|水|shui3';f='水果|水果|shui3 guo3';g='清水|清水|qing1 shui3';b='銀行|银行|yin2 hang2';w='行走|行走|xing2 zou3';h='后|后|hou4';j='後|后|hou4'
 four('03.02',lexical,[lx(s,'水','MEANING'),lx(f,'水','MEANING'),lx(g,'水','MEANING'),lx(f,'永','MEANING')],[le(s,'水','shui3','shuǐ'),le(f,'水','shui3 guo3','shuǐ'),le(g,'水','qing1 shui3','shuǐ'),'HOLD'])
 four('03.03',lexical,[lx(b,'行','READING'),lx(w,'行','READING'),lx(b,'行','READING'),lx('行|行|hang2','行','READING')],[le(b,'行','yin2 hang2','xíng'),le(w,'行','xing2 zou3','xíng'),le(b,'行','yin2 hang2','xíng'),'HOLD'])
 four('03.04',lexical,[lx(h,'后','IDENTITY'),lx(j,'后','IDENTITY'),lx(j,'後','IDENTITY'),lx(h,'後','IDENTITY')],[le(h,'后','hou4','hòu'),le(j,'后','hou4','hòu'),le(j,'後','hou4','hòu'),'HOLD'])
 def rec(mode,response,target='买',hint=False):return dict(target=target,mode=mode,response=response,hint=hint,actor='SYNTHETIC',task_version='H02-FIXTURE-1')
 def r_exp(mode,n,i='FIXED_INDEPENDENT_TEXT_TASK_ONLY'):return dict(mode=mode,score=n,independence=i,other_channels='UNKNOWN',diagnosis='NOT_INFERRED')
 four('04.04',recognition,[rec('VISUAL','卖'),rec('READING_TEXT','mai3'),rec('MEANING_TEXT','BUY'),rec('MEANING_TEXT',None)],[r_exp('VISUAL',0),r_exp('READING_TEXT',1),r_exp('MEANING_TEXT',1),r_exp('MEANING_TEXT',None,'MISSING')])
 four('05.01',recognition,[rec('VISUAL','买'),rec('READING_TEXT','mai4'),rec('READING_TEXT','mai3',hint=True),rec('MEANING_TEXT','SELL')],[r_exp('VISUAL',1),r_exp('READING_TEXT',0),r_exp('READING_TEXT',1,'ASSISTED'),r_exp('MEANING_TEXT',0)])
 for i,x in enumerate([dict(rec('VISUAL','买'),hint=1),dict(rec('VISUAL','买'),actor='AI'),dict(rec('VISUAL','买'),task_version='OTHER'),rec('READING_TEXT','买')]):check('H02.05.01.RQ01','DENY'+str(i),recognition,x,'HOLD')
 # Reverse lookup is restricted to this exact source sample, never a complete dictionary.
 def by_class(x):
  if type(x)is not str:return 'HOLD'
  return sorted(c for c,v in data.items() if x in v.get('kPhonetic','').split())
 check('H02.02.05.RQ01','REVERSE',by_class,'203',sorted('青清情睛'))
 def by_char(x):
  if type(x)is not str or x not in data:return 'HOLD'
  return sorted(k for k,v in words.items() if x in v['simplified'] or x in v['traditional'])
 check('H02.03.02.RQ01','REVERSE',by_char,'水',sorted([s,f,g]))
 check('H02.03.03.RQ01','REVERSE',by_char,'行',sorted([b,w]))
 def by_simplified(x):
  if type(x)is not str:return 'HOLD'
  return sorted(k for k,v in words.items() if x==v['simplified'])
 check('H02.03.04.RQ01','REVERSE',by_simplified,'后',sorted([h,j]))
 def observed_errors(x):
  if type(x)is not list:return 'HOLD'
  rs=[recognition(v) for v in x]
  if any(type(v)is not dict for v in rs):return 'HOLD'
  return dict(errors=[i for i,v in enumerate(rs) if v['score']==0],unobserved=[i for i,v in enumerate(rs) if v['score'] is None],diagnosis='NOT_INFERRED')
 check('H02.04.04.RQ01','REVERSE',observed_errors,[rec('VISUAL','卖'),rec('READING_TEXT','mai3'),rec('MEANING_TEXT',None)],dict(errors=[0],unobserved=[2],diagnosis='NOT_INFERRED'))
 check('H02.05.01.RQ01','REVERSE',observed_errors,[rec('VISUAL','买'),rec('READING_TEXT','mai4'),rec('MEANING_TEXT','SELL')],dict(errors=[1,2],unobserved=[],diagnosis='NOT_INFERRED'))
 assert len({c['id'] for c in cases})==len(cases)
 sources=[dict(id='U17-TR38',url='https://www.unicode.org/reports/tr38/tr38-39.html',sha256=PINS['tr38.html'],body_sha256=hashlib.sha256(body.encode()).hexdigest(),anchors=[hashlib.sha256(a.encode()).hexdigest() for a in anchors],rights='HOLD'),dict(id='U17-UNIHAN',url='https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip',sha256=PINS['Unihan.zip'],rights='HOLD'),dict(id='CEDICT',url='https://www.mdbg.net/chinese/dictionary?page=cc-cedict',sha256=sha(dictpath),rights='CC-BY-SA-4.0_RELEASE_HOLD')]
 save(H/'results.json',dict(sources=sources,source_rows=loc,dictionary_rows=rows,dictionary_gloss_checks=gloss_checks,extra_identity_pin={'UnicodeData.txt':PINS['UnicodeData.txt'],'status':'HASH_ONLY_NOT_SEMANTIC_SOURCE'},cases=cases,scope='FIXED_AUTHOR_WRITTEN_CASES_NO_ACTUAL_LEARNER',full_RQ_added=0))
 print('ANCHORS',len(anchors),'UNIHAN_ROWS',len(loc),'DICTIONARY_ROWS',len(rows),'GLOSS_ANCHORS',len(gloss_checks),'CASES',len(cases))
if __name__=='__main__':main()
