"""Full inventory ASR completion; bounded seventh lesson anchor comparison.
Lessons 8–10 require detailed human-readable source comparison, not assumed matches."""
import json,hashlib,pathlib,collections
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
assert sha('r5-l4-lesson06-audio-receipt.json')=='bc8499e97e899ef1bfe4ce97d778254c4388fbea13a3107ee5f7a461357e1571'
prev=read('r5-l4-lesson06-audio-receipt.json');assert prev['counts']['cumulative_asr_tracks']==47
inventory=read('r4-c4-audio-technical-inventory.json')['records'];assert len(inventory)==77
inv={(r['lesson'],r['track']):r for r in inventory}
assert len(inv)==77
raw=read('r5-l4-remaining-asr-raw.json');assert len(raw['results'])==30
refs={1:[('市场调查','市場調查'),('内容方面','內容方面'),('客户真正的想法','客戶真正的想法')],3:[('下周去上海出差','下周去上海出差'),('新产品的看法','新產品的看法'),('提前准备好问题','提前準備好問題')],5:[('产品的优缺点','產品的優缺點'),('实际效果并不理想','實際效果並不理想'),('不同客户的想法','不同客户的想法')],7:[('经常换工作','經常換工作'),('专业知识','專業知識'),('管理方式','管理方式')]}
errors={1:['邮箱误识有鄉','网店误识網電','按时误识暗時'],3:['采访误识台灣'],5:['谈成了一笔生意错识','面对不同客户时误识是'],7:['适应新工作错识','工资误识公子','重视学习误识正式學習']}
rows=[];seen=set()
for r in raw['results']:
 l,t=r['lesson'],r['track'];k=(l,t)
 assert k not in seen and l>=7;seen.add(k)
 v=inv[k];assert r['audio_sha256']==v['sha256'] and r['filename']==v['filename'] and r['duration_seconds']==v['duration_seconds'] and v['decode_status']=='PASS'
 seg=r['segments'];assert seg and all(s['start']<=s['end'] and s['text'].strip() for s in seg)
 anchors=[]
 if l==7 and t%2:
  for expected,rec in refs[t]:
   s=next(x for x in seg if rec in x['text'])
   anchors.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
  assert [a['segment_start_seconds'] for a in anchors]==sorted(a['segment_start_seconds'] for a in anchors)
 page=82+2*((t-1)//2) if l==7 else None
 rows.append({'lesson':l,'track':t,'filename':r['filename'],'audio_sha256':r['audio_sha256'],'drive_file_id':v['drive_file_id'],'duration_seconds':r['duration_seconds'],'asr_elapsed_seconds':r['elapsed_seconds'],'segment_count':len(seg),'raw_segment_digest':hashlib.sha256(json.dumps(seg,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf')} if page else None,'short_anchor_matches':anchors,'observed_asr_errors':errors.get(t,[]) if l==7 and t%2 else None,'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE' if anchors else 'HOLD_WORD_LEVEL_QUALIFICATION_NOT_VERIFIED' if not t%2 else 'ASR_COMPLETE_DETAILED_TEXT_COMPARISON_PENDING','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
assert seen=={k for k in inv if k[0]>=7}
# Confirm all 47 previous tracks by inventory identity and actual historical receipt chain.
names=['r4-c4-audio-asr-pilot-receipt.json']+[f'r5-l4-lesson{i:02}-audio-receipt.json' for i in range(2,7)]
history={}
for i,n in enumerate(names,1):
 d=read(n)
 for r in d['records']:
  k=(i,r['track']);assert k not in history and r['audio_sha256']==inv[k]['sha256'];history[k]=r['audio_sha256']
assert len(history)==47 and not set(history)&seen and set(history)|seen==set(inv)
counts=collections.Counter(r['disposition'] for r in rows)
assert counts=={'CONTENT_ANCHORS_ALIGNED_CANDIDATE':4,'HOLD_WORD_LEVEL_QUALIFICATION_NOT_VERIFIED':16,'ASR_COMPLETE_DETAILED_TEXT_COMPARISON_PENDING':10}
out={'task':'R5-L4-AUDIO','status':'ALL_77_AVAILABLE_TRACKS_ASR_COMPLETE_NOT_AUDIO_QUALIFIED','source_pins':{'technical_inventory_sha256':sha('r4-c4-audio-technical-inventory.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-remaining-asr-raw.json'),'execution_script_sha256':sha('run-r5-l4-audio-remaining.py'),'prior_receipts':{n:sha(n) for n in names}},'model_files':raw['model_files'],'packages':raw['packages'],'settings':raw['settings'],'counts':{'batch_asr_tracks':30,'batch_audio_seconds':round(sum(r['duration_seconds'] for r in rows),3),'batch_processing_seconds':round(sum(r['asr_elapsed_seconds'] for r in rows),3),'batch_text_anchor_aligned':4,'batch_anchor_matches':12,'batch_text_comparison_pending':10,'batch_vocabulary_holds':16,'cumulative_asr_tracks':77,'available_tracks':77,'cumulative_content_anchor_aligned':27,'cumulative_anchor_matches':81,'cumulative_text_comparison_pending':10,'cumulative_word_level_holds':40,'remaining_available_tracks_not_asr_processed':0,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 按实际库存身份精确对账77轨，缺轨不替换；批量无提示CPU转写与教材逐语境核对、人工听辨分开，未核内容保留待核。','limitations':['第8–10课低清预览不能作为精确教材正文证据；10条课文待精读及对齐，40词表发音HOLD。','77轨仅实际已有库存，不等于上下册全量；上册缺槽2-7、10-5、10-7仍按历史及库存定位，未证明不存在原源。','原音频及完整转写仅临时处理；正式音频关系、人工听辨及发音资格均未授予。']}
P('r5-l4-remaining-audio-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['counts'])
