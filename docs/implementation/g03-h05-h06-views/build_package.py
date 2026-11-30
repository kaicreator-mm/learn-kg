"""Canonical candidate planning evidence, no historic owner replacement or full credit."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent;sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
s=importlib.util.spec_from_file_location('builder',D/'g03-k07-cross-k08/build_package.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
K='chinese';E='evidence';V='0.1.0-g03-h05-h06-views-candidate-1';b.V=V;b.rows={K:{},E:{}}
load,sha,canon,dig,save,rel,pr,add,ref=(getattr(b,x) for x in ('load','sha','canon','dig','save','rel','pr','add','ref'))
rp=H/'results.json';op=H/'h06-role-overlay.json';old=D/'g03-h06-readwrite/results.json';r=load(rp);ov=load(op);oldr=load(old)
sources={}
z=r['source'];sources['H05']=add(E,'EVIDENCE','Source','G03.H05.VIEWS.ACTFL',[pr(rp,'/source','ACTUAL_PINNED_CONTEXT_FRAMEWORK')],['Instructional performance framework, original Chinese dialogue cases separate.'],'No Chinese pragmatic corpus, general intent inference, actual learner or publication permission.',title='ACTFL Performance Descriptors',identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator='Actual HTML block anchors in results.json',recorded_rights=z['rights'])
for i,z in enumerate(oldr['sources']):
 sources[z['id']]=add(E,'EVIDENCE','Source','G03.H06.VIEWS.'+z['id'],[pr(old,'/sources/'+str(i),'PRIOR_EXACT_ACCEPTED_CONTEXTUAL_SOURCE')],['Prior #77 accepted contextual framework only.'],'No empirical diagnostic or intervention effects, official rating or rights.',title=z['id'],identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights=z['rights'])
old_design={z['rq']:z for z in load(D/'g03-h06-readwrite/design.json')}
old_scope={z['rq']:(i,z) for i,z in enumerate(ov['rows'])}
coverage=[]
for i,z in enumerate(r['design']):
 q=z['id'];o=q[:3];req=ROOT/'docs/drafts/s01'/f'{o}-requirements.json';ix,t=next((j,t) for j,t in enumerate(load(req)['records']) if t['requirement_id']==q)
 tid=t['d3_id'];cid=tid+'.VIEWS.C01';cr=ref(K,o,'Claim',cid)
 pp=[pr(rp,'/design/'+str(i),'ORIGINAL_FINITE_EVIDENCE_PLANNING'),pr(req,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
 cond=['Stipulated finite alternatives/conditions; costs synthetic seconds, not measured intervention effect.',z['boundary']];neg=t['negative_boundary']+'；'+z['boundary']
 if o=='H06':
  si,sc=old_scope[q];pp.append(pr(op,'/rows/'+str(si),'EXACT_APPEND_ONLY_HISTORICAL_SCOPE_CORRECTION'))
  statement=sc['effective_statement']+' 对固定观察保留多个候选及区分证据；按目标比较两种有明确前提和预算的取证方案。'
  residual=sc['residual']+'；实际诊断/干预及专业泛化保持HOLD。'
  source=old_design[q]['source']
 else:
  statement='固定合成对话中仅在给定上下文和角色已明示时记录交际功能与响应；对'+z['observed']+'保留候选'+('、'.join(z['hypotheses']))+'，使用后续明示条件区分，不推断真实意图；按目标比较有条件的取证或交际方案。'
  residual='真实普通话会话、关系/场合差异及实际交际效果、文化适切性与一般语用推断尚无验证。'
  source='H05'
 cond.append(residual)
 tr=add(K,o,'Topic',tid,[pp[1]],cond,t['negative_boundary'],label=t['label'],depth=3,parent_ref=None)
 add(K,o,'Requirement',q,[pp[1]],cond,t['negative_boundary'],topic_ref=tr,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='PARTIAL_CANDIDATE_HOLD_REMAINING')
 loc=add(K,o,'Locator',cid+'.LOC',pp,cond,neg,source_ref=sources[source],location='Context-only source anchor in exact prior or current results; planning rules are original finite designs.',attribution='RECORDED_NOT_REVERIFIED',verification='Actual contextual source pin; independent new method review pending.')
 def relation(id,typ,fr):
  add(K,o,'Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
 relation(cid+'.EVIDENCE','evidence_for',loc);cs=[];vs=[]
 for j,c in enumerate(r['cases']):
  if c['rq']!=q:continue
  assert c['passed'] and c['input_sha256']==dig(c['input'])
  ci=cid+'.'+c['id'].split(':')[-1];pv=pp+[pr(rp,'/cases/'+str(j),'ACTUAL_AUTHOR_FINITE_CHECK')];vr=ref(K,o,'Validation',ci+'.VALIDATION')
  cc=add(K,o,'Case',ci,pv,cond,neg,target_refs=[cr],view=c['view'],input_spec=canon(c['input']),expected_spec=canon(c['author_expected']),oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY')
  cs.append(cc);relation(ci+'.EXAMPLE','example_of',cc)
  vs.append(add(K,o,'Validation',ci+'.VALIDATION',pv,cond,neg,target_refs=[cr],case_refs=[cc],method='Finite original candidate filtering and declared conditional strategy comparison; not actual diagnosis, intervention effect or human observation.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(c['input']),result_digest=dig(c['actual']),run_status='BUILDER_RUN'))
 add(K,o,'Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=statement,source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[loc],case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
 coverage.append(dict(rq=q,claim=cr,proposed_full=False,remaining=residual,prior_partial=o=='H06',new_partial_candidate=o=='H05',case_count=len(cs)))
mf={}
for k in (E,K):
 d=ROOT/'knowledge/v0.1.0'/('g03-h05-h06-views-'+k);d.mkdir(exist_ok=True);p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in b.rows[k].values()))
 m=d/(k+'.manifest.json');save(m,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['H05','H06'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(mf[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(b.rows[k]))],qualification_receipt_refs=[]));mf[k]=m
im=Importer(ROOT,mode='research',catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in mf.items()})
try:
 result=im.run((K,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(z[2] for z in c.execute('PRAGMA database_list')) for c in im.connections.values())
finally:im.close()
save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in mf.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,b.rows.values())),claims=len(coverage),new_author_checks=len(r['cases']),old_H06_partial=9,new_H05_partial_candidate=5,independent_full=0)))
print('PACKAGE',[(k,len(v)) for k,v in b.rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']))
