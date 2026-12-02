"""Build evidence-bound HSK semantic contrasts and collocations from B08; no canonical relation vocabulary bypass."""
import collections,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[4]
B08=ROOT/'knowledge/v0.1.1/chinese-integrated-b08'
OUT=pathlib.Path(__file__).resolve().parent
VERSION='0.1.1-hsk-integrated-b08'
MANIFEST_SHA='d1eb1e928428f37c94ed3ea69a3913387ce93f6bc77b8ed455cbac847830430b'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ptr(x,p):
 for k in p[1:].split('/'):
  k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
def ref(r):return dict(package_id='chinese',version=VERSION,kind=r['kind'],owner=r['owner'],stable_id=r['stable_id'])
def need(x,m):
 if not x:raise ValueError(m)
manifest=B08/'chinese.manifest.json';need(sha(manifest)==MANIFEST_SHA,'B08 manifest pin changed')
records=[]
for p in sorted(B08.glob('*.jsonl')):records.extend(json.loads(x) for x in p.read_text().splitlines())
byid={(r['kind'],r['stable_id']):r for r in records};lexemes=collections.defaultdict(list);senses=collections.defaultdict(list)
for r in records:
 if r['kind']=='Lexeme':lexemes[r['lemma']].append(r)
 if r['kind']=='Sense':senses[r['lexeme_ref']['stable_id']].append(r)
source_cache={}
def source_object(prov):
 k=(prov['source_path'],prov['source_sha256'])
 if k not in source_cache:
  p=ROOT/prov['source_path'];need(p.is_file() and sha(p)==prov['source_sha256'],'source hash '+prov['source_path']);source_cache[k]=json.loads(p.read_text())
 return ptr(source_cache[k],prov['json_pointer'])
def example_for(s):
 for p in s['provenance']:
  x=source_object(p)
  if isinstance(x,dict) and isinstance(x.get('example'),str) and x['example'].strip():
   return dict(text=x['example'],source={k:p[k] for k in ('source_path','source_sha256','json_pointer','source_status')})
 raise ValueError('no authored example for '+s['stable_id'])
def pick(form,pos,gloss=None):
 found=[]
 for l in lexemes[form]:
  for s in senses[l['stable_id']]:
   if s['part_of_speech']==pos and (gloss is None or gloss in s['gloss']):found.append((l,s))
 need(len(found)==1,f'ambiguous/missing {form}/{pos}: {[(x[0]["stable_id"],x[1]["gloss"]) for x in found]}')
 return found[0]
def sense_ref(form,pos,gloss=None):return ref(pick(form,pos,gloss)[1])
# Exact-source evidence index for collocation attestation. This counts project-authored examples, not real-world corpus frequency.
example_rows=[];seen=set()
for r in records:
 for p in r.get('provenance',[]):
  k=(p['source_path'],p['source_sha256'],p['json_pointer'])
  if k in seen:continue
  seen.add(k)
  try:x=source_object(p)
  except Exception:continue
  if isinstance(x,dict) and isinstance(x.get('example'),str):example_rows.append((x['example'],dict(source={k:p[k] for k in ('source_path','source_sha256','json_pointer','source_status')})))
def attested(phrase):
 hits=[]
 for text,e in example_rows:
  if phrase in text and all(x['source']['json_pointer']!=e['source']['json_pointer'] or x['source']['source_path']!=e['source']['source_path'] for x in hits):hits.append(dict(text=text,source=e['source']))
 need(hits,'no exact project-example attestation: '+phrase)
 return hits
# Explicit semantic dimensions and usage boundaries; only exact POS senses are linked.
anti=[
 ('大','小','SIZE','只比较物体或空间的尺寸/体积。'),('高','矮','VERTICAL_HEIGHT','只比较垂直高度或身高，不评价身份或能力。'),('多','少','QUANTITY','只比较数量，不表示增加/减少动作。'),('快','慢','SPEED','只比较动作或移动速度。'),('早','晚','TIME_RELATIVE','相对于明确时间参照点。'),('远','近','DISTANCE','相对于明确地点参照。'),('热','冷','TEMPERATURE','描述温度或体感，不作为情绪或关系判断。'),('新','旧','NEWNESS_OR_USE','描述物品新旧/使用状态，不推断价值。'),('贵','便宜','PRICE','只比较价格，不等于质量高低。'),('长','短','LENGTH','限定长度/时长维度，不混入长大义。'),('难','容易','DIFFICULTY','限定任务完成所需努力或条件。')]
