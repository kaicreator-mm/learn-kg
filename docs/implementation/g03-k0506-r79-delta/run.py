"""Residual test with actual target function; no historic expected changes."""
import ast,json,hashlib,copy
from pathlib import Path
from fractions import Fraction
H=Path(__file__).resolve().parent;D=H.parent/'g03-k05-k06-methods'
r=json.loads((D/'results.json').read_text())
tree=ast.parse((D/'run.py').read_text());ns={'Fraction':Fraction,'bank':r['bank'],'categories':r['categories'],'post':r['post']}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('valid','key','evaluate')],type_ignores=[]),str(D/'run.py'),'exec'),ns)
base=next(c for c in r['cases'] if c['id']=='K05.03.02:matched')['input'];cases=[]
def run(id,x,expected):
 actual=ns['evaluate'](x);assert actual==expected,(id,actual,expected)
 # Nonfinite input represented as explicit type/value marker only in persisted evidence.
 def norm(v):
  if type(v)is float and (v!=v or abs(v)==float('inf')):return {'nonfinite':repr(v),'type':'float'}
  if type(v)is dict:return {k:norm(z) for k,z in v.items()}
  return v
 cases.append(dict(id=id,input=norm(x),actual=actual,expected=expected))
for f in ('seconds_a','seconds_b','delay_a','delay_b'):
 for n,v in [('bool',True),('float_equal',float(base[f])),('fraction',0.5),('zero',0),('negative',-1),('null',None),('str',str(base[f])),('nan',float('nan')),('inf',float('inf')),('ninf',-float('inf'))]:
  run(f+':'+n,dict(base,**{f:v}),'HOLD_NOT_COMPARABLE')
for a,b in [('seconds_a','seconds_b'),('delay_a','delay_b')]:
 for n,v in [('bool',True),('float',0.5),('zero',0),('negative',-1)]:
  run(a+':both:'+n,dict(base,**{a:v,b:v}),'HOLD_NOT_COMPARABLE')
 run(a+':mismatch',dict(base,**{b:base[b]+1}),'HOLD_NOT_COMPARABLE')
 for v in [1,60,86400]:
  x=dict(base,**{a:v,b:v});y=dict(switches=[1,3],scores=[2,1],same_practice_seconds=x['seconds_a'],effect='UNKNOWN',optimal_policy='UNKNOWN');run(a+':valid:'+str(v),x,y)
assert len(cases)==56
(H/'results.json').write_text(json.dumps(dict(status='AUTHOR_RESIDUAL_CHECKS',cases=cases),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('DELTA',len(cases),'PASS')
