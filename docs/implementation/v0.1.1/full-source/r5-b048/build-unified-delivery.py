"""Assemble independent research handoff from exact existing assets, no content redefinition."""
import pathlib,hashlib,json,shutil,zipfile,sys
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent;out=H/'delivery';out.mkdir()
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def copy(src,dst,h=None):
 p=R/src
 if h:assert sha(p)==h,src
 t=out/dst;t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,t)
shutil.copytree(H/'canonical',out/'canonical')
copy('r5-b048/verify-canonical.py','verify-canonical.py')
copy('r5-b033/drive-readback.zip','packages/hsk1-4-v3.zip','73ac750f5cfc83085d15c18bb3698671921dee26442f48eae48be487acf8b42a')
copy('r5-b043/readback5.zip','packages/hsk5.zip','90727ead61893308e02d4b602ce286171a3159b9a7a11e8bd4853d2252db1450')
copy('r5-b043/readback6.zip','packages/hsk6.zip','dd320af198b7bb21403fe7c838b47a8fb8c2521e158553e29c8ba1b3e7eb4fa0')
for folder,files in {
 'r5-b044':['unified-navigation.json','r5_unified_navigation.py','selftest.json'],
 'r5-b035':['r5-l4-vocab-practice.json','r5_l4_vocab_practice_query.py'],
 'r5-b031':['r5-l4-lesson08-context.json','r5_l4_context_query.py'],
 'r5-b045':['research-evidence.json'],
 'r5-b046':['research-application.json'],
 'r5-b047':['ROADMAP.md','r5-closeout.md','r5-b047-receipt.json','source-handoff-roster.jsonl','source-handoff-summary.json'],
 'r5-b048':['aux79.json','topic-members.json','current-source-ledger.jsonl','current-source-summary.json','current-drive-inventory-raw.json','build-auxiliary-members.py','build-topic-members.py','build-current-source-ledger.py']
}.items():
 for n in files:copy(folder+'/'+n,folder+'/'+n)
# Preserve the original 410 grammar entries and 589 current ability fixtures through their existing packages.
# The whole-catalog feedback engine uses exact full pin (do not recompute from separate level packages).
sys.path.insert(0,str(R/'r5-b038'));import r5_review_overlay_engine as engine
_,old,cat,pin=engine.load(R,R/'r5-b041/review-overlay-manifest.json')
assert pin=='797c9f1974d85f01cf82f072d8d6236ffce84084683c4075bf14a24af2a415c0' and len(cat)==589
full=out/'learning';full.mkdir()
(full/'fixtures.json').write_text(json.dumps(cat,ensure_ascii=False,indent=2)+'\n')
(full/'catalog.json').write_text(json.dumps({'catalog_pin':pin,'fixtures':589,'tasks':136,'actual_learner_attempts':0,'status':'RESEARCH_MANUAL_REVIEW_ONLY'},indent=2)+'\n')
for n in ('r4_learning_loop.py','r5_learning_loop_v2.py','r5_l123_focused_overlay.py','r5_l123_application_query_full.py','r5_learning_loop_v3.py'):
 copy('r5-b043/fresh5/'+n,'learning/'+n)
copy('r5-b048/learning_cli.py','learning/learning_cli.py')
copy('r5-b048/verify-delivery.py','verify-delivery.py')
(out/'README.md').write_text('''# Learn-KG v0.1.1 内部研究收尾候选（B048）

以人类可读 JSON/JSONL 为交付，无持久 SQLite、原始书籍/媒体或生产学习者数据。现有规范数据、来源与候选状态保留。Python 3.10+；规范导入需要 jsonschema（历史 importer 依赖），其他查询仅标准库。执行 python verify-delivery.py；也可 python verify-canonical.py canonical 单独导入。三个分级 ZIP 按原样保留，解压后执行各自 README 的查询；导航 python r5-b044/r5_unified_navigation.py selftest。全目录学习入口 python learning/learning_cli.py summary 或 recommend --level 5 --task 1 --day 0；record 需要明确人工评价或模拟输入。

本包是技术可恢复候选，不是已独立验收的完整等级、官方评分、生产应用或公开发布。所有缺口以 closeout-remainder.json 为准；源表新增辅助投影不是规范记录。保留 0.1.2 后续研究义务，未完成不计完成。''',encoding='utf8')
copy('r5-b048/closeout-remainder.json','closeout-remainder.json')
files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
assert len(files)>230
manifest={'status':'INTERNAL_RESEARCH_CLOSEOUT_CANDIDATE','source_commit':'ef39d4e6f33d55c55c2d6d804f711e57a9cc3d08','canonical_manifest_sha256':'77c9cb562f39f1c2e5c1233526aa754ee42ca5b0a6271c3e46088f76255e5eac','files':files,'counts':{'canonical_records':53808,'primary_navigation_members':8833,'primary_direct_links':19751,'primary_tasks':136,'ability_fixtures':589,'grammar_exercises':410,'l56_review_points':615,'study_support':2395,'lexical_context_practices':305,'source_topics_l456':217,'source_topics_l79':92,'auxiliary_vocabulary':5600,'auxiliary_reading':1148,'auxiliary_writing':500,'auxiliary_task_headings':30,'auxiliary_grammar_examples':11},'qualification':'RESEARCH_ONLY','rights':'HOLD'}
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
with zipfile.ZipFile(H/'learn-kg-v011-r5-closeout-internal.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():
   i=zipfile.ZipInfo(str(p.relative_to(out)),(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes(),compresslevel=6)
print('FILES',len(files)+1,'BYTES',(H/'learn-kg-v011-r5-closeout-internal.zip').stat().st_size,'SHA',sha(H/'learn-kg-v011-r5-closeout-internal.zip'))
