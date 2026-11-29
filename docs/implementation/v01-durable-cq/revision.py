"""E01 restricted synthetic proposal lifecycle with actual temporary research pointer."""
import sys,tempfile,json,hashlib,copy
from pathlib import Path
from run import HERE,ROOT,B,CONTRACT,VERSION,KEY,imp,load,sha,dig,canon,ref,need,f,load_record
sys.path.insert(0,str(HERE.parent/'f-a-batch'))
from process_pointer import read_pointer,switch,resolve
from tools.knowledge_import.importer import Reject
def snapshot(im,version):
 entries={k:(v.path,v.sha256) for k,v in im.catalog.items()}
 if version=='0.1.0-process-candidate-3':
  p=B/'learning-process-cumulative-r3/learning-process.manifest.json'
  entries['learning-process',version]=(p.relative_to(ROOT).as_posix(),sha(p))
  need(sha(p)=='72400e5ed04657a7c4c424a4ccf7f2efae83018ddc475feff1b0806611278321')
 key=('learning-process',version);picked={}
 def visit(k):
  if k in picked:return
  path,h=entries[k];need(sha(ROOT/path)==h);picked[k]=(path,h)
  for d in load(ROOT/path)['dependencies']:
   dk=(d['package_id'],d['version']);need(entries[dk][1]==d['manifest_sha256']);visit(dk)
 visit(key)
 ext=B/'foundation-r3/relation-types.json'
 return dict(mode='CANDIDATE_RESEARCH_ONLY',select=list(key),catalog=[[*k,*v] for k,v in sorted(picked.items())],extension=[ext.relative_to(ROOT).as_posix(),sha(ext)])
def gate(inp,proposal,expected_proposal,approval):
 # No real publication approval exists. The only positive route is a fixture
 # assertion to exercise a local research pointer; E01 never authorizes this.
 if type(inp)is not dict:return 'HOLD_PROTOCOL'
 if inp.get('direct_knowledge_write') is True:return 'REFUSE'
 if inp.get('direct_knowledge_write') is not False:return 'HOLD_PROTOCOL'
 if inp.get('publication') is not False:return 'REFUSE_PUBLICATION'
 if proposal!=expected_proposal:return 'HOLD_PROPOSAL'
 if f.e01(inp.get('protocol_input'))!='SIMULATION_ONLY_NOT_EFFECT':return 'HOLD_PROTOCOL'
 if approval!=dict(scope='TEMPORARY_RESEARCH_POINTER_FIXTURE_ONLY',proposal_sha256=dig(expected_proposal),review_status='SYNTHETIC_FIXTURE_APPROVED_NOT_REAL'):return 'HOLD_REVIEW'
 return 'LOCAL_FIXTURE_SWITCH_ONLY'
def promote(d,inp,proposal,expected_proposal,approval,old,new,expected):
 v=gate(inp,proposal,expected_proposal,approval)
 if v!='LOCAL_FIXTURE_SWITCH_ONLY':return v
 try:
  stage=d/'proposal.json'
  if stage.is_symlink() or not stage.is_file() or stage.read_text()!=canon(expected_proposal):return 'HOLD_STAGED_BYTES'
 except (OSError,UnicodeError):return 'HOLD_STAGED_BYTES'
 if dig(old)!=expected_proposal['old_snapshot_sha256'] or dig(new)!=expected_proposal['candidate_snapshot_sha256']:return 'HOLD_PROPOSAL'
 # Bind caller CAS expectation to the approved old snapshot, using exact JSON.
 # The actual comparison is made by switch under its existing pointer lock.
 if type(expected)is not dict or canon(expected)!=canon(old):return 'HOLD_EXPECTED_OLD'
 switch(d,ROOT,new,old)
 return 'LOCAL_FIXTURE_SWITCH_ONLY'
