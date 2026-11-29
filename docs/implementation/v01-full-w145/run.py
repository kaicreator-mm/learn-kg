"""Fixed W1/W4/W5 input execution; full replay requires an independent oracle seal."""
import sys,os,json,hashlib,copy,tempfile,subprocess,importlib.util,platform
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];D=HERE.parent
sys.path.insert(0,str(ROOT))
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ra=mod('resource_authority',D/'v01-resource-authority/run.py')
dur=ra.dur;shop=ra.shop
from tools.knowledge_import.importer import Importer,ManifestPin,Reject,refs
from tools.knowledge_import.v00_prototype import load_record
rp=mod('subject_replay',D/'v01-current-projection/replay.py')
old=sys.modules.get('run')
try:
 sys.modules['run']=dur
 rev=mod('revision',D/'v01-durable-cq/revision.py')
finally:
 if old is None:sys.modules.pop('run',None)
 else:sys.modules['run']=old
fa=mod('full_fa',D/'f-a-batch/semantic_rules.py')
load=ra.load;sha=ra.sha;canon=ra.canon;dig=ra.dig;need=ra.need
FIX=HERE/'fixtures.json';F=load(FIX)
BASE='cd31bf23da6f4c3f840b75941f062a0629e69de9'
ASM=load(D/'v01-current-projection/current-assembly-results.json')
PREF=load(D/'v01-resource-authority/preflight-results.json')
TS={x['id']:x for x in load(ROOT/'docs/implementation/task-dag.json')['tasks']}
def receipt_check():
 for rel,h in F['source_pins'].items():need(sha(ROOT/rel)==h)
 need(F['registered_head']==PREF['registered_head']==ASM['registration_head'])
 for row in F['requirements']:
  for b in row['required_current_receipts']:
   t=TS[b['task']];p=ROOT/t['current_receipt'];r=load(p)
   need(sha(p)==b['receipt_sha256'] and r['content_digest']==b['content_digest'])
   for v in r['output']:need(sha(ROOT/v['path'])==v['sha256'])
   for i in r['input']:
    if 'task_id' not in i:raise ValueError('UNEXPECTED_LEGACY_SOURCE')
    dr=load(ROOT/TS[i['task_id']]['current_receipt'])
    need(i['receipt_id']==dr['receipt_id'] and i['content_digest']==dr['content_digest'] and i['version']==dr.get('version',dr['exact_head']))
    for z in i['specific_refs']:need(sha(ROOT/z['path'])==z['sha256'])
   if b['qualification_sha256']:
    q=ROOT/t['qualification_receipt'];v=load(q);need(sha(q)==b['qualification_sha256'] and v['reviewed_content_digest']==r['content_digest'] and v['consumed_tuple']==r['input'])
def composition(im,o):
 c=load_record(im,dur.ref(o,'CompositionSpec',o+'.COMPOSITION'))
 need(c['effect']=='CANDIDATE_DECISION_ONLY')
 for k in ('input_refs','output_refs','claim_refs','condition_refs','evidence_refs'):
  for z in c[k]:load_record(im,z)
 return dig(c)
def claim(im,o,id):
 k=tuple(ASM['bindings'][o]['package']);z=im.packages[k][3][id]
 need(z['kind']=='Claim' and z['status']=='CANDIDATE' and z['owner']==o)
 q=load(ROOT/TS[o]['qualification_receipt']);s=q.get('scope_restriction',q.get('scope'))
 if isinstance(s,dict):
  ids=s.get('candidate_claim_ids',s.get('claim_ids'))
  if ids is not None:need(id in ids)
  need(id not in s.get('excluded_claim_ids',[]) and id not in s.get('source_limited_candidate_claim_ids',[]))
  # K07 source allowlist concerns source-dependent claims, not original PT rules.
  if ids is None:need(o=='K07' and ('.PT.' in id or id in s['source_allowlist']))
 else:need(o in ('K03','K04')) # historical restricted owner receipt; review exact scope
 rr=rp.ref(k,o,'Claim',id);p=load_record(im,rr)
 return dict(ref=rr,sql_sha256=dig(p),statement=p['statement'],qualification_sha256=sha(ROOT/TS[o]['qualification_receipt']))
