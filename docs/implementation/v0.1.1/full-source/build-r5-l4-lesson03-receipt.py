import json,hashlib,pathlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
assert sha('r5-l4-lesson02-audio-receipt.json')=='aa7f50abac495d886db7dc06269db2d60804ace5ace55bc3ecef4063fecf7a83'
raw=json.load(open('r5-l4-lesson03-asr-raw.json'));assert len(raw['results'])==8
prev=json.load(open('r5-l4-lesson02-audio-receipt.json'));assert prev['counts']['cumulative_asr_tracks']==15
inv={r['track']:r for r in json.load(open('r4-c4-audio-technical-inventory.json'))['records'] if r['lesson']==3}
refs={1:[('直接右转','直接右轉'),('手机地图','手機地圖'),('中文地名','中文地名')],3:[('下载了微信和支付宝','下載了微信和支付寶'),('手机进行支付','手机进行支付'),('今天下午一点送到','今天下午1点送到')],5:[('几乎都用手机支付','幾乎都用手機支付'),('而且送货很快','而且送貨很快'),('购物习惯','購物習慣')],7:[('身份证号等个人信息','身份證號等個人信息'),('个人信息能否得到保护','個人信息能否得到保護'),('密码随便告诉别人','密碼隨便告訴別人')]}
errors={1:['马路误识满路','好找误识好长'],2:['十字路口误识十字路考','目的地误识目地地'],3:['扫码结账误识扫马截仗','购物误识够误','快递员误识快地远'],4:['不仅误识不紧','扫码误识走马','结账误识紧张'],5:['结账误识截账','乱花钱误识漏花钱'],6:['寄误识记','等误识党','货误识火'],7:['姓名误识信名','机票误识揭票'],8:['随便未准确识别，输出隐秀；部分词重复次数不符']}
rows=[]
for r in raw['results']:
 t=r['track'];assert r['audio_sha256']==inv[t]['sha256'] and inv[t]['decode_status']=='PASS'
 page=34+2*((t-1)//2);anchors=[]
 for expected,rec in refs.get(t,[]):
  s=next(s for s in r['segments'] if rec in s['text'])
  anchors.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
 assert [a['segment_start_seconds'] for a in anchors]==sorted(a['segment_start_seconds'] for a in anchors)
 rows.append({'lesson':3,'track':t,'filename':r['filename'],'audio_sha256':r['audio_sha256'],'drive_file_id':inv[t]['drive_file_id'],'duration_seconds':r['duration_seconds'],'asr_elapsed_seconds':r['elapsed_seconds'],'segment_count':len(r['segments']),'raw_segment_digest':hashlib.sha256(json.dumps(r['segments'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf'),'source_type':'TEXT_BODY' if t%2 else 'VOCABULARY_LIST'},'short_anchor_matches':anchors,'observed_asr_errors':errors[t],'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE' if t%2 else 'HOLD_WORD_LEVEL_ASR_UNRELIABLE','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
assert set(inv)==set(range(1,9)) and sum(len(r['short_anchor_matches']) for r in rows)==12
out={'task':'R5-L4-AUDIO','status':'ACTUAL_LESSON03_CPU_ASR_BOUNDED_ALIGNMENT','source_pins':{'prior_receipt_sha256':sha('r5-l4-lesson02-audio-receipt.json'),'technical_inventory_sha256':sha('r4-c4-audio-technical-inventory.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-lesson03-asr-raw.json'),'execution_script_sha256':sha('run-r5-l4-audio-lesson03.py')},'model':'Systran/faster-whisper-tiny','model_files':raw['model_files'],'settings':raw['settings'],'packages':raw['packages'],'counts':{'batch_asr_tracks':8,'batch_content_anchor_aligned':4,'batch_word_level_holds':4,'batch_ordered_anchor_matches':12,'batch_audio_seconds':round(sum(r['duration_seconds'] for r in rows),3),'batch_processing_seconds':round(sum(r['asr_elapsed_seconds'] for r in rows),3),'cumulative_asr_tracks':23,'cumulative_content_anchor_aligned':11,'cumulative_word_level_holds':12,'cumulative_anchor_matches':33,'remaining_available_tracks_not_asr_processed':54,'available_tracks':77,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 继续复用已验证的课文级无提示ASR；以实读教材课文和轨号定位，保留词表及课文错识，锚点匹配不等同完整语义核定。','limitations':['人工听辨和逐词发音资格均为0；12生词轨保持HOLD，未新增正式音频关系。','原音频及完整转写不上传GitHub。']}
P('r5-l4-lesson03-audio-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
