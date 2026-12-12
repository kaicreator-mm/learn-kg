import json,hashlib,pathlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
assert sha('r5-l4-lesson05-audio-receipt.json')=='678d9715bde474a601ef3bd224ef74110dcc3bbab2de0a86eed3f2e41eefe2b8'
raw=json.load(open('r5-l4-lesson06-asr-raw.json'));assert len(raw['results'])==8
prev=json.load(open('r5-l4-lesson05-audio-receipt.json'));assert prev['counts']['cumulative_asr_tracks']==39
inv={r['track']:r for r in json.load(open('r4-c4-audio-technical-inventory.json'))['records'] if r['lesson']==6}
refs={1:[('身体不舒服','身体不舒服'),('去医院检查一下','去医院检查一下'),('帮你翻译','帮你翻译')],3:[('外国朋友生病了','外國朋友生病了'),('家庭地址','家庭地址'),('护照去挂号','护照去挂号')],5:[('检查结果出来后','检查结果出来后'),('体温降下来','体温降下来'),('身体不那么难受了','身体不那么难受了')],7:[('看病的过程','看病的過程'),('国际部的收费比较高','國際部的收費比較高'),('合适的治疗方法','合適的治療方法')]}
errors={1:['咳得误识可得'],2:['咳嗽误识咳嗓','部分重复朗读合并'],3:['姓名误识性命','大厅误识大听'],4:['护士误识故事','国籍误识国际','大厅误识大庭'],5:['力气误识厉气','按时误识暗时','出了一身汗误识处理深汉'],6:['偶尔误识歐爾','身误识深','降误识將','打针误识打真','难受误识藍獸'],7:['语言误识與研','普通部误识普通步','一步一步误识一部一部'],8:['部、步误识不','通的重复合并']}
rows=[]
for r in raw['results']:
 t=r['track'];assert r['audio_sha256']==inv[t]['sha256'] and inv[t]['decode_status']=='PASS'
 page=70+2*((t-1)//2);anchors=[]
 for expected,rec in refs.get(t,[]):
  s=next(s for s in r['segments'] if rec in s['text'])
  anchors.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
 assert [a['segment_start_seconds'] for a in anchors]==sorted(a['segment_start_seconds'] for a in anchors)
 rows.append({'lesson':6,'track':t,'filename':r['filename'],'audio_sha256':r['audio_sha256'],'drive_file_id':inv[t]['drive_file_id'],'duration_seconds':r['duration_seconds'],'asr_elapsed_seconds':r['elapsed_seconds'],'segment_count':len(r['segments']),'raw_segment_digest':hashlib.sha256(json.dumps(r['segments'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf'),'source_type':'TEXT_BODY' if t%2 else 'VOCABULARY_LIST'},'short_anchor_matches':anchors,'observed_asr_errors':errors[t],'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE' if t%2 else 'HOLD_WORD_LEVEL_ASR_UNRELIABLE','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
assert set(inv)==set(range(1,9)) and sum(len(r['short_anchor_matches']) for r in rows)==12
out={'task':'R5-L4-AUDIO','status':'ACTUAL_LESSON06_CPU_ASR_BOUNDED_ALIGNMENT','source_pins':{'prior_receipt_sha256':sha('r5-l4-lesson05-audio-receipt.json'),'technical_inventory_sha256':sha('r4-c4-audio-technical-inventory.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-lesson06-asr-raw.json'),'execution_script_sha256':sha('run-r5-l4-audio-lesson06.py')},'model':'Systran/faster-whisper-tiny','model_files':raw['model_files'],'settings':raw['settings'],'packages':raw['packages'],'counts':{'batch_asr_tracks':8,'batch_content_anchor_aligned':4,'batch_word_level_holds':4,'batch_word_list_ordered_exact_text_candidates':0,'batch_ordered_anchor_matches':12,'batch_audio_seconds':round(sum(r['duration_seconds'] for r in rows),3),'batch_processing_seconds':round(sum(r['asr_elapsed_seconds'] for r in rows),3),'cumulative_asr_tracks':47,'cumulative_content_anchor_aligned':23,'cumulative_word_level_holds':24,'cumulative_anchor_matches':69,'remaining_available_tracks_not_asr_processed':30,'available_tracks':77,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 继续复用已验证的课文级无提示ASR；以实读教材课文和轨号定位，保留词表及课文错识，锚点匹配不等同完整语义核定。','limitations':['人工听辨和逐词发音资格均为0；24生词轨保持HOLD，未新增正式音频关系。','原音频及完整转写不上传GitHub。']}
P('r5-l4-lesson06-audio-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
