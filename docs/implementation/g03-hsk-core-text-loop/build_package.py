"""Generate human-readable canonical original Mandarin text candidate, no external source content."""
from pathlib import Path
from collections import defaultdict
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parents[2]
B=R/'knowledge/v0.1.0/chinese-confirmation-text-v01';B.mkdir(parents=True,exist_ok=True)
L=H/'lesson.json';lesson=json.loads(L.read_text());VERSION='0.1.0-confirmation-text-candidate-1'
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(o,k,id):return dict(package_id='chinese',version=VERSION,owner=o,kind=k,stable_id=id)
rows=defaultdict(list)
def add(o,k,id,pointer,**kw):
 r=dict(kind=k,stable_id=id,owner=o,status='CANDIDATE',conditions=['仅限本原创文字预约确认材料及明确的情境。'],negative_boundary=lesson['scope'],provenance=[dict(source_path=L.relative_to(R).as_posix(),source_sha256=sha(L),json_pointer=pointer,source_status='PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW')],**kw);rows[o].append(r);return ref(o,k,id)
claims={}
for o,label,scope,statement,pointer in [
 ('H02','本课汉字身份','记录本课词形中实际汉字和码点','仅记录所给词形中的汉字身份；不推断字形规范或笔顺。','/lexicon'),
 ('H03','本课词语及限定意义','记录本课词形、读音和情境义','词项、读音与本课情境义分别保存；非全义项或官方词表。','/lexicon'),
 ('H04','预约确认构式','两种原创确认/纠正表达','给定预约事实，核对问句时间与实际安排；不推断所有问句或实际口语。','/patterns'),
 ('H06','预约文字确认任务','对给定明示时间事实作有限确认或否认','只评价该文字任务是否正确确认或否认；缺应答未知，不证明真实能力。','/items')]:
 t=o+'.TEXT.TOPIC';q=o+'.TEXT.REQ'
 tr=add(o,'Topic',t,pointer,label=label,depth=1,parent_ref=None)
 add(o,'Requirement',q,pointer,scope=scope,source_leads=[],coverage_status='RESEARCH_PREPARATION',topic_ref=tr)
 claims[o]=add(o,'Claim',o+'.TEXT.CLAIM',pointer,topic_id=t,requirement_id=q,claim_type='ORIGINAL_BOUNDED_PROJECT_CONTENT',statement=statement,source_status='PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None)
def c(o):return [claims[o]]
chars={};targets=[]
pos=['TIME_WORD','TIME_UNIT','VERB','ADJECTIVE','PARTICLE','NEGATIVE_COPULAR_PHRASE','VERB']
for i,x in enumerate(lesson['lexicon']):
 assert ''.join(x['characters'])==x['word']
 for ch in x['characters']:
  if ch not in chars:chars[ch]=add('H02','HanCharacter','H02.TEXT.U'+format(ord(ch),'X'),f'/lexicon/{i}',character=ch,codepoint='U+'+format(ord(ch),'04X'),script='HAN',claim_refs=c('H02'))
 base='H03.TEXT.LEX.'+str(i+1)
 reading=add('H03','Reading',base+'.READ',f'/lexicon/{i}',notation=x['pinyin'],system='HANYU_PINYIN',tone=None,reading_scope='CONTEXTUAL_DISPLAY_NOT_ACOUSTIC_WITNESS',claim_refs=c('H03'))
 lx=add('H03','Lexeme',base,f'/lexicon/{i}',lemma=x['word'],form_refs=[chars[ch] for ch in x['characters']],reading_refs=[reading],claim_refs=c('H03'))
 sense=add('H03','Sense',base+'.SENSE',f'/lexicon/{i}',domain='APPOINTMENT_CONFIRMATION_TEXT',gloss=x['sense'],part_of_speech=pos[i],lexeme_ref=lx,claim_refs=c('H03'))
 targets.extend([lx,sense])
for i,x in enumerate(lesson['patterns']):
 targets.append(add('H04','Construction','H04.TEXT.'+x['id'],f'/patterns/{i}',pattern=x['template'],meaning=x['scope'],slot_constraints=['时间必须由本课明确预约事实给出。'],condition_refs=[],claim_refs=c('H04')))
skill=add('H06','SkillType','H06.TEXT.SKILL','/goal',label='有限预约文字确认',performance_boundary=lesson['scope'],claim_refs=c('H06'))
obj=add('H06','LearningObject','H06.TEXT.OBJECT','/items',granularity='ORIGINAL_FINITE_TEXT_LESSON',target_refs=[skill,*targets],component_refs=[],claim_refs=c('H06'))
obs=add('H06','ObservationSpec','H06.TEXT.OBS','/items',construct_ref=skill,method='保存呈现字节、实际响应及辅助情况；未观察不得计零。',unit='FIXED_TEXT_ITEM_POINT',independence_requirement='独立作答；当前仅脚本端点测试。',missing='UNKNOWN_NOT_ZERO',claim_refs=c('H06'))
mod=add('H06','Modality','H06.TEXT.MODALITY','/modality',label='文字',capability_requirements=['能读取UTF-8文字'],not_equivalent_to=['听力','口语'],claim_refs=c('H06'))
add('H06','Resource','H06.TEXT.RESOURCE','/id',resource_identity=lesson['id'],rights='HOLD',accessibility=['仅实际测试本地UTF-8字节传输；不证明人类可及性'],modality_refs=[mod],claim_refs=c('H06'))
hours={6:'六',7:'七',8:'八',9:'九',10:'十'}
for i,item in enumerate(lesson['items']):
 a,b=hours[item['actual']],hours[item['requested']]
 txt=f"安排：明天{a}点在{item['context']}见。\n问：明天{b}点见，对吗？" if item['family']=='DIRECT_TIME' else f"明天预约表：甲：{a}点；乙：{hours[item['distractor']]}点。\n甲问：我明天{b}点见，对吗？"
 add('H06','TaskSpec','H06.TEXT.TASK.'+item['id'],f'/items/{i}',construct_ref=skill,object_refs=[obj],prompt=txt,scoring_spec='只对明示时间相符与否作有限确认或否认评分；缺少响应未知。',observation_refs=[obs],independence_requirement='没有答案泄露；脚本测试不等于人类独立作答。',claim_refs=c('H06'))
files=[]
for o,rr in sorted(rows.items()):
 p=B/(o+'.jsonl');p.write_text(''.join(canon(r)+'\n' for r in rr));files.append(dict(path=p.name,format='JSONL_RECORDS',record_count=len(rr),sha256=sha(p)))
m=dict(schema_version='learn-kg-canonical-candidate-1',package_id='chinese',version=VERSION,status='CANDIDATE',rights='HOLD',owners=sorted(rows),dependencies=[],files=files,qualification_receipt_refs=[])
(B/'chinese.manifest.json').write_text(json.dumps(m,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('ORIGINAL CANONICAL',sum(map(len,rows.values())),'records',len(rows),'owners')
