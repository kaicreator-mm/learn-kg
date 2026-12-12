import json,hashlib,pathlib,collections
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('descriptor05.json')=='eab84285235758a378f49368cd2e656b03da61cce7510e9fc81cf942a24ca83a'
assert sha('syllabus.pdf')=='ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941'
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('reconstructed-parent/chinese.manifest.json')=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
assert sha('c4-output/r4-c4-candidate-route-index.json')=='85f48926b1854a677650ec3bb380dfeec87f7ac090e78d1b0c6ae0643d4d02d4'
by={}
for f in json.load(open('reconstructed-parent/chinese.manifest.json'))['files']:
 p=P('reconstructed-parent')/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for l in p.open():
   r=json.loads(l);assert r['stable_id'] not in by;by[r['stable_id']]=r
assert len(by)==53667
assert sha('lower.pdf')=='ca041a0ff1cad6ec64bbceb7eb89dde0c8e9907e1fc5bb05d8b1d574ef0f562f'
assert sha('r4-c4-learning-fixtures04.json')=='72f771dc45052e1ee50db852ff878cd7fda943304d1129b9953ff6db3fc7256b'
a=json.load(open('descriptor05.json'));idx=json.load(open('c4-output/r4-c4-candidate-route-index.json'));members={r['ordinal']:r for r in idx['members']}
tasks={r['ordinal']:r for r in a['targets']}; inp=json.load(open('r4-c4-learning-fixtures05-input.json'));assert {r['n'] for r in inp}==set(tasks)=={20,21,22,23,24}
out=[];counts=collections.Counter()
for t in inp:
 n=t['n'];src=tasks[n];target=src['member_id'];mats={k:{'material_id':f'R4C4.T{n:02}.M{k}','genre':g,'text':text,'provenance':'PROJECT_AUTHORED_GEOGRAPHY_AND_TEXTBOOK_CONTEXT' if n==20 else 'PROJECT_AUTHORED_FICTIONAL_OR_PRACTICE_MATERIAL'} for k,g,text in t['materials']}
 refs=[]
 for i in t['words']:
  m=members[i];assert m['disposition']=='CANDIDATE'
  route=[r for r in idx['routes'] if r['ordinal']==i and r['task_member_id']==target and r['status']=='CANDIDATE_NOT_QUALIFIED'];assert len(route)==1,(n,i)
  word=next(f['value'] for f in by[m['member_id']]['raw_fields'] if f['name']=='form')
  assert any(word in x['text'] for x in mats.values()),(n,word)
  refs.append({'form':word,'member_id':m['member_id'],'sense_id':m['historical_sense_id'],'route_id':route[0]['route_id'],'role':'OPTIONAL_VOCABULARY_SUPPORT'})
 desc={r['ordinal']:r for r in src['descriptors']};assert len(t['items'])==len(desc)
 fixtures=[]
 for i,k,prompt,answer,typ,boundary in t['items']:
  d=desc[i];mode=d['modality'].replace('_CANDIDATE','');counts[mode]+=1
  assert k in mats and answer and prompt
  assert mode!='LISTEN' or mats[k]['genre']=='LISTEN_SCRIPT'
  fixtures.append({'id':f'R4C4.T{n:02}.D{i:02}.FIX01','descriptor_ordinal':i,'descriptor_sha256':d['sha256'],'modality':mode,'prior_route_task':d['task'],'textbook_route_refs':[{'id':x,**a['evidence'][x]} for x in d['evidence_refs']],'material_id':mats[k]['material_id'],'additional_material_ids':[mats['B']['material_id']] if False else [],'prompt':prompt,'reference_points':answer,'evaluation_type':typ,'assessment_boundary':boundary,'delivery':'FACILITATOR_READ_ALOUD_NOT_RECORDED' if mode=='LISTEN' else 'TEXT_OR_INTERACTION_NOT_EXECUTED','status':'AUTHORED_NOT_EXECUTED'})
 assert {f['descriptor_ordinal'] for f in fixtures}==set(desc)
 out.append({'task_ordinal':n,'task_member_id':target,'title':src['title'],'materials':list(mats.values()),'optional_vocabulary_support':refs,'fixtures':fixtures,'remaining_scope':src['remaining_scope']})
assert counts=={'LISTEN':5,'SPEAK':9,'READ':5,'WRITE':4},counts
fs=[f for t in out for f in t['fixtures']];assert len({f['id'] for f in fs})==23
d={'task':'R4-C4','stage':'DESCRIPTOR_LEARNING_FIXTURES_BATCH_05','status':'AUTHORED_NOT_EXECUTED','parent_ref':'2911669c7605bdaa7a3b154950fc467604564740','sources':{'descriptor_route_batch_sha256':sha('descriptor05.json'),'syllabus_sha256':sha('syllabus.pdf'),'syllabus_pages_visually_read':[28,29],'upper_sha256':sha('upper.pdf'),'lower_sha256':sha('lower.pdf'),'lower_pdf_pages_visually_read':[119,123],'textbook_scope':'继承第05批上下册18页证据，本批重读考纲及下册119、123页，另补常识性地理介绍，未核定民族统计。','base_route_sha256':sha('c4-output/r4-c4-candidate-route-index.json')},'tasks':out,'counts':{'tasks':len(out),'descriptor_fixtures':len(fs),'materials':sum(len(t['materials']) for t in out),'optional_vocab_routes':sum(len(t['optional_vocabulary_support']) for t in out),'modality_counts':dict(counts),'cumulative_descriptor_fixtures_with_prior_task25_26':len(fs)+json.load(open('r4-c4-learning-fixtures04.json'))['counts']['cumulative_descriptor_fixtures_with_prior_task25_26'],'total_syllabus_descriptors':139,'qualified_descriptors_added':0,'executed_learner_tasks':0},'methodology':{'id':'M09.3','lesson':'从已定位描述到可执行素材、提示、参考要点和开放评价边界；听力脚本不冒充音频；允许跨技能复用素材但分别记录施测方式；问答与独立陈述分开；补充省市介绍、商业服务说明、社会调查、作品简介与比赛报告；区分真实地理常识和虚构场景、预约与完成、样本与总体、计划与结果；内容评价与观点/隐私分开；词汇支持仅作可选，不规定必须使用。'},'limitations':['23项原创练习尚未独立语义验收、实际施测或录音。教材两页复查仅支持旅行文化语境，不新增词汇定位或民族分布核定。','与既有任务1–19及25/26的101项候选合计124/139描述有具体素材练习；不等于完整考纲子主题覆盖或能力验收。','50义项HOLD、296教材位置及正式发布仍未完成。']}
P('r4-c4-learning-fixtures05.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(d['counts']);print('SHA256',sha('r4-c4-learning-fixtures05.json'))
