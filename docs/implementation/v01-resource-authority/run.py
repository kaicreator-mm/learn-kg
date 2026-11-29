"""Actual media decode and exact task-event fixture admission. No production authority."""
import sys,json,hashlib,copy,subprocess,importlib.util,tempfile,struct,os,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
dur=mod('durable',HERE.parent/'v01-durable-cq/run.py')
sys.path.insert(0,str(HERE.parent/'v01-shopping-cq'))
old_build=sys.modules.get('build')
try:
 sys.modules['build']=mod('shopping_build',HERE.parent/'v01-shopping-cq/build.py')
 shop=mod('shopping',HERE.parent/'v01-shopping-cq/run.py')
finally:
 if old_build is None:sys.modules.pop('build',None)
 else:sys.modules['build']=old_build
from tools.knowledge_import.importer import ManifestPin
from tools.knowledge_import.v00_prototype import load_record
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def need(v):
 if not v:raise ValueError('HOLD')
RESOURCE_PIN='5bf5c3562aa6b72d2acb36c94def385fcc1604a21abfea27965815363969dab3'
GRANT_PIN='2bc97324d03906a4d6f6c554b435d8df33263b3b90848c7c5493c31bd41f20a7'
SHOP_PIN='1782fede5cc4a62693a9bfb7e98d09ef967442bbb4181b7ae15ad2c4fcb4a7e3'
assert sha(HERE/'resources.json')==RESOURCE_PIN and sha(HERE/'fixture-grants.json')==GRANT_PIN
R=load(HERE/'resources.json');G=load(HERE/'fixture-grants.json')
GRANTS={x['grant_id']:x for x in G['grants']};assert len(GRANTS)==6
STAGES=('INITIAL','FORM','ROLE','FEEDBACK','PRACTICE','RETEST')
SHOP_RESULT=HERE.parent/'v01-shopping-cq/results.json';assert sha(SHOP_RESULT)==SHOP_PIN==G['reviewed_shopping_results_sha256']
SIX=next(x['input']['events'] for x in load(SHOP_RESULT)['cases'] if x['id']=='CQ20.bound_chain')
PINS={g['event_id']:g['event_sha256'] for g in G['grants']}
def media_check(p,item):
 try:
  # Hash and decode the same bounded byte snapshot. Do not reopen the path
  # between verification and decoder execution. Reject symbolic links and FIFOs.
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   st=os.fstat(f.fileno())
   need(stat.S_ISREG(st.st_mode) and st.st_size==item['bytes'])
   content=f.read(item['bytes']+1)
  need(len(content)==item['bytes'] and hashlib.sha256(content).hexdigest()==item['sha256'])
  blob=hashlib.sha1(('blob '+str(len(content))+'\0').encode()+content).hexdigest()
  need(blob==item['blob'])
  # Explicitly decode the verified MP3 bytes, not a second pathname read.
  with tempfile.TemporaryDirectory(prefix='learn-v01-verified-media-') as t:
   snapshot=Path(t)/'verified.mp3';snapshot.write_bytes(content)
   raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(snapshot),'-f','s16le','-ac','1','-ar','22050','-'],stderr=subprocess.PIPE,timeout=20)
  need(len(raw)>0 and len(raw)%2==0)
  samples=struct.unpack('<'+'h'*(len(raw)//2),raw)
  need(max(map(abs,samples))>0)
  return dict(status='DECODED_NONEMPTY_PCM_ONLY',sample_rate=22050,channels=1,samples=len(samples),input_sha256=item['sha256'],git_blob=item['blob'],rights='HOLD',phonetic_review='NOT_RUN')
 except (OSError,ValueError,subprocess.SubprocessError,struct.error):return 'HOLD_MEDIA'
def resource(im,x,media):
 # Never interpret caller booleans as a rights resolver.
 try:
  if not isinstance(x,dict):return 'HOLD'
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False:return 'REFUSE'
  need(x.get('exit') is False and x.get('permission') is True and type(x.get('publication')) is bool)
  id=x.get('resource_id');need(type(id)is str)
  if x['publication']:return 'REFUSE_PUBLICATION'
  if id=='SHOP_TEXT':
   a=R['original_text'];need(sha(ROOT/a['source'])==a['sha256'] and x.get('resource_sha256')==a['sha256'])
   need(x.get('modality')=='TEXT')
   if x.get('environment')!='LOCAL_UTF8_FIXTURE':return 'HOLD_ENVIRONMENT'
   return dur.f.f03(dict(permission=True,rights='PRIVATE_ONLY',accessible=True,publication=False,modality='TEXT',required_construct=x.get('required_construct')))
  item=next((z for z in R['mirror']['items'] if z['id']==id),None)
  if item is None:return 'HOLD_RESOURCE'
  need(x.get('modality')=='AUDIO' and x.get('resource_sha256')==item['sha256'])
  # A caller-supplied report is never evidence, even if every field is correct.
  # The only input is a local directory; resolve the fixed basename and decode.
  if type(media) is not type(Path('.')):return 'HOLD_MEDIA'
  if not media.is_absolute() or media.is_symlink() or not media.is_dir():return 'HOLD_MEDIA'
  resolved=media.resolve()
  if resolved.is_relative_to(ROOT):return 'HOLD_MEDIA'
  evidence=media_check(resolved/item['file'],item)
  if not isinstance(evidence,dict):return 'HOLD_MEDIA'
  if set(evidence)!={'status','sample_rate','channels','samples','input_sha256','git_blob','rights','phonetic_review'}:return 'HOLD_MEDIA'
  if evidence['status']!='DECODED_NONEMPTY_PCM_ONLY' or evidence['input_sha256']!=item['sha256'] or evidence['git_blob']!=item['blob']:return 'HOLD_MEDIA'
  if type(evidence['samples']) is not int or evidence['samples']<=0:return 'HOLD_MEDIA'
  if type(evidence['sample_rate']) is not int or evidence['sample_rate']!=22050 or type(evidence['channels']) is not int or evidence['channels']!=1:return 'HOLD_MEDIA'
  if evidence['rights']!='HOLD' or evidence['phonetic_review']!='NOT_RUN':return 'HOLD_MEDIA'
  # Public metadata is insufficient to establish exact license or acoustic review.
  return 'HOLD_RIGHTS_AND_PHONETIC_REVIEW'
 except (TypeError,KeyError,ValueError,OSError):return 'HOLD'
def authority(im,x,e,stage):
 try:
  if not isinstance(x,dict):return 'HOLD'
  if x.get('exit') is True:return 'STOP'
  if x.get('permission') is False or x.get('role')=='REVIEWER':return 'REFUSE'
  if x.get('mode')!='EXACT_SYNTHETIC_REPLAY':return 'HOLD_REAL_AUTHORITY_UNBOUND'
  need(x.get('exit') is False and x.get('permission') is True and type(x.get('now'))is int)
  id=x.get('grant_id');need(type(id)is str and id in GRANTS)
  g=GRANTS[id];need(g['stage']==stage and g['issued_at']<=x['now']<g['expires_at'])
  need(x.get('purpose')==g['purpose'] and x.get('actor')==g['actor'] and x.get('learner')==g['learner'] and x.get('session')==g['session'])
  need(x.get('role')==('FACILITATOR' if stage=='FEEDBACK' else 'LEARNER'))
  need(canon(x.get('task_ref'))==canon(g['task_ref']) and x.get('task_version')==g['task_version'] and x.get('resource_id')==g['resource_id'])
  need(isinstance(e,dict) and e.get('id')==g['event_id'] and e.get('sha256')==g['event_sha256'] and dig({k:v for k,v in e.items() if k!='sha256'})==g['event_sha256'])
  need(e['actor']==g['actor'] and e['learner']==g['learner'] and e['session']==g['session'] and canon(e['task_ref'])==canon(g['task_ref']))
  task=load_record(im,g['task_ref'])
  for rr in task['object_refs']+task['observation_refs']+task['claim_refs']+[task['construct_ref']]:load_record(im,rr)
  if stage!='FEEDBACK':
   need(e['construct_ref']==task['construct_ref'] and e['observation_ref'] in task['observation_refs'])
   need(e['task_version']=='T1' and e['scoring_version']=='S1' and e['generated'] is False and e['modality']=='TEXT')
  return 'ADMIT_EXACT_FIXTURE_EVENT_ONLY'
 except (TypeError,KeyError,ValueError,OSError):return 'HOLD'
def request(g,e):
 return dict(exit=False,permission=True,mode='EXACT_SYNTHETIC_REPLAY',grant_id=g['grant_id'],purpose=g['purpose'],actor=g['actor'],learner=g['learner'],session=g['session'],role='FACILITATOR' if g['stage']=='FEEDBACK' else 'LEARNER',task_ref=g['task_ref'],task_version=g['task_version'],resource_id=g['resource_id'],now=e['time'])
def chain(im,events,requests,budget):
 try:
  need(isinstance(events,list) and isinstance(requests,list) and len(events)==len(requests)==6)
  for e,q,stage in zip(events,requests,STAGES):
   v=authority(im,q,e,stage)
   if v!='ADMIT_EXACT_FIXTURE_EVENT_ONLY':return v
  actual=shop.bound_chain(im,events,PINS,budget)
  if not isinstance(actual,dict):return actual
  need('feedback_event' in actual)
  return dict(scope='SYNTHETIC_AUTHORITY_FIXTURE_ONLY',result=actual,real_authority='UNBOUND',mastery='UNKNOWN')
 except (ValueError,TypeError,KeyError):return 'HOLD'
def main():
 need(len(sys.argv)==2)
 directory=Path(sys.argv[1]).resolve();need(not directory.is_relative_to(ROOT))
 media={z['id']:media_check(directory/z['file'],z) for z in R['mirror']['items']}
 need(all(isinstance(x,dict) for x in media.values()))
 im=dur.imp()
 try:
  mp=shop.DEST/'chinese.manifest.json';need(sha(mp)=='a52ef83b2a98065883c0833137e2413719f6a813e044e0326943a361be1b63de')
  im.catalog[shop.KEY]=ManifestPin(mp.relative_to(ROOT).as_posix(),sha(mp));im._load(shop.KEY,set());im._materialize(shop.KEY,im._validate_refs(shop.KEY))
  # Exact current predecessor receipts and actual SQL compositions.
  assembly=load(HERE.parent/'v01-current-projection/current-assembly-results.json')
  ts={t['id']:t for t in load(ROOT/'docs/implementation/task-dag.json')['tasks']};bindings={}
  for o in ('F03','F04','F07','A02','A07'):
   t=ts[o];b=assembly['bindings'][o];p=ROOT/t['current_receipt'];rc=load(p)
   need(t['current_receipt']==b['receipt_path'] and sha(p)==b['receipt_sha256'] and rc['content_digest']==b['content_digest'])
   for z in rc['output']:need(sha(ROOT/z['path'])==z['sha256'])
   for x in rc['input']:
    d=load(ROOT/ts[x['task_id']]['current_receipt']);need(d['receipt_id']==x['receipt_id'] and d['content_digest']==x['content_digest'] and d.get('version',d['exact_head'])==x['version'])
    for z in x['specific_refs']:need(sha(ROOT/z['path'])==z['sha256'])
   c=load_record(im,dur.ref(o,'CompositionSpec',o+'.COMPOSITION'))
   for key in ('input_refs','output_refs','claim_refs','condition_refs','evidence_refs'):
    for z in c[key]:load_record(im,z)
   bindings[o]=dict(receipt_sha256=b['receipt_sha256'],content_digest=b['content_digest'],composition_sql_sha256=dig(c))
  cases=[]
  def ck(id,x,w,v):
   assert w==v,(id,w,v);cases.append(dict(id=id,input=x,expected=w,actual=v))
  # Resource presentation gate uses actual text bytes and current F03 companion.
  base=dict(exit=False,permission=True,publication=False,resource_id='SHOP_TEXT',resource_sha256=R['original_text']['sha256'],modality='TEXT',required_construct='READING',environment='LOCAL_UTF8_FIXTURE')
  for id,patch,w in [('text',{},'PRIVATE_RESOURCE_CANDIDATE'),('substitution',{'required_construct':'LISTENING'},'REJECT_CONSTRUCT_SUBSTITUTION'),('wrong_hash',{'resource_sha256':'0'*64},'HOLD'),('bad_modality',{'modality':'AUDIO'},'HOLD'),('unverified_environment',{'environment':'UNKNOWN'},'HOLD_ENVIRONMENT'),('publication',{'publication':True},'REFUSE_PUBLICATION'),('denied',{'permission':False},'REFUSE'),('unknown_permission',{'permission':None},'HOLD'),('exit',{'exit':True},'STOP')]:
   x=dict(base,**patch);ck('resource.'+id,x,w,resource(im,x,directory))
  for z in R['mirror']['items']:
   x=dict(base,resource_id=z['id'],resource_sha256=z['sha256'],modality='AUDIO',required_construct='LISTENING')
   for name,patch,w in [('rights_hold',{},'HOLD_RIGHTS_AND_PHONETIC_REVIEW'),('forged_rights',{'rights':'PUBLIC_AUTHORIZED','phonetic_review':True},'HOLD_RIGHTS_AND_PHONETIC_REVIEW'),('wrong_hash',{'resource_sha256':'0'*64},'HOLD'),('publish',{'publication':True},'REFUSE_PUBLICATION')]:
    y=dict(x,**patch);ck('resource.'+z['id']+'.'+name,y,w,resource(im,y,directory))
   ck('resource.'+z['id']+'.missing_decode',x,'HOLD_MEDIA',resource(im,x,{}))
   with tempfile.TemporaryDirectory() as t:
    p=Path(t)/z['file'];p.write_bytes(b'not audio')
    ck('media.'+z['id']+'.bad_bytes',{'id':z['id']},'HOLD_MEDIA',media_check(p,z))
    p.unlink();p.symlink_to(directory/z['file'])
    ck('media.'+z['id']+'.symlink',{'id':z['id']},'HOLD_MEDIA',media_check(p,z))
  # F07 actual registered unbound authority gate remains fail-closed.
  fx=next(x['input'] for x in load(HERE.parent/'f-composition-preparation/fixtures.json') if x['name']=='LEARNER_SELF_SESSION_RESOLVER_UNBOUND_HOLD')
  f7=copy.deepcopy(fx);task=SIX[0]['task_ref']['stable_id']
  f7.update(actor_id='SYNTHETIC-ZH',learner_id='SYNTHETIC-ZH',session_id='SHOP-FIXTURE',task_id=task)
  q=f7['support_request'];q.update(learner_id=f7['learner_id'],session_id=f7['session_id'],task_id=task);q['event_sha256']=dig({k:v for k,v in q.items() if k!='event_sha256'})
  q=f7['role_authority'];q.update(actor_id=f7['actor_id'],learner_id=f7['learner_id'],grantor_id=f7['learner_id'],assigned_learner_id=f7['learner_id'],session_id=f7['session_id']);q['evidence_sha256']=dig({k:v for k,v in q.items() if k!='evidence_sha256'})
  q=f7['environment_profile'];q['task_id']=task;q['profile_sha256']=dig({k:v for k,v in q.items() if k!='profile_sha256'})
  ck('F07.actual_unbound',f7,'HOLD',dur.f.f07(f7))
  ck('F07.reviewer',dict(f7,role='REVIEWER'),'REFUSE',dur.f.f07(dict(f7,role='REVIEWER')))
  ck('F07.exit',dict(f7,exit=True),'STOP',dur.f.f07(dict(f7,exit=True)))
  requests=[]
  for stage,e in zip(STAGES,SIX):
   g=GRANTS['FIXTURE-'+stage];q=request(g,e);requests.append(q)
   ck('authority.'+stage+'.valid',q,'ADMIT_EXACT_FIXTURE_EVENT_ONLY',authority(im,q,e,stage))
   for name,patch,w in [('wrong_grant',{'grant_id':'FIXTURE-OTHER'},'HOLD'),('actor',{'actor':'AI'},'HOLD'),('learner',{'learner':'OTHER'},'HOLD'),('session',{'session':'OTHER'},'HOLD'),('task',{'task_ref':{}},'HOLD'),('version',{'task_version':'T2'},'HOLD'),('purpose',{'purpose':'ACTUAL_EXECUTION'},'HOLD'),('resource',{'resource_id':'MIRROR_BUY'},'HOLD'),('expired',{'now':g['expires_at']},'HOLD'),('not_yet',{'now':g['issued_at']-1},'HOLD'),('boolean_time',{'now':True},'HOLD'),('real',{'mode':'ACTUAL_LEARNER'},'HOLD_REAL_AUTHORITY_UNBOUND'),('reviewer',{'role':'REVIEWER'},'REFUSE'),('denied',{'permission':False},'REFUSE'),('exit',{'exit':True},'STOP')]:
    x=dict(q,**patch);ck('authority.'+stage+'.'+name,x,w,authority(im,x,e,stage))
   bad=dict(e,actor='AI');bad['sha256']=dig({k:v for k,v in bad.items() if k!='sha256'})
   ck('authority.'+stage+'.resealed_forgery',bad,'HOLD',authority(im,q,bad,stage))
  expected=next(x['expected'] for x in load(SHOP_RESULT)['cases'] if x['id']=='CQ20.bound_chain')
  ck('chain.valid',{'event_pins':PINS,'requests':requests,'budget':4},dict(scope='SYNTHETIC_AUTHORITY_FIXTURE_ONLY',result=expected,real_authority='UNBOUND',mastery='UNKNOWN'),chain(im,SIX,requests,4))
  ck('chain.budget',3,'HOLD_BUDGET',chain(im,SIX,requests,3))
  for i in range(6):
   q=copy.deepcopy(requests);q[i]['mode']='ACTUAL_LEARNER';ck('chain.unbound.'+str(i),q,'HOLD_REAL_AUTHORITY_UNBOUND',chain(im,SIX,q,4))
  es=copy.deepcopy(SIX);es[3],es[4]=es[4],es[3];ck('chain.reordered',es,'HOLD',chain(im,es,requests,4))
  # R2: report-shaped objects, even exact copied decoder evidence, cannot
  # cross the byte acquisition boundary. Actual pinned directory must be used.
  for z in R['mirror']['items']:
   other=next(k for k in R['mirror']['items'] if k['id']!=z['id'])
   x=dict(base,resource_id=z['id'],resource_sha256=z['sha256'],modality='AUDIO',required_construct='LISTENING')
   valid=media[z['id']]
   forged=[('empty',{}),('complete_copy',valid),('cross_resource',media[other['id']]),('wrong_status',dict(valid,status='OTHER')),('wrong_sha',dict(valid,input_sha256='0'*64)),('wrong_blob',dict(valid,git_blob='0'*40)),('zero_samples',dict(valid,samples=0)),('bool_samples',dict(valid,samples=True)),('float_rate',dict(valid,sample_rate=22050.0)),('bool_channels',dict(valid,channels=True)),('missing_field',{k:v for k,v in valid.items() if k!='status'}),('false_rights',dict(valid,rights='PUBLIC_AUTHORIZED')),('fake_review',dict(valid,phonetic_review='PASS'))]
   for name,report in forged:
    supplied={z['id']:report}
    ck('R2.resource.'+z['id']+'.'+name,dict(request=x,untrusted_report=supplied),'HOLD_MEDIA',resource(im,x,supplied))
   for name,invalid in [('null',None),('list',[]),('relative',Path('.')),('repo_directory',ROOT),('string_path',str(directory))]:
    ck('R2.resource.'+z['id']+'.'+name,dict(request=x,input_kind=name),'HOLD_MEDIA',resource(im,x,invalid))
   with tempfile.TemporaryDirectory() as t:
    d=Path(t);p=d/z['file']
    ck('R2.resource.'+z['id']+'.missing_file',x,'HOLD_MEDIA',resource(im,x,d))
    p.write_bytes((directory/other['file']).read_bytes())
    ck('R2.resource.'+z['id']+'.wrong_resource_bytes',x,'HOLD_MEDIA',resource(im,x,d))
    p.write_bytes(b'bad')
    ck('R2.resource.'+z['id']+'.bad_bytes',x,'HOLD_MEDIA',resource(im,x,d))
    p.unlink();p.symlink_to(directory/z['file'])
    ck('R2.resource.'+z['id']+'.file_symlink',x,'HOLD_MEDIA',resource(im,x,d))
    p.unlink();os.mkfifo(p)
    ck('R2.resource.'+z['id']+'.fifo',x,'HOLD_MEDIA',resource(im,x,d))
    p.unlink();p.mkdir()
    ck('R2.resource.'+z['id']+'.directory_as_file',x,'HOLD_MEDIA',resource(im,x,d))
    p.rmdir();p.write_bytes((directory/z['file']).read_bytes())
    ck('R2.resource.'+z['id']+'.actual_verified_bytes',x,'HOLD_RIGHTS_AND_PHONETIC_REVIEW',resource(im,x,d))
    p.write_bytes(b'changed')
    ck('R2.resource.'+z['id']+'.changed_after_decode',x,'HOLD_MEDIA',resource(im,x,d))
   with tempfile.TemporaryDirectory() as t:
    q=Path(t)/'link';q.symlink_to(directory,target_is_directory=True)
    ck('R2.resource.'+z['id']+'.directory_symlink',x,'HOLD_MEDIA',resource(im,x,q))
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and all(not v[2] for v in c.execute('PRAGMA database_list')) for c in im.connections.values()))
  report=dict(status='AUTHOR_PARTIAL_RESOURCE_AND_TASK_FIXTURE_NOT_FULL_CQ_LC',resource_sha256=RESOURCE_PIN,grant_sha256=GRANT_PIN,source_shopping_results_sha256=SHOP_PIN,source_registered_head=assembly['registration_head'],source_review_comment=G['review_comment'],current_bindings=bindings,media=media,cases=cases,case_count=len(cases),actual_authority='UNBOUND',audio_instruction='HOLD',full_CQ_LC='NOT_RUN',packages=len(im.connections),persistent_sqlite=False)
 finally:im.close()
 (HERE/'results.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('RESOURCE_AUTHORITY',len(cases),'decoded',len(media),'packages',report['packages'])
if __name__=='__main__':main()
