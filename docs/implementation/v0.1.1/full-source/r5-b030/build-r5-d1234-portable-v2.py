"""Build deterministic offline delivery from exact B024 archive and validated B026/B029 additions."""
import argparse,hashlib,json,pathlib,shutil,sys,zipfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def build(work,archive,out):
 work=P(work).resolve();archive=P(archive).resolve();out=P(out).resolve()
 assert sha(archive)=='aa6df7ccc03af17c8f4fdf9cfb2c8e0523a88edabd3d3d973ff9805d5cfb0fca'
 assert not out.exists()
 out.mkdir();base=out/'base';base.mkdir()
 with zipfile.ZipFile(archive) as z:
  assert len(z.namelist())==38 and z.testzip() is None
  for n in z.namelist():
   assert P(n).name==n
   (base/n).write_bytes(z.read(n))
 assert sha(base/'portable-manifest.json')=='1406832ead90832d7bc82ca73dcad6cf8f5da19a41f55c0f6a875e680dbd4f26'
 m=read(base/'portable-manifest.json')
 for n,h in m['files'].items():assert sha(base/n)==h
 pins={'r5_d1234_study_routes.py':'6c09a03fe1734e7d8977021f0e7aa1d98c328447b6d87df218e3f01101dbdf67','r5_d1234_study_routes_v2.py':'73bf69cbda781c76c3a7953e429b475228bf855402b30d97a86dd6caaef6cdd0','r5-l4-study-support-candidates.json':'b69b442adf0ae2deeff1adef4f11c3a4c7f601ea14af6c4a72c82721ac6d011c','r5-b029/r5_l456_grammar_query_v7.py':'a38902262be1d82075eb74e7477c5d8f931d07626858c7f5102caa44682e58f7','r5-b029/r5-b029-receipt.json':'a01189cc141562fbea116841b45249eba00aa77b48d5be3f6a14bb63967c5ccf','r5-b028/r5_l456_grammar_query_v6.py':'2d5026e1fb390374eafd8041e6cc94ff52ffb7e7914ee9ee06279b694924843b'}
 for n,h in pins.items():assert sha(work/n)==h,n
 for n in list(pins)[:3]:shutil.copyfile(work/n,out/n)
 shutil.copyfile(HERE/'r5_d1234_portable_v2.py',out/'r5_d1234_portable_v2.py')
 sys.path.insert(0,str(work/'r5-b029'));import r5_l456_grammar_query_v7 as q
 r=q.selftest(work);assert r['members']==195 and r['exercises']==366
 ms,_,es=q.load(work);old=read(base/'r5-l4-portable-grammar.json')
 assert all(ms[x['member_id']]==x for x in old['members']) and all(es[x['id']]==x for x in old['exercises'])
 oldids={x['member_id'] for x in old['members']}
 add=[x for x in ms.values() if x['level']==4 and x['member_id'] not in oldids]
 ids={x['member_id'] for x in add};ex=[x for x in es.values() if x['member_id'] in ids]
 assert len(add)==23 and len(ex)==46 and all(x['level']==4 for x in ex)
 dump(out/'grammar-delta.json',{'members':add,'exercises':ex,'source_commit':'221eca73885361add6b03e0c7b8916c60c5ad854','source_receipt_sha256':pins['r5-b029/r5-b029-receipt.json'],'qualification':'NONE'})
 scope=dict(m['scope'])
 scope.update(status='INTERNAL_RESEARCH_PORTABLE_V2_NOT_FORMAL_RELEASE',level4_specialized_grammar_members=83,level4_specialized_grammar_exercises=158,study_support_links=2135,fixtures_with_support=383)
 scope['limitations']=[x for x in scope['limitations'] if '专项60/95' not in x]+['四级专项83/95仅限定子型候选；B023隔离12个四级成员。','40条新增词义支持为实施者候选；复习导航非正式先修。']
 dump(out/'delivery-manifest.json',{'source_commit':'221eca73885361add6b03e0c7b8916c60c5ad854','base_archive_sha256':sha(archive),'scope':scope,'files':{str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}})
 dest=out.with_suffix('.zip')
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(out.rglob('*')):
   if p.is_file():
    i=zipfile.ZipInfo(str(p.relative_to(out)),(2026,12,13,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16
    z.writestr(i,p.read_bytes(),compresslevel=9)
 print(dest,sha(dest),dest.stat().st_size)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('work',type=P);p.add_argument('base_archive',type=P);p.add_argument('output',type=P);a=p.parse_args();build(a.work,a.base_archive,a.output)
