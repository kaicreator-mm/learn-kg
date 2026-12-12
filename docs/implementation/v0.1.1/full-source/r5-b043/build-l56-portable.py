"""Build two independent internal research snapshots, not canonical graph packages."""
import json,pathlib,hashlib,sys,shutil,zipfile,collections
P=pathlib.Path;HERE=P(__file__).resolve().parent;ROOT=HERE.parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
pins={'reconstructed-parent/chinese.manifest.json':'5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5','r5-l5-research-member-index.json':'369af07f39a5b6b6fe2880fa889f8ca8a682bf1206e043a6ed5537cf4ff1eb34','r5-l6-research-member-index.json':'a4bddc8af3af95123c774d948f5b00a6096a4559da7af2f3ade6a67109257a2c','r5-b041/review-overlay-manifest.json':'385d21472799143e1c5d0f96edbaa2588cb6b77f98ef88453de9db59677d0a66','r5-b042/l56-study-routes.json':'d96d78a7e53ce3a3ac93be4ef6508c3b9d1bf17611d950e8eb3f245981f03596','r5-b023/r5_l456_grammar_query_v8.py':'6e48ff81c0c9d9c46187f0c047519ac208662ab9f279026e0d556f8108a4fbf1','r5-b038/r5_review_overlay_engine.py':'1803d506aaf17f42c9d704d8711065362c3420b50cfbd136be11414a0aabbf8c','r5-b032/r5-c4-focused-replacement-delta.jsonl':'1959c4da84b4f9785b5dc21ce82cd35adb73f9e27c01c741158ca8b5ece988e7'}
runtime={'r4_learning_loop.py':'ecc3c56378e2f6d0cc59e439096527f94293dad9539548d09dd071381a01f656','r5_learning_loop_v2.py':'a4d9b018636169ff9e3e4ff6edab3b3425ab901d6031a71fcb85d42a5000f95c','r5_l123_focused_overlay.py':'90f9dd296861150fbf111fced0a80167087a3b513ccb0275e231d090e938426f','r5_l123_application_query_full.py':'a8dc9b0efbc1af42af2272c0558b0f0beaa47044165c4d1e5dce7cd37344cc32','r5-b036/r5_learning_loop_v3.py':'c2c9b93577ba5d2d5879201a9aebe9fa118f468cf962a36a02eadcf300e3d772'}
for n,h in dict(pins,**runtime).items():assert sha(ROOT/n)==h,n
canon={}
for f in read(ROOT/'reconstructed-parent/chinese.manifest.json')['files']:
 p=ROOT/'reconstructed-parent'/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for r in map(json.loads,p.open()):assert r['stable_id'] not in canon;canon[r['stable_id']]=r
