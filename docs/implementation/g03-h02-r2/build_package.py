"""Separate candidate source and method package, no registered owner changes."""
import json,hashlib,sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
spec=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
b.V='0.1.0-g03-h02-r2-candidate-1'
K='chinese';E=b.E;V=b.V;b.rows={K:{},E:{}}
load=b.load;sha=b.sha;canon=b.canon;dig=b.dig;save=b.save;rel=b.rel;pr=b.pr;add=b.add;ref=b.ref
rp=H/'results.json';dp=H/'design.json';req=ROOT/'docs/drafts/s01/H02-requirements.json'
r=load(rp);sources={}
for i,z in enumerate(r['sources']):
 sources[z['id']]=add(E,'EVIDENCE','Source','G03.H02.R16.'+z['id'],[pr(rp,'/sources/'+str(i),'ACTUAL_PINNED_SOURCE_BODY')],['Exact versioned source sample only.'],'No publication permission inferred; no learner diagnosis.',title=z['id'],identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights=z['rights'])
coverage=[]
for i,z in enumerate(load(dp)):
 q=z['rq'];ix,t=next((j,t) for j,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.R16.C01';cr=ref(K,'H02','Claim',cid)
 pp=[pr(dp,'/'+str(i),'ORIGINAL_FINITE_METHOD_DESIGN'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Fixed synthetic original method, no actual learner or empirical effect.',z['residual']];neg=z['negative']
 topic=add(K,'H02','Topic',tid,[pp[1]],cond,t['negative_boundary'],label=t['label'],depth=3,parent_ref=None)
 add(K,'H02','Requirement',q,[pp[1]],cond,t['negative_boundary'],topic_ref=topic,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 locators=[]
 for source in z['sources']:
  locators.append(add(K,'H02','Locator',cid+'.LOC.'+source,pp,cond,neg,source_ref=sources[source],location='Exact reviewed prior source or new fixed Make Me a Hanzi source/line evidence in results.json.',attribution='RECORDED_NOT_REVERIFIED',verification='Author checked exact source anchors; independent scope pending.'))
 def relation(id,typ,fr):
  add(K,'H02','Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 for j,locator in enumerate(locators):relation(cid+'.EVIDENCE.'+str(j),'evidence_for',locator)
 cs=[];vs=[]
 for view in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'):
  j,c=next((j,c) for j,c in enumerate(r['cases']) if c['rq']==q and c['view']==view);assert c['passed'] and dig(c['input'])==c['input_sha256']
  ci=cid+'.'+view;prov=pp+[pr(rp,'/cases/'+str(j),c['evidence'])]
  if c['evidence']=='PRIOR_EXACT_ACCEPTED_VIEW_REUSED':
   old=c['prior_case'];oldpath=ROOT/old['path'];assert sha(oldpath)==old['sha256']
   prev=load(oldpath)['cases'][int(old['pointer'].split('/')[-1])];assert dig(prev)==old['case_sha256']
   prov.append(pr(oldpath,old['pointer'],'PRIOR_EXACT_ACCEPTED_VIEW_REUSED'))
  vr=ref(K,'H02','Validation',ci+'.VALIDATION')
  cc=add(K,'H02','Case',ci,prov,cond,neg,target_refs=[cr],view=view,input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);relation(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,'H02','Validation',ci+'.VALIDATION',prov,cond,neg,target_refs=[cr],case_refs=[cc],method='Prior exact accepted view replay evidence reused; no new execution claimed.' if c['evidence']=='PRIOR_EXACT_ACCEPTED_VIEW_REUSED' else 'New author finite source or synthetic check; no independent seal or learner observation.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
 add(K,'H02','Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=locators,case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=z['residual']))
manifests={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-h02-r2-'+k);d.mkdir(exist_ok=True)
 p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 mf=d/(k+'.manifest.json');save(mf,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H02'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(manifests[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));manifests[k]=mf
cat={(k,V):ManifestPin(rel(p),sha(p)) for k,p in manifests.items()};im=Importer(ROOT,mode='research',catalog=cat)
try:
 result=im.run((K,V));assert all(cc.execute('PRAGMA query_only').fetchone()==(1,) and all(not x[2] for x in cc.execute('PRAGMA database_list')) for cc in im.connections.values())
finally:im.close()
ts={t['id']:t for t in load(D/'task-dag.json')['tasks']}
def rpin(t):
 p=ROOT/ts[t]['current_receipt'];return dict(task=t,path=rel(p),sha256=sha(p),content_digest=load(p)['content_digest'])
direct=[x['id'] for x in ts.values() if 'H02' in x['depends_on'] and x.get('current_receipt')]
seen=set(direct);front=list(direct)
while front:
 x=front.pop()
 for t in ts.values():
  if x in t['depends_on'] and t.get('current_receipt') and t['id'] not in seen:seen.add(t['id']);front.append(t['id'])
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in manifests.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),view_cases=len(coverage)*4,new_author_checks=sum(c['evidence']=='NEW_AUTHOR_EXECUTION' for c in r['cases']),reused_accepted_views=sum(c['evidence']=='PRIOR_EXACT_ACCEPTED_VIEW_REUSED' for c in r['cases']),independent_full=0),impact=dict(current=rpin('H02'),direct_consumers=[rpin(t) for t in sorted(direct)],transitive=sorted(seen),rebind='NOT_PERFORMED')))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']),'IMPACT',len(direct),len(seen))
