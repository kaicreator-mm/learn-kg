import json,hashlib,pathlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
assert sha('r5-l4-lesson04-audio-receipt.json')=='82b7b5a5f49cacdcb8e8c5d34b217e3a37ee0c3469aebf155aa54fcfe0ef7f2b'
raw=json.load(open('r5-l4-lesson05-asr-raw.json'));assert len(raw['results'])==8
prev=json.load(open('r5-l4-lesson04-audio-receipt.json'));assert prev['counts']['cumulative_asr_tracks']==31
inv={r['track']:r for r in json.load(open('r4-c4-audio-technical-inventory.json'))['records'] if r['lesson']==5}
refs={1:[('习惯吃中餐了吗','习惯吃中餐了吗'),('先用水把鱼煮熟','先用水把鱼煮熟'),('辣椒油','辣椒油')],3:[('越来越喜欢吃辣','越来越喜欢吃辣'),('肚子不舒服','肚子不舒服'),('慢慢适应了','慢慢适应了')],5:[('红烧羊肉','红烧羊肉'),('酸汤米线','酸汤米线'),('把钱转给了他','把錢轉給了他')],7:[('正式聚餐和普通聚餐不同','正式聚餐和普通聚餐不同'),('按照年龄大小来安排','按照年龄大小来安排'),('尊重老人的表现','尊重老人的表現')]}
errors={1:['人名误识加月','更像误识更香','辣不辣误识辣補辣'],2:['至少误识聚少','煮/熟等词出现大量重复祝','水煮鱼尾部错识'],3:['顺序一换误识順去一幅','怕不辣误识怕補辣'],4:[],5:['聚误识居','辣子鸡误识辣子妻','松鼠鳜鱼误识松鼠贵鱼','各付各的误识各覆誤的'],6:['午餐误识五餐','咸误识闪','聚餐误识巨餐','菜名多处错识及重复'],7:['座位误识作为','聚餐时误识計餐石'],8:['重视漏识或误识正式','座位误识作为','等误识當']}
rows=[]
for r in raw['results']:
 t=r['track'];assert r['audio_sha256']==inv[t]['sha256'] and inv[t]['decode_status']=='PASS'
 page={1:58,2:59,3:60,4:61,5:62,6:62,7:64,8:64}[t];anchors=[]
 for expected,rec in refs.get(t,[]):
  s=next(s for s in r['segments'] if rec in s['text'])
  anchors.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
 assert [a['segment_start_seconds'] for a in anchors]==sorted(a['segment_start_seconds'] for a in anchors)
 rows.append({'lesson':5,'track':t,'filename':r['filename'],'audio_sha256':r['audio_sha256'],'drive_file_id':inv[t]['drive_file_id'],'duration_seconds':r['duration_seconds'],'asr_elapsed_seconds':r['elapsed_seconds'],'segment_count':len(r['segments']),'raw_segment_digest':hashlib.sha256(json.dumps(r['segments'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf'),'source_type':'TEXT_BODY' if t%2 else 'VOCABULARY_LIST'},'short_anchor_matches':anchors,'observed_asr_errors':errors[t],'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE' if t%2 else 'HOLD_WORD_LEVEL_ASR_UNRELIABLE','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
# The fifth lesson track 4 contains seven vocabulary labels, each twice in order.
w4=next(r for r in raw['results'] if r['track']==4)
translation=str.maketrans('順夠達','顺够达')
labels=['敢','肚子','相同','顺序','够','不够','达到']
tokens=[s['text'].strip().translate(translation) for s in w4['segments']]
assert tokens==[w for w in labels for _ in range(2)]
next(r for r in rows if r['track']==4)['word_list_text_match']={'status':'ORDERED_EXACT_TEXT_CANDIDATE_ONLY','matched_distinct_words':7,'reference_words':7,'matched_segments':14,'pronunciation_qualification':'NONE'}
assert set(inv)==set(range(1,9)) and sum(len(r['short_anchor_matches']) for r in rows)==12
out={'task':'R5-L4-AUDIO','status':'ACTUAL_LESSON05_CPU_ASR_BOUNDED_ALIGNMENT','source_pins':{'prior_receipt_sha256':sha('r5-l4-lesson04-audio-receipt.json'),'technical_inventory_sha256':sha('r4-c4-audio-technical-inventory.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-lesson05-asr-raw.json'),'execution_script_sha256':sha('run-r5-l4-audio-lesson05.py')},'model':'Systran/faster-whisper-tiny','model_files':raw['model_files'],'settings':raw['settings'],'packages':raw['packages'],'counts':{'batch_asr_tracks':8,'batch_content_anchor_aligned':4,'batch_word_level_holds':4,'batch_word_list_ordered_exact_text_candidates':1,'batch_ordered_anchor_matches':12,'batch_audio_seconds':round(sum(r['duration_seconds'] for r in rows),3),'batch_processing_seconds':round(sum(r['asr_elapsed_seconds'] for r in rows),3),'cumulative_asr_tracks':39,'cumulative_content_anchor_aligned':19,'cumulative_word_level_holds':20,'cumulative_anchor_matches':57,'remaining_available_tracks_not_asr_processed':38,'available_tracks':77,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 继续复用已验证的课文级无提示ASR；以实读教材课文和轨号定位，保留词表及课文错识，锚点匹配不等同完整语义核定。','limitations':['人工听辨和逐词发音资格均为0；20生词轨保持HOLD，未新增正式音频关系。','原音频及完整转写不上传GitHub。']}
P('r5-l4-lesson05-audio-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
