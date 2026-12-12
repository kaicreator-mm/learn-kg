"""Read independent inventory; do not equate same form with same sense or level."""
import json,pathlib,hashlib
P=pathlib.Path;sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha('r5-word-source.json')=='d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d'
prior=json.load(open('r5-l456-specialized-local-receipt.json'));src=json.load(open('r5-word-source.json'))
assert len(src)==11094 and len(prior['gaps'])==5
keys=set().union(*(r.keys() for r in src))
assert keys=={'序号','拼音','等级','级别','词性','词语'},keys
rows=[]
for g in prior['gaps']:
 f=g['source_row'];word=f.get('form')
 matches=[]
 if word:
  stem=word.rstrip('123456789')
  matches=[{'json_pointer':f'/{j}','row':r,'exact_numbered_form':r['词语']==word,'exact_pinyin':r['拼音']==f['pinyin'],'same_numeric_level':str(r['级别'])==f['level']} for j,r in enumerate(src) if r['词语'].rstrip('123456789')==stem]
 rows.append(dict(g,secondary_rows=matches,disposition='RETAIN_ORIGINAL_GAP',reason='补充源无释义；编号和等级不可自动对齐。' if word else '补充源是词汇列表，不含固定格式用例。'))
assert sum(len(r['secondary_rows']) for r in rows)==7
out={'task':'R5-C5/C6','status':'ACTUAL_SECONDARY_SOURCE_READ_NEGATIVE_RESULT','source':{'drive_file_id':'1airaI3OX5vpxOb0nwszqMpTCDuztDmUp','path':'learn-kg/word.json','sha256':sha('r5-word-source.json'),'rows':len(src),'fields':sorted(keys)},'counts':{'checked_gaps':5,'matched_secondary_row_references':7,'resolved':0,'unmapped_or_hold':5},'records':rows,'methodology':'M09.5: 同形编号、拼音、词性与等级分别比对；补充词形表不作为义项证据；保留失败来源试验而不反复读取。','limitations':['未证实补充词表版本与当前HSK考纲一致，不能用它替换现行考纲。','缺少释义或可靠例句，5缺口均未解除。']}
P('r5-lexical-gap-source-probe-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out['counts'])
