"""Cumulative coverage and exact immutable adoption proof, not qualification."""
import json,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=ROOT)
def main():
 parent=HERE.parent
 base='996356965743f70480b4bd827f15ca035f22e1c1'
 review=[
 ('41','7244730525','0fdd8139265779e7590e20ad4d05f53400802381','15cd4eace825678b034ac4bf6598a6c3afe476b3','v01-current-projection'),
 ('42','7249237383','a071f4cbb2aa71ad259496af115d8ac510ab1e4d','47242b3fa08ec7e1a51e7e6741278b1ffae426f5','v01-cq-model-evidence'),
 ('45','7250036710','b592354aa342cac45af643d3a6ab957eac02773b','24535097a8504fa190461bcb2796659ba3277efc','v01-shopping-cq'),
 ('45','7250036710','8644319760d589a8f100fad94dcfa10dd2d857be','4bcaa85df8be665b448a09aabfc2a46e112168fb','v01-durable-cq')]
 bindings=[]
 for issue,comment,head,tree,folder in review:
  assert git('rev-parse',head+'^{tree}').decode().strip()==tree
  subprocess.check_call(['git','merge-base','--is-ancestor',head,'HEAD'],cwd=ROOT)
  prefix=parent/folder
  paths=git('ls-tree','-r','--name-only',head,'--',prefix.relative_to(ROOT).as_posix()).decode().splitlines()
  assert paths
  files=[]
  for path in paths:
   p=ROOT/path;assert p.read_bytes()==git('show',head+':'+path)
   files.append(dict(path=path,sha256=sha(p)))
  bindings.append(dict(issue=int(issue),review_comment=int(comment),head=head,tree=tree,scope='ACCEPTED_SCOPED_PREPARATION_ONLY',files=files))
 for path in git('ls-tree','-r','--name-only','b592354aa342cac45af643d3a6ab957eac02773b','--','knowledge/v0.1.0/chinese-shopping-v01').decode().splitlines():
  assert (ROOT/path).read_bytes()==git('show','b592354aa342cac45af643d3a6ab957eac02773b:'+path)
 # All registered source files retained byte-identical; added files excluded.
 registered=git('ls-tree','-r','--name-only',base).decode().splitlines()
 changed=git('diff','--name-only','--diff-filter=DMRTUXB',base,'HEAD').decode().splitlines()
 assert not changed,changed
 assert not git('diff','--name-only','--diff-filter=DMRTUXB',base).decode().strip()
 # Preserve two sibling ledger layers independently without overwriting shared prior fields.
 a=load(parent/'v01-shopping-cq/coverage.json');b=load(parent/'v01-durable-cq/coverage.json')
 x=load(parent/'v01-cq-model-evidence/coverage.json');req=load(ROOT/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json')['items']
 rr=load(HERE/'results.json');dr=load(HERE/'draft-results.json')
 assert rr['case_count']==191 and dr['case_count']==52 and dr['draft_count']==16
 assert all(c['actual']==c['expected'] for q in (rr,dr) for c in q['cases'])
 assert all(len(d['entries'])==26 and sum(e['lc_id'] is not None for e in d['entries'])==12 for d in (a,b,x))
 assert all(e['full_disposition']=='NOT_RUN_FULL_CQ_LC' for d in (a,b,x) for e in d['entries'])
 limits={
 'CQ01':'Exact shopping relation graph accepted; actual integrated goal/construct decomposition and evaluation route still needs a full sealed CQ oracle.',
 'CQ02':'Shopping local contrast patterns accepted; actual auditory discrimination and cause-specific evidence remain unestablished.',
 'CQ03':'Current A04 HOLD and P08 finite choices; full evidence-derived applicability and remediation selection not established.',
 'CQ04':'Synthetic immediate/delayed and fixture variant; actual structural novelty and exact full oracle pending.',
 'CQ05':'Assisted/missing channels and time; calibrated estimate and integrated state observation contract pending.',
 'CQ06':'Frozen BKT/HLR numerical witnesses accepted; complete K02/A03 integrated estimation oracle pending.',
 'CQ07':'P08 exact finite budget and alternatives accepted; full evidence-driven A04 selection pending.',
 'CQ08':'New actual original confirmation drafts and independent-review gate HOLD; independent content review and separately authorized delivery/retest pending.',
 'CQ09':'Conditional CTT/SEM and fairness negative accepted; full construct validity/measurement interpretation route pending.',
 'CQ10':'Stratified observational counterexample accepted; full research evidence route/oracle pending.',
 'CQ11':'Two subject P06 projection and fixture event chains accepted; complete same-strategy conditions and incompatible target route pending.',
 'CQ12':'Finite selection reasons and evidence pins accepted; complete F06/A04 actual reason trace pending.',
 'CQ13':'Synthetic voluntary choice/exit and F07 authority denial; real authorization and environment accessibility support not established.',
 'CQ14':'Fixed E01 simulation and research pointer accepted; actual observed study approval and causal result not established.',
 'CQ15':'Accepted written shopping task and three-slot rubric; complete independent communicative goal oracle pending.',
 'CQ16':'Exact atomic/compound/task graph accepted; full task scheduling and cross-view oracle pending.',
 'CQ17':'New public audio blob decode and rights evidence; exact media license, phonetic review and task-specific delivery environment HOLD.',
 'CQ18':'Accepted shopping six-event chain plus new fixed task-level fixture grant admission; real authority and production F04 contract remain UNBOUND.',
 'CQ19':'F05 independent channels and exact synthetic joined scores; full time/version and estimate route pending.',
 'CQ20':'Bound synthetic contrasts/feedback/retest accepted, local candidate targets only; full diagnosis/remediation oracle pending.',
 'CQ21':'F07 real resolver UNBOUND; new fixed replay grants and refusal, no authenticated actual learner.',
 'CQ22':'Immediate/delayed fixture evidence; structural novelty and general transfer UNKNOWN.',
 'CQ23':'Actual durable temporary JSON process recovery accepted; full lifecycle integration and actual authority pending.',
 'CQ24':'Guarded local research pointer proposal and rollback accepted; actual approval/review and effect evaluation unbound.',
 'CQ25':'Two exact subject routes with audited no unrelated subject open accepted; full cross-subject CQ oracle pending.',
 'CQ26':'Exact current public closure, source pins and rollback accepted; full publication/rights and final verification gate pending.'}
 new={'CQ08':('draft-results.json',[c['id'] for c in dr['cases']]),'CQ17':('results.json',[c['id'] for c in rr['cases'] if c['id'].startswith(('resource.','media.','R2.resource.'))]),'CQ18':('results.json',[c['id'] for c in rr['cases'] if c['id'].startswith(('authority.','chain.'))]),'CQ21':('results.json',[c['id'] for c in rr['cases'] if c['id'].startswith(('authority.','F07.'))]),'CQ13':('results.json',[c['id'] for c in rr['cases'] if c['id'].startswith('F07.')])}
 entries=[]
 for r,m,s,t in zip(req,x['entries'],a['entries'],b['entries']):
  assert r['id']==m['id']==s['id']==t['id'] and r['lc_id']==m['lc_id']==s['lc_id']==t['lc_id']
  # Base evidence immutable in both sibling ledgers; their added fields may coexist.
  for k,v in m.items():assert s.get(k)==v and t.get(k)==v,(r['id'],k)
  row=dict(m,shopping_delta={k:v for k,v in s.items() if k not in m},durable_delta={k:v for k,v in t.items() if k not in m},remaining_limit=limits[r['id']],full_disposition='NOT_RUN_FULL_CQ_LC',independent_full_oracle='NOT_RUN')
  if r['id'] in new:
   fn,ids=new[r['id']];assert ids
   row['new_preparation']=dict(path=(HERE/fn).relative_to(ROOT).as_posix(),sha256=sha(HERE/fn),case_ids=ids,review_status='PENDING')
  entries.append(row)
 out=dict(status='CUMULATIVE_RESTRICTED_V01_EVIDENCE_NOT_FULL_ACCEPTANCE',registered_head=base,registered_tree=git('rev-parse',base+'^{tree}').decode().strip(),registered_paths_unchanged=len(registered),accepted_slices=bindings,adopted_merge='f6f23c78bb8bff3bf01ea20756215ed7ba98d09c',requirements_sha256=sha(ROOT/'docs/drafts/s01/cq-lifecycle-fixture-requirements.json'),new_evidence={f:sha(HERE/f) for f in ('resources.json','fixture-grants.json','results.json','draft-results.json')},CQ_full_pass=0,LC_full_pass=0,CQ_total=26,LC_total=12,entries=entries)
 (HERE/'coverage.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('AGGREGATE',len(registered),len(bindings),sum(len(b['files']) for b in bindings),len(entries),'CQ, 12 LC')
if __name__=='__main__':main()
