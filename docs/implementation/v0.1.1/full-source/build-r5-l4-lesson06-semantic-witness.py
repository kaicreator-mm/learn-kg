"""Bind actual textbook contexts to existing scoped research endpoints; no mapping mutation."""
import json,pathlib,hashlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('scoped-semantic-output/r4-c4-scoped-semantic-query-index.json')=='706e2d64b7d7330f039120761bb85dda0dbb5e72106884a193311d3c60d65255'
ix=read('scoped-semantic-output/r4-c4-scoped-semantic-query-index.json')
spec=[
(1049,'步','H03.R4C4.SUPP.V01049.S01',76,'一步一步','程序过程中的步骤，不是步行距离。'),
(1050,'部','H03.R4C4.SUPP.V01050.S01.CLAIM',76,'国际部','医院部门构词，不是影视作品量词。'),
(1274,'光','H03.R4C4.SUPP.V01274.S01',74,'光吃药','范围副词，仅限语言用法，不授予医疗建议资格。'),
(1464,'厉害','H03.R4C4.SUPP.V01464.S01.CLAIM',70,'咳得很厉害','症状程度补语，不是能力评价，不判断病因。'),
(1641,'身','H03.R4C4.SUPP.V01641.S01.CLAIM',74,'身上','身体位置，不是衣物计量。'),
(1641,'身','H03.R4C4.SUPP.V01641.S02.CLAIM',74,'一身汗','覆盖范围，不是衣物套数。'),
(1743,'通','H03.R4C4.SUPP.V01743.S01.CLAIM',76,'语言不通','语言交流状态，不是道路通行。')]
rows=[]
for ordinal,form,k,page,anchor,b in spec:
 mid=f'H04.B21J.V{ordinal:05}.MEMBER';q=next(r for r in ix['records'] if r['member_id']==mid and r['knowledge_id']==k)
 assert q['scope']=='RESEARCH_ONLY_NO_FORMAL_MAPPING' and k not in ix['inactive_senses']
 rows.append({'member_id':mid,'form':form,'knowledge_id':k,'prior_decision':q['decision'],'pdf_page':page,'printed_page':page-10,'short_anchor':anchor,'boundary':b,'status':'DIRECT_CONTEXT_CORROBORATION_EXISTING_SCOPED_CANDIDATE'})
assert len(rows)==7 and len({r['member_id'] for r in rows})==6
out={'task':'R5-L4-SEM','status':'DIRECT_CONTEXT_WITNESS_RECONCILIATION','source_pins':{'textbook_sha256':sha('upper.pdf'),'scoped_index_sha256':sha('scoped-semantic-output/r4-c4-scoped-semantic-query-index.json')},'counts':{'existing_scoped_endpoints_corroborated':7,'distinct_members':6,'pages_read':4,'new_canonical_records':0,'formal_mapping_changes':0},'records':rows,'additional_observations':[{'form':'表','pdf_page':72,'anchor':'这张表','decision':'HISTORICAL_FORM_SENSE_SUPPORT_ONLY'},{'form':'收费','pdf_page':76,'anchor':'收费比较高','decision':'NOMINAL_CONTEXT_NOT_DIRECT_VERB_WITNESS'},{'form':'有效','pdf_page':74,'anchor':'更有效','decision':'PREDICATIVE_USE_SUPPORT_ONLY_NOT_MEDICAL_EFFICACY_EVIDENCE'}],'methodology':'M09.5: 以教材短锚点区分同形历史义与已限定增补义；跨模态文本证据不提升声学资格；不将已有证据重复计为新增覆盖。','limitations':['7项为既有研究端点的教材语境回读，不新增语义映射、独立验收或正式教材覆盖计数。','保留原四P1及全部HOLD。']}
P('r5-l4-lesson06-semantic-witness.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['counts'])
