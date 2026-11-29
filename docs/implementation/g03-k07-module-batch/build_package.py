"""Canonical K07 module candidate; no current owner replacements."""
import sys,json,hashlib,collections
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
def load(p):return json.loads(p.read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix()
V='0.1.0-g03-k07-module-candidate-1';K='learning-core';O='K07';E='evidence'
rows={K:{},E:{}}
def ref(k,o,kind,id):return dict(package_id=k,version=V,owner=o,kind=kind,stable_id=id)
def pr(p,ptr,s):return dict(source_path=rel(p),source_sha256=sha(p),json_pointer=ptr,source_status=s)
def add(k,o,kind,id,provenance,conditions,negative,**kw):
 assert id not in rows[k];rows[k][id]=dict(kind=kind,stable_id=id,owner=o,status='CANDIDATE',conditions=conditions,negative_boundary=negative,provenance=provenance,**kw);return ref(k,o,kind,id)
def main():
 dp=H/'design.json';rp=H/'results.json';rq=ROOT/'docs/drafts/s01/K07-requirements.json';design=load(dp);res=load(rp);reqs=load(rq)['records'];req={x['requirement_id']:(i,x) for i,x in enumerate(reqs)}
 assert len(design)==16 and len({z['rq'] for z in design})==16
 sources=[]
 for i,s in enumerate(res['sources']):
  sources.append(add(E,'EVIDENCE','Source','G03.K07.SOURCE.'+str(i),[pr(rp,'/sources/'+str(i),'ACTUAL_PINNED_GUIDANCE')],['CMU Eberly Center actual guidance page body.'],'Not an experimental evaluation of our methods.',title='CMU Eberly Center '+s['id'],identifier=s['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(s),recorded_locator=s['url'],recorded_rights='Publication rights not inferred.'))
 coverage=[]
 for i,z in enumerate(design):
  q=z['rq'];j,t=req[q];tid=t['d3_id'];cid=tid+'.R12.C01';cr=ref(K,O,'Claim',cid)
  p=[pr(dp,'/'+str(i),'ORIGINAL_FINITE_CURRICULUM_DESIGN'),pr(rq,'/records/'+str(j),'EXACT_ORIGINAL_REQUIREMENT')]
  cond=['Fixed finite curriculum method; synthetic examples only.',z['residual']]
  neg=z['negative']
  tr=add(K,O,'Topic',tid,[p[1]],cond,t['negative_boundary'],label=t['label'],depth=3,parent_ref=None)
  qr=add(K,O,'Requirement',q,[p[1]],cond,t['negative_boundary'],topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='AUTHOR_PROPOSED_FULL_FINITE_PENDING_REVIEW' if z['complete'] else 'PARTIAL_CANDIDATE_HOLD_REMAINING')
  cases=[];vals=[];locs=[]
  if z['method'] in ('goal','level','map','hierarchy'):
   n=0 if z['method']=='map' else 1
   lr=add(K,O,'Locator',cid+'.GUIDANCE',[pr(rp,'/sources/'+str(n),'ACTUAL_GUIDANCE_LIMITED_TO_ALIGNMENT_OR_COMPONENT_SKILLS')],cond,neg,source_ref=sources[n],location='Official guidance on objective/assessment alignment or measurable component skills; not support for exact original scoring or effectiveness.',attribution='RECORDED_NOT_REVERIFIED',verification='Author checked actual body and anchors; independent source scope pending.')
   locs.append(lr)
   add(K,O,'Relation',cid+'.GUIDANCE.EVIDENCE',p,cond,neg,relation_type='evidence_for',from_ref=lr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
  check={c['view']:(a,c) for a,c in enumerate(res['cases']) if c['rq']==q}
  for view in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'):
   caseid=cid+'.'+view;vr=None
   if z['complete']:
    n,c=check[view];assert c['passed'] and c['input_sha256']==dig(c['input'])
    pp=p+[pr(rp,'/cases/'+str(n),'ACTUAL_AUTHOR_FIXTURE_CHECK')]
    inp=canon(c['input']);expected=canon(c['author_expected']);vr=ref(K,O,'Validation',caseid+'.VALIDATION')
   else:
    pp=p;inp=dict(FORWARD=z['example'],REVERSE='给定实际目标/观察，反查该规则可用条件与证据缺口：'+z['statement'],INTERVENTION='改变任务或支持条件后重新评估：'+z['residual'],COUNTEREXAMPLE=z['negative'])[view]
    expected='Design only: '+z['negative']
   case=add(K,O,'Case',caseid,pp,cond,neg,target_refs=[cr],view=view,input_spec=inp,expected_spec=expected,oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY' if z['complete'] else 'NOT_RUN')
   cases.append(case)
   add(K,O,'Relation',caseid+'.EXAMPLE',pp,cond,neg,relation_type='example_of',from_ref=case,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
   if z['complete']:
    vals.append(add(K,O,'Validation',caseid+'.VALIDATION',pp,cond,neg,target_refs=[cr],case_refs=[case],method='Exact fixed author synthetic method check',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
  add(K,O,'Claim',cid,p,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locs,case_refs=cases,validation_refs=vals,supersedes_refs=[],refinement_of=None)
  coverage.append(dict(rq=q,claim=cr,original_requirement_sha256=sha(rq),original_requirement= t['research_requirement'],proposed_complete=z['complete'],remaining=z['residual']))
 manifests={}
 for k in (E,K):
  d=ROOT/'knowledge/v0.1.0'/('g03-k07-module-'+k);d.mkdir(exist_ok=True)
  p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in rows[k].values()))
  mf=d/(k+'.manifest.json')
  save(mf,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE' if k==E else O],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(manifests[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(rows[k]))],qualification_receipt_refs=[]))
  manifests[k]=mf
 cat={(k,V):ManifestPin(rel(p),sha(p)) for k,p in manifests.items()}
 im=Importer(ROOT,mode='research',catalog=cat)
 try:
  result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and all(not x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values())
 finally:im.close()
 ts={t['id']:t for t in load(D/'task-dag.json')['tasks']}
 def rpin(t):
  p=ROOT/ts[t]['current_receipt'];r=load(p);return dict(task=t,path=rel(p),sha256=sha(p),content_digest=r['content_digest'])
 direct=[x['id'] for x in ts.values() if O in x['depends_on'] and x.get('current_receipt')]
 seen=set(direct);front=list(direct)
 while front:
  x=front.pop()
  for t in ts.values():
   if x in t['depends_on'] and t.get('current_receipt') and t['id'] not in seen:seen.add(t['id']);front.append(t['id'])
 save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in manifests.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,rows.values())),claims=16,view_cases=64,actual_view_checks=40,proposed_full=10,independent_full=0),impact=dict(current=rpin(O),direct_consumers=[rpin(t) for t in sorted(direct)],transitive=sorted(seen),rebind='NOT_PERFORMED')))
 print('PACKAGE',[(k,len(v)) for k,v in rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']),'DIRECT',len(direct),'TRANSITIVE',len(seen))
if __name__=='__main__':main()