relations=[]
for i,(a,b,dim,bound) in enumerate(anti,1):
 la,sa=pick(a,'形容词');lb,sb=pick(b,'形容词')
 relations.append(dict(id=f'B09.ANT.{i:03d}',relation_type='ANTONYM_PAIR_CANDIDATE',left_form=a,right_form=b,dimension=dim,left_ref=ref(sa),right_ref=ref(sb),distinction=f'{a} 与 {b} 在 {dim} 维度形成相反取值。',conditions=[bound,'仅适用于所列限定义项。'],negative_boundary='不自动传递到同形词的其他词性、其他义项或不同评价维度；不声明全义项反义。',source_examples=[dict(side='left',**example_for(sa)),dict(side='right',**example_for(sb))],status='CANDIDATE_NOT_CANONICAL_RELATION'))
near=[
 ('觉得','认为','个人感受/主观判断与明确观点判断的语用差异；不能视为完全可替换。'),('喜欢','爱','喜欢表达好感；爱通常涉及更深的感情或更强承诺，依对象和语境。'),('学','学习','均可表示获得知识技能；学常见于简洁口语搭配，学习可用于更完整/正式活动描述。'),('说','讲','均涉及语言表达；讲常带叙述、解释或讲授内容，需看宾语与语境。'),('做','干','均可表示实施活动；干较口语，常用于泛指做事/工作，不能替换所有做。'),('常常','经常','均表示较高频率的重复；频率强度不作绝对等级，语体和语境可能不同。'),('和','跟','限定连接名词性成分的连词用法；不把介词用法和所有结构一概等同。')]
for i,(a,b,note) in enumerate(near,1):
 la,sa=pick(a,'动词') if a not in ('常常','经常','和') else pick(a,'副词') if a in ('常常','经常') else pick(a,'连词')
 lb,sb=pick(b,'动词') if b not in ('常常','经常','跟') else pick(b,'副词') if b in ('常常','经常') else pick(b,'连词')
 relations.append(dict(id=f'B09.NEAR.{i:03d}',relation_type='NEAR_SYNONYM_CANDIDATE',left_form=a,right_form=b,left_ref=ref(sa),right_ref=ref(sb),distinction=note,conditions=['只在所列词性及语境下比较。'],negative_boundary='近义不等于同义；不得自动替换、合并 Lexeme 或传递义项。',source_examples=[dict(side='left',**example_for(sa)),dict(side='right',**example_for(sb))],status='CANDIDATE_NOT_CANONICAL_RELATION'))
contrasts=[
 ('再','副词','又','副词','REPETITION_TIME','再常指后续/计划中的再次动作；又常指已发生或当前再次出现。'),
 ('还是','连词','或者','连词','CHOICE_SCOPE','还是用于选择问句连接备选项；或者常用于陈述中的可能备选项。'),
 ('刚','副词','刚才','时间名词','RECENT_TIME_FORM','刚修饰动作表示不久前发生；刚才指说话参照点前不久的时段。'),
 ('因为','连词','所以','连词','CAUSE_RESULT','因为引出原因；所以引出结果，二者是互补功能而非近义词。'),
 ('来','动词','去','动词','DEICTIC_DIRECTION','来朝向说话人/参照点；去远离说话人/参照点。'),
 ('听','动词','听见','动词','PROCESS_RESULT','听表示听觉活动；听见表示听觉感知到结果，不等于所有听都听见。'),
 ('买','动词','卖','动词','CONVERSE_ACTION','买与卖在交易参与角色和物品流向上构成相反视角，不是一般形容词反义。'),
]
for i,(a,pa,b,pb,dim,note) in enumerate(contrasts,1):
 la,sa=pick(a,pa);lb,sb=pick(b,pb)
 relations.append(dict(id=f'B09.CON.{i:03d}',relation_type='USAGE_CONTRAST_CANDIDATE',left_form=a,right_form=b,dimension=dim,left_ref=ref(sa),right_ref=ref(sb),distinction=note,conditions=['依所列词性、义项和语境比较。'],negative_boundary='不是同义、互斥或可自动替换关系；不自动生成逆向或传递边。',source_examples=[dict(side='left',**example_for(sa)),dict(side='right',**example_for(sb))],status='CANDIDATE_NOT_CANONICAL_RELATION'))
