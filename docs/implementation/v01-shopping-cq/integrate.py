"""New shopping task with exact previously reviewed shared process projection."""
import sys,json,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(ROOT)]
from run import KEY,DEST,sha,load,dig,ref,key,event,bound_chain
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
PROJ=HERE.parent/'v01-current-projection'
PK=('learning-process','0.1.0-v01-shared-projection-1')
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=mod('proc',HERE.parent/'process-cumulative/semantic_checks.py')
f=mod('f05',HERE.parent/'f-composition-preparation/semantic_checks.py')
def main():
 proof=load(PROJ/'projection-evidence.json')
 assert sha(PROJ/'projection-evidence.json')=='0788954b0460e7b2d9355bdd4a85a34799c9c66274e48932773319635b39f76c'
 assert proof['source_registration_head']=='996356965743f70480b4bd827f15ca035f22e1c1'
 ts={t['id']:t for t in load(ROOT/'docs/implementation/task-dag.json')['tasks']}
 bindings={}
 for o in ('P06','P08','F05'):
  t=ts[o];r=proof['source_owner_receipts'][o];rp=ROOT/t['current_receipt']
  assert t['current_receipt']==r['receipt_path'] and sha(rp)==r['receipt_sha256']
  rc=load(rp);assert rc['content_digest']==r['content_digest']
  for z in rc['output']:assert sha(ROOT/z['path'])==z['sha256']
  if t.get('qualification_receipt'):
   qp=ROOT/t['qualification_receipt'];assert sha(qp)==r['qualification_sha256'] and load(qp)['reviewed_content_digest']==rc['content_digest']
  bindings[o]=r
 cat={(z['package_id'],z['version']):ManifestPin(z['path'],z['sha256']) for z in load(PROJ/'catalog.json')['entries']}
 assert cat[PK].sha256==proof['projection_manifest_sha256']=='fc87d452aaa853d02ec7323012151341a440b7ce21b91fefa36d9e4dcfb6ce1b'
 mp=DEST/'chinese.manifest.json';cat[KEY]=ManifestPin(mp.relative_to(ROOT).as_posix(),sha(mp))
 ext=ROOT/'knowledge/v0.1.0/foundation-r3/relation-types.json'
 im=Importer(ROOT,mode='research',catalog=cat,extension=ManifestPin(ext.relative_to(ROOT).as_posix(),sha(ext)))
 def pr(o,k,id):return dict(package_id=PK[0],version=PK[1],owner=o,kind=k,stable_id=id)
 def proc(o,x):return p.evaluate(im,load_record(im,pr(o,'FlowSpec',o+'.FLOW')),x,o,load_record)
 try:
  for k in (PK,KEY):im._load(k,set())
  links={k:im._validate_refs(k) for k in im.packages}
  for k,v in links.items():im._materialize(k,v)
  assert {k for k in im.connections if k[0]=='chinese'}=={KEY}
  # Check the new candidate does not duplicate stable IDs or lexical identities in registered Chinese package.
  old=ROOT/'knowledge/v0.1.0/chinese-cumulative-r2/chinese.manifest.json'
  assert sha(old)=='e2e92a12595c8a15bda667bc8d68c587efdea65dc07b0aab38637853881eae35'
  new=im.packages[KEY][3];oldids=set()
  for ent in load(old)['files']:
   path=old.parent/ent['path'];assert sha(path)==ent['sha256']
   if ent['format']!='JSONL_RECORDS':continue
   for row in map(json.loads,path.read_text().splitlines()):
    oldids.add(row['stable_id'])
    assert not(row['kind']=='Lexeme' and row['lemma'] in ('买','卖'))
  assert not (set(new)&oldids)
  rr=load(HERE/'results.json');bc=next(z for z in rr['cases'] if z['id']=='CQ20.bound_chain')
  x=bc['input'];actual=bound_chain(im,x['events'],x['pins'],x['budget']);assert actual==bc['expected']
  events=[x['events'][i] for i in (0,4,5)]
  fc=load_record(im,pr('F05','CompositionSpec','F05.COMPOSITION'))
  for z in fc['input_refs']+fc['output_refs']+fc['condition_refs']+fc['evidence_refs']+fc['claim_refs']:load_record(im,z)
  joined=[]
  for e,sc in zip(events,actual['events']):
   assert event(im,e,x['pins'])==sc
   expected=key(im,e['context'])
   # P06 scores the verb slot only; three-slot score is a distinct F05 observation.
   v=proc('P06',dict(task_version=e['task_version'],observed_task_version=e['task_version'],scoring_version=e['scoring_version'],expected_scoring_version='S1',response_status='OBSERVED',response=e['response']['verb'],key=expected['verb'],hint_used=e['hint'],hypotheses=actual['diagnosis']['hypotheses']))
   assert v['score']==sc['slots']['verb']
   inp=dict(expected_scoring_version='S1',response=dict(status='OBSERVED',value=json.dumps(e['response'],ensure_ascii=False,sort_keys=True),task_version=e['task_version']),self_report=dict(status='MISSING'),score=dict(status='OBSERVED',value=sc['score'],scoring_version=e['scoring_version'],denominator=3),estimate=dict(status='NOT_RUN'))
   channels=f.f05(inp);assert channels['combined_mastery']=='NOT_INFERRED' and channels['channels']['score']['value']==sc['score']
   joined.append(dict(event_sha256=e['sha256'],verb_score=v,three_slot_score=sc['score'],f05=channels))
  assert [z['verb_score']['update'] for z in joined]==['REQUEST_DISCRIMINATING_OBSERVATION','REQUEST_INDEPENDENT_RETEST','NONE']
  # Explicitly synthetic, not authority resolution or actual selection by a learner.
  goal='SHOP_TEXT_ROLE';opts=[dict(id='ROLE_REVIEW',goal=goal,cost=4,construct_preserved=True,accessible=True,authorized=True),dict(id='TONE_AUDIO',goal=goal,cost=4,construct_preserved=False,accessible=None,authorized=None)]
  base=dict(exit=False,budget=4,goal=goal,authorized=True,estimate_status='BOUNDED',learner_selection=actual['diagnosis']['decision'],options=opts)
  choices=[]
  for id_,patch,w in [('candidate',{},dict(status='CANDIDATE_SELECTED_NOT_EXECUTED',id='ROLE_REVIEW')),('budget',{'budget':3},'DEFER_NO_FEASIBLE_ACTION'),('exit',{'exit':True},'STOP'),('no_authority',{'authorized':False},'HOLD'),('unknown_state',{'estimate_status':'UNKNOWN'},'REQUEST_OBSERVATION'),('audio_choice',{'learner_selection':'TONE_AUDIO'},dict(status='OFFER_FEASIBLE_CHOICES',eligible=['ROLE_REVIEW'],unknown=[]))]:
   a=dict(base,**patch);v=proc('P08',a);assert v==w,(id_,v,w);choices.append(dict(id=id_,input=a,expected=w,actual=v))
  assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not r[2] for r in c.execute('PRAGMA database_list')) for c in im.connections.values())
  out=dict(status='FINITE_SYNTHETIC_COMPOSITION_PENDING_REVIEW',registered_head=proof['source_registration_head'],bindings=bindings,projection_manifest_sha256=cat[PK].sha256,shopping_manifest_sha256=cat[KEY].sha256,shopping_results_sha256=sha(HERE/'results.json'),opened_packages=[list(k) for k in im.connections],records=sum(len(z[3]) for z in im.packages.values()),typed_refs=sum(map(len,links.values())),old_public_ids_nonoverlap=True,joined=joined,choices=choices,actual_authority='UNBOUND',audio='NOT_AVAILABLE',scope='P06 verb-slot, F05 three-slot separate; P08 synthetic candidate only; no evidence of causal remediation, general task engine, actual independent learner or full CQ/LC')
 finally:im.close()
 (HERE/'integration-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('SHOP_COMPOSE',len(joined),len(choices),len(out['opened_packages']),out['records'],out['typed_refs'])
if __name__=='__main__':main()
