"""Build separate K07/K08 candidate roots; preserve prior exact packages."""
import json,hashlib,sys,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
def load(p):return json.loads(Path(p).read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix()
V='0.1.0-g03-k07-cross-k08-candidate-1';K='learning-core';E='evidence'
rows={K:{},E:{}}
def ref(k,o,kind,id):return dict(package_id=k,version=V,owner=o,kind=kind,stable_id=id)
def pr(p,ptr,s):return dict(source_path=rel(p),source_sha256=sha(p),json_pointer=ptr,source_status=s)
def add(k,o,kind,id,prov,cond,neg,**kw):
 assert id not in rows[k];rows[k][id]=dict(kind=kind,stable_id=id,owner=o,status='CANDIDATE',conditions=cond,negative_boundary=neg,provenance=prov,**kw);return ref(k,o,kind,id)
def main():
 rp=H/'k08-results.json';cp=H/'cross-results.json';dp=H/'design.json';r=load(rp);c=load(cp)
 sources={}
 for i,z in enumerate(r['sources']):
  sources[z['id']]=add(E,'EVIDENCE','Source','G03.K08.SOURCE.'+z['id'],[pr(rp,'/sources/'+str(i),'ACTUAL_PINNED_BACKGROUND_SOURCE')],['Framework/review context only; no exact method empirical support.'],'No diagnosis, treatment or general effect estimate.',title=z['id']+' framework background',identifier=z['url'],access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon(z),recorded_locator=z['url'],recorded_rights='Publication and derivative rights not inferred.')
 # The actual P06 route is internal engineering evidence, not an external empirical source.
 sources['W4']=add(E,'EVIDENCE','Source','G03.K07.W4.ENGINEERING',[pr(cp,'/prior_case','PRIOR_EXACT_W4_EXECUTION_AND_NEW_ACTUAL_REPLAY')],['Fixed engineering replay only; earlier sealed W4 evidence.'],'No real learner, human prerequisite or structural transfer.',title='Exact W4 two-domain P06 engineering witness',identifier='LEARN_KG_V010_W4',access='ACTUAL_BYTES',rights='HOLD',qualification='HOLD',bibliography=canon({k:c[k] for k in ('prior_source_fixture_sha256','prior_source_results_sha256','prior_case','prior_semantic_output_sha256')}),recorded_locator=rel(cp),recorded_rights='Internal candidate engineering evidence, no release granted.')
 coverage=[]
 def emit(o,z,p,ptr,checks,actual_source):
  reqpath=ROOT/('docs/drafts/s01/'+o+'-requirements.json');q=z['rq'];ix,t=next((i,t) for i,t in enumerate(load(reqpath)['records']) if t['requirement_id']==q)
  tid=t['d3_id'];cid=tid+('.R13.C01' if o=='K07' else '.R12.C01');cr=ref(K,o,'Claim',cid)
  pp=[pr(p,ptr,'ORIGINAL_FINITE_METHOD_DESIGN'),pr(reqpath,'/records/'+str(ix),'EXACT_ORIGINAL_REQUIREMENT')]
  cond=['Finite candidate only; synthetic observations, not actual learner authority.',z['residual']];neg=z['negative']
  topic=add(K,o,'Topic',tid,[pp[1]],cond,t['negative_boundary'],label=t['label'],depth=3,parent_ref=None)
  add(K,o,'Requirement',q,[pp[1]],cond,t['negative_boundary'],topic_ref=topic,scope=t['research_requirement'],source_leads=t['source_leads'],coverage_status='AUTHOR_PROPOSED_FULL_FINITE_PENDING_REVIEW' if z['complete'] else 'PARTIAL_CANDIDATE_HOLD_REMAINING')
  locator=add(K,o,'Locator',cid+'.LOC',pp,cond,neg,source_ref=sources[z['source']],location='Exact evidence artifact, framework background only; original finite methods separately authored.' if o=='K08' else 'Exact W4 typed process dependency and actual replay evidence.',attribution='RECORDED_NOT_REVERIFIED',verification='Actual source bytes and bounded evidence checked by author; independent scope pending.')
  def relation(id,typ,fr):
   add(K,o,'Relation',id,pp,cond,neg,relation_type=typ,from_ref=fr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_inverse=False,automatic_transitive=False)
  relation(cid+'.EVIDENCE','evidence_for',locator)
  cases=[];vals=[]
  for v in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'):
   caseid=cid+'.'+v;vr=None
   if z['complete']:
    n,check=checks[v];assert check['passed'] and check['input_sha256']==dig(check['input'])
    prov=pp+[pr(actual_source,'/cases/'+str(n),'ACTUAL_AUTHOR_FINITE_CHECK')]
    inp=canon(check['input']);exp=canon(check['author_expected']);vr=ref(K,o,'Validation',caseid+'.VALIDATION')
   else:
    prov=pp;inp={'FORWARD':z['example'],'REVERSE':'从观察反查适用条件与缺失证据：'+z['statement'],'INTERVENTION':'改变情境或证据条件：'+z['residual'],'COUNTEREXAMPLE':neg}[v];exp='Design only: '+neg
   cc=add(K,o,'Case',caseid,prov,cond,neg,target_refs=[cr],view=v,input_spec=inp,expected_spec=exp,oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY' if z['complete'] else 'NOT_RUN')
   cases.append(cc);relation(caseid+'.EXAMPLE','example_of',cc)
   if z['complete']:vals.append(add(K,o,'Validation',caseid+'.VALIDATION',prov,cond,neg,target_refs=[cr],case_refs=[cc],method='Exact fixed author finite method check; prior W4/W23 execution independently accepted, new oracle not independently sealed.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(check['input']),result_digest=dig(check['actual']),run_status='BUILDER_RUN'))
  add(K,o,'Claim',cid,pp,cond,neg,topic_id=tid,requirement_id=q,claim_type='ORIGINAL_FINITE_METHOD_DESIGN',statement=z['statement'],source_status='ORIGINAL_PROJECT_METHOD_NOT_EMPIRICAL_PENDING_INDEPENDENT_REVIEW',locator_refs=[locator],case_refs=cases,validation_refs=vals,supersedes_refs=[],refinement_of=None)
  coverage.append(dict(rq=q,claim=cr,requirement_sha256=sha(reqpath),proposed_full=z['complete'],remaining=z['residual']))
 z=dict(rq='K07.03.04.RQ01',statement='在固定任务合同中，汉语确认和数学分数比较均以不同TaskSpec/SkillType/ObservationSpec绑定到同一固定版本P06 FlowSpec。实际两条路径消费相同流程及SQL摘要，适用前提分别为确认先前命题及时间、正分母非负有理数；共同流程条件为先辅助响应、后独立新实例且时序和任务/评分版本明确。反向按流程身份与版本摘要检索两个实际消费任务，改变帮助条件、任务版本或构念时拒绝。仅建立有限跨包流程依赖，不建立汉语与数学构念互为先修。',negative='共享标签或流程不证明领域语义等价、学习迁移、普遍必要先修或完整A05运行时。',residual='固定两领域流程调用依赖；实际学习者、通用依赖推理和生产授权不在范围。',complete=True,source='W4')
 # Persist statement separately so provenance targets actual authored text, not implicit builder code.
 zp=H/'cross-design.json';save(zp,{'record':z})
 emit('K07',z,zp,'/record',{v['id']:(i,v) for i,v in enumerate(c['cases'])},cp)
 for i,z in enumerate(load(dp)):
  emit('K08',z,dp,'/'+str(i),{v['view']:(j,v) for j,v in enumerate(r['cases']) if v['rq']==z['rq']},rp)
 manifests={}
 for k in (E,K):
  d=ROOT/'knowledge/v0.1.0'/('g03-k07-cross-k08-'+k);d.mkdir(exist_ok=True)
  p=d/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in rows[k].values()))
  mf=d/(k+'.manifest.json');save(mf,dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=['EVIDENCE'] if k==E else ['K07','K08'],dependencies=[] if k==E else [dict(package_id=E,version=V,manifest_sha256=sha(manifests[E]))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(rows[k]))],qualification_receipt_refs=[]));manifests[k]=mf
 cat={(k,V):ManifestPin(rel(p),sha(p)) for k,p in manifests.items()};im=Importer(ROOT,mode='research',catalog=cat)
 try:
  result=im.run((K,V));assert all(cc.execute('PRAGMA query_only').fetchone()==(1,) and all(not x[2] for x in cc.execute('PRAGMA database_list')) for cc in im.connections.values())
 finally:im.close()
 ts={t['id']:t for t in load(D/'task-dag.json')['tasks']}
 def rpin(t):
  p=ROOT/ts[t]['current_receipt'];r=load(p);return dict(task=t,path=rel(p),sha256=sha(p),content_digest=r['content_digest'])
 impacts=[]
 for o in ('K07','K08'):
  direct=[x['id'] for x in ts.values() if o in x['depends_on'] and x.get('current_receipt')];seen=set(direct);front=list(direct)
  while front:
   x=front.pop()
   for t in ts.values():
    if x in t['depends_on'] and t.get('current_receipt') and t['id'] not in seen:seen.add(t['id']);front.append(t['id'])
  impacts.append(dict(owner=o,current=rpin(o),direct_consumers=[rpin(t) for t in sorted(direct)],transitive=sorted(seen),rebind='NOT_PERFORMED'))
 save(H/'package-results.json',dict(status='CANDIDATE_IMPORT_PASS_NO_OWNER_REPLACEMENT',manifests={k:dict(path=rel(p),sha256=sha(p)) for k,p in manifests.items()},import_result=result,coverage=coverage,counts=dict(records=sum(map(len,rows.values())),claims=16,view_cases=64,actual_view_checks=36,proposed_full=9,independent_full=0),impact=impacts))
 print('PACKAGE',[(k,len(v)) for k,v in rows.items()],'REFS',sum(x['typed_refs'] for x in result['packages']),'IMPACTS',[(x['owner'],len(x['direct_consumers']),len(x['transitive'])) for x in impacts])
if __name__=='__main__':main()
