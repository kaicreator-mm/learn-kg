"""Inputs only, no expected outcomes or target implementation."""
import json,hashlib,copy
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
p=load(H/'preflight.json');cases=[]
def add(group,id,x):
 cases.append(dict(group=group,id=id,input=x,input_sha256=dig(x)))
def mut(x,**kw):return dict(copy.deepcopy(x),**kw)
for i,r in enumerate(p['pairs']):
 x=dict(route='REFERENCE',request=r['request'],policy_manifest_sha256=p['manifest']['sha256'],consumer_sha256=r['consumer_sha256'],consumer_manifest_sha256=r['consumer_manifest_sha256'],purpose='RESEARCH_REFERENCE')
 add('D1','pair:'+str(i),x)
x=cases[0]['input'];q=x['request']
for k,v in [('purpose','ACTIVE_PREMISE'),('purpose','RELEASE'),('policy_manifest_sha256','0'*64),('consumer_sha256','0'*64),('consumer_manifest_sha256','0'*64),('route','RAW_SQL'),('route','LINEAGE'),('purpose',None),('purpose',True)]:
 add('D1','request:'+k+':'+str(v),mut(x,**{k:v}))
for k,v in [('mode','APPROVED'),('record_sha256','0'*64),('manifest_sha256','0'*64),('conditions',[]),('negative_boundary','OTHER'),('consumer',mut(q['consumer'],version='STALE')),('ref',mut(q['ref'],version='STALE')),('operation','ACTIVE_PREMISE')]:
 add('D1','nested:'+k,mut(x,request=mut(q,**{k:v})))
add('D1','request:extra',mut(x,approved=True))
add('D1','request:null',None)
m=load(D/'g03-r05-admission/admission-manifest.json');e=m['excluded'][0]
z=next(v for v in load(D/'g03-scope-adjudication/adjudication-input.json')['claim_rows'] if v['ref']==e['ref'])
rq=mut(q,ref=e['ref'],record_sha256=e['canonical_sha256'],manifest_sha256=next(v['manifest_sha256'] for v in m['package_pins'] if v['package']==[e['ref']['package_id'],e['ref']['version']]),conditions=z['conditions'],negative_boundary=z['negative_boundary'])
add('D1','excluded:actual',mut(x,request=rq))
for name,r in sorted(p['metadata_routes'].items()):
 for j,e in enumerate(p['metadata_edges']):
  x=dict(route='METADATA',policy_manifest_sha256=p['manifest']['sha256'],role_policy_sha256=p['role_policy']['sha256'],prior_route=name,input_sha256=r['input_sha256'],semantic_output_sha256=r['semantic_output_sha256'],edge=e,purpose='METADATA_ONLY')
  add('D1','metadata:'+name+':'+str(j),x)
  if name=='W1.goal.positive':
   for v in ('NORMATIVE_LEVEL','ACTIVE_PREMISE','RELEASE'):add('D1','metadata:purpose:'+str(j)+':'+v,mut(x,purpose=v))
   add('D1','metadata:stale:'+str(j),mut(x,semantic_output_sha256='0'*64))
   add('D1','metadata:edge:'+str(j),mut(x,edge=mut(e,pointer='/foreign')))
# Exact existing source labelled bytes are not approved; no real listening positive is claimed.
a=load(D/'g03-h01-phonetics/results.json')['acoustic']
audio={k:dict(mp3_sha256=a[k]['mp3_sha256'],pcm_sha256=a[k]['pcm_sha256'],source_label=k,label_status=a[k]['label_authentication'],rights=a[k]['rights']) for k in ('mai3','mai4')}
base=dict(mode='SYNTHETIC_LOCAL',construct='LISTENING_TONE',subject='ZH',actor='SYNTHETIC_LEARNER',session='C1-R06-FIXTURE-01',task='C1-TONE-01',task_version='T1',score_version='S1',clock='FIXTURE_CLOCK',event_id='C1-EVENT-01',resource=audio['mai3'],device='LOCAL_PCM_LOOPBACK',permission='UNBOUND',phonetic_witness='UNBOUND',publication=False,opt_in=True,supervision='STIPULATED',budget=2,assistance=False,response='TONE3',now=100,expiry=200,revoked=False)
add('C1','audio:unbound',base)
for k,v in [('device','LOCAL_UTF8_FILE'),('construct','READING'),('subject','MATH'),('actor','AI_GENERATED'),('opt_in',False),('revoked',True),('now',201),('budget',0),('publication',True),('assistance',None),('response',None),('permission','CALLER_ASSERTED_GRANTED'),('phonetic_witness','CALLER_ASSERTED_VERIFIED')]:
 add('C1','audio:'+k,mut(base,**{k:v}))
add('C1','audio:wrong-hash',mut(base,resource=mut(base['resource'],pcm_sha256='0'*64)))
add('C1','audio:wrong-resource',mut(base,resource=audio['mai4']))
# Transport-only control is synthetic, not an alternate lawful speech positive.
add('C1','transport:fixture',dict(mode='SYNTHETIC_TRANSPORT_ONLY',sample_rate=16000,channels=1,samples=[0,1000,-1000,0],purpose='BYTE_TRANSPORT_ONLY',construct='NONE',publication=False))
add('C1','transport:mislabel',dict(mode='SYNTHETIC_TRANSPORT_ONLY',sample_rate=16000,channels=1,samples=[0,1000,-1000,0],purpose='BYTE_TRANSPORT_ONLY',construct='LISTENING_TONE',publication=False))
assert len({r['id'] for r in cases})==len(cases)
(H/'fixtures.json').write_text(json.dumps(dict(status='INPUTS_ONLY_AWAIT_INDEPENDENT_PRE_EXECUTION_ORACLE',preflight_sha256=sha(H/'preflight.json'),cases=cases,blocked_positive='Actual licensed audio bytes and independent phonetic witness absent; no speech positive input until independently verified and successor fixture sealed',expected_values='NOT_AUTHORED',implementation='NOT_STARTED'),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('INPUTS',len(cases),'D1',sum(x['group']=='D1' for x in cases),'C1',sum(x['group']=='C1' for x in cases))
