import json,hashlib,pathlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r4-c4-audio-technical-inventory.json')=='74a3ca8ea899a38436d491e0505d34255e764e11069d94b89bb32fdd1a969f82'
assert sha('r5-l4-lesson03-audio-receipt.json')=='b47e5912dfa65730ad94117bf545bedd5cd68088b51366edddd0e6083873e4ee'
raw=json.load(open('r5-l4-lesson04-asr-raw.json'));assert len(raw['results'])==8
prev=json.load(open('r5-l4-lesson03-audio-receipt.json'));assert prev['counts']['cumulative_asr_tracks']==23
inv={r['track']:r for r in json.load(open('r4-c4-audio-technical-inventory.json'))['records'] if r['lesson']==4}
refs={1:[('手机停机了','手机停机了'),('手机没有信号','手机没有信号'),('联系方式','联系方式')],3:[('超市买了不少东西','超市买了不少东西'),('我帮您提上去吧','我帮您提上去吧'),('互相帮助','互相幫助')],5:[('短距离出行','短距離出行'),('电动车速度快','電動車速度快'),('打算买一辆电动车','打算買一輛電動車')],7:[('扫码购买食物和饮料','掃碼購買食物和飲料'),('早餐车','早餐車'),('心情变得更加愉快','心情變得更加愉快')]}
errors={1:['电话费误识电话废','上不了网误识上不了王','大学站误识大学战'],2:['感谢误识赶谢','联系误识连细'],3:['袋子误识带子','剩下的误识上下的','邻居误识林居'],4:['剩误识上','算误识宋且长重复','互相误识呼香'],5:['骑误识其','锻炼误识断脸','力气误识地起'],6:['既误识距','省误识上','力气误识立起'],7:['雨伞雨衣相关短语错识','省了误识省得'],8:['购买误识够买','来得及误识来的起','愉快误识愚快']}
rows=[]
for r in raw['results']:
 t=r['track'];assert r['audio_sha256']==inv[t]['sha256'] and inv[t]['decode_status']=='PASS'
 page=46+2*((t-1)//2);anchors=[]
 for expected,rec in refs.get(t,[]):
  s=next(s for s in r['segments'] if rec in s['text'])
  anchors.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
 assert [a['segment_start_seconds'] for a in anchors]==sorted(a['segment_start_seconds'] for a in anchors)
 rows.append({'lesson':4,'track':t,'filename':r['filename'],'audio_sha256':r['audio_sha256'],'drive_file_id':inv[t]['drive_file_id'],'duration_seconds':r['duration_seconds'],'asr_elapsed_seconds':r['elapsed_seconds'],'segment_count':len(r['segments']),'raw_segment_digest':hashlib.sha256(json.dumps(r['segments'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf'),'source_type':'TEXT_BODY' if t%2 else 'VOCABULARY_LIST'},'short_anchor_matches':anchors,'observed_asr_errors':errors[t],'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE' if t%2 else 'HOLD_WORD_LEVEL_ASR_UNRELIABLE','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
assert set(inv)==set(range(1,9)) and sum(len(r['short_anchor_matches']) for r in rows)==12
out={'task':'R5-L4-AUDIO','status':'ACTUAL_LESSON04_CPU_ASR_BOUNDED_ALIGNMENT','source_pins':{'prior_receipt_sha256':sha('r5-l4-lesson03-audio-receipt.json'),'technical_inventory_sha256':sha('r4-c4-audio-technical-inventory.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-lesson04-asr-raw.json'),'execution_script_sha256':sha('run-r5-l4-audio-lesson04.py')},'model':'Systran/faster-whisper-tiny','model_files':raw['model_files'],'settings':raw['settings'],'packages':raw['packages'],'counts':{'batch_asr_tracks':8,'batch_content_anchor_aligned':4,'batch_word_level_holds':4,'batch_ordered_anchor_matches':12,'batch_audio_seconds':round(sum(r['duration_seconds'] for r in rows),3),'batch_processing_seconds':round(sum(r['asr_elapsed_seconds'] for r in rows),3),'cumulative_asr_tracks':31,'cumulative_content_anchor_aligned':15,'cumulative_word_level_holds':16,'cumulative_anchor_matches':45,'remaining_available_tracks_not_asr_processed':46,'available_tracks':77,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 继续复用已验证的课文级无提示ASR；以实读教材课文和轨号定位，保留词表及课文错识，锚点匹配不等同完整语义核定。','limitations':['人工听辨和逐词发音资格均为0；16生词轨保持HOLD，未新增正式音频关系。','原音频及完整转写不上传GitHub。']}
P('r5-l4-lesson04-audio-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
