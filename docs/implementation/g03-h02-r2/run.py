"""Scoped P2 successor views and source-bound stroke evidence; not handwriting recognition."""
import ast,hashlib,importlib.util,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def mod(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def cp(c):return 'U+'+format(ord(c),'04X')
def select(x,fields):return type(x)is dict and set(x)==set(fields)
PINS={'README.md':'6ffcf76fe14ff4c4a57b40fe1e2f40fadf7398a0ad8dca68e6c169e8843756d1','COPYING':'26fa6b699b32401de4b75a4af574c2e0a99b3df6cb12df9313d257ee4634359c','dictionary.txt':'744bb05d5b0742e9ee35c37791f94d56a173349b3367569e7ca11e510364d203','graphics.txt':'a28c478b5178e98f67f510b2d52fde08a69dc664654ef43498253b9b764d46ee'}
def main():
 src=Path(sys.argv[1]);assert all(sha(src/f)==v for f,v in PINS.items())
 sr=D/'g03-h02-structure/results.json';ur=D/'g03-h02-unihan/results.json';sp=sr.with_name('run.py');up=ur.with_name('run.py')
 assert sha(sr)=='1faa93f8902df50fa46f2c81015377637f858f6d2e83575e05fc89f73b4ec9c7' and sha(ur)=='c883b1594e6c73348d1dd0301c04130bb1821d0f39efa12b7c3e8c300232715c'
 assert sha(sp)=='e4b9d715bd7bc8cb6e4a911a175ea014a2af5963d46009a511c84a368ead30eb' and sha(up)=='0db51e10ce99137902716decfc27a450ea6efdcfb283c37cc6484d3c5ea9de36'
 a,b=load(sr),load(ur);s=mod('ids_r2',sp);cases=[];fixes=[]
 def check(q,v,fn,x,y):
  z=fn(x);assert canon(z)==canon(y),(q,v,z,y)
  row=dict(id=q+'.'+v,rq=q,view=v,input=x,input_sha256=dig(x),actual=z,author_expected=y,passed=True,evidence='NEW_AUTHOR_EXECUTION')
  cases.append(row);return row
 def prior(doc,p,q,withheld):
  for i,z in enumerate(doc['cases']):
   if z['rq']==q and z['view'] in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'):
    ref=dict(path=str(p.relative_to(H.parents[2])),sha256=sha(p),pointer='/cases/'+str(i),case_sha256=dig(z))
    if z['view']==withheld:fixes.append(dict(rq=q,withheld_view=withheld,old_case=ref,old_input_sha256=z['input_sha256']))
    else:cases.append(dict(z,evidence='PRIOR_EXACT_ACCEPTED_VIEW_REUSED',prior_case=ref))
 q='H02.04.03.RQ01';prior(a,sr,q,'REVERSE')
 def inverse(c):
  if type(c)is not str or len(c)!=1:return 'HOLD_SCOPE'
  return dict(source_example_descriptions=[d for k,d in s.EXAMPLES if k==c],normative_glyph='NOT_ESTABLISHED',historical_origin='NOT_ESTABLISHED',character_generation='NOT_PERFORMED')
 def ie(d):return dict(source_example_descriptions=d,normative_glyph='NOT_ESTABLISHED',historical_origin='NOT_ESTABLISHED',character_generation='NOT_PERFORMED')
 check(q,'REVERSE',inverse,'回',ie(['⿴囗口']))
 check(q,'SUBTRACTION_INVERSE',inverse,'𠀪',ie(['㇯其㇒']))
 check(q,'UNKNOWN',inverse,'木',ie([]))
 for i,v in enumerate([None,'回口',True,[],'']):check(q,'DENY_'+str(i),inverse,v,'HOLD_SCOPE')
 # Actual accepted lexical function, exact AST and data context from independently reviewed artifacts.
 data={}
 for r in b['source_rows']:data.setdefault(r['char'],{})[r['field']]=r['value']
 words={r['traditional']+'|'+r['simplified']+'|'+r['reading']:r for r in b['dictionary_rows']}
 tree=ast.parse(up.read_text());mainnode=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='main')
 nodes=[x for x in mainnode.body if isinstance(x,ast.FunctionDef) and x.name in ('select','lexical')]
 assert len(nodes)==2
 env=dict(data=data,words=words,cp=cp)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(up),'exec'),env);lexical=env['lexical']
 q='H02.03.03.RQ01';prior(b,ur,q,'INTERVENTION')
 bank=dict(key='銀行|银行|yin2 hang2',char='行',claim='READING');walk=dict(bank,key='行走|行走|xing2 zou3')
 def transition(x):
  if not select(x,['before','after']) or any(not select(x[k],['key','char','claim']) for k in ('before','after')):return 'HOLD'
  u,v=x['before'],x['after']
  if u['char']!=v['char'] or u['claim']!=v['claim'] or u['key']==v['key']:return 'HOLD'
  z,w=lexical(u),lexical(v)
  if type(z)is not dict or type(w)is not dict:return 'HOLD'
  return dict(before=z,after=w,word_reading_changed=z['word_reading']!=w['word_reading'],character_default_changed=z['char_default']!=w['char_default'],causal_effect='NOT_ESTABLISHED')
 def le(x,reading):
  return dict(char_codepoint='U+884C',char_default='xíng',word_identity=x['key'],word_reading=reading,word_entry_sha256=words[x['key']]['entry_sha256'],character_gloss_is_word_sense=False,component_meaning='UNKNOWN',word_sense_validation='EXACT_DICTIONARY_ENTRY_ONLY')
 check(q,'INTERVENTION',transition,dict(before=bank,after=walk),dict(before=le(bank,'yin2 hang2'),after=le(walk,'xing2 zou3'),word_reading_changed=True,character_default_changed=False,causal_effect='NOT_ESTABLISHED'))
 for i,x in enumerate([dict(before=bank,after=bank),dict(before=bank,after=dict(walk,char='走')),dict(before=bank,after=dict(walk,claim='IDENTITY')),dict(before=bank,after=dict(walk,key='UNKNOWN')),dict(before=bank),None]):check(q,'DENY_'+str(i),transition,x,'HOLD')
 for f in fixes:
  z=next(c for c in cases if c['rq']==f['rq'] and c['view']==f['withheld_view']);assert z['input_sha256']!=f['old_input_sha256'];f.update(new_case=z['id'],new_input_sha256=z['input_sha256'],new_result_sha256=dig(z['actual']))
 read=' '.join((src/'README.md').read_text().split());copy=' '.join((src/'COPYING').read_text().split())
 anchors=['ordered by','1024x1024','will be as long as the strokes list','Any given entry in this list may be null','People\'s Republic of China (PRC) stroke order','sources that the files are derived from have different licenses']
 assert all(x in read for x in anchors)
 assert 'Lesser General Public License' in copy and 'Arphic Public License' in copy
 chars='木林森水永清情睛青买卖回';sample={};raw_rows=[]
 for fn in ('dictionary.txt','graphics.txt'):
  for n,line in enumerate((src/fn).open(),1):
   z=json.loads(line);c=z['character']
   if c not in chars:continue
   row=sample.setdefault(c,{});assert fn not in row;row[fn]=z
   raw_rows.append(dict(file=fn,line=n,character=c,line_sha256=hashlib.sha256(line.rstrip('\r\n').encode()).hexdigest()))
 assert len(sample)==len(chars) and len(raw_rows)==24
 summary={}
 for c,rows in sample.items():
  d,g=rows['dictionary.txt'],rows['graphics.txt'];n=len(g['strokes'])
  assert n==len(g['medians'])==len(d['matches']) and n>0
  assert all(type(x)is str and x.startswith('M') for x in g['strokes'])
  assert all(type(m)is list and len(m)>0 and all(type(p)is list and len(p)==2 and all(type(v)is int for v in p) for p in m) for m in g['medians'])
  assert all(m is None or (type(m)is list and all(type(i)is int and i>=0 for i in m)) for m in d['matches'])
  summary[c]=dict(codepoint=cp(c),count=n,stroke_sha256=[dig(x) for x in g['strokes']],median_sha256=[dig(x) for x in g['medians']],matches=d['matches'],decomposition=d['decomposition'],shape_source='EXACT_DATASET_REFERENCE_NOT_NORMATIVE')
 def reference(c):
  if type(c)is not str or c not in summary:return 'HOLD'
  r=summary[c];return dict(char=c,count=r['count'],order=list(range(r['count'])),stroke_sha256=r['stroke_sha256'],region_normative='NOT_ESTABLISHED',source='MMAH_FIXED')
 def by_count(n):
  if type(n)is not int or n<1:return 'HOLD'
  return sorted(c for c,r in summary.items() if r['count']==n)
 def order_check(x):
  if not select(x,['char','indices','reference_pin']) or type(x['char'])is not str or x['char'] not in summary:return 'HOLD'
  r=reference(x['char']);v=x['indices']
  if x['reference_pin']!=dig(r) or type(v)is not list or any(type(i)is not int for i in v):return 'HOLD'
  return dict(exact_order=v==r['order'],valid_prefix=len(v)<=r['count'] and v==r['order'][:len(v)],length_matches_reference=len(v)==r['count'],handwriting_shape='NOT_ASSESSED',normative='NOT_ESTABLISHED')
 def oc(c,indices):return dict(char=c,indices=indices,reference_pin=dig(reference(c)))
 def oe(exact,prefix,complete):return dict(exact_order=exact,valid_prefix=prefix,length_matches_reference=complete,handwriting_shape='NOT_ASSESSED',normative='NOT_ESTABLISHED')
 q='H02.02.02.RQ01'
 check(q,'FORWARD',reference,'木',dict(char='木',count=4,order=[0,1,2,3],stroke_sha256=summary['木']['stroke_sha256'],region_normative='NOT_ESTABLISHED',source='MMAH_FIXED'))
 check(q,'REVERSE',by_count,4,sorted('木水'))
 check(q,'INTERVENTION',order_check,oc('木',[0,2,1,3]),oe(False,False,True))
 check(q,'COUNTEREXAMPLE',order_check,oc('木',[0,1]),oe(False,True,False))
 check(q,'EXACT',order_check,oc('木',[0,1,2,3]),oe(True,True,True))
 check(q,'WRONG_PIN',order_check,dict(oc('木',[0,1,2,3]),reference_pin=dig(reference('水'))),'HOLD')
 def writing(x):
  if not select(x,['char','indices','reference_pin','actor','hint','task_version']) or x['actor']!='SYNTHETIC' or type(x['hint'])is not bool or x['task_version']!='H02-STROKE-1':return 'HOLD'
  p={k:x[k] for k in ('char','indices','reference_pin')}
  if p['indices'] is None:
   r=reference(p['char'])
   if type(r)is not dict or p['reference_pin']!=dig(r):return 'HOLD'
   return dict(order_score=None,category='MISSING',glyph_quality='UNKNOWN',real_writing='NOT_PERFORMED')
  z=order_check(p)
  if type(z)is not dict:return 'HOLD'
  return dict(order_score=int(z['exact_order']),category='ASSISTED' if x['hint'] else 'SYNTHETIC_ORDER_ONLY',glyph_quality='UNKNOWN',real_writing='NOT_PERFORMED')
 def wr(c,i,h=False):return dict(oc(c,i),actor='SYNTHETIC',hint=h,task_version='H02-STROKE-1')
 def we(n,c):return dict(order_score=n,category=c,glyph_quality='UNKNOWN',real_writing='NOT_PERFORMED')
 def errors(xs):
  if type(xs)is not list:return 'HOLD'
  ys=[writing(x) for x in xs]
  if any(type(y)is not dict for y in ys):return 'HOLD'
  return dict(order_errors=[i for i,y in enumerate(ys) if y['order_score']==0],missing=[i for i,y in enumerate(ys) if y['order_score'] is None],ability='NOT_INFERRED')
 q='H02.05.02.RQ01';ok=wr('木',[0,1,2,3]);bad=wr('木',[0,2,1,3]);missing=wr('木',None)
 check(q,'FORWARD',writing,ok,we(1,'SYNTHETIC_ORDER_ONLY'))
 check(q,'REVERSE',errors,[ok,bad,missing],dict(order_errors=[1],missing=[2],ability='NOT_INFERRED'))
 check(q,'INTERVENTION',writing,dict(ok,hint=True),we(1,'ASSISTED'))
 check(q,'COUNTEREXAMPLE',writing,missing,we(None,'MISSING'))
 for i,x in enumerate([dict(ok,actor='AI'),dict(ok,hint=1),dict(ok,task_version='OTHER'),dict(ok,indices=[True,1,2,3]),dict(ok,reference_pin='BAD')]):check(q,'DENY_'+str(i),writing,x,'HOLD')
 def compare(x):
  if not select(x,['a','b']) or any(type(x[k])is not str or x[k] not in summary for k in ('a','b')):return 'HOLD'
  u,v=summary[x['a']],summary[x['b']]
  return dict(same_character=x['a']==x['b'],same_count=u['count']==v['count'],same_ordered_path_data=u['stroke_sha256']==v['stroke_sha256'],decompositions=[u['decomposition'],v['decomposition']],human_discrimination='NOT_MEASURED',regional_glyph_equivalence='NOT_ESTABLISHED')
 q='H02.04.01.RQ01'
 def ce(same,count,paths,ds):return dict(same_character=same,same_count=count,same_ordered_path_data=paths,decompositions=ds,human_discrimination='NOT_MEASURED',regional_glyph_equivalence='NOT_ESTABLISHED')
 check(q,'FORWARD',compare,dict(a='清',b='情'),ce(False,True,False,['⿰氵青','⿰忄青']))
 check(q,'REVERSE',by_count,11,sorted('清情'))
 check(q,'INTERVENTION',compare,dict(a='清',b='睛'),ce(False,False,False,['⿰氵青','⿰目青']))
 check(q,'COUNTEREXAMPLE',compare,dict(a='木',b='水'),ce(False,True,False,['⿻十八','⿻亅？']))
 check(q,'SELF',compare,dict(a='清',b='清'),ce(True,True,True,['⿰氵青','⿰氵青']))
 check(q,'UNKNOWN',compare,dict(a='清',b='未'),'HOLD')
 assert len({c['id'] for c in cases})==len(cases)
 base='https://github.com/skishore/makemeahanzi/tree/bddc96d41bef78427ed0e034e9f7e31d71fd1b92'
 sources=a['sources']+b['sources']+[dict(id='MMAH',url=base,files=PINS,anchors=[hashlib.sha256(x.encode()).hexdigest() for x in anchors],rights='DICTIONARY_LGPL3_OR_LATER_GRAPHICS_ARPHIC_PUBLIC_LICENSE_RELEASE_HOLD')]
 save(H/'results.json',dict(sources=sources,source_rows=raw_rows,sample=summary,cases=cases,fixes=fixes,prior_artifacts=[dict(path=str(p.relative_to(H.parents[2])),sha256=sha(p)) for p in (sr,ur,sp,up)],full_rq_added=0,scope='TWO_REPAIRED_VIEWS_AND_THREE_NEW_PARTIAL_SOURCE_METHOD_CANDIDATES'))
 print('CASES',len(cases),'NEW',sum(c['evidence']=='NEW_AUTHOR_EXECUTION' for c in cases),'REUSED',sum(c['evidence']!='NEW_AUTHOR_EXECUTION' for c in cases),'SOURCE_ROWS',len(raw_rows),'FIXES',len(fixes))
if __name__=='__main__':main()
