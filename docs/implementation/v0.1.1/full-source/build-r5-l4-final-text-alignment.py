"""Final available text-track context anchors, not full transcription or pronunciation qualification."""
import json,pathlib,hashlib,collections
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.load(P(p).open())
assert sha('upper.pdf')=='5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68'
assert sha('r5-l4-remaining-audio-receipt.json')=='a618f36a41b255209150639dcdfa66387788fdc8f77d90b4b9f0db8618e4d128'
prior=read('r5-l4-remaining-audio-receipt.json')
assert sha('r5-l4-remaining-asr-raw.json')==prior['source_pins']['temporary_raw_sha256']
refs={
(8,1):(94,[('最近学习太紧张了','最近学习太紧张了'),('能放松的地方都行','能放松的地方都行'),('不到长城非好汉','不到长城非好汉')],['郊区误识交区','游玩误识有碗']),
(8,3):(96,[('经常加班、熬夜','經常加班、熬夜'),('太大压力','太大壓力'),('该工作时就工作','该工作时就工作')],['挺忙误识听忙','周末误识终末','郊区误识交区']),
(8,5):(98,[('工作效率下降','工作效率下降'),('开始做出改变','开始做出改变'),('好好放松自己','好好放松自己')],['经验误识亲眼','郊区误识交区']),
(8,7):(100,[('眼前的美景','眼前的美景'),('了解历史文化','了解历史文化'),('偶尔也会自己开车','偶尔也会自己开车')],['长城、故宫错识','农家乐误识农家的']),
(9,1):(106,[('祝你生日快乐','祝你生日快乐'),('喜欢这个巧克力','喜欢这个巧克力'),('普通朋友','普通朋友')],['花误识话','细心误识信心']),
(9,3):(108,[('结婚后这么幸福','结婚后这么幸福'),('共同爱好','共同爱好'),('很有责任感','很有责任感')],['尽管误识仅管','理解误识理一解']),
(9,5):(110,[('更早进入公司','更早進入公司'),('表现积极','表現積極'),('最后成了夫妻','最後成了夫妻')],['人名多处错识','友情误识邀請']),
(9,7):(112,[('感情越来越深','感情越來越深'),('遇见爱情的方式并不重要','遇見愛情的方式並不重要'),('共同经营好家庭','共同經營好家庭')],['遇见误识預見','人名多处错识']),
(10,1):(118,[('零下二十几度','零下二十几度'),('温度差别','温度差别'),('提前查好目的地的天气','提前查好目的地的天气')],['哈尔滨误识汉儿冰','冻坏误识动坏','东北误识冬北']),
(10,3):(120,[('计划去哈尔滨','計劃去哈爾賓'),('这么低的温度','這麼低的溫度'),('会举办很多活动','會舉辦很多活動')],['寒假误识含下','摄氏度错识','看雪误识看学'])}
pending={(r['lesson'],r['track']):r for r in prior['records'] if r['disposition']=='ASR_COMPLETE_DETAILED_TEXT_COMPARISON_PENDING'}
assert set(pending)==set(refs)
raw={(r['lesson'],r['track']):r for r in read('r5-l4-remaining-asr-raw.json')['results']}
rows=[]
for k,(page,anchors,errors) in refs.items():
 r=raw[k];p=pending[k];seg=r['segments']
 assert r['audio_sha256']==p['audio_sha256'] and hashlib.sha256(json.dumps(seg,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()==p['raw_segment_digest']
 matches=[]
 for expected,rec in anchors:
  s=next(s for s in seg if rec in s['text'])
  matches.append({'textbook_anchor':expected,'recognized_anchor':rec,'segment_start_seconds':s['start'],'segment_end_seconds':s['end']})
 assert [a['segment_start_seconds'] for a in matches]==sorted(a['segment_start_seconds'] for a in matches)
 rows.append({'lesson':k[0],'track':k[1],'filename':r['filename'],'audio_sha256':r['audio_sha256'],'raw_segment_digest':p['raw_segment_digest'],'textbook':{'volume':'4A','pdf_page':page,'printed_page':page-10,'source_sha256':sha('upper.pdf')},'short_anchor_matches':matches,'observed_asr_errors':errors,'disposition':'CONTENT_ANCHORS_ALIGNED_CANDIDATE','human_listening':'NOT_PERFORMED','pronunciation_qualification':'NONE'})
assert len(rows)==10 and sum(len(r['short_anchor_matches']) for r in rows)==30
out={'task':'R5-L4-AUDIO','status':'ALL_AVAILABLE_TEXT_TRACKS_CONTEXT_ANCHORED_CANDIDATE','source_pins':{'prior_receipt_sha256':sha('r5-l4-remaining-audio-receipt.json'),'textbook_sha256':sha('upper.pdf'),'temporary_raw_sha256':sha('r5-l4-remaining-asr-raw.json')},'counts':{'new_text_tracks':10,'new_ordered_anchors':30,'cumulative_asr_tracks':77,'available_tracks':77,'cumulative_content_anchor_aligned':37,'cumulative_anchor_matches':111,'cumulative_text_comparison_pending':0,'cumulative_word_level_holds':40,'human_listening_accepted':0},'records':rows,'methodology':'M09.4/M09.5: 在全量ASR后按需高分辨率阅读教材正文；短锚点按音段顺序核定，错误及简繁差异保留，不重跑模型、不冒充逐句精确或发音验收。','limitations':['37/37仅现有课文轨短锚点匹配，不是逐句语义准确率；40生词轨发音HOLD。','上册3缺槽及下册源缺口保持；人工听辨0，不新增正式音频关系。','原音频及完整转写不入Git。']}
P('r5-l4-final-text-alignment-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['counts'])
