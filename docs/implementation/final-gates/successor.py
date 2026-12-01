"""Register only exact approved final gates and actual V02 receipt; preserve the pre-G04 snapshot."""
import argparse,hashlib,importlib.util,json,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
s=importlib.util.spec_from_file_location('historical_register',H/'register.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
sha,load,dig,pin,need,save=old.sha,old.load,old.dig,old.pin,old.need,old.save
ACTIVE=D/'active-gate-registration.json'
SNAP=H/'registration-74.json'
G03='8c11e06871efef5045ef81b5279295f89b167cb0c93ed6b29348ce979c358cc4'
G04_CONTRACT='38c4370be2fc2a684a9c963fae6d844fbea849f9c5c36aff0834df4db87be563'
PREFLIGHT='6587a506bd2f36a26577ed0b66466124b421231584ac30dfaee5b6dd2ce92eab'
REVIEW='49f7997f71d4e8eb6e875d118e5ef1618ed34947140e21f1834b1974bae34323'
def inputs(c,t,p,ad):
 result=[]
 for z in ad['checked']:
  k=z['task_id'];x=c.current(t,p,k);result.append(dict(task_id=k,receipt_id=x['receipt_id'],content_digest=x['content_digest'],version=x.get('version',x['exact_head']),specific_refs=[p[k]]))
 return result
def resolve():
 c,a,t,p=old.base();g=load(ACTIVE)
 need(g['status']=='ACTIVE_GATE_SUCCESSOR_REGISTRATION' and g['base_registration']==pin(D/'active-registration.json') and g['base_dag']==a['authoritative_dag'] and g['controller']==pin(H/'successor.py'),'OVERLAY')
 need(pin(SNAP)==g['pre_g04_snapshot'] and sha(SNAP)=='f6ef5348b6d193c54428626e27c97476f95f4d9019efd5344ac1277074bb8ad3','SNAPSHOT')
 gates=g['gate_receipts'];order=['G03','G04','V02'];n=len(gates);need(2<=n<=3 and set(gates)==set(order[:n]),'ORDER')
 for k in order[:n]:
  pp=gates[k];x=c.read_pin(pp);typ=t[k]['output_receipt'];need(x['task_id']==k and x['state']==x['receipt_type']==typ,'RECEIPT')
  need(x['content_digest']==dig(dict(input=x['input'],output=x['output'])),'DIGEST')
  for o in x['output']:need(pin(R/o['path'])==o,'OUTPUT')
  ad=c.admit(a,t,p,k);need(x['input']==inputs(c,t,p,ad),'INPUT')
  if k=='G03':need(pp['sha256']==G03 and x['review']['comment']==7312770611,'G03')
  elif k=='G04':need(x['review']['comment']==7313644085 and x['review']['body_sha256']==REVIEW and x['exact_head']=='34bdbc0b2c9e8bf4472bb1985a76d8321143a44f' and x['tree']=='95e87a7661caf5b937a7891f09dd57bee59b0327' and sha(H/'g04-contract.json')==G04_CONTRACT,'G04')
  else:
   need(x['scope']=='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING' and x['validation']['actual_final_archive_sha256']==load(H/'v02-delivery.json')['archive_sha256'] and x['validation']['inherited_preflight_sha256']==PREFLIGHT,'V02')
  t[k]=dict(t[k],status=typ,current_receipt=pp['path']);p[k]=pp;c.admit(a,t,p,k)
 need(len(p)==73+n and g['formal']==str(len(p))+'/78' and g['future_gates']==['G03','G04','V02','G05','REL01'][n:] and g['next']==g['future_gates'][0],'PROGRESS')
 return c,a,t,p,g
def register_g04(review):
 c,a,t,p=old.resolve()[:4]
 q=load(review);need(q['id']==7313644085 and hashlib.sha256(q['body'].encode()).hexdigest()==REVIEW and 'VERDICT=ACCEPT_SCOPED_FINAL_OWNER_A_G04_DATA_CONTRACT_FREEZE' in q['body'] and 'CONTROLLER_ADOPTION=AUTHORIZED_EXACT_WITHOUT_ADDITIONAL_INDEPENDENT_REVIEW' in q['body'],'REVIEW124')
 need(sha(H/'g04-contract.json')==G04_CONTRACT and sha(H/'preflight-results.json')==PREFLIGHT,'CONTRACTS')
 g=load(ACTIVE);need(g['formal']=='74/78' and sha(ACTIVE)=='f6ef5348b6d193c54428626e27c97476f95f4d9019efd5344ac1277074bb8ad3','PREVIOUS')
 ad=c.admit(a,t,p,'G04');ins=inputs(c,t,p,ad);contract=load(H/'g04-contract.json')
 need([(x['task_id'],x['receipt_id'],x['content_digest'],x['version'],x['specific_refs'][0]) for x in ins]==[(x['task_id'],x['receipt_id'],x['content_digest'],x['version'],x['pin']) for x in contract['input']],'CURRENT_CONTRACT_INPUT')
 shutil.copyfile(ACTIVE,SNAP);outs=[pin(H/'g04-contract.json'),pin(H/'preflight-results.json'),pin(SNAP)]
 receipt=R/'evidence/tasks/G04/G04-OWNER-A-FORMAL-01.json'
 save(receipt,dict(task_id='G04',attempt_id='G04-OWNER-A-FORMAL-01',receipt_id='TASK:G04:G04-OWNER-A-FORMAL-01',role='CONTROLLER_REGISTERING_INDEPENDENT_REVIEW',exact_head='34bdbc0b2c9e8bf4472bb1985a76d8321143a44f',tree='95e87a7661caf5b937a7891f09dd57bee59b0327',version='34bdbc0b2c9e8bf4472bb1985a76d8321143a44f',state='GATE_ACCEPTED',receipt_type='GATE_ACCEPTED',review=dict(issue=124,comment=7313644085,body_sha256=REVIEW,verdict='ACCEPT_SCOPED_FINAL_OWNER_A_G04_DATA_CONTRACT_FREEZE'),owner_scope=7309878492,input=ins,output=outs,content_digest=dig(dict(input=ins,output=outs)),scope='OWNER_A_LOCAL_REFERENCE_AND_FINITE_ENGINEERING',rights='LOCAL_ONLY_PUBLIC_RELEASE_NOT_GRANTED',full_cq='0/26',full_lc='0/12'))
 g['gate_receipts']['G04']=pin(receipt);g.update(controller=pin(H/'successor.py'),pre_g04_snapshot=pin(SNAP),formal='75/78',next='V02',future_gates=['V02','G05','REL01'])
 save(ACTIVE,g)
def main():
 p=argparse.ArgumentParser();p.add_argument('--register-g04',type=Path);p.add_argument('--task',default='V02');args=p.parse_args()
 if args.register_g04:register_g04(args.register_g04)
 c,a,t,p,g=resolve();ad=c.admit(a,t,p,args.task);print(json.dumps(dict(formal=g['formal'],admission=ad,gate_receipts=g['gate_receipts']),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