# Only collocations with exact examples in supplied HSK material and semantically compatible component senses.
colloc_specs=[
 ('吃饭',[('吃','动词'),('饭','名词')],'VERB_OBJECT'),('喝水',[('喝','动词'),('水','名词')],'VERB_OBJECT'),('看书',[('看','动词'),('书','名词')],'VERB_OBJECT'),('听音乐',[('听','动词'),('音乐','名词')],'VERB_OBJECT'),('说汉语',[('说','动词'),('汉语','名词')],'VERB_OBJECT'),('学汉语',[('学','动词'),('汉语','名词')],'VERB_OBJECT'),('做作业',[('做','动词'),('作业','名词')],'VERB_OBJECT'),('回家',[('回','动词'),('家','名词')],'VERB_GOAL'),('开门',[('开','动词'),('门','名词')],'VERB_OBJECT'),('关门',[('关','动词'),('门','名词')],'VERB_OBJECT'),('买书',[('买','动词'),('书','名词')],'VERB_OBJECT'),('问老师',[('问','动词'),('老师','名词')],'VERB_RECIPIENT_OR_OBJECT'),('走路',[('走','动词'),('路','名词')],'VERB_NOUN_COLLOCATION'),('去学校',[('去','动词'),('学校','名词')],'VERB_GOAL'),('到家',[('到','动词'),('家','名词')],'VERB_GOAL'),('离开了教室',[('离开','动词'),('教室','名词')],'VERB_OBJECT'),('等车',[('等','动词'),('车','名词')],'VERB_OBJECT'),('写字',[('写','动词'),('字','名词')],'VERB_OBJECT'),('回答这个问题',[('回答','动词'),('问题','名词')],'VERB_CONTENT_OBJECT'),('拿一本书',[('拿','动词'),('书','名词')],'VERB_CLASSIFIER_OBJECT'),('送她一本书',[('送','动词'),('书','名词')],'VERB_RECIPIENT_CONTENT_FRAME'),('给我一本书',[('给','动词'),('书','名词')],'VERB_RECIPIENT_CONTENT_FRAME')]
collocations=[]
for i,(phrase,parts,pattern) in enumerate(colloc_specs,1):
 comp=[]
 for form,pos in parts:
  l,s=pick(form,pos);comp.append(dict(lexeme_ref=ref(l),sense_ref=ref(s),form=form,part_of_speech=pos,gloss=s['gloss']))
 ev=attested(phrase)
 collocations.append(dict(id=f'B09.COL.{i:03d}',phrase=phrase,pattern=pattern,components=comp,project_example_attestations=len(ev),examples=ev,conditions=['已在项目现有 HSK 原创示例中出现。','仅作为搭配候选，不声称来自大规模自然语料频次统计。'],negative_boundary='搭配不意味着两个词项合并为一个 Lexeme；不自动推广到其他宾语、语境或句法框架。',status='CANDIDATE_NOT_CANONICAL_RELATION'))
# Explicitly retain why tempting examples were not admitted.
excluded=[dict(phrase='坐车/坐地铁',reason='当前 B08 的“坐”义项只明确描述坐姿，缺少乘坐交通工具的对应义项；不错误复用。'),dict(phrase='打电话',reason='当前“打”义项描述击打动作，不能仅因短语常见就错误链接。'),dict(phrase='看电视/看电影',reason='当前已选“看”义项限定阅读文字材料，缺少观看媒介的对应义项。'),dict(phrase='睡觉/上班',reason='当前按整体词项处理，不拆成未经证明的透明词素关系。'),dict(phrase='告诉我地址',reason='“地址”尚未进入 B08 规范词项，暂不建立悬空组件引用。')]
# Sidecar schema intentionally stays outside canonical Relation because IF01 has no approved antonym/near-synonym/collocation types.
base=dict(package_id='chinese',version=VERSION,manifest_sha256=MANIFEST_SHA,scope='HSK_ONLY',status='CANDIDATE_OWNER_RESEARCH_SIDECAR',canonical_relation_vocabulary_extended=False)
sem={**base,'relations':relations,'counts':dict(antonym_pairs=len(anti),near_synonym_pairs=len(near),usage_contrasts=len(contrasts))}
col={**base,'collocations':collocations,'excluded_examples':excluded,'counts':dict(collocation_candidates=len(collocations),distinct_patterns=len(set(x['pattern'] for x in collocations)),project_example_attestations=sum(x['project_example_attestations'] for x in collocations))}
for name,obj in [('semantic-relations.json',sem),('collocations.json',col)]: (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
evidence_rows=[e for r in relations for e in r['source_examples']]+[e for r in collocations for e in r['examples']];summary=dict(status='B09_BUILT_CANDIDATE',base_manifest_sha256=MANIFEST_SHA,base_records=len(records),semantic_relation_candidates=len(relations),antonym_pairs=len(anti),near_synonym_pairs=len(near),usage_contrasts=len(contrasts),collocation_candidates=len(collocations),project_example_attestations=sum(x['project_example_attestations'] for x in collocations),evidence_source_files=len({e['source']['source_path'] for e in evidence_rows}),distinct_example_texts=len({e['text'] for e in evidence_rows}),distinct_example_source_pointers=len({(e['source']['source_path'],e['source']['json_pointer']) for e in evidence_rows}),excluded_overgeneralizations=excluded,canonical_relation_types_added=0,sha256={n:sha(OUT/n) for n in ('semantic-relations.json','collocations.json')})
(OUT/'build-results.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