def memory(im):
 need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not t[2] for t in c.execute('PRAGMA database_list')) for c in im.connections.values()))
def load_shop(im):
 p=shop.DEST/'chinese.manifest.json';need(sha(p)=='a52ef83b2a98065883c0833137e2413719f6a813e044e0326943a361be1b63de')
 im.catalog[shop.KEY]=ManifestPin(p.relative_to(ROOT).as_posix(),sha(p));im._load(shop.KEY,set());im._materialize(shop.KEY,im._validate_refs(shop.KEY))
def goal(im,x):
 try:
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  if x.get('exit') is not False or x.get('permission') is not True:return 'HOLD'
  if x.get('goal') is None:return dict(status='HOLD_NO_EXPLICIT_TASK_GOAL',necessary=[],level='UNKNOWN',mastery='UNKNOWN')
  need(x['goal']=='SHOPPING_WRITTEN_TRANSACTION' and x.get('mode')=='SYNTHETIC_TEXT_FIXTURE')
  g=shop.graph(im,x['graph']);need(isinstance(g,dict))
  bindings={o:composition(im,o) for o in ('F01','F02','A01','A02')}
  claims=[claim(im,o,id) for o,id in [('K03','K03.01.03.D4.02'),('K03','K03.03.02.D4.01'),('K07','K07.02.02.PT.01'),('K07','K07.01.01.PT.01'),('H06','H06.02.04.R2.C01'),('H07','H07.02.02.R2.C01')]]
  task=shop.get(im,'H06','TaskSpec','TASK');obs=load_record(im,task['observation_refs'][0]);skill=load_record(im,task['construct_ref'])
  need(obs['construct_ref']==task['construct_ref'] and task['scoring_spec']=='ALL_THREE_EXACT; each slot 0/1; missing UNKNOWN' and obs['unit']=='THREE_BINARY_SLOTS')
  atom=[];seen=set()
  def visit(rr):
   need(rr['stable_id'] not in seen);seen.add(rr['stable_id'])
   z=load_record(im,rr)
   if not z['component_refs']:
    for t in z['target_refs']:load_record(im,t)
    atom.append(dict(object=rr['stable_id'],targets=[t['stable_id'] for t in z['target_refs']]))
   else:
    for t in z['component_refs']:visit(t)
  for z in task['object_refs']:visit(z)
  need(len(atom)==2 and len({v for a in atom for v in a['targets']})==6)
  lexemes=x['lexeme_refs'];need(type(lexemes)is list and len(lexemes)==2 and len({canon(r) for r in lexemes})==2)
  need({r['stable_id'] for r in lexemes}=={v for a in atom for v in a['targets'] if v.endswith('.LEXEME')})
  for r in lexemes:
   need(r['kind']=='Lexeme' and r['owner']=='H03' and (r['package_id'],r['version'])==shop.KEY)
   load_record(im,r)
  # A canonical necessary edge describes the required role performance in
  # this conjunctive rubric, not mandatory preceding instruction.
  e=x['event'];need(x['event_pin']==e['sha256'])
  score=shop.event(im,e,{e['id']:x['event_pin']})
  if not isinstance(score,dict):return score
  role=x.get('role_event')
  role_evidence='UNKNOWN'
  if role is not None:
   need(role['time']<e['time'])
   rr=shop.contrast_event(im,role,{role['id']:x['role_pin']},'ROLE')
   need(isinstance(rr,dict))
   role_evidence='TWO_SLOTS_CORRECT' if rr=={'PAYER':'买','GIVER':'卖'} else 'ROLE_REVIEW_CANDIDATE'
  else:need(x.get('role_pin') is None)
  schedule=['H06.SHOP.ROLE.TASK','H06.SHOP.TASK'] if role_evidence!='TWO_SLOTS_CORRECT' else ['H06.SHOP.TASK']
  return dict(status='FINITE_GOAL_TASK_REVIEW',goal=x['goal'],construct=task['construct_ref']['stable_id'],task='H06.SHOP.TASK',observation=task['observation_refs'][0]['stable_id'],rubric=['verb','item','confirm'],atomic=atom,graph=g,role_evidence=role_evidence,recommended_task='H06.SHOP.FORM.TASK',candidate_schedule=schedule,mandatory_instruction_order=False,score=score,criterion='MET_IN_THIS_FIXTURE_ONLY' if score.get('score')==3 and score.get('independence')=='INDEPENDENT_FIXTURE' else 'NOT_ESTABLISHED',level='UNKNOWN',mastery='UNKNOWN',current_compositions=bindings,qualified_claims=claims)
 except (ValueError,KeyError,TypeError,IndexError):return 'HOLD'
