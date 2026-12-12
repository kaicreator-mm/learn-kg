"""Build deterministic portable archive; no raw textbooks, audio or level 5/6 data."""
import hashlib,json,pathlib,shutil,zipfile,sys
P=pathlib.Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
root=P('.');base=root/'r5-d1234-rebuild';out=root/'r5-d1234-portable'
assert not out.exists()
assert sha(base/'r5-d1234-research-manifest.json')=='279a8a0c0f40826717d336d462f29faccafaa338eb64e8275be2fe38580ac516'
assert sha(root/'r5_l456_grammar_query_v5.py')=='35185616163742964826b915ce49bf1dbead482490f27f33c114b51f95022b13'
import r5_l456_grammar_query_v5 as g
ms,_,es=g.load(root)
l4=[r for r in ms.values() if r['level']==4];ex=[r for r in es.values() if r['level']==4]
assert len(l4)==60 and len(ex)==112
out.mkdir()
manifest=read(base/'r5-d1234-research-manifest.json')
for n,h in manifest['files'].items():
 assert sha(base/n)==h;shutil.copyfile(base/n,out/n)
shutil.copyfile(base/'r5-d1234-research-manifest.json',out/'r5-d1234-research-manifest.json')
pins={'r5_d1234_query_v2.py':'7f6a48079b4ff3796939e90ea0944c06c3f102a0dd985c53c98754b831448b2f','r5_l123_focused_overlay.py':'90f9dd296861150fbf111fced0a80167087a3b513ccb0275e231d090e938426f','r5-l123-focused-correction.json':'77cce04c87b18928dcf553541f7966e14ce2ffc813451658e0eade188a2bdc63','r5-l4-final-text-alignment-receipt.json':'2c7c01b4cac89c5bb06792b7aaffddbba143738dac1fa0f7be14ada945f98f56','r5-l2-copybook-full-receipt.json':'f63f6fc14e58eb58629360a40fb271e9df9d65074e1f93c6caad6bcdf167478b'}
for n,h in pins.items():
 assert sha(root/n)==h;shutil.copyfile(root/n,out/n)
shutil.copyfile(root/'r5_d1234_portable.py',out/'r5_d1234_portable.py')
dump(out/'r5-l4-portable-grammar.json',{'members':l4,'exercises':ex,'source_query_sha256':sha(root/'r5_l456_grammar_query_v5.py'),'source_receipt_sha256':sha(root/'r5-l456-grammar-query-v5-receipt.json'),'qualification':'NONE'})
scope={'status':'INTERNAL_RESEARCH_PORTABLE_NOT_FORMAL_RELEASE','canonical_baseline_records':53808,'members':4112,'semantic_links':8235,'tasks':84,'ability_fixtures':383,'corrected_fixtures':10,'level4_specialized_grammar_members':60,'level4_specialized_grammar_exercises':112,'actual_learner_attempts':0,'levels':[1,2,3,4],'limitations':['一级教材缺页；二级音视频、笔顺和图文菜单资格缺口；三级听力残余；四级四P1、教材及音频源缺口。','四级77现有音轨已ASR，37课文短锚点对齐，40生词发音HOLD，人工听辨0。','四级专项60/95仅限定子型；其余语法成员仍有基础知识查询，不代表专项覆盖。','独立专业与交付资格未授予；发布权利HOLD；学习者视图不是安全访问控制。','不包含五六级数据、原教材音视频、完整规范主包或SQLite持久数据库。']}
dump(out/'portable-manifest.json',{'source_commit':'5e534e04c22ea57183410baae35a1c0a1ca2a0d5','scope':scope,'files':{p.name:sha(p) for p in sorted(out.iterdir())}})
# fixed ordering and timestamps allow exact replay
z=root/'r5-d1234-portable-internal.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as a:
 for p in sorted(out.iterdir()):
  i=zipfile.ZipInfo(p.name,(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16
  a.writestr(i,p.read_bytes(),compresslevel=9)
with zipfile.ZipFile(z) as a:
 assert a.testzip() is None
 assert set(a.namelist())=={p.name for p in out.iterdir()}
 for p in out.iterdir():assert a.read(p.name)==p.read_bytes()
print('archive',z.stat().st_size,sha(z),'files',len(list(out.iterdir())))
