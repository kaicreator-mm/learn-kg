"""Author regression probes for exact #70 residuals, separate from unchanged sealed matrix."""
import importlib.util,json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;ROOT=H.parents[2];sys.path.insert(0,str(ROOT))
from tools.knowledge_import.restricted_admission import RestrictedAdmission,canonical,sha
from tools.knowledge_import.candidate_admission import CandidateAdmission,strict_json
from tools.knowledge_import.candidate_audio import AudioCandidate
def load(p):return json.loads(Path(p).read_text())
S=Path(sys.argv[1]);p=S/'D1-inputs.json';assert sha(p)=='71280c9ff178fcdf67958ada236633402b7ca79181a5e70b151e1aa12bf24ebc'
a=load(p)['cases'];e=load(S/'D1-expected.json')['cases']
assert sha(S/'D1-expected.json')=='7e5df74ff0e3e3c43e9db84ce510a884b1320b3590a5f8890ee4d14fdfdf98eb'
refcase=next((x,y) for x,y in zip(a,e,strict=True) if y['expected']['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY')
metacase=next((x,y) for x,y in zip(a,e,strict=True) if y['expected']['status']=='RESTRICTED_METADATA_ROLE_ONLY')
out=[]
def check(i,actual,expected):
 assert canonical(actual)==canonical(expected),(i,actual,expected)
 out.append(dict(id=i,actual=actual,expected=expected))
def deny(i,c,x,status):
 v=c.lookup(x);check(i,[v['status'],v['payload'],v['active_premise_approval'],v['release_approval']],[status,None,'NOT_GRANTED','NOT_GRANTED'])
def positive(i,c,pair):check(i,c.lookup(pair[0]['input']),pair[1]['expected'])
sp=importlib.util.spec_from_file_location('dur_delta',D/'v01-durable-cq/run.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);im=m.imp()
try:
 shop=('chinese','0.1.0-shopping-candidate-1');im._load(shop,set());im._materialize(shop,im._validate_refs(shop))
 mp=D/'g03-r05-admission/admission-manifest.json';b=mp.read_bytes();h=sha(mp)
 g=RestrictedAdmission(im,D/'g03-scope-adjudication/adjudication-input.json',D/'g03-r01-r05-source-rebuild/results.json')
 role=(D/'g03-r05-r2/source-role-policy.json').read_bytes()
 c=CandidateAdmission(g,role)
 check('unbound-upstream-bind',c.bind_manifest(b,h),'HOLD_MANIFEST_PIN_OR_POLICY')
 for name,pair in [('ref',refcase),('meta',metacase)]:deny('unbound:'+name,c,pair[0]['input'],'HOLD_MANIFEST_UNBOUND')
 check('bind-upstream',g.bind_manifest(mp,h),'BOUND_RESTRICTED_RESEARCH_ONLY')
 check('wrapper-bind',c.bind_manifest(b,h),'BOUND_RESTRICTED_RESEARCH_ONLY')
 positive('bound-ref',c,refcase);positive('bound-meta',c,metacase)
 check('invalidate-upstream',g.bind_manifest(mp,'0'*64),'HOLD_MANIFEST_PIN_OR_POLICY')
 # Test metadata first, so the reference route cannot mask a metadata-only failure.
 deny('invalidate-meta',c,metacase[0]['input'],'HOLD_MANIFEST_UNBOUND')
 deny('invalidate-ref',c,refcase[0]['input'],'HOLD_MANIFEST_UNBOUND')
 check('rebind-wrapper-while-upstream-invalid',c.bind_manifest(b,h),'HOLD_MANIFEST_PIN_OR_POLICY')
 check('restore-upstream',g.bind_manifest(mp,h),'BOUND_RESTRICTED_RESEARCH_ONLY')
 deny('restore-only-upstream-meta',c,metacase[0]['input'],'HOLD_MANIFEST_UNBOUND')
 deny('restore-only-upstream-ref',c,refcase[0]['input'],'HOLD_MANIFEST_UNBOUND')
 check('restore-wrapper',c.bind_manifest(b,h),'BOUND_RESTRICTED_RESEARCH_ONLY')
 positive('restored-meta',c,metacase);positive('restored-ref',c,refcase)
 # New independent author overflow checks: positive/negative, nested list/object, and bytes.
 wires=['{"route":1e999}','{"route":-1e999}','{"route":"REFERENCE","request":{"nested":[1e999]}}','{"route":"METADATA","edge":{"nested":-1e999}}','[1e999]','1e999','{"x":NaN}','{"x":Infinity}','{"x":-Infinity}','{"x":1,"x":2}']
 ac=load(D/'g03-h01-phonetics/results.json')['acoustic']['mai3']
 resource=dict(mp3_sha256=ac['mp3_sha256'],pcm_sha256=ac['pcm_sha256'],source_label='mai3',label_status=ac['label_authentication'],rights=ac['rights'])
 seen=[];audio=AudioCandidate(resource,lambda b:seen.append(b) or b)
 for j,w in enumerate(wires):
  for encoding,v in [('str',w),('bytes',w.encode())]:
   try:strict_json(v)
   except ValueError:check(f'decoder:{j}:{encoding}','HOLD_REQUEST','HOLD_REQUEST')
   else:raise AssertionError(w)
   deny(f'D1-wire:{j}:{encoding}',c,v,'HOLD_REQUEST')
   y=audio.evaluate(v);check(f'C1-wire:{j}:{encoding}',[y['status'],y['projection'],y['score'],y['effects']['speech_device_writes'],y['effects']['transport_bytes']],['HOLD_REQUEST',None,None,0,0])
 assert not seen
 for w,v in [('1e2',100.0),('-1e-3',-.001),('{"x":[1,2.5]}',{'x':[1,2.5]})]:check('finite:'+w,strict_json(w),v)
finally:im.close()
(H/'delta-results.json').write_text(json.dumps(dict(status='AUTHOR_DELTA_ONLY_PENDING_INDEPENDENT_REVIEW',cases=out,count=len(out),seal_unchanged=True),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('DELTA',len(out),flush=True)