assert len(canon)==53667
replaced={r['stable_id'] for r in map(json.loads,(ROOT/'r5-b032/r5-c4-focused-replacement-delta.jsonl').open())}
sys.path.insert(0,str(ROOT/'r5-b038'));import r5_review_overlay_engine as engine
_,old,allcat,pin=engine.load(ROOT,ROOT/'r5-b041/review-overlay-manifest.json')
assert pin=='797c9f1974d85f01cf82f072d8d6236ffce84084683c4075bf14a24af2a415c0'
sys.path.insert(0,str(ROOT/'r5-b023'));import r5_l456_grammar_query_v8 as grammar
gm,_,ge=grammar.load(ROOT);assert len(gm)==217 and len(ge)==410
study=read(ROOT/'r5-b042/l56-study-routes.json')
for lv in (5,6):
 idx=read(ROOT/f'r5-l{lv}-research-member-index.json');members={r['member_id']:r for r in idx['members']};knowledge={}
 for i,r in members.items():
  c=canon[i];assert i not in replaced and c['status']==r['status'] and c['mapping_status']==r['mapping_status']
  assert {x['name']:x['value'] for x in c['raw_fields']}==r['raw']
  assert {x['stable_id'] for x in c['semantic_refs']}=={k['id'] for k in r['semantic']}
  for k in r['semantic']:
   sid=k['id'];z=canon[sid];assert sid not in replaced and z['kind']==k['kind'] and z['status']==k['status']
   # Direct endpoint projection with provenance; referenced external objects are not claimed to be closed.
   knowledge[sid]=z
 cat={i:f for i,f in allcat.items() if f['level']==lv}
 tasks={i:t for i,t in study['tasks'].items() if t['level']==lv}
 fs={i:study['fixtures'][i] for i in cat}
 sm={v['member_id']:study['members'][v['member_id']] for t in tasks.values() for v in t['vocabulary']}
 ss={v['sense_id']:study['senses'][v['sense_id']] for t in tasks.values() for v in t['vocabulary']}
 g={i:r for i,r in gm.items() if r['level']==lv};ex={i:r for i,r in ge.items() if r['level']==lv}
 assert set(g)<set(members) and all(i in ex for r in g.values() for i in r['exercise_ids'])
 counts={'members':len(members),'semantic_links':sum(len(r['semantic']) for r in members.values()),'distinct_knowledge_endpoints':len(knowledge),'tasks':len(tasks),'fixtures':len(cat),'review_points':sum(len(f['reference']) for f in cat.values()),'grammar_members':len(g),'grammar_exercises':len(ex),'unmapped_or_hold':len(idx['unmapped_or_hold']),'task_support_links':sum(len(t['vocabulary']) for t in tasks.values()),'cross_level_support_links':sum(v['cross_level'] for t in tasks.values() for v in t['vocabulary'])}
 assert counts['members']==idx['counts']['members'] and counts['semantic_links']==idx['counts']['semantic_links'] and counts['fixtures']==idx['counts']['descriptor_locators']
 out=HERE/f'hsk{lv}';out.mkdir()
 dump(out/'knowledge.json',{'members':members,'knowledge':knowledge,'exclusions':idx['unmapped_or_hold']})
 dump(out/'fixtures.json',cat);dump(out/'grammar.json',{'members':g,'exercises':ex});dump(out/'study.json',{'tasks':tasks,'fixtures':fs,'members':sm,'senses':ss})
 for n in runtime:shutil.copyfile(ROOT/n,out/P(n).name)
 shutil.copyfile(HERE/'l56_portable.py',out/'l56_portable.py')
 (out/'README.md').write_text(f'# HSK {lv} 内部研究知识包\n\nPython 3.10+ 标准库。解压后运行 python l56_portable.py selftest 或 summary。lookup --form 词语；member/reverse/task/fixture/study/grammar --id 精确ID；recommend --day 0；人工评价 record --state FILE --attempt FILE。\n\n作答与复习分开，--facilitator 仅为展示。原音频及教材未纳入；听力须朗读或播放。原来源标识与待核项保留。非规范图谱闭包、非官方评分、非独立专业通过、非公开发布。旧目录账本不自动迁移。\n',encoding='utf8')
 dump(out/'manifest.json',{'status':'INTERNAL_RESEARCH_PROJECTION_NOT_FORMAL_RELEASE','level':lv,'source_commit':'7efba8412636760cf2936d5e592df68d748c5e2b','full_catalog_pin':pin,'catalog_pin':old.core.content_hash(cat),'counts':counts,'source_pins':pins,'files':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()},'limits':['直接成员及知识端点投影，未声明完整规范引用闭包；不可用作正式规范导入包。','五六级教材未提供，考纲及项目原创候选；无实际听辨、独立专业及学习效果资格。','原始编号词义与语法HOLD保留；权利与公开发布资格HOLD。','复习关联不等于先修或错误归因。']})
 with zipfile.ZipFile(out.with_suffix('.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(out.iterdir()):
   i=zipfile.ZipInfo(p.name,(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes(),compresslevel=9)
 print(lv,counts,'zip',sha(out.with_suffix('.zip')))
