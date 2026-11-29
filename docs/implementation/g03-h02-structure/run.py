"""Unicode16 IDS finite structural interpretation: source-backed examples, not glyph or etymology inference."""
import json,hashlib,sys
from html.parser import HTMLParser
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
class Body(HTMLParser):
 def __init__(self):super().__init__();self.parts=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,x):
  if not self.skip:self.parts.append(x)
ARITY={chr(c):2 for c in range(0x2ff0,0x3000)}
ARITY.update({'⿲':3,'⿳':3,'⿾':1,'⿿':1,'㇯':2})
# Exact 17 source table examples; second subtraction example uses a different table notation, not needed.
EXAMPLES=[('仁','⿰亻二'),('吉','⿱士口'),('街','⿲彳圭亍'),('壹','⿳士冖豆'),('回','⿴囗口'),('凰','⿵几皇'),('凶','⿶凵㐅'),('匡','⿷匚王'),('仄','⿸厂人'),('式','⿹弋工'),('超','⿺走召'),('巫','⿻工从'),('㕚','⿼叉丶'),('氷','⿽水丶'),('𣥄','⿾正'),('𠄔','⿿予'),('𠀪','㇯其㇒')]
LEAVES=frozenset('木水口日月'+''.join(s[1:] for _,s in EXAMPLES))
# Fixed local operand alphabet and bounds, not universal Unicode validity.
def parse(s):
 if type(s)is not str or not 1<=len(s)<=64:return 'HOLD_SCOPE'
 def go(i,depth):
  if depth>16 or i>=len(s):raise ValueError()
  t=s[i];i+=1
  if t in LEAVES:return t,i
  if t not in ARITY:raise ValueError()
  a=[t]
  for _ in range(ARITY[t]):
   n,i=go(i,depth+1);a.append(n)
  return a,i
 try:
  a,i=go(0,0);return a if i==len(s) else 'HOLD_SCOPE'
 except ValueError:return 'HOLD_SCOPE'
def serialize(t):
 def go(n,depth):
  if depth>16:raise ValueError()
  if type(n)is str and n in LEAVES:return n
  if type(n)is not list or not n or type(n[0])is not str or n[0] not in ARITY or len(n)!=ARITY[n[0]]+1:raise ValueError()
  return n[0]+''.join(go(a,depth+1) for a in n[1:])
 try:
  s=go(t,0);return s if canon(parse(s))==canon(t) else 'HOLD_SCOPE'
 except ValueError:return 'HOLD_SCOPE'
def occurrences(s,leaf):
 if type(leaf)is not str or leaf not in LEAVES:return 'HOLD_SCOPE'
 t=parse(s)
 if t=='HOLD_SCOPE':return t
 out=[]
 def walk(t,path,roles):
  if type(t)is str:
   if t==leaf:out.append(dict(path=path,roles=roles))
   return
  for i,n in enumerate(t[1:]):
   role=('SUBTRACTION_BASE' if i==0 else 'SUBTRACTION_REMOVAL') if t[0]=='㇯' else ('TRANSFORM_OPERAND' if ARITY[t[0]]==1 else 'ORDERED_GRAPHIC_OPERAND')
   walk(n,path+[i],roles+[role])
 walk(t,[],[])
 return out
def reverse(leaf,descs):
 if type(descs)is not list or len(descs)>64 or any(type(s)is not str for s in descs) or type(leaf)is not str or leaf not in LEAVES:return 'HOLD_SCOPE'
 out=[]
 for i,s in enumerate(descs):
  o=occurrences(s,leaf)
  if o=='HOLD_SCOPE':return 'HOLD_SCOPE'
  if o:out.append(dict(index=i,description=s,occurrences=o))
 return out
