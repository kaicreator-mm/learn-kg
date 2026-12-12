"""Actual 7–9 source-member projection; not canonical semantics or per-level mapping."""
import pathlib,hashlib,json,re,collections,pymupdf
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
src=R/'syllabus.pdf';assert sha(src)=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
doc=pymupdf.open(src);rows=[];errors=[]
for pn in range(215,355):
 p=doc[pn-1];lines=p.get_text('blocks')[0][4].splitlines()
 # Ordinals and level are distinct adjacent cells; final cell may legitimately be blank.
 starts=[i for i in range(len(lines)-1) if re.fullmatch(r'\d{4,5}',lines[i]) and lines[i+1]=='7-9']
 expected=list(range(5401+40*(pn-215),5441+40*(pn-215)))
 actual=[int(lines[i]) for i in starts]
 if actual!=expected:errors.append([pn,'ORDINAL_SET',actual]);continue
 for j,i in enumerate(starts):
  v=lines[i+2:starts[j+1] if j+1<len(starts) else len(lines)]
  if len(v) not in (2,3) or not re.search(r'[\u3400-\u9fff]',v[0]):
   errors.append([pn,int(lines[i]),v]);continue
  rows.append({'id':'R5.AUX79.V'+lines[i],'group':'7-9','ordinal':int(lines[i]),'form':v[0],'pinyin':v[1],'pos':v[2] if len(v)==3 else None,'pdf_page':pn,'status':'SOURCE_MEMBER_CANDIDATE'})
chars={}
for kind,lo,hi,expected in [('READ',370,376,1148),('WRITE',382,384,500)]:
 a=[]
 for pn in range(lo,hi+1):
  p=doc[pn-1];t=p.get_text()
  for n,c in re.findall(r'(?m)^\s*(\d+)\.\s*([\u3400-\u9fff\U00020000-\U0002FA1F])\s*$',t):
   a.append({'id':f'R5.AUX79.{kind}.{int(n):04d}','group':'7-9','ordinal':int(n),'glyph':c,'pdf_page':pn,'status':'SOURCE_MEMBER_CANDIDATE'})
 assert [r['ordinal'] for r in a]==list(range(1,expected+1)),(kind,len(a))
 chars[kind]=a
tasks=[]
for pn in range(48,58):
 for t in doc[pn-1].get_text().splitlines():
  if re.match(r'^[一二三四五六七八九十]+、',t):
   tasks.append({'id':f'R5.AUX79.T{len(tasks)+1:02d}','group':'7-9','title':t.split('、',1)[1],'pdf_page':pn,'status':'SOURCE_TASK_HEADING_CANDIDATE'})
assert len(tasks)==30
# Original examples only for common constructions visible in the source, not full semantic certification.
examples=[(404,'换句话说','用另一种方式重述','预算不足。换句话说，我们需要缩小项目范围。'),(405,'综上所述','归纳前文','综上所述，方案还需要一次试验。'),(405,'视……而定','说明结果依赖条件','出发时间视天气而定。'),(405,'仅次于X','限定比较次序','这座城市的人口在本省仅次于省会。'),(406,'所谓……，就是……','给出解释','所谓独立复测，就是不提供原来的提示再做新题。'),(406,'与其……，宁愿/宁可……','比较取舍','与其仓促提交，我宁愿再检查一遍。'),(406,'宁可/宁愿……，也不……','表达取舍','我宁可多花一点时间，也不省略必要的检查。'),(406,'别看……，……','表面印象与事实对照','别看这个工具小，它能解决不少问题。'),(406,'无论……与否，都……','不同条件下结果一致','无论计划通过与否，都要记录讨论结果。'),(406,'幸亏/幸好……，不然/否则……','实际有利条件与反事实后果','幸好提前备份了数据，否则就要重新整理。'),(406,'一来……，二来……，三来……','分项说明理由','一来材料齐全，二来人员充足，三来时间合适。')]
grammar=[]
for pn,pattern,gloss,ex in examples:
 assert pattern in doc[pn-1].get_text(),(pn,pattern)
 grammar.append({'id':f'R5.AUX79.G{len(grammar)+1:02d}','source_pattern':pattern,'pdf_page':pn,'project_gloss':gloss,'original_example':ex,'status':'PROJECT_AUTHORED_CANDIDATE'})
print('vocab extracted',len(rows),'errors',len(errors),errors[:6])
assert len({r['ordinal'] for r in rows})==len(rows)
nav=json.load(open(R/'r5-b044/unified-navigation.json'))
lower=collections.defaultdict(list)
for i,r in nav['members'].items():
 f=r['raw'].get('form')
 if f:lower[f].append(i)
cross=[{'aux_id':r['id'],'existing_member_ids':lower[r['form']],'relation':'EXACT_FORM_ONLY_NO_SENSE_EQUIVALENCE'} for r in rows if r['form'] in lower]
counts={'vocabulary_rows':len(rows),'vocabulary_expected':5600,'vocabulary_unresolved':5600-len(rows),'reading_members':len(chars['READ']),'writing_members':len(chars['WRITE']),'task_headings':len(tasks),'representative_grammar':len(grammar),'same_form_navigation':len(cross)}
dump(H/'aux79.json',{'source_sha256':sha(src),'source_group':'7-9','counts':counts,'vocabulary':rows,'characters':chars,'tasks':tasks,'grammar_examples':grammar,'same_form_navigation':cross,'unresolved':errors,'limits':['联合级不拆分7/8/9；源成员不是义项或专业核定；词性原空保留；仅代表性语法实例，不宣称完整语法/话题或描述符覆盖。','同形导航不代表同义或先修。','未新增规范记录，内部研究使用。']})
print(counts)
