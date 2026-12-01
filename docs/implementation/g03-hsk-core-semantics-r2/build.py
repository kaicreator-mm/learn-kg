"""Generate standalone canonical original core HSK teaching candidates, not normative membership."""
import hashlib,json
from collections import defaultdict
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
L=H/'core.json';data=json.loads(L.read_text());V='0.1.0-hsk-core-semantics-candidate-2';B=R/'knowledge/v0.1.0/chinese-core-semantics-v02';B.mkdir(parents=True,exist_ok=True)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(o,k,id):return dict(package_id='chinese',version=V,owner=o,kind=k,stable_id=id)
rows=defaultdict(list)
def add(o,k,id,pointer,**kw):
 r=dict(kind=k,stable_id=id,owner=o,status='CANDIDATE',conditions=['仅适用本候选所列明确情境与限定教学任务。'],negative_boundary=data['scope'],provenance=[dict(source_path=L.relative_to(R).as_posix(),source_sha256=sha(L),json_pointer=pointer,source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')],**kw);rows[o].append(r);return ref(o,k,id)
claims={}
for o,label,scope,pointer in [('H02','核心字形身份','原字形和码点，不含字形规范、笔顺或部件语义','/lexicon'),('H03','核心情境词义','限定读音、词项、词义与例句；原始词典候选证据单独保留，不等同官方成员','/lexicon'),('H04','核心语法构式','限定语义、使用条件和反例边界，不穷尽句法','/constructions'),('H06','阅读及受控文字练习','有限答案判分，仅文字任务，不证明开放写作、听力或口语','/constructions')]:
 t=o+'.CORE.TOPIC';q=o+'.CORE.REQ';tr=add(o,'Topic',t,pointer,label=label,depth=1,parent_ref=None)
 add(o,'Requirement',q,pointer,scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION',topic_ref=tr)
 claims[o]=add(o,'Claim',o+'.CORE.CLAIM',pointer,topic_id=t,requirement_id=q,claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=scope,source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
def c(o):return [claims[o]]
chars={};words={}
for i,x in enumerate(data['lexicon']):
 p=f'/lexicon/{i}';base='H03.CORE.'+x['id']
 for ch in x['word']:
  if ch not in chars:chars[ch]=add('H02','HanCharacter','H02.CORE.U'+format(ord(ch),'X'),p,character=ch,codepoint='U+'+format(ord(ch),'04X'),script='HAN',claim_refs=c('H02'))
 rd=add('H03','Reading',base+'.READ',p,notation=x['pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='NUMERIC_LEXICAL_READING_NOT_ACOUSTIC_WITNESS',claim_refs=c('H03'))
 lx=add('H03','Lexeme',base,p,lemma=x['word'],form_refs=[chars[ch] for ch in x['word']],reading_refs=[rd],claim_refs=c('H03'))
 sense=add('H03','Sense',base+'.SENSE',p,domain='CORE_CONTEXT_EXAMPLE',gloss=x['meaning'],part_of_speech=x['pos'],lexeme_ref=lx,claim_refs=c('H03'))
 words[x['word']]=[lx,sense]
extra={}
for i,x in enumerate(data['extra_senses']):
 p=f'/extra_senses/{i}';lx=words[x['word']][0];extra[x['id']]=add('H03','Sense','H03.CORE.'+x['id']+'.SENSE',p,domain='CORE_CONTEXT_EXAMPLE',gloss=x['meaning'],part_of_speech=x['pos'],lexeme_ref=lx,claim_refs=c('H03'))
skills={};observations={}
for kind,lab in [('READ','有限阅读理解'),('CLOZE','受控文字填空')]:
 skills[kind]=add('H06','SkillType','H06.CORE.'+kind+'.SKILL','/constructions',label=lab,performance_boundary=data['scope'],claim_refs=c('H06'))
 observations[kind]=add('H06','ObservationSpec','H06.CORE.'+kind+'.OBS','/constructions',construct_ref=skills[kind],method='保存实际文字呈现、应答和提示状态；仅对有限固定答案判分。',unit='FIXED_TEXT_ITEM_POINT',independence_requirement='未观察不计零；脚本测试不等同真实独立学习者。',missing='UNKNOWN_NOT_ZERO',claim_refs=c('H06'))
mod=add('H06','Modality','H06.CORE.TEXT','/scope',label='文字',capability_requirements=['能读取UTF-8文字'],not_equivalent_to=['听力','口语'],claim_refs=c('H06'))
add('H06','Resource','H06.CORE.RESOURCE','/id',resource_identity=data['id'],rights='HOLD',accessibility=['实际文字字节传输，不代表人类可及性'],modality_refs=[mod],claim_refs=c('H06'))
for i,g in enumerate(data['constructions']):
 p=f'/constructions/{i}';base='H04.CORE.'+g['id'];gr=add('H04','Construction',base,p,pattern=g['pattern'],meaning=g['meaning'],slot_constraints=[g['boundary']],condition_refs=[],claim_refs=c('H04'))
 target=[gr]+[r for w in g['words'] for r in ([words[w][0],extra[g['sense_overrides'][w]]] if w in g.get('sense_overrides',{}) else words[w])]
 for k in skills:
  id='H06.CORE.'+g['id']+'.'+k
  obj=add('H06','LearningObject',id+'.OBJECT',p,granularity='ORIGINAL_FINITE_CORE_TEXT_TASK',target_refs=[skills[k],*target],component_refs=[],claim_refs=c('H06'))
  prompt=g['example']+'\n'+g['question'] if k=='READ' else g['cloze']
  add('H06','TaskSpec',id,p,construct_ref=skills[k],object_refs=[obj],prompt=prompt,scoring_spec='限定题干及两项备选的精确应答；不评价开放作答。',observation_refs=[observations[k]],independence_requirement='无答案字段；当前仅脚本工程测试。',claim_refs=c('H06'))
files=[]
for o,rr in sorted(rows.items()):
 p=B/(o+'.jsonl');p.write_text(''.join(canon(r)+'\n' for r in rr));files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(rr),sha256=sha(p)))
m=dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=V,status='CANDIDATE',rights='HOLD',owners=sorted(rows),dependencies=[],files=files,qualification_receipt_refs=[])
(B/'chinese.manifest.json').write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('canonical original core',sum(map(len,rows.values())), 'records')
