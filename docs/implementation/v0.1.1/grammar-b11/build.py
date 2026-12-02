"""Build an exact HSK construction-to-lexeme evidence map from the B10 snapshot."""
import collections,hashlib,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[4]
B10=ROOT/'knowledge/v0.1.1/chinese-integrated-b10'
D=pathlib.Path(__file__).resolve().parent
V='0.1.1-hsk-integrated-b10'
M_SHA='eef2f99a6c2d07a9660812fe04883ec53777ede2e28d2178558c17c73a38c6d2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def ref(r):return dict(package_id='chinese',version=V,kind=r['kind'],owner=r['owner'],stable_id=r['stable_id'])
def find_span(text,form,start=0):
 i=text.find(form,start)
 return [i,i+len(form)] if i>=0 else None
def main():
 m=B10/'chinese.manifest.json';need(sha(m)==M_SHA,'B10 manifest pin')
 records=[]
 for f in json.loads(m.read_text())['files']:
  if f['format']!='JSONL_RECORDS':continue
  q=B10/f['path'];need(sha(q)==f['sha256'],'B10 shard hash '+f['path'])
  records+=list(map(json.loads,q.read_text().splitlines()))
 idx={(r['kind'],r['stable_id']):r for r in records}
 lex=collections.defaultdict(list);sense=collections.defaultdict(list);cons={}
 for r in records:
  if r['kind']=='Lexeme':lex[r['lemma']].append(r)
  elif r['kind']=='Sense':sense[r['lexeme_ref']['stable_id']].append(r)
  elif r['kind']=='Construction':cons[r['stable_id']]=r
 src_cache={}
 def source(p):
  k=(p['source_path'],p['source_sha256'])
  if k not in src_cache:
   q=ROOT/p['source_path'];need(q.is_file() and sha(q)==p['source_sha256'],'source hash '+p['source_path']);src_cache[k]=json.loads(q.read_text())
  x=src_cache[k]
  for part in p['json_pointer'][1:].split('/'):
   if not part:continue
   part=part.replace('~1','/').replace('~0','~');x=x[int(part)] if isinstance(x,list) else x[part]
  return x
 def options(form):
  out=[]
  for l in lex[form]:
   for s in sense[l['stable_id']]:out.append((l,s))
  return out
 def select(form,text,i,cands):
  opts=options(form)
  if len(opts)==1:return opts[0], 'UNIQUE_EXACT_LEXEME_SENSE'
  after=text[i+len(form):i+len(form)+10];before=text[max(0,i-8):i]
  wanted=None
  if form=='坐':
   wanted='乘坐交通工具' if after.startswith(('车','地铁','公交')) else '使身体处于坐姿'
  elif form=='在':
   if before.endswith(('坐','放')) or text.startswith('老师在医院工作',max(0,i-2)):wanted='引出动作发生的处所'
   elif text.startswith('公园在学校北边',max(0,i-2)):wanted='表示人或物所处地点'
  elif form=='和':wanted='连接同层级名词性成分'
  elif form=='包':wanted='盛放携带物品的袋状容器'
  elif form=='长':wanted='长度相对大'
  elif form=='天':wanted='按日计量时间' if before.endswith('每') else '地面上方可见的天空'
  elif form=='看':
   if after.startswith('书') or ('这本书' in after):wanted='阅读文字材料'
  elif form=='还是':
   if '坐车吧' in after or before.endswith('我们'):wanted='比较方案后倾向某一选择'
   else:wanted='在选择问句中连接备选项'
  elif form=='上':wanted='从低处移往高处' if after.startswith('车') else '参照对象的上方或表面'
  elif form=='张':wanted='用于纸张、桌面等常见平展物品计数'
  elif form=='画':wanted='绘制形成的图画' if before.endswith('张') else None
  elif form=='得':wanted='连接动词和描写表现的补语'
  elif form=='考试':wanted='用于评价知识或能力的考查活动'
  elif form=='比':wanted='引出比较对象'
  elif form=='练习':wanted='为学习或提高能力而反复实践'
  elif form=='有':wanted='指出某处存在某人或某物' if before.endswith('桌上') else '表示领有某物'
  elif form=='工作':wanted='从事工作活动'
  elif form=='点':wanted='表示钟点时间' if before[-1:] in '一二三四五六七八九十两' else None
  elif form=='会':wanted='表示学会的技能'
  elif form=='可以':wanted='表示在情境中获准'
  elif form=='高':wanted='垂直高度相对大'
  elif form=='因为':
   matched=[x for x in opts if x[1]['part_of_speech']=='连词']
   if len(matched)==1:return matched[0],'CONTEXT_BOUNDED_POS_SELECTION'
  elif form=='就':wanted='在明确的时序构式中' if before.endswith('课') else '在假设条件之后引出结果'
  elif form=='家':wanted='居住或家庭生活的所在'
  elif form=='过':
   if before.endswith('去'):wanted='表示以往有某种经历'
  elif form=='快':wanted='速度相对大'
  elif form=='把':wanted='在处置式中将受事提前至动作前'
  elif form=='跟':wanted='引出共同参与动作的人'
  elif form=='小':
   if after[:1] in '李林王':wanted='在部分称谓前表示亲切等关系'
  elif form=='起':
   if before.endswith('明天'):wanted=None
   elif before.endswith('早'):wanted='由低位或坐卧状态向上移动'
  elif form=='练习':wanted='为学习或提高能力而反复实践'
  if wanted:
   matched=[x for x in opts if wanted in x[1]['gloss']]
   if len(matched)==1:return matched[0],'CONTEXT_BOUNDED_SENSE_SELECTION'
  return None,'AMBIGUOUS_OR_UNSUPPORTED_SENSE'
 # Compounds which must not be split into misleading single-character lexemes.
 blocked={
  '小李':'PROPER_NAME_NOT_A_GENERAL_LEXEME','小林':'PROPER_NAME_NOT_A_GENERAL_LEXEME','小王':'PROPER_NAME_NOT_A_GENERAL_LEXEME',
  '市场':'LEXEME_GAP_DO_NOT_SPLIT','进场':'LEXEME_GAP_DO_NOT_SPLIT','拿走':'RESULTATIVE_COMPOUND_NOT_IN_B10','记住':'RESULTATIVE_COMPOUND_NOT_IN_B10','上车':'TRANSPORT_COMPOUND_NOT_YET_SENSED','北京':'PROPER_PLACE_NAME_NOT_A_GENERAL_LEXEME',
 }
 blocked_forms=sorted(blocked,key=lambda x:(-len(x),x))
 forms=sorted(lex,key=lambda x:(-len(x),x))
 # Common reduplication is mapped to the base sense without pretending the surface is a separate lexeme.
 aabb={'干干净净':('干净','H03.B05.L0636.SENSE')}
 bound_forms={'桌':('桌子','H03.B03.L0295','H03.B03.L0295.SENSE')}
 mappings=[];total_occ=total_unmapped=total_ambiguous=0
 for cid,c in sorted(cons.items()):
  p=next((x for x in c['provenance'] if isinstance(source(x),dict) and isinstance(source(x).get('example'),str)),None)
  need(p is not None,'no exact example source '+cid)
  src=source(p);text=src['example']
  occ=[];unmapped=[];ambiguous=[];skip_positions={};i=0
  while i<len(text):
   if i in skip_positions:
    i=skip_positions[i];continue
   # Ignore punctuation and whitespace as separators, not lexical items.
   if text[i].isspace() or text[i] in '，。！？；：、“”‘’（）()《》':
    i+=1;continue
   if text.startswith('起',i) and text[:i].endswith('明天'):
    unmapped.append(dict(surface='起',span=[i,i+1],reason='TEMPORAL_ONSET_FUNCTION_NOT_SEPARATELY_SENSED'));i+=1;continue
   if text.startswith('出来',i) and text[:i].endswith('得'):
    unmapped.append(dict(surface='出来',span=[i,i+2],reason='POTENTIAL_RESULTATIVE_COMPLEMENT_NOT_SUPPORTED_BY_DIRECTIONAL_SENSE'));i+=2;continue
   bf=next((f for f in bound_forms if text.startswith(f+'上',i)),None)
   if bf:
    base,lid,sid=bound_forms[bf];l=next(x for x in lex[base] if x['stable_id']==lid);s=next(x for x in sense[lid] if x['stable_id']==sid)
    occ.append(dict(surface=bf,span=[i,i+len(bf)],base_form=base,match_mode='BOUND_FORM',lexeme_ref=ref(l),sense_ref=ref(s),part_of_speech=s['part_of_speech'],sense_gloss=s['gloss'],resolution='CONTEXT_BOUNDED_SHORT_FORM_BEFORE_LOCATIVE'))
    i+=len(bf);continue
   b=next((f for f in blocked_forms if text.startswith(f,i)),None)
   if b:
    sp=[i,i+len(b)];unmapped.append(dict(surface=b,span=sp,reason=blocked[b]));i+=len(b);continue
   a=next((f for f in aabb if text.startswith(f,i)),None)
   if a:
    base,id=aabb[a];l=next(x for x in lex[base] if x['stable_id']=='H03.B05.L0636');s=next(x for x in sense[l['stable_id']] if x['stable_id']==id)
    occ.append(dict(surface=a,span=[i,i+len(a)],base_form=base,match_mode='AABB_REDUPLICATION',lexeme_ref=ref(l),sense_ref=ref(s),part_of_speech=s['part_of_speech'],sense_gloss=s['gloss'],resolution='EXPLICIT_MORPHOLOGICAL_FORM'))
    i+=len(a);continue
   # Split separable 离合词 across intervening aspect/duration material, but retain one lexical identity.
   if text.startswith('睡了八个小时觉',i):
    pair=options('睡觉');need(len(pair)==1,'sleep lexeme must be unique');l,s=pair[0];sp1=find_span(text,'睡',i);sp2=find_span(text,'觉',sp1[1]);need(sp1 and sp2,'separable 睡觉 evidence')
    occ.append(dict(surface='睡...觉',span_parts=[sp1,sp2],base_form='睡觉',match_mode='SEPARABLE_LEXEME',lexeme_ref=ref(l),sense_ref=ref(s),part_of_speech=s['part_of_speech'],sense_gloss=s['gloss'],resolution='CONSTRUCTION_SUPPORTED_SEPARABLE_FORM'))
    skip_positions[sp2[0]]=sp2[1];i=sp1[1];continue
   f=next((x for x in forms if text.startswith(x,i)),None)
   if f:
    chosen,why=select(f,text,i,options(f))
    if chosen:
     l,s=chosen;occ.append(dict(surface=f,span=[i,i+len(f)],match_mode='EXACT',lexeme_ref=ref(l),sense_ref=ref(s),part_of_speech=s['part_of_speech'],sense_gloss=s['gloss'],resolution=why))
