"""Append-only exact gate registration after #123. The original 73 receipt base stays immutable."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def pin(p):return dict(path=p.relative_to(R).as_posix(),sha256=sha(p))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def base():
 s=importlib.util.spec_from_file_location('base_controller',D/'g03-registration-activation/controller.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
 a,t,p=c.resolve();return c,a,t,p
def build(receipt):
 c,a,t,p=base();q=load(receipt);need(q['id']==7312770611 and hashlib.sha256(q['body'].encode()).hexdigest()=='36676d52295fb961452a8eae5eabc4bedaf150ede24e6e2ed9232df1a42705d8' and 'CONTROLLER_ADOPTION=AUTHORIZED_EXACT_WITHOUT_ANOTHER_INDEPENDENT_REVIEW' in q['body'],'REVIEW123')
 pre=c.admit(a,t,p,'G03');need(len(pre['checked'])==22,'PREDECESSORS')
 inputs=[]
 for item in pre['checked']:
  k=item['task_id'];x=c.current(t,p,k)
  inputs.append(dict(task_id=k,receipt_id=x['receipt_id'],content_digest=x['content_digest'],version=x.get('version',x['exact_head']),specific_refs=[p[k]]))
 manifest=D/'g03-final-freeze/final-manifest.json';need(sha(manifest)=='64d0fb4ac6134252e1346d57d00c2132bb63068d28dd0e1ea8d972e876e95de6','G03_MANIFEST')
 outputs=[pin(manifest),pin(D/'g03-final-freeze/results.json'),pin(D/'g03-owner-a-process-closure/registration.json'),pin(D/'g03-delivery-route-closure/route-rebind.json'),pin(D/'g03-final-freeze/preimport-result.json')]
 path=R/'evidence/tasks/G03/G03-OWNER-A-FORMAL-01.json'
 rec=dict(task_id='G03',attempt_id='G03-OWNER-A-FORMAL-01',receipt_id='TASK:G03:G03-OWNER-A-FORMAL-01',role='CONTROLLER_REGISTERING_INDEPENDENT_REVIEW',exact_head='876cffefeafc4eeb5059c466a50164370d269d7b',tree='27bc933bb590c52b79037268fe0f2b20b87beeaf',version='876cffefeafc4eeb5059c466a50164370d269d7b',base='f83a3e63e3d5e18b9e738b816458d773ac37b814',state='GATE_ACCEPTED',receipt_type='GATE_ACCEPTED',review=dict(issue=123,comment=7312770611,body_sha256='36676d52295fb961452a8eae5eabc4bedaf150ede24e6e2ed9232df1a42705d8',verdict='ACCEPT_SCOPED_FINAL_OWNER_A_KNOWLEDGE_FREEZE'),owner_scope=7309878492,input=inputs,output=outputs,content_digest=dig(dict(input=inputs,output=outputs)),original_p1='CLOSED_SCOPED_4_OF_4',p2='DISPOSED_EXCLUDED_INFERENCE_LINEAGE_ONLY',scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',full_cq='0/26',full_lc='0/12',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS')
 save(path,rec)
 active=dict(status='ACTIVE_GATE_SUCCESSOR_REGISTRATION',base_registration=pin(D/'active-registration.json'),base_dag=a['authoritative_dag'],controller=pin(H/'register.py'),gate_receipts={'G03':pin(path)},formal='74/78',next='G04',future_gates=['G04','V02','G05','REL01'],product_runtime='NOT_ACTIVATED',release='HOLD',precedence='Original active-registration.json remains exact historical 73-receipt module base; this gate-successor overlay is authoritative for current final gates. No fallback to historic gate state.')
 save(D/'active-gate-registration.json',active)
def resolve():
 c,a,t,p=base();g=load(D/'active-gate-registration.json')
 need(g['status']=='ACTIVE_GATE_SUCCESSOR_REGISTRATION' and g['base_registration']==pin(D/'active-registration.json') and g['base_dag']==a['authoritative_dag'] and g['controller']==pin(H/'register.py'),'OVERLAY')
 for k,pp in g['gate_receipts'].items():
  need(k in ('G03',),'UNEXPECTED_GATE');x=c.read_pin(pp);need(x['task_id']==k and x['state']==x['receipt_type']=='GATE_ACCEPTED' and x['review']['comment']==7312770611 and x['exact_head']=='876cffefeafc4eeb5059c466a50164370d269d7b' and x['tree']=='27bc933bb590c52b79037268fe0f2b20b87beeaf','GATE_RECEIPT')
  need(x['content_digest']==dig(dict(input=x['input'],output=x['output'])),'GATE_DIGEST')
  for o in x['output']:need(pin(R/o['path'])==o,'OUTPUT_PIN')
  for i in x['input']:
   k2=i['task_id'];r=c.current(t,p,k2);need(i['receipt_id']==r['receipt_id'] and i['content_digest']==r['content_digest'] and i['version']==r.get('version',r['exact_head']) and i['specific_refs']==[p[k2]],'INPUT_TUPLE')
  t[k]=dict(t[k],status='GATE_ACCEPTED',current_receipt=pp['path']);p[k]=pp;c.admit(a,t,p,k)
 need(len(p)==74 and g['formal']=='74/78','COUNT')
 return c,a,t,p,g
def main():
 p=argparse.ArgumentParser();p.add_argument('--register',type=Path);p.add_argument('--task',default='G04');args=p.parse_args()
 if args.register:build(args.register)
 c,a,t,p,g=resolve();res=c.admit(a,t,p,args.task);print(json.dumps(dict(formal=g['formal'],admission=res,gate_receipts=g['gate_receipts']),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
