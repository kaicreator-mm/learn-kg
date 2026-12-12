"""Implementer quality correction, not independent professional acceptance."""
import collections,hashlib,json,pathlib,re,copy
import pymupdf
import r5_l123_application_query_full as low
import r4_learning_loop as core
P=pathlib.Path;sha=core.sha
read=core.read
assert sha(P('syllabus.pdf'))=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha(P('r5_l123_application_query_full.py'))=='a8dc9b0efbc1af42af2272c0558b0f0beaa47044165c4d1e5dce7cd37344cc32'
cat=low.load(P('.'));doc=pymupdf.open('syllabus.pdf')
source={}
dag=read(P('task-dag-r5.json'))
for lev,pages in [(1,range(5,9)),(2,range(9,14)),(3,range(14,21))]:
 rows=[];cur=None
 for n in pages:
  for raw in doc[n-1].get_text().splitlines():
   s=raw.strip()
   if not s or s in ('汉考国际','汉','际') or s.isdigit() or s.startswith('HSK（'):continue
   if re.match(r'^[一二三四五六七八九十]+、',s):rows.append([]);cur=None
   elif s=='\uf0d8':cur=[];rows[-1].append(cur)
   elif cur is not None:cur.append(s)
 for n,descs in enumerate(rows,1):
  for i,d in enumerate(descs,1):source[lev,n,i]=hashlib.sha256(re.sub(r'\s+','',''.join(d)).encode()).hexdigest()
out=[]
for i,prompt,ref,mat,reason in read(P('r5-l123-focused-correction-input.json')):
 f=cat[i];k=(f['level'],f['task_ordinal'],f['descriptor_ordinal'])
 assert source[k]==f['descriptor_sha256'],k
 updates={'prompt':prompt,'reference':ref,'scope_notes':[reason]}
 if mat is not None:updates['materials']=[{'material_id':i+'.M.CORRECTED','genre':'ORIGINAL_TEXT','text':mat}]
 g=dict(f,**updates)
 assert g['descriptor_sha256']==f['descriptor_sha256'] and g['qualification']=='NONE'
 assert core.fixture_view(g,True)['reference']==ref and 'reference' not in core.fixture_view(g)
 if g['modality']=='LISTEN':assert not core.fixture_view(g)['materials']
 out.append({'fixture_id':i,'level':f['level'],'descriptor_sha256':f['descriptor_sha256'],'task_member_id':f['task_member_id'],'prior_fixture_sha256':core.content_hash(f),'source_file':f['source_path'],'source_sha256':f['source_sha256'],'json_pointer':f['json_pointer'],'original_reference':f['reference'],'original_prompt':f['prompt'],'updates':updates,'revised_fixture_sha256':core.content_hash(g),'disposition':'IMPLEMENTER_CORRECTED_CANDIDATE','reason':reason})
assert len(out)==10 and len({r['fixture_id'] for r in out})==10
assert collections.Counter(r['level'] for r in out)=={1:3,2:4,3:3}
d={'status':'IMPLEMENTER_CORRECTED_CANDIDATE_NOT_INDEPENDENT_ACCEPTANCE','source_pins':{'syllabus_sha256':sha(P('syllabus.pdf')),'base_consumer_sha256':sha(P('r5_l123_application_query_full.py'))},'counts':{'corrected_fixtures':10,'mixed_listen_oral':8,'self_contained_person_material':1,'written_interaction':1,'new_descriptor_members':0},'records':out,'methodology':'M09.5: 复合能力分项评价；不把重复陈述、赞同观点或单一标准措辞当成实际交际。补足输入依赖；原题及身份不变，目录版本更新，禁止将旧成绩静默迁移。','limitations':['仅实施者定向语义修正，不是独立专业验收；全部589描述候选分母不变。','二级图片菜单仍仅图标辅助，未授正式图文任务资格；实际听力和真实学习者未执行。']}
P('r5-l123-focused-correction.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(d['counts'])
