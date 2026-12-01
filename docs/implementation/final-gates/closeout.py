"""Adopt exact G05 and validate final gate successor receipts. No public distribution."""
import argparse,hashlib,importlib.util,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
s=importlib.util.spec_from_file_location('prior',H/'successor.py');reg=importlib.util.module_from_spec(s);s.loader.exec_module(reg)
sha,load,pin,need,save,dig=reg.sha,reg.load,reg.pin,reg.need,reg.save,reg.dig
ACTIVE=D/'active-gate-registration.json';SNAP=H/'registration-76.json'
REVIEW='8395dffc468268986d28b416e8b4749563c0deb2223fe1093c6c32057723488b'
ARCHIVE='a1a4af105a6634dfbdcb28be5f1be7359eeed11ecd4a5a4e859e4e473c157eeb'
DELIVERY='ab6073229cdd408fafe4d56d32fd969585a54addc7a4794e13d32e7816b7c53f'
def resolve():
 reg.ACTIVE=SNAP
 c,a,t,p,h=reg.resolve()
 g=load(ACTIVE);need(g['controller']==pin(H/'closeout.py') and g['pre_g05_snapshot']==pin(SNAP) and sha(SNAP)=='2653fea8eb74765dd227a6796aa33cd23a925a6c930c58927e4ad9baddc6e20a','SNAPSHOT')
 need(g['base_registration']==h['base_registration'] and g['base_dag']==h['base_dag'] and all(g['gate_receipts'][k]==v for k,v in h['gate_receipts'].items()),'BASE')
 n=len(g['gate_receipts']);need(n in (4,5) and set(g['gate_receipts'])==set(['G03','G04','V02','G05','REL01'][:n]),'ORDER')
 for k in ['G05','REL01'][:n-3]:
  pp=g['gate_receipts'][k];x=c.read_pin(pp);typ=t[k]['output_receipt'];need(x['task_id']==k and x['state']==x['receipt_type']==typ and x['scope']=='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING','RECEIPT')
  need(x['content_digest']==dig(dict(input=x['input'],output=x['output'])),'DIGEST')
  for o in x['output']:need(pin(R/o['path'])==o,'OUTPUT')
  ad=c.admit(a,t,p,k);need(x['input']==reg.inputs(c,t,p,ad),'INPUT')
  if k=='G05':need(x['review']['comment']==7315016803 and x['review']['body_sha256']==REVIEW and x['exact_head']=='60679a0f43b5faf6658b08e70bd5196051124068' and x['tree']=='bd5230f3ae96995123514838155918ae0eaed6fa' and x['archive_sha256']==ARCHIVE and sha(H/'v02-delivery.json')==DELIVERY,'G05')
  else:need(x['release_scope']=='OWNER_LOCAL_ONLY' and x['archive_sha256']==ARCHIVE and x['public_release']=='NOT_GRANTED','RELEASE_SCOPE')
  t[k]=dict(t[k],status=typ,current_receipt=pp['path']);p[k]=pp;c.admit(a,t,p,k)
 future=['G03','G04','V02','G05','REL01'][n:];need(len(p)==73+n and g['formal']==str(len(p))+'/78' and g['future_gates']==future and g['next']==(future[0] if future else None),'PROGRESS')
 return c,a,t,p,g
def register(review):
 c,a,t,p,g=reg.resolve();need(g['formal']=='76/78' and sha(ACTIVE)=='2653fea8eb74765dd227a6796aa33cd23a925a6c930c58927e4ad9baddc6e20a','BASE76')
 q=load(review);need(q['id']==7315016803 and hashlib.sha256(q['body'].encode()).hexdigest()==REVIEW and 'VERDICT=ACCEPT_SCOPED_FINAL_OWNER_A_G05_LOCAL_DELIVERY' in q['body'] and 'CONTROLLER_ADOPTION=AUTHORIZED_EXACT_WITHOUT_ADDITIONAL_INDEPENDENT_REVIEW' in q['body'],'REVIEW125')
 need(sha(H/'v02-delivery.json')==DELIVERY and load(H/'v02-delivery.json')['archive_sha256']==ARCHIVE,'DELIVERY')
 ad=c.admit(a,t,p,'G05');ins=reg.inputs(c,t,p,ad);need(len(ins)==1 and ins[0]['specific_refs'][0]['sha256']=='f77b7b0bf1165b2c8ccfa9125581e4f52dee8098b92df0b03c63fdd4b2195c65','V02')
 shutil.copyfile(ACTIVE,SNAP);outs=[pin(H/'v02-delivery.json'),pin(H/'g04-contract.json'),pin(H/'preflight-results.json'),pin(SNAP)]
 receipt=R/'evidence/tasks/G05/G05-OWNER-A-FORMAL-01.json'
 save(receipt,dict(task_id='G05',attempt_id='G05-OWNER-A-FORMAL-01',receipt_id='TASK:G05:G05-OWNER-A-FORMAL-01',role='CONTROLLER_REGISTERING_INDEPENDENT_REVIEW',exact_head='60679a0f43b5faf6658b08e70bd5196051124068',tree='bd5230f3ae96995123514838155918ae0eaed6fa',version='60679a0f43b5faf6658b08e70bd5196051124068',state='GATE_ACCEPTED',receipt_type='GATE_ACCEPTED',review=dict(issue=125,comment=7315016803,body_sha256=REVIEW,verdict='ACCEPT_SCOPED_FINAL_OWNER_A_G05_LOCAL_DELIVERY'),owner_scope=7309878492,input=ins,output=outs,content_digest=dig(dict(input=ins,output=outs)),archive_sha256=ARCHIVE,scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',full_cq='0/26',full_lc='0/12',original_p1='CLOSED_SCOPED_4_OF_4',human_witness='DEFERRED_DOWNSTREAM_NOT_PASS',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED'))
 g['gate_receipts']['G05']=pin(receipt);g.update(controller=pin(H/'closeout.py'),pre_g05_snapshot=pin(SNAP),formal='77/78',next='REL01',future_gates=['REL01']);save(ACTIVE,g)
def main():
 p=argparse.ArgumentParser();p.add_argument('--register-g05',type=Path);args=p.parse_args()
 if args.register_g05:register(args.register_g05)
 c,a,t,p,g=resolve();ad=c.admit(a,t,p,'REL01');print(json.dumps(dict(formal=g['formal'],admission=ad,gate_receipts=g['gate_receipts']),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