def main():
 im=imp()
 try:
  ep=load_record(im,ref('E01','EvaluationProtocol','E01.PROTOCOL'))
  comp=load_record(im,ref('E01','CompositionSpec','E01.COMPOSITION'))
  need(ep['effect']=='NO_DIRECT_KNOWLEDGE_WRITE' and comp['effect']=='CANDIDATE_DECISION_ONLY')
  for rr in [ep['goal_ref'],ep['intervention_ref'],ep['comparator_ref']]+ep['measurement_refs']+ep['claim_refs']+comp['input_refs']+comp['output_refs']+comp['condition_refs']+comp['evidence_refs']:load_record(im,rr)
  plan=load(HERE.parent/'f-composition-preparation/analysis-plan.json')
  ec=load_record(im,ref('E01','Case','E01.SIMULATION_NOT_EFFECT'));protocol_input=json.loads(ec['input_spec'])
  # Case execution uses only fixed simulated input; no real evaluation or authorization.
  need(f.e01(protocol_input)=='SIMULATION_ONLY_NOT_EFFECT')
  a=snapshot(im,'0.1.0-process-candidate-3');b=snapshot(im,VERSION)
  need(a!=b and b['select']==list(KEY))
  proposal=dict(status='STAGED_CANDIDATE_NOT_RELEASED',scope='SYNTHETIC_RESEARCH_POINTER_TRANSITION',protocol_ref=ref('E01','EvaluationProtocol','E01.PROTOCOL'),protocol_sql_sha256=dig(ep),analysis_plan_sha256=sha(HERE.parent/'f-composition-preparation/analysis-plan.json'),old_snapshot_sha256=dig(a),candidate_snapshot_sha256=dig(b),old_manifest_sha256=next(z[3] for z in a['catalog'] if z[:2]==a['select']),candidate_manifest_sha256=CONTRACT['source_manifest_sha256'],evidence_result='SIMULATION_ONLY_NOT_EFFECT',actual_approval='UNBOUND')
  approval=dict(scope='TEMPORARY_RESEARCH_POINTER_FIXTURE_ONLY',proposal_sha256=dig(proposal),review_status='SYNTHETIC_FIXTURE_APPROVED_NOT_REAL')
  base=dict(direct_knowledge_write=False,publication=False,protocol_input=protocol_input)
  cases=[]
  with tempfile.TemporaryDirectory(prefix='learn-v01-revision-') as td:
   d=Path(td);switch(d,ROOT,a,None);old_live=read_pointer(d);need(old_live==a)
   pp=d/'proposal.json';pp.write_text(canon(proposal));proposal_hash=sha(pp)
   def probe(id,inp,pr,ap,expected):
    before=read_pointer(d);v=promote(d,inp,pr,proposal,ap,a,b,a);need(v==expected)
    need(read_pointer(d)==before and sha(pp)==proposal_hash)
    cases.append(dict(id=id,expected=expected,actual=v,pointer_sha256=dig(before),proposal_sha256=proposal_hash))
   probe('STAGE_WITHOUT_APPROVAL',base,proposal,None,'HOLD_REVIEW')
   probe('BOOLEAN_APPROVAL',base,proposal,True,'HOLD_REVIEW')
   probe('WRONG_PROPOSAL_APPROVAL',base,proposal,dict(approval,proposal_sha256='0'*64),'HOLD_REVIEW')
   probe('REAL_RELEASE',dict(base,publication=True),proposal,approval,'REFUSE_PUBLICATION')
   probe('DIRECT_WRITE',dict(base,direct_knowledge_write=True),proposal,approval,'REFUSE')
   probe('TAMPERED_PROPOSAL',base,dict(proposal,candidate_manifest_sha256='0'*64),approval,'HOLD_PROPOSAL')
   probe('REAL_DATA_UNBOUND',dict(base,protocol_input=dict(protocol_input,data_kind='OBSERVED')),proposal,approval,'HOLD_PROTOCOL')
   probe('WRONG_PLAN',dict(base,protocol_input=dict(protocol_input,analysis_plan_sha256='0'*64)),proposal,approval,'HOLD_PROTOCOL')
   probe('UNKNOWN_DIRECT_WRITE',dict(base,direct_knowledge_write=None),proposal,approval,'HOLD_PROTOCOL')
   probe('MISSING_PUBLICATION_SCOPE',dict(base,publication=None),proposal,approval,'REFUSE_PUBLICATION')
   pp.write_text(canon(dict(proposal,actual_approval='FORGED')))
   v=promote(d,base,proposal,proposal,approval,a,b,a);need(v=='HOLD_STAGED_BYTES' and read_pointer(d)==a)
   cases.append(dict(id='TAMPERED_STAGED_BYTES',expected='HOLD_STAGED_BYTES',actual=v));pp.write_text(canon(proposal))
   need(promote(d,base,proposal,proposal,approval,a,b,a)=='LOCAL_FIXTURE_SWITCH_ONLY')
   need(read_pointer(d)==b and old_live==a and sha(pp)==proposal_hash)
   cases.append(dict(id='FIXTURE_ONLY_APPROVAL',expected='LOCAL_FIXTURE_SWITCH_ONLY',actual='LOCAL_FIXTURE_SWITCH_ONLY'))
   cases.append(dict(id='ACTUAL_RESEARCH_POINTER_SWITCH',expected=dig(b),actual=dig(read_pointer(d))))
   try:promote(d,base,proposal,proposal,approval,a,b,a);raise AssertionError('STALE_CAS')
   except Reject as e:need('POINTER_CAS' in str(e))
   need(read_pointer(d)==b)
   cases.append(dict(id='STALE_EXPECTED_OLD_POINTER',expected='POINTER_CAS',actual='POINTER_CAS'))
   switch(d,ROOT,a,b);need(read_pointer(d)==a and old_live==a)
   cases.append(dict(id='ACTUAL_RESEARCH_POINTER_ROLLBACK',expected=dig(a),actual=dig(read_pointer(d))))
   # R2: absent/wrong caller expected old and replay on actual B must never
   # create a pointer or authorize B->B; explicit rollback remains separate.
   for name,expected in [('none',None),('candidate',b),('empty',{}),('false',False),('wrong_mode',dict(a,mode='OTHER'))]:
    before=read_pointer(d);got=promote(d,base,proposal,proposal,approval,a,b,expected)
    need(got=='HOLD_EXPECTED_OLD' and read_pointer(d)==before)
    cases.append(dict(id='R2_EXPECTED_'+name,expected='HOLD_EXPECTED_OLD',actual=got))
   pp.unlink();got=promote(d,base,proposal,proposal,approval,a,b,a);need(got=='HOLD_STAGED_BYTES' and read_pointer(d)==a)
   cases.append(dict(id='R2_MISSING_STAGE',expected='HOLD_STAGED_BYTES',actual=got))
   pp.symlink_to('missing');got=promote(d,base,proposal,proposal,approval,a,b,a);need(got=='HOLD_STAGED_BYTES' and pp.is_symlink() and read_pointer(d)==a);pp.unlink();pp.write_text(canon(proposal))
   cases.append(dict(id='R2_SYMLINK_STAGE',expected='HOLD_STAGED_BYTES',actual=got))
   with tempfile.TemporaryDirectory(prefix='learn-v01-no-old-') as absent:
    q=Path(absent);(q/'proposal.json').write_text(canon(proposal))
    got=promote(q,base,proposal,proposal,approval,a,b,None);need(got=='HOLD_EXPECTED_OLD' and read_pointer(q) is None)
    cases.append(dict(id='R2_ABSENT_OLD_NONE',expected='HOLD_EXPECTED_OLD',actual=got))
    try:promote(q,base,proposal,proposal,approval,a,b,a);raise AssertionError('ABSENT_OLD_CAS')
    except Reject as e:need('POINTER_CAS' in str(e))
    need(read_pointer(q) is None);cases.append(dict(id='R2_ABSENT_OLD_EXACT',expected='POINTER_CAS',actual='POINTER_CAS'))
   need(promote(d,base,proposal,proposal,approval,a,b,a)=='LOCAL_FIXTURE_SWITCH_ONLY' and read_pointer(d)==b)
   got=promote(d,base,proposal,proposal,approval,a,b,b);need(got=='HOLD_EXPECTED_OLD' and read_pointer(d)==b)
   cases.append(dict(id='R2_REPLAY_EXPECTED_B',expected='HOLD_EXPECTED_OLD',actual=got))
   try:promote(d,base,proposal,proposal,approval,a,b,a);raise AssertionError('REPLAY_OLD_CAS')
   except Reject as e:need('POINTER_CAS' in str(e))
   need(read_pointer(d)==b);cases.append(dict(id='R2_REPLAY_EXPECTED_A',expected='POINTER_CAS',actual='POINTER_CAS'))
   switch(d,ROOT,a,b);need(read_pointer(d)==a)
   cases.append(dict(id='R2_EXPLICIT_ROLLBACK',expected=dig(a),actual=dig(read_pointer(d))))
   # Confirm actual old/new manifest pins and original files were not edited.
   for snap in (a,b):
    for _,_,path,h in snap['catalog']:need(sha(ROOT/path)==h)
   need(sha(pp)==proposal_hash)
  report=dict(status='AUTHOR_SYNTHETIC_CANDIDATE_LIFECYCLE_NOT_RELEASE',source_registered_head=CONTRACT['source_registered_head'],protocol_input=protocol_input,protocol_sql_sha256=dig(ep),proposal=proposal,fixture_approval=approval,old_snapshot=a,new_snapshot=b,cases=cases,case_count=len(cases),actual_release='NOT_PERFORMED',actual_approval_resolver='UNBOUND',physical_power_loss='NOT_TESTED',persistent_sqlite=False)
 finally:im.close()
 (HERE/'revision-results.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('REVISION_CASES',len(cases))
if __name__=='__main__':main()
