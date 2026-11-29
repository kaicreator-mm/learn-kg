import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];DEST=ROOT/'knowledge/v0.1.0/chinese-shopping-v01';V='0.1.0-shopping-candidate-1'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def main():
 p=HERE/'design.json';d=load(p);rows={}
 def ref(o,k,id):return dict(package_id='chinese',version=V,owner=o,kind=k,stable_id=id)
 def add(o,k,id,ptr,**fields):
  id=o+'.SHOP.'+id
  assert id not in rows
  rows[id]=dict(kind=k,stable_id=id,owner=o,status='CANDIDATE',conditions=['限定普通商品交易义与原创书面合成任务；未独立审核。'],negative_boundary='不认定官方HSK分级、全义项、实际学习者能力、听辨或真实迁移；权利HOLD。',provenance=[dict(source_path=p.relative_to(ROOT).as_posix(),source_sha256=sha(p),json_pointer=ptr,source_status='PUBLIC_SOURCE_LEAD_OR_ORIGINAL_FIXTURE_PENDING_REVIEW')],**fields)
  return ref(o,k,id)
 def claims(o,ids):
  t=add(o,'Topic','TOPIC','/claims',label='购物交易角色与限定学习任务',depth=1,parent_ref=None)
  q=add(o,'Requirement','REQ','/claims',topic_ref=t,scope='Finite explicit shopping transaction slice',source_leads=[s['url'] for s in d['sources']],coverage_status='RESEARCH_PREPARATION')
  return {k:add(o,'Claim','CLAIM.'+k.upper(),'/claims/'+k,topic_id=t['stable_id'],requirement_id=q['stable_id'],claim_type='LEXICAL_FACT_SOURCE_LEAD' if k=='lexical' else 'PROJECT_FINITE_TASK_CONTRACT',statement=d['claims'][k],source_status='SOURCE_LEAD_OBSERVED_PENDING_INDEPENDENT_REVIEW' if k=='lexical' else 'PROJECT_AUTHORED_PENDING_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None) for k in ids}
 a=claims('H03',['lexical']);b=claims('H06',['graph','task','diagnosis']);l=a['lexical'];g=b['graph'];t=b['task'];di=b['diagnosis']
 atom=[];senses=[]
 for k,x in d['lexical'].items():
  tag=k.upper();ptr='/lexical/'+k
  reading=add('H03','Reading',tag+'.READING',ptr,notation=x['pinyin'],system='HANYU_PINYIN',tone=x['tone'],reading_scope='CITATION_TONE_ONLY',claim_refs=[l])
  lex=add('H03','Lexeme',tag+'.LEXEME',ptr,lemma=x['lemma'],form_refs=[],reading_refs=[reading],claim_refs=[l])
  sense=add('H03','Sense',tag+'.SENSE',ptr,lexeme_ref=lex,gloss=x['gloss'],part_of_speech='VERB',domain='ORDINARY_PAID_GOODS_TRANSACTION',claim_refs=[l]);senses.append(sense)
  atom.append(add('H06','LearningObject',tag+'.ATOM',ptr,claim_refs=[g],target_refs=[lex,sense,reading],component_refs=[],granularity='ATOMIC_LEXICAL_TARGET'))
 def rel(o,id,typ,a,b,claim):
  return add(o,'Relation',id,'/claims/'+('lexical' if o=='H03' else 'graph'),relation_type=typ,from_ref=a,to_ref=b,claim_refs=[claim],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False)
 rel('H03','CONVERSE','converse_in_context',senses[0],senses[1],l)
 form=add('H06','SkillType','FORM.SKILL','/claims/graph',label='书面买卖词形辨别',performance_boundary='字形到指定词项，不是语音辨别',claim_refs=[g])
 role=add('H06','SkillType','ROLE.SKILL','/claims/graph',label='根据给定交易信息选择角色词',performance_boundary='固定书面角色分类',claim_refs=[g])
 full=add('H06','SkillType','FULL.SKILL','/rubric',label='书面交易角色、商品、确认三槽任务',performance_boundary='固定合取量规；不是综合语言能力',claim_refs=[t])
 rel('H06','REC','recommended_sequence',form,role,g);rel('H06','NEC','necessary_prerequisite',role,full,g)
 combo=add('H06','LearningObject','COMBO','/claims/graph',claim_refs=[g],target_refs=[form,role],component_refs=atom,granularity='COMPOUND_DISCRIMINATION')
 for i,x in enumerate(atom):rel('H06','COMP.'+str(i),'component_of',x,combo,g)
 taskobj=add('H06','LearningObject','TASK.OBJECT','/rubric',claim_refs=[t],target_refs=[full],component_refs=[combo],granularity='TASK')
 rel('H06','COMP.TASK','component_of',combo,taskobj,g)
 for name,skill in [('FORM',form),('ROLE',role)]:
  ob=add('H06','ObservationSpec',name+'.OBS','/claims/diagnosis',claim_refs=[di],construct_ref=skill,method='Score both exact printed contrast responses against canonical lexical keys.',unit='TWO_BINARY_SLOTS',independence_requirement='Synthetic text only, same session, no hint or generated answer.',missing='UNKNOWN_NOT_ZERO')
  add('H06','TaskSpec',name+'.TASK','/claims/diagnosis',claim_refs=[di],construct_ref=skill,object_refs=[combo],prompt='Choose the matching written word for both printed pinyin cues.' if name=='FORM' else 'Choose the written role word for the person who pays and for the person who hands over goods.',scoring_spec='TWO_EXACT_SLOTS',observation_refs=[ob],independence_requirement='Synthetic text; not a hearing test.')
 obs=add('H06','ObservationSpec','OBS','/rubric',claim_refs=[t,di],construct_ref=full,method='Retain actual fixture text, slot responses, actor, hint and event pins; score against exact context.',unit='THREE_BINARY_SLOTS',independence_requirement='Original synthetic fixture events only; do not infer real learner authority.',missing='UNKNOWN_NOT_ZERO')
 add('H06','TaskSpec','TASK','/rubric',claim_refs=[t,di],construct_ref=full,object_refs=[taskobj],prompt='根据明确的商品、付钱方、交付方，填写角色词、商品、是否确认。',scoring_spec='ALL_THREE_EXACT; each slot 0/1; missing UNKNOWN',observation_refs=[obs],independence_requirement='Synthetic controlled text; separate hints and generated responses.')
 files=[]
 for o in ('H03','H06'):
  f=DEST/(o+'.jsonl');rs=[r for r in rows.values() if r['owner']==o];f.write_text(''.join(canon(r)+'\n' for r in rs))
  files.append(dict(path=f.name,sha256=sha(f),format='JSONL_RECORDS',record_count=len(rs)))
 m=dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=V,status='CANDIDATE',rights='HOLD',owners=['H03','H06'],dependencies=[],files=files,qualification_receipt_refs=[])
 f=DEST/'chinese.manifest.json';f.write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('SHOPPING_RECORDS',len(rows),sha(f))
if __name__=='__main__':main()