def main():
 p=Path(sys.argv[1]);assert sha(p)=='3ec1255cbe4f6096937732cbd6caca31e82a4c5b405d39bbd5b187f7216477b4'
 b=Body();b.feed(p.read_text());t=' '.join(' '.join(b.parts).split())
 anchors=['IDS_UnaryOperator := U+2FFE | U+2FFF','IDS_BinaryOperator := U+2FF0 | U+2FF1 | U+2FF4 | ... | U+2FFD | U+31EF','IDS_TrinaryOperator := U+2FF2 | U+2FF3','there is no equivalence defined for described ideographs','If the target character lacks the stroke or component to be removed, the sequence has no meaning.']
 assert all(a in t for a in anchors)
 cases=[]
 def check(q,v,fn,x,y):
  a=fn(x);assert canon(a)==canon(y),(q,v,a,y)
  cases.append(dict(id=q+'.'+v,rq=q,view=v,input=x,input_sha256=dig(x),actual=a,author_expected=y,passed=True))
 q='H02.02.04.RQ01'
 for c,s in EXAMPLES:
  anchor=f'U+{ord(s[0]):04X} {s[0]} U+{ord(c):04X} {c} → '+ ' '.join(s)
  assert anchor in t,anchor
  anchors.append(anchor)
  check(q,'SOURCE_'+f'{ord(s[0]):04X}',parse,s,[s[0],*s[1:]])
 check(q,'FORWARD',parse,'⿴囗⿰木木',['⿴','囗',['⿰','木','木']])
 check(q,'REVERSE',serialize,['⿳','木',['⿾','木'],['⿲','木','口','日']],'⿳木⿾木⿲木口日')
 for i,x in enumerate([['⿰','木'],['⿾','木','口'],['⿲','木','口','A'],['㇯','木'],['⿰','木',True]]):
  check(q,'SERIALIZE_DENY_'+str(i),serialize,x,'HOLD_SCOPE')
 check(q,'INTERVENTION',parse,'⿲木口','HOLD_SCOPE')
 check(q,'COUNTEREXAMPLE',lambda x:parse(x[0])==parse(x[1]),['⿰木口','⿱木口'],False)
 for i,s in enumerate(['','⿰木','⿰木木木','⿾木木','㇯木','⿳木木','木木','⿰木A','⿿'*17+'木','木'*65,None,True]):
  check(q,'DENY_'+str(i),parse,s,'HOLD_SCOPE')
 q='H02.04.02.RQ01'
 def r(path,roles):return dict(path=path,roles=roles)
 g='ORDERED_GRAPHIC_OPERAND'
 check(q,'FORWARD',lambda x:occurrences(*x),['⿱木⿰木木','木'],[r([0],[g]),r([1,0],[g,g]),r([1,1],[g,g])])
 check(q,'REVERSE',lambda x:reverse(*x),['木',['⿰木口','⿱口木','⿴囗口']],[dict(index=0,description='⿰木口',occurrences=[r([0],[g])]),dict(index=1,description='⿱口木',occurrences=[r([1],[g])])])
 check(q,'INTERVENTION',lambda x:occurrences(*x),['⿾⿰木木','木'],[r([0,0],['TRANSFORM_OPERAND',g]),r([0,1],['TRANSFORM_OPERAND',g])])
 check(q,'COUNTEREXAMPLE',lambda x:occurrences(*x),['㇯木木','木'],[r([0],['SUBTRACTION_BASE']),r([1],['SUBTRACTION_REMOVAL'])])
 for i,x in enumerate([['⿰木木','口'],['⿰木','木'],['木','木'],['⿰木木','AA'],['⿰木木',None]]):
  check(q,'BOUNDARY_'+str(i),lambda x:occurrences(*x),x,[[], 'HOLD_SCOPE',[r([],[])],'HOLD_SCOPE','HOLD_SCOPE'][i])
 check(q,'REVERSE_MALFORMED',lambda x:reverse(*x),['木',['⿰木木','⿰木']],'HOLD_SCOPE')
 q='H02.04.03.RQ01'
 # Only exact source-described relation, no composed-character generation or historical claim.
 def lookup(s):
  if parse(s)=='HOLD_SCOPE':return 'HOLD_SCOPE'
  return dict(source_example_characters=[c for c,d in EXAMPLES if d==s],normative_glyph='NOT_ESTABLISHED',historical_origin='NOT_ESTABLISHED',character_generation='NOT_PERFORMED')
 def e(cs):return dict(source_example_characters=cs,normative_glyph='NOT_ESTABLISHED',historical_origin='NOT_ESTABLISHED',character_generation='NOT_PERFORMED')
 check(q,'FORWARD',lookup,'⿴囗口',e(['回']))
 check(q,'REVERSE',lookup,'㇯其㇒',e(['𠀪']))
 check(q,'INTERVENTION',lookup,'⿱口囗',e([]))
 check(q,'COUNTEREXAMPLE',lookup,'㇯木口',e([]))
 check(q,'MALFORMED',lookup,'⿴囗','HOLD_SCOPE')
 assert len({c['id'] for c in cases})==len(cases)
 source=dict(id='UNICODE16_CH18',url='https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-18/',sha256=sha(p),body_sha256=hashlib.sha256(t.encode()).hexdigest(),locator='18.2.1 IDS syntax and Figure 18-8',anchors=[hashlib.sha256(a.encode()).hexdigest() for a in anchors],rights='HOLD',qualification='PENDING_INDEPENDENT_REVIEW')
 (H/'results.json').write_text(json.dumps(dict(sources=[source],cases=cases,scope='FIXED_SOURCE_EXAMPLES_AND_ORIGINAL_STRUCTURAL_METHODS',full_rq_added=0),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('SOURCE_ANCHORS',len(anchors),'CASES',len(cases),'OPERATORS',len(ARITY))
if __name__=='__main__':main()