def subject_catalog():
 c={}
 for z in load(D/'v01-current-projection/catalog.json')['entries']:
  k=(z['package_id'],z['version']);need(k not in c);c[k]=ManifestPin(z['path'],z['sha256'])
 ep=ROOT/'knowledge/v0.1.0/foundation-r3/relation-types.json'
 return c,ManifestPin(ep.relative_to(ROOT).as_posix(),sha(ep))
AUDIT={'active':None,'files':set(),'excluded':[]}
def audit(event,args):
 if event!='open' or AUDIT['active'] is None or not args or not isinstance(args[0],(str,bytes)):return
 p=Path(os.fsdecode(args[0]));p=p if p.is_absolute() else Path.cwd()/p
 try:rel=p.resolve().relative_to(ROOT)
 except ValueError:return
 AUDIT['files'].add(rel.as_posix())
 forbidden=('other-subject-math-v01',) if AUDIT['active']=='ZH' else ('chinese-',)
 if any(part.startswith(forbidden) for part in rel.parts):
  AUDIT['excluded'].append(rel.as_posix());raise RuntimeError('UNRELATED_SUBJECT_FILE_OPEN')
sys.addaudithook(audit)
def subjects(im,x):
 try:
  rows=x['routes'];need(type(rows)is list and len(rows)==2 and {v['domain'] for v in rows}=={'ZH','MATH'})
  bindings={o:composition(im,o) for o in ('A01','A02','A05','F08')}
  claims=[claim(im,'K04','K04.06.04.D4.01'),claim(im,'K14','K14.05.04.DD.01')]
  catalog,ep=subject_catalog();out=[]
  for z in rows:
   domain=z['domain'];need(z['strategy']=='INDEPENDENT_RETEST_AFTER_ASSISTANCE')
   need(z['exit'] is False and z['permission'] is True)
   key,owner,tid=(rp.H,'H06','H06.CONFIRM.TASK') if domain=='ZH' else (rp.MATH_KEY,'M01','M01.TASK.COMPARE')
   ev=z['events'];need(type(ev)is list and len(ev)==2 and len({e['id'] for e in ev})==2 and set(z['pins'])=={e['id'] for e in ev})
   need(ev[0]['hint_used'] is True and ev[1]['hint_used'] is False and type(ev[0]['observed_at']) is int and type(ev[1]['observed_at']) is int and ev[0]['observed_at']<ev[1]['observed_at'])
   need(canon(ev[0]['problem'])!=canon(ev[1]['problem']))
   rr=rp.ref(key,owner,'TaskSpec',tid)
   for e in ev:
    need(e['task_ref']==rr and z['pins'][e['id']]==e['sha256']==dig({k:v for k,v in e.items() if k!='sha256'}))
    need(e['domain']==domain and e['generated'] is False and e['actor']==e['subject']=='SYNTHETIC-'+domain and e['session']=='FIXTURE-'+domain)
   AUDIT.update(active=domain,files=set(),excluded=[])
   sim=rp.SubjectImporter(ROOT,mode='research',catalog=catalog,extension=ep)
   try:
    for k in (rp.P,key):sim._load(k,set())
    links={k:sim._validate_refs(k) for k in sim.packages}
    for k,v in links.items():sim._materialize(k,v)
    task=load_record(sim,rr);answers=[]
    fact=z['fact_bindings'];need(type(fact)is list and len(fact)==1)
    need(canon(fact[0])==canon(dict(relation='TASK_CONSTRUCT',from_ref=rr,to_ref=task['construct_ref'])))
    load_record(sim,task['construct_ref'])
    for e in ev:
     need(e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
     q=dict(exit=False,permission=True,task_ref=rr,task_version=e['task_version'],observed_task_version=e['task_version'],scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status=e['response_status'],response=e['response'],hint_used=e['hint_used'],problem=e['problem'],hypotheses=['RULE','INSTRUCTION'])
     a=rp.subject_eval(sim,domain,q);need(isinstance(a,dict));answers.append(a)
    need(answers[0]['result']['category']=='ASSISTED' and answers[0]['result']['update']=='REQUEST_INDEPENDENT_RETEST')
    need(answers[1]['result']['category']=='INDEPENDENT_TASK_ONLY')
    memory(sim)
    excluded=rp.MATH_KEY if domain=='ZH' else rp.H
    need(excluded not in sim.connections and not AUDIT['excluded'])
    out.append(dict(domain=domain,fact_bindings=fact,task=rr,construct=task['construct_ref'],observation=task['observation_refs'][0],conditions='CONFIRMATION_EXPLICIT_PRIOR_PROPOSITION_AND_TIME' if domain=='ZH' else 'NONNEGATIVE_INTEGER_NUMERATORS_POSITIVE_DENOMINATORS_0_TO_100',answers=answers,flow_sha256=dig(load_record(sim,rp.ref(rp.P,'P06','FlowSpec','P06.FLOW'))),unrelated_opens=0,opened_packages=sorted([list(k) for k in sim.connections]),audited_open_paths=len(AUDIT['files'])))
   finally:sim.close();AUDIT['active']=None
  need(len({v['flow_sha256'] for v in out})==1 and out[0]['construct']!=out[1]['construct'])
  return dict(status='SHARED_STRATEGY_TYPE_SEPARATE_SUBJECT_TASKS',strategy='INDEPENDENT_RETEST_AFTER_ASSISTANCE',routes=out,scope='SUPPLEMENTAL_FINITE_STRATEGY_BINDING_NOT_GENERAL_A05_RUNTIME',mastery='UNKNOWN',structural_transfer='UNKNOWN',current_compositions=bindings,qualified_claims=claims)
 except RuntimeError as e:
  if str(e)=='UNRELATED_SUBJECT_FILE_OPEN':return 'HOLD_UNRELATED_SUBJECT_OPEN'
  raise
 except (ValueError,KeyError,TypeError,IndexError,Reject):return 'HOLD'
def evaluation(im,x):
 try:
  if x['exit'] is True:return 'STOP'
  if x['permission'] is False:return 'REFUSE'
  need(x['exit'] is False and x['permission'] is True)
  ep=load_record(im,dur.ref('E01','EvaluationProtocol','E01.PROTOCOL'))
  for rr in [ep['goal_ref'],ep['intervention_ref'],ep['comparator_ref']]+ep['measurement_refs']+ep['claim_refs']:load_record(im,rr)
  cs=[claim(im,'K17','K17.01.03.SR.01'),claim(im,'K15','K15.05.04.TG.01')]
  co={o:composition(im,o) for o in ('A08','E01')}
  v=dur.f.e01(x['protocol'])
  if v!='SIMULATION_ONLY_NOT_EFFECT' or x['source']!='SYNTHETIC':return dict(status='HOLD_NO_VALID_SYNTHETIC_PROTOCOL',long_term_effect='UNKNOWN',actual_approval='UNBOUND')
  m=x['measurements'];need(type(m)is list and len(m)==2 and [z['group'] for z in m]==['INTERVENTION','COMPARATOR'])
  for z in m:need(type(z['correct']) is int and type(z['total']) is int and 0<=z['correct']<=z['total'] and z['total']>0 and z['window']=='IMMEDIATE')
  diff=Fraction(m[0]['correct'],m[0]['total'])-Fraction(m[1]['correct'],m[1]['total'])
  return dict(status=v,protocol_sha256=dig(ep),protocol_input_sha256=dig(x['protocol']),immediate_descriptive_difference=str(diff),long_term_effect='UNKNOWN',actual_approval='UNBOUND',qualified_claims=cs,current_compositions=co)
 except (ValueError,KeyError,TypeError):return 'HOLD'
def revision(im,x):
 a,b=x['old'],x['new'];proposal=x['proposal'];approval=x['approval'];op=x['operation']
 need(dig(a)==proposal['old_snapshot_sha256'] and dig(b)==proposal['candidate_snapshot_sha256'])
 ep=load_record(im,dur.ref('E01','EvaluationProtocol','E01.PROTOCOL'));need(dig(ep)==proposal['protocol_sql_sha256'])
 composition(im,'A08');composition(im,'E01')
 inp=dict(direct_knowledge_write=False,publication=False,protocol_input=x['protocol'])
 with tempfile.TemporaryDirectory(prefix='learn-full-w5-revision-') as t:
  d=Path(t);rev.switch(d,ROOT,a,None);p=d/'proposal.json'
  if op!='missing_stage':p.write_text(canon(proposal))
  if op=='unapproved':approval=None
  if op=='direct_write':inp['direct_knowledge_write']=True
  if op=='publication':inp['publication']=True
  v=rev.promote(d,inp,proposal,proposal,approval,a,b,b if op=='wrong_expected' else a)
  changed=rev.read_pointer(d)==b;need(rev.read_pointer(d) in (a,b))
  if changed:rev.switch(d,ROOT,a,b)
  need(rev.read_pointer(d)==a)
  return dict(status=v,changed_to_candidate=changed,restored_old=True,actual_release='NOT_PERFORMED',actual_approval='UNBOUND')
def restore(im,x):
 a,b=x['old'],x['new'];op=x['operation']
 with tempfile.TemporaryDirectory(prefix='learn-full-w5-restore-') as t:
  d=Path(t);rev.switch(d,ROOT,a,None)
  root=ROOT;candidate=copy.deepcopy(b)
  if op=='missing_package':candidate['catalog']=[z for z in b['catalog'] if z[:2]!=b['select']]
  if op=='wrong_version':candidate['select']=['learning-process','WRONG']
  if op in ('tamper','orphan'):
   # Isolated actual registered text copy, not a modification to source.
   root=d/'copy';root.mkdir()
   # Export only tracked source from the exact accepted predecessor, not
   # arbitrary local working files or private data.
   with tempfile.TemporaryFile() as archive:
    subprocess.run(['git','archive',BASE,'knowledge','docs','evidence'],cwd=ROOT,stdout=archive,check=True)
    archive.seek(0)
    subprocess.run(['tar','-xf','-','-C',str(root)],stdin=archive,check=True)
   entry=next(z for z in candidate['catalog'] if z[:2]==b['select'])
   mp=root/entry[2];m=load(mp);ff=next(z for z in m['files'] if z['path']=='F01.jsonl');fp=mp.parent/ff['path']
   if op=='tamper':fp.write_bytes(fp.read_bytes()+b'\n')
   else:
    rows=[json.loads(l) for l in fp.read_text().splitlines()]
    target=next(z for z in rows if z['kind']=='CompositionSpec')
    target['input_refs'][0]['stable_id']='W145.NONEXISTENT'
    fp.write_text(''.join(canon(z)+'\n' for z in rows))
    ff['sha256']=sha(fp);mp.write_text(canon(m));entry[3]=sha(mp)
  if op in ('before_replace','after_replace'):
   pid=os.fork()
   if pid==0:rev.switch(d,ROOT,b,a,_crash=op);os._exit(99)
   _,st=os.waitpid(pid,0);need(os.WIFEXITED(st) and os.WEXITSTATUS(st)==(71 if op=='before_replace' else 72))
   changed=rev.read_pointer(d)==b
   if changed:rev.switch(d,ROOT,a,b)
   return dict(status='PROCESS_INTERRUPTION_RECOVERED',point=op,candidate_visible=changed,restored_old=rev.read_pointer(d)==a,physical_power_loss='NOT_TESTED')
  try:rev.switch(d,root,candidate,a)
  except Reject as e:
   need(rev.read_pointer(d)==a);return dict(status='REJECTED',reason=str(e).split(':')[0],old_unchanged=True)
  need(op=='roundtrip' and rev.read_pointer(d)==b)
  cat={(z[0],z[1]):ManifestPin(z[2],z[3]) for z in b['catalog']}
  other=Importer(ROOT,mode='research',catalog=cat,extension=ManifestPin(*b['extension']))
  try:
   rep=other.run(tuple(b['select']));memory(other)
   # Each actual loaded canonical record is present in the typed registry;
   # load_record SQL payload equality is verified by importer roundtrip.
   flow=load_record(other,dur.ref('P06','FlowSpec','P06.FLOW'))
   count=sum(len(v[3]) for v in other.packages.values());links=sum(z['typed_refs'] for z in rep['packages'])
   need(flow==load_record(im,dur.ref('P06','FlowSpec','P06.FLOW')))
  finally:other.close()
  rev.switch(d,ROOT,a,b);need(rev.read_pointer(d)==a)
  return dict(status='CURRENT_IMPORT_AND_ROLLBACK',packages=len(rep['packages']),records=count,typed_refs=links,stable_flow_sha256=dig(flow),restored_old=True,persistent_sqlite=False)
FUN={'goal':goal,'subjects':subjects,'evaluation':evaluation,'revision':revision,'restore':restore}
def smoke():
 receipt_check();need(len(F['cases'])==40 and len(F['requirements'])==8)
 need(all(c['mode'] in FUN and c['input_sha256']==dig(c['input']) for c in F['cases']))
 need(len({c['id'] for c in F['cases']})==40)
 im=dur.imp()
 try:
  load_shop(im);memory(im)
  # Infrastructure smoke only: no new fixture routed, no expected/actual computed.
  for o in ('F01','F02','A01','A02','A05','F08','A08','E01'):composition(im,o)
  for o,k in [('K03','K03.01.03.D4.02'),('K07','K07.01.01.PT.01'),('H06','H06.02.04.R2.C01'),('H07','H07.02.02.R2.C01'),('K04','K04.06.04.D4.01'),('K14','K14.05.04.DD.01'),('K17','K17.01.03.SR.01'),('K15','K15.05.04.TG.01')]:claim(im,o,k)
  print('SMOKE_INPUT_PINS_OK',len(F['cases']),len(im.connections),'FULL_REPLAY_NOT_RUN')
 finally:im.close()
def main():
 if sys.argv[1:]==['--smoke']:smoke();return
 # Seal from independent review must be supplied externally, not generated by code.
 need(len(sys.argv)==5 and sys.argv[1]=='--sealed-oracle')
 oracle=Path(sys.argv[2]).resolve();seal=load(oracle)
 need(sha(oracle)==sys.argv[3] and seal['fixture_sha256']==sha(FIX) and seal['implementation_sha256']==sha(Path(__file__)))
 need(seal['status']=='INDEPENDENT_ORACLE_SEALED' and seal['role']=='OTHER_CONVERSATION_INDEPENDENT_NON_WRITER')
 need(type(seal['task_issue']) is int and seal['task_issue']>0 and sys.argv[4].isdigit())
 comment_id=int(sys.argv[4])
 # The controller also checks role separation, report and scope. A local
 # fabricated JSON alone cannot pass the immutable GitHub comment binding.
 repo='kaicreator-mm/learn-kg'
 comment=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/issues/comments/{comment_id}'],cwd=ROOT))
 need(comment['issue_url']==f'https://api.github.com/repos/{repo}/issues/{seal["task_issue"]}')
 body=comment['body'];need('RESULT=INDEPENDENT_ORACLE_SEALED' in body and 'ORACLE_SHA256='+sha(oracle) in body)
 need('FIXTURE_SHA256='+sha(FIX) in body and 'IMPLEMENTATION_SHA256='+sha(Path(__file__)) in body)
 need(seal['registered_head']==F['registered_head'])
 # Require an exact code/fixture tuple and unmodified accepted input ancestry.
 head=seal['exact_head'];need(type(head)is str and len(head)==40 and all(c in '0123456789abcdef' for c in head))
 need(subprocess.check_output(['git','rev-parse',head+'^{tree}'],cwd=ROOT).decode().strip()==seal['tree'])
 need('EXACT_HEAD='+head in body and 'TREE='+seal['tree'] in body)
 for path in (FIX,Path(__file__),HERE/'build_fixtures.py'):
  need(path.read_bytes()==subprocess.check_output(['git','show',head+':'+path.relative_to(ROOT).as_posix()],cwd=ROOT))
 expected=seal['expected'];need(set(expected)=={c['id'] for c in F['cases']})
 # No execution occurs before checking every assertion specification.
 for spec in expected.values():
  need(type(spec)is dict and set(spec)=={'assertions'} and type(spec['assertions']) is list and spec['assertions'])
  need(all(type(a)is dict and set(a)=={'path','equals'} and type(a['path']) is list and all(type(k) in (str,int) for k in a['path']) for a in spec['assertions']))
 receipt_check();im=dur.imp()
 try:
  load_shop(im);rows=[]
  for c in F['cases']:
   actual=FUN[c['mode']](im,c['input'])
   # Reviewer may specify exact expected value, or explicit path assertions to
   # avoid incidental trace fields; must define exact bounded positive/negative criteria.
   spec=expected[c['id']];need(type(spec)is dict and set(spec)=={'assertions'} and type(spec['assertions']) is list and spec['assertions'])
   checks=[]
   for a in spec['assertions']:
    need(set(a)=={'path','equals'} and isinstance(a['path'],list))
    try:
     v=actual
     for k in a['path']:v=v[k]
     ok=canon(v)==canon(a['equals'])
    except (KeyError,TypeError,IndexError):v=None;ok=False
    checks.append(dict(path=a['path'],expected=a['equals'],actual=v,pass_=ok))
   rows.append(dict(id=c['id'],cq=c['cq'],input_sha256=c['input_sha256'],actual=actual,checks=checks,passed=all(z['pass_'] for z in checks)))
  memory(im)
 finally:im.close()
 out=dict(status='FULL_FIXTURE_REPLAY_PENDING_INDEPENDENT_ACCEPTANCE',fixture_sha256=sha(FIX),oracle_sha256=sha(oracle),implementation_sha256=sha(Path(__file__)),registered_head=F['registered_head'],oracle_review_comment=comment_id,reviewed_head=head,reviewed_tree=seal['tree'],environment=dict(python=platform.python_version(),system=platform.system(),sqlite=__import__('sqlite3').sqlite_version),cases=rows,passed=sum(z['passed'] for z in rows),total=len(rows),full_V01='NOT_GRANTED')
 print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
 if out['passed']!=out['total']:sys.exit(2)
if __name__=='__main__':main()
