"""Build two narrow readable candidates: distinct G19 retest and version-bound F05 composition."""
import json,hashlib,copy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
OLD=R/'knowledge/v0.1.0/chinese-core-semantics-v02';NEW=R/'knowledge/v0.1.0/chinese-core-semantics-v03'
COMMON=R/'knowledge/v0.1.0/common-f05-s2-v01'
V0='0.1.0-hsk-core-semantics-candidate-2';V1='0.1.0-hsk-core-semantics-candidate-3';FV='0.1.0-f05-s2-candidate-1'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def ref(pkg,ver,owner,kind,id):return dict(package_id=pkg,version=ver,owner=owner,kind=kind,stable_id=id)
def walk(x,pkg,old,new):
 if isinstance(x,dict):
  if set(x)=={'package_id','version','owner','kind','stable_id'} and x['package_id']==pkg:
   need(x['version']==old,'REF_VERSION');x['version']=new
  for v in x.values():walk(v,pkg,old,new)
 elif isinstance(x,list):
  for v in x:walk(v,pkg,old,new)
 return x
def manifest(folder,m,rows):
 folder.mkdir(parents=True,exist_ok=True);files=[]
 for owner,rs in rows.items():
  p=folder/(owner+'.jsonl');p.write_text(''.join(canon(r)+'\n' for r in rs));files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(rs),sha256=sha(p.read_bytes())))
 m['files']=files;write(folder/(m['package_id']+'.manifest.json'),m)
def main():
 design=H/'design.json';d=read(design);old=OLD/'chinese.manifest.json';need(sha(old.read_bytes())=='ba326242d90a63b10b08a94a2d6dde65972aaee7aa33d2c919185e6e91ea81f7','BASE')
 m=read(old);rows={}
 for f in m['files']:
  raw=(OLD/f['path']).read_bytes();need(sha(raw)==f['sha256'],'SHARD');rs=[json.loads(l) for l in raw.splitlines()];rows[rs[0]['owner']]=[walk(r,'chinese',V0,V1) for r in rs]
 h={x['stable_id']:x for x in rows['H06']};o=copy.deepcopy(h['H06.CORE.G19.READ.OBJECT']);t=copy.deepcopy(h['H06.CORE.G19.READ'])
 def prov(ptr):return [dict(source_path=design.relative_to(R).as_posix(),source_sha256=sha(design.read_bytes()),json_pointer=ptr,source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')]
 o['stable_id']='H06.CORE.G19.READ.RETEST.OBJECT';o['provenance']=prov('/retest');t['stable_id']='H06.CORE.G19.READ.RETEST';t['object_refs']=[ref('chinese',V1,'H06','LearningObject',o['stable_id'])];t['prompt']=d['retest']['prompt'];t['provenance']=prov('/retest');rows['H06'] += [o,t]
 m['version']=V1;manifest(NEW,m,rows)
 # All old records have only exact mechanical local version rebinding; no new meaning or rubric.
 need(sum(map(len,rows.values()))==533,'CORE_COUNT')
 raw=R/'knowledge/v0.1.0/learning-process-cumulative-r4/F05.jsonl';need(sha(raw.read_bytes())=='1d53a170fab9ade60c967ab0df91b70e641dce5a85dd9d81d8a9d2ee00cf50c9','F05')
 orig={r['stable_id']:r for r in map(json.loads,raw.read_text().splitlines())}
 def fr(kind,id):return ref('learning-process',FV,'F05',kind,id)
 def record(kind,id,**kw):return dict(kind=kind,stable_id=id,owner='F05',status='CANDIDATE',conditions=['仅限已绑定的九项HSK文字任务的T2/S2实际脚本观察。'],negative_boundary='不推断综合掌握、实际学习效果、生产授权或未绑定任务。',provenance=prov('/s2'),**kw)
 topic=fr('Topic','F05.S2.TOPIC');claim=fr('Claim','F05.S2.CLAIM')
 rr=[record('Topic',topic['stable_id'],label='限定S2观测通道',depth=1,parent_ref=None),record('Requirement','F05.S2.REQ',scope=d['s2']['scope'],source_leads=[],coverage_status='RESEARCH_PREPARATION',topic_ref=topic),record('Claim',claim['stable_id'],topic_id=topic['stable_id'],requirement_id='F05.S2.REQ',claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=d['s2']['scope'],source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)]
 selected=['F05.SKILL.OBSERVATION_INTEGRITY']+['F05.'+k+'.'+s for k in ('OBS','STATE') for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')]
 for id in selected:
  q=copy.deepcopy(orig[id]);q['provenance']=prov('/s2');q['claim_refs']=[];walk(q,'learning-process','0.1.0-process-candidate-4',FV);q['claim_refs']=[claim];rr.append(q)
 guard=record('ConditionSpec','F05.S2.GUARD',claim_refs=[claim],clauses=[dict(field=k,op='EQ',value=v) for k,v in [('expected_scoring_version','S2'),('score.scoring_version','S2'),('response.task_version','T2'),('score.denominator',1)]],combination='ALL',unknown='HOLD')
 obs=[fr('ObservationSpec','F05.OBS.'+s) for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')];states=[fr('StateDimension','F05.STATE.'+s) for s in ('RESPONSE','SELF_REPORT','SCORE','ESTIMATE')]
 tasks=[ref('chinese',V1,'H06','TaskSpec',id) for id in d['s2']['task_ids']]
 comp=record('CompositionSpec','F05.S2.COMPOSITION',claim_refs=[claim],view_id='F05.S2',input_refs=tasks+obs,output_refs=states,condition_refs=[fr('ConditionSpec',guard['stable_id'])],alternative_refs=[],failure_policy='未知、版本不符或未绑定观察HOLD；无授权REFUSE；退出STOP。',evidence_refs=obs,effect='CANDIDATE_DECISION_ONLY')
 rr.extend([guard,comp]);mf=dict(schema_version=m['schema_version'],package_id='learning-process',version=FV,status='CANDIDATE',rights='HOLD',owners=['F05'],dependencies=[dict(package_id='chinese',version=V1,manifest_sha256=sha((NEW/'chinese.manifest.json').read_bytes()))],qualification_receipt_refs=[])
 manifest(COMMON,mf,{'F05':rr});print('core533, common F05',len(rr))
if __name__=='__main__':main()
