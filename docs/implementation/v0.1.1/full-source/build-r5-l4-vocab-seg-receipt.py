import json,hashlib,pathlib,re
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r5-l4-lesson02-audio-receipt.json')=='aa7f50abac495d886db7dc06269db2d60804ace5ace55bc3ecef4063fecf7a83'
raw=json.load(open('r5-l4-vocab-seg-raw.json'));baseline=json.load(open('r5-l4-lesson02-asr-raw.json'))
assert raw['model_files']==baseline['model_files']
refs={2:['房东','出租','房租','收拾','租','嗯','亮','就是'],4:['种','周围','不过','毕业','恐怕','热闹','入住']}
norm=lambda t:re.sub(r'[\s,，。！!、]+','',t.translate(str.maketrans('東圍熱鬧種畢業','东围热闹种毕业')))
rows=[]
for r in raw['results']:
 t=r['track'];b=next(x for x in baseline['results'] if x['track']==t);assert r['audio_sha256']==b['audio_sha256']
 expected=refs[t];assert len(r['windows'])==2*len(expected)
 tok=[norm(x) for s in b['segments'] for x in re.split(r'[,，、。！!\s]+',s['text']) if x.strip()]
 old=[w for w in expected if w in tok]
 windows=[];hit=[]
 for i,s in enumerate(r['windows']):
  text=norm(s['text']);w=expected[i//2];exact=text==w
  if exact:hit.append(w)
  windows.append({'start':s['start'],'end':s['end'],'expected_word':w,'recognized_text':text if len(text)<=12 else None,'recognized_character_count':len(text),'recognized_text_sha256':hashlib.sha256(text.encode()).hexdigest(),'exact_text_match':exact,'position_scope':'ORDERED_PAIR_HYPOTHESIS_NOT_MANUAL_BOUNDARY'})
 rows.append({'track':t,'audio_sha256':r['audio_sha256'],'pdf_page':23 if t==2 else 25,'reference_words':expected,'baseline_exact_distinct_words':old,'segmented_exact_distinct_words':[w for w in expected if w in hit],'baseline_elapsed_seconds':b['elapsed_seconds'],'segmented_elapsed_seconds':r['elapsed_seconds'],'window_count':len(windows),'matching_windows':len(hit),'windows':windows,'disposition':'SEGMENTATION_IMPROVES_BOUNDED_TEXT_MATCH_RETAIN_HOLD'})
counts={'tracks_reprocessed':2,'new_tracks_processed':0,'distinct_reference_words':sum(len(r['reference_words']) for r in rows),'baseline_distinct_exact_matches':sum(len(r['baseline_exact_distinct_words']) for r in rows),'segmented_distinct_exact_matches':sum(len(r['segmented_exact_distinct_words']) for r in rows),'speech_window_candidates':sum(r['window_count'] for r in rows),'ordered_window_exact_matches':sum(r['matching_windows'] for r in rows),'baseline_processing_seconds':sum(r['baseline_elapsed_seconds'] for r in rows),'segmented_processing_seconds':sum(r['segmented_elapsed_seconds'] for r in rows),'human_listening_accepted':0,'cumulative_asr_tracks':15,'word_track_holds':8}
assert counts['distinct_reference_words']==15 and counts['speech_window_candidates']==30
assert counts['baseline_distinct_exact_matches']==5 and counts['segmented_distinct_exact_matches']==12 and counts['ordered_window_exact_matches']==20,counts
out={'task':'R5-L4-AUDIO','status':'BOUNDED_PAIRED_SEGMENTATION_EXPERIMENT_RETAINS_HOLD','pins':{'audio_receipt_sha256':sha('r5-l4-lesson02-audio-receipt.json'),'textbook_sha256':sha('upper.pdf'),'execution_script_sha256':sha('run-r5-l4-vocab-segmentation.py'),'temporary_raw_sha256':sha('r5-l4-vocab-seg-raw.json')},'model_files':raw['model_files'],'settings':raw['settings'],'counts':counts,'records':rows,'methodology':'M09.4/M09.5: 相同音频与模型配对比较，静音中点划窗后独立解码；精确词形对齐不以子串计数，区分覆盖与重复；声学窗口与双次朗读顺序为待人工核定假设。','limitations':['仅两条选定失败音轨的探索性比较，非代表性准确率；参考词表不作模型提示。','分段仍有长重复、同音及英文误识；20/30为按预期双次顺序的文字匹配，不是实际声调或发音核定。','两轨维持HOLD；不新增已处理轨数、人工听辨数或正式资格。']}
P('r5-l4-vocab-seg-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(counts)
