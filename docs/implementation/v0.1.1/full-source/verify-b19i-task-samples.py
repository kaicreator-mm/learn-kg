"""Controlled task prototypes using actual SQLite knowledge readback; not a general learner evaluator."""
import hashlib,json,pathlib
p=pathlib.Path(__file__).resolve().parent
r=json.loads((p/'b19i-import-receipt.json').read_text())
assert r['manifest_sha256']=='373b23d947b16882b4102010bc0ac5bbe9df966a5359676c188ecff22bf09fe8'
q=r['task_knowledge_readback']
g={v['id']:v for v in q['comparison']}
c={v['character']:v['id'] for v in q['character_identity']}
assert g['H04.B02.G33']['meaning']=='否认A在该尺度上超过B'
assert g['H04.CORE.G18']['pattern']=='A比B+形容词'
assert set(c)=={'河','海','湖'}
tasks=[
 dict(id='G01',target='H04.B02.G33',prompt='这条路不比那条路长。仅根据这句话，哪项判断成立？',options={'A':'这条路的长度不超过那条路','B':'这条路一定更短','C':'这条路一定更长'},answer='A',feedback='不比……长只否定超过；相等也是可能的。',phase='INITIAL'),
 dict(id='G02',target='H04.B02.G33',prompt='今天的气温不比昨天高。仅根据这句话，哪项判断成立？',options={'A':'今天一定更冷','B':'今天的气温不高于昨天','C':'今天一定更热'},answer='B',feedback='不比……高不表示一定更低；也可能相等。',phase='DISTINCT_RETEST'),
 dict(id='G03',target='H04.CORE.G18',prompt='这张桌子比那张桌子长。哪张桌子较长？',options={'A':'那张','B':'两张必定一样长','C':'这张'},answer='C',feedback='比较句中的A在所说尺度上超过B；此处比较长度。',phase='CONTRAST'),
 dict(id='C01',target=c['河'],prompt='从以下三个字中选择与句中加粗目标字“河”相同的字形：小河从村边流过。',options={'A':'湖','B':'河','C':'海'},answer='B',feedback='目标是字形河；本题不判断部件、读音或词义掌握。',phase='INITIAL'),
 dict(id='C02',target=c['河'],prompt='从以下三个字中选择与句中目标字“河”相同的字形：我们沿河散步。',options={'A':'海','B':'湖','C':'河'},answer='C',feedback='目标仍是字形河；换用新句子，只验证有提示的字形匹配。',phase='DISTINCT_RETEST')
]
# This is a finite, hand-authored answer key with graph-resolved targets.
# No free text or inferred mastery accepted. Distinguish blank, unsupported and wrong.
def assess(task,answer):
 if answer is None or answer=='':return 'NO_RESPONSE'
 if answer not in task['options']:return 'UNSUPPORTED_RESPONSE'
 return 'CORRECT' if answer==task['answer'] else 'INCORRECT'
checks=[]
for t in tasks:
 assert t['target'] in g or t['target'] in c.values()
 wrong=next(k for k in t['options'] if k!=t['answer'])
 for a,want in [(t['answer'],'CORRECT'),(wrong,'INCORRECT'),(None,'NO_RESPONSE'),('任意开放回答','UNSUPPORTED_RESPONSE')]:
  got=assess(t,a);assert got==want
  checks.append(dict(task_id=t['id'],response=a,expected=want,actual=got))
result=dict(status='CONTROLLED_TASK_PROTOTYPE_PASS',manifest_sha256=r['manifest_sha256'],actual_import_receipt_sha256=hashlib.sha256((p/'b19i-import-receipt.json').read_bytes()).hexdigest(),targets=q,tasks=tasks,checks=checks,limitations=['hand-authored prompts, options and answer keys','actual knowledge was read from SQLite during build; this script consumes that exact receipt','synthetic responses only; no general grammar checker or free-output evaluator','recognition here is prompted glyph matching, not independent reading, writing, component analysis or mastery','distinct retest examples do not prove learner improvement'])
(p/'b19i-task-samples-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('TASK_PROTOTYPE_PASS',len(tasks),'TASKS',len(checks),'CHECKS')
