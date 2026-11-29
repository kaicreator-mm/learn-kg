"""Scoped actual outcome strictness checks after initial 103-case run."""
import run as r
import copy,tempfile,json
from pathlib import Path
def main():
 im=r.dur.imp();checks=[]
 def check(id,a,b):
  assert r.canon(a)==r.canon(b),(id,a,b);checks.append(dict(id=id,actual=a,expected=b))
 def prepare(d):
  assert r.initialize(im,d)=='INITIALIZED'
  for i in ('choose','supervise','clock0','stage0','clock1','stage1','clock2','stage2'):
   s,_=r.read(im,d);assert r.transition(im,d,i,r.COMMANDS[i],r.dig(s))=='COMMITTED'
 def finish(d):
  s,_=r.read(im,d);return r.transition(im,d,'finish',r.COMMANDS['finish'],r.dig(s))
 try:
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);prepare(d);check('exact_projection_committed',finish(d),'PROJECTION_COMMITTED')
   original=r.outcome(im,d);assert isinstance(original,dict)
   tamper=copy.deepcopy(original);tamper['projection']['remaining']=False
   # Keep old projection digest, so Python bool/int equality alone would accept.
   r.write(d,'outcome.json',tamper);check('boolean_substitution_old_digest',r.outcome(im,d),'HOLD_OUTCOME_PIN')
   tamper['projection_sha256']=r.dig(tamper['projection']);r.write(d,'outcome.json',tamper);check('boolean_substitution_resealed',r.outcome(im,d),'HOLD_OUTCOME_PIN')
   r.write(d,'outcome.json',original);check('restore_exact_receipt',r.outcome(im,d),original)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);prepare(d)
   old=r.base.t.text_case
   def wrong(im,x):
    a=old(im,x);a['remaining']=False;return a
   r.base.t.text_case=wrong
   try:
    try:finish(d)
    except ValueError as e:check('incorrect_projection_refused',str(e),'PROJECTION_RESULT_PIN')
    else:raise AssertionError('WRONG_RESULT_ADMITTED')
   finally:r.base.t.text_case=old
   check('failure_terminal',r.read(im,d)[0]['execution'],'CONSUMED_PENDING_PROJECTION')
   check('failure_no_outcome',r.outcome(im,d),'HOLD_CONSUMED_OUTCOME_UNAVAILABLE')
   check('failure_no_retry',finish(d),'DUPLICATE_NO_CHANGE')
  (r.H/'outcome-results.json').write_text(json.dumps(dict(status='AUTHOR_STRICT_OUTCOME_CHECKS',cases=checks,total=len(checks)),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
  print('OUTCOME_CHECKS',len(checks))
 finally:im.close()
if __name__=='__main__':main()
