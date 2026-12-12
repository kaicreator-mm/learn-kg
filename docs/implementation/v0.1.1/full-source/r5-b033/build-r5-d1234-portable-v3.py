"""Build a successor snapshot, leaving delivered V2 bytes unchanged."""
import hashlib,json,pathlib,zipfile,sys,shutil
P=pathlib.Path;HERE=P(__file__).resolve().parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
def dump(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
work=P(sys.argv[1]).resolve();out=P(sys.argv[2]).resolve();assert not out.exists()
pins={'r5-b030/drive-readback.zip':'1c5aed6326029970c7f6456a6f4cec9fe37c71df56688786a0e21081e4672ad0','r5-b023/r5_l456_grammar_query_v8.py':'6e48ff81c0c9d9c46187f0c047519ac208662ab9f279026e0d556f8108a4fbf1','r5-b023/r5-l45-grammar-application08.json':'2497dff39f259b613673e82223332b2b7d52c50663dc1705b820190403ba0ad5','r5-b032/r5-c4-focused-replacement-delta.jsonl':'1959c4da84b4f9785b5dc21ce82cd35adb73f9e27c01c741158ca8b5ece988e7','r5-b032/r5-c4-focused-query-index.json':'e72b0b38f0c657c5f690f387fffb9f140ed1d8a384c21d1c9be24e72f8ca4d5c','r5-b032/r5-c4-focused-acceptance.json':'bc6a4b5dc4669bdc20019794d9dd911383aecbd4a5e4a142e2fdf5cdc76fae40'}
for n,h in pins.items():assert sha(work/n)==h,n
out.mkdir();base=out/'v2';base.mkdir()
with zipfile.ZipFile(work/'r5-b030/drive-readback.zip') as z:
 assert len(z.namelist())==44 and z.testzip() is None
 for n in z.namelist():
  p=(base/n).resolve();assert p.is_relative_to(base);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
sys.path.insert(0,str(work/'r5-b023'));import r5_l456_grammar_query_v8 as latest
assert latest.selftest(work)['members']==217
ms,_,es=latest.load(work)
old=read(base/'base/r5-l4-portable-grammar.json');delta=read(base/'grammar-delta.json')
oldms={r['member_id']:r for r in old['members']+delta['members']};oldes={r['id']:r for r in old['exercises']+delta['exercises']}
assert all(ms[i]==x for i,x in oldms.items()) and all(es[i]==x for i,x in oldes.items())
new=[x for x in ms.values() if x['level']==4 and x['member_id'] not in oldms];ids={x['member_id'] for x in new};ex=[x for x in es.values() if x['member_id'] in ids]
assert len(new)==12 and len(ex)==24
dump(out/'grammar-extension.json',{'members':new,'exercises':ex,'qualification':'NONE','source_commit':'cd4335836a76e9d82a78899be0ca38c8e85d3a67'})
a=read(work/'r5-b032/r5-c4-focused-acceptance.json');q=read(work/'r5-b032/r5-c4-focused-query-index.json');by={r['stable_id']:r for r in map(json.loads,(work/'r5-b032/r5-c4-focused-replacement-delta.jsonl').open())}
assert len(by)==9 and len(q['records'])==52
idx={r['candidate_id']:r for r in q['records']}
rows=[]
for x in a['records']:
 r=idx[x['candidate_id']];kid=r['knowledge_id'];assert kid in by and by[kid]['status']=='CANDIDATE'
 rows.append({'member_id':x['member_id'],'decision':x['decision'],'operation':'REPLACE_EXISTING' if x['form']=='熟' else 'ADD_RESEARCH_ENDPOINT','knowledge':by[kid]})
dump(out/'semantic-extension.json',{'review_comment':7657455914,'canonical_source_manifest_sha256':'77c9cb562f39f1c2e5c1233526aa754ee42ca5b0a6271c3e46088f76255e5eac','records':rows,'scope':'RESEARCH_ONLY_NO_FORMAL_MAPPING'})
shutil.copyfile(HERE/'r5_d1234_portable_v3.py',out/'r5_d1234_portable_v3.py')
m=read(base/'delivery-manifest.json');scope=dict(m['scope']);scope.update(status='INTERNAL_RESEARCH_PORTABLE_V3_NOT_FORMAL_RELEASE',level4_specialized_grammar_members=95,level4_specialized_grammar_exercises=182,semantic_links=8239,reviewed_semantic_proposals=52)
scope['limitations']=[x for x in scope['limitations'] if '专项83/95' not in x and '四P1' not in x]+['四级专项95/95为限定子型候选；独立专项专业核定仍未完成。','52语义提案限定独立通过；非正式映射、整库资格或全义项。','一级教材缺页、二级音视频/笔顺/图文菜单、三级听力、四级教材和音频来源缺口保持。','B031另有8项词义练习候选，未纳入本次快照。']
dump(out/'snapshot-manifest.json',{'source_commit':'455800a75603b9f4f6aacf9bf0fc25a2a57f7a6d','base_archive_sha256':pins['r5-b030/drive-readback.zip'],'source_pins':pins,'scope':scope,'files':{str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}})
with zipfile.ZipFile(out.with_suffix('.zip'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():
   i=zipfile.ZipInfo(str(p.relative_to(out)),(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes(),compresslevel=9)
print('archive',sha(out.with_suffix('.zip')),out.with_suffix('.zip').stat().st_size)
