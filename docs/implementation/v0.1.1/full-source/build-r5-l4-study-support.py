"""Bounded optional vocabulary support for 10 previously unlinked authored fixtures."""
import hashlib,json,pathlib
import r5_d1234_study_routes as base
P=pathlib.Path
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
assert sha('r5_d1234_study_routes.py')=='6c09a03fe1734e7d8977021f0e7aa1d98c328447b6d87df218e3f01101dbdf67'
assert sha('r5-d1234-study-routes-receipt.json')=='bb2255cf284c92662303cac001ed4a7f68f68933baa39d839642c4967c175634'
d=base.load(P('r5-d1234-portable-verify'))
m,forms,rev,cat,tasks,links,*_=d
prior=read('r5-d1234-study-routes-receipt.json')
missing={i for i,v in links.items() if not v};assert missing==set(prior['fixtures_without_support'])
inputs=read('r5-l4-study-support-input.json');assert {i for i,_ in inputs}==missing and len(inputs)==10
records=[]
for fid,items in inputs:
 f=cat[fid];assert f['level']==4 and not links[fid]
 assert len(items)==4 and len({w for w,_ in items})==4
 for w,anchor in items:
  assert w in anchor
  loc=[{'kind':'PROMPT','anchor':anchor}] if anchor in f['prompt'] else []
  loc += [{'kind':'MATERIAL','material_id':x['material_id'],'anchor':anchor} for x in f['materials'] if anchor in x['text']]
  assert loc,(fid,w,anchor)
  choices=[(mid,k['knowledge']) for mid in forms[w] if m[mid]['section']=='HSK词汇大纲' for k in m[mid]['knowledge'] if k['scope']=='RESEARCH_BASE_CANDIDATE' and k['knowledge']['kind']=='Sense' and k['knowledge']['status']=='CANDIDATE']
  assert len(choices)==1,(w,choices)
  mid,k=choices[0]
  assert m[mid]['raw']['form']==w
  records.append({'fixture_id':fid,'fixture_descriptor_sha256':f['descriptor_sha256'],'fixture_source_sha256':f['source_sha256'],'member_id':mid,'knowledge_id':k['stable_id'],'form':w,'source_level':m[mid]['level'],'gloss':k.get('gloss',k.get('content',{}).get('gloss')),'witness':loc,'role':'OPTIONAL_STUDY_SUPPORT','relation':'IMPLEMENTER_CONTEXT_BOUND_CANDIDATE','textbook_context_refs':f.get('textbook_refs',[]),'qualification':'NONE'})
assert len(records)==40 and all(r['gloss'] for r in records)
out={'status':'IMPLEMENTER_CONTEXT_BOUND_CANDIDATES','base_manifest_sha256':base.PIN,'base_routes_receipt_sha256':sha('r5-d1234-study-routes-receipt.json'),'records':records,'methodology':'M09.5: 用原练习正文或任务提示短锚点与考纲词义原身份绑定；不跨义项猜测，不将低级词汇重归级，不将可选支持当作先修或测评因果。','limitations':['原创练习材料中的词义支持，并非教材原句、音频转写或新增正式规范关系。','实施者候选，独立专业资格未授予；完整历史教材和发音缺口保持。']}
P('r5-l4-study-support-candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('records',len(records),'fixtures',len(missing),'levels',__import__('collections').Counter(r['source_level'] for r in records))
