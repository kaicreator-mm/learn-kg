"""Apply the five independently reviewed decisions; preserve all other records."""
import json,hashlib,pathlib,sys,zipfile,tempfile,shutil,collections
P=pathlib.Path
work=P(sys.argv[1]).resolve();out=P(sys.argv[2]).resolve()
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
read=lambda p:json.loads(P(p).read_text())
js=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):P(p).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
parent=work/'reconstructed-parent';archive=work/'merged.zip';old=work/'scoped-semantic-output/r4-c4-scoped-semantic-canonical-delta.jsonl';last=work/'r5-batch006-output/r5-batch006-canonical-delta.jsonl'
pins={archive:'252718a0cbb22feb4037fb2169e50c84c567532c069080d54fbaf503467eed7c',parent/'chinese.manifest.json':'5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5',old:'b6354f163888eae0f8effec923ccb25139ac09e348d6e45a7a947c0b659b5b5c',last:'440c9d4367475bccaa7e4fd5163ee720f2ba9707abf8eae95779209b1f939877'}
for p,h in pins.items():assert sha(p)==h,p
m=read(parent/'chinese.manifest.json');ver='0.1.1-hsk-integrated-r5-batch032-candidate'
def bind(x,prev):
 if isinstance(x,list):return [bind(v,prev) for v in x]
 if isinstance(x,dict):
  y={k:bind(v,prev) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese':
   assert x['version']==prev;y['version']=ver
  return y
 return x
data={}
def add(p,prev):
 for l in P(p).open():
  r=bind(json.loads(l),prev);assert r['stable_id'] not in data;data[r['stable_id']]=r
for f in m['files']:
 p=parent/f['path'];assert sha(p)==f['sha256']
 if f['format']=='JSONL_RECORDS':add(p,m['version'])
assert len(data)==53667
add(old,'0.1.1-hsk-integrated-r4-c4-scoped-semantic-candidate');add(last,'0.1.1-hsk-integrated-r5-batch006-candidate');assert len(data)==53808
before={k:js(v) for k,v in data.items()}
review=out/'r5-c4-focused-acceptance.json';d=read(review);assert d['comment_id']==7657455914 and d['counts']=={'sense':29,'context':23,'total':52,'P0':0,'P1':0,'P2':0}
prefix='docs/implementation/v0.1.1/full-source/'
pr_path=prefix+'r5-b032/'+review.name
changes=[]
oldindex=read(work/'scoped-semantic-output/r4-c4-scoped-semantic-query-index.json')
assert len(oldindex['records'])==48
index={r['candidate_id']:r for r in oldindex['records']}
for j,x in enumerate(d['records']):
 cid=x['candidate_id'];c=x['content'];decision=x['decision'];claim=data[cid+'.CLAIM'];sense=data[cid]
 assert claim['kind']=='Claim' and sense['kind']=='Sense'
 assert data[x['member_id']]['kind']=='SourceMembership'
 pr={'source_path':pr_path,'source_sha256':sha(review),'json_pointer':f'/records/{j}','source_status':'INDEPENDENT_SCOPED_SEMANTIC_ACCEPTANCE_RESEARCH_ONLY'}
 conditions=['独立语义限定通过，研究候选；来源权利、正式映射及发布未获资格。','原创例句：'+c['positive_example'],'旧义对照：'+c['historical_control_example']]
 claim.update(status='CANDIDATE',statement=x['form']+'：'+c['proposed_gloss'],conditions=conditions,negative_boundary=c['negative_boundary'],source_status=pr['source_status'])
 claim['provenance'].append(pr);changes.append(claim)
 if decision=='ACCEPT_SENSE':
  sense.update(status='CANDIDATE',gloss=c['proposed_gloss'],part_of_speech=c['proposed_part_of_speech'],conditions=conditions,negative_boundary=c['negative_boundary'])
  sense['provenance'].append(pr);changes.append(sense);kid=cid
 else:
  assert x['form']=='压力' and sense['status']=='HOLD';kid=cid+'.CLAIM'
 index[cid]={'candidate_id':cid,'decision':decision,'knowledge_id':kid,'member_id':x['member_id'],'scope':'RESEARCH_ONLY_NO_FORMAL_MAPPING','source_sha256':sha(review),'json_pointer':f'/records/{j}'}
assert len(changes)==9 and len(index)==52
assert collections.Counter(r['decision'] for r in index.values())=={'ACCEPT_SENSE':29,'ACCEPT_CONTEXT':23}
assert {k for k in data if js(data[k])!=before[k]}=={r['stable_id'] for r in changes}
for id in ('H03.R4C4.SUPP.V01391.S01','H03.R4C4.SUPP.V01840.S01'):assert data[id]['status']=='HOLD' and js(data[id])==before[id]
for r in index.values():assert data[r['knowledge_id']]['status']=='CANDIDATE'
with tempfile.TemporaryDirectory(prefix='r5-c4-focused-') as td:
 root=P(td)
 with zipfile.ZipFile(archive) as z:z.extractall(root)
 for p in sorted((work/'parent-provenance').rglob('*.json')):
  dst=root/p.relative_to(work/'parent-provenance');assert not dst.exists() or sha(dst)==sha(p);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
 for p in (work/'c4-stage').glob('*.json'):
  dst=root/prefix/p.name;assert not dst.exists() or sha(dst)==sha(p);shutil.copyfile(p,dst)
 # Reuse only exact required source files from the current workspace.
 required={}
 for r in data.values():
  for pr in r['provenance']:
   path=pr['source_path'];h=pr['source_sha256'];assert required.setdefault(path,h)==h
 for path,h in required.items():
  dst=root/path
  if not dst.exists():
   src=review if path==pr_path else work/P(path).name
   assert src.is_file() and sha(src)==h,(path,h)
   dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
  assert sha(dst)==h,path
 dest=root/'knowledge/v0.1.1/chinese-integrated-r5-batch032-candidate';dest.mkdir()
 assert m['rights']=='HOLD' and m['status']=='CANDIDATE'
 m['version']=ver;m['files']=[]
 for owner in m['owners']:
  p=dest/(owner+'.jsonl');rr=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in rr));m['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(rr),sha256=sha(p)))
 mp=dest/'chinese.manifest.json';dump(mp,m)
 sys.path.insert(0,str(root));from tools.knowledge_import import importer as imp
 profile=root/prefix/'b21t-reuse';assert sha(profile/'mapping-contract.json')=='5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8' and sha(profile/'interface-contract.json')=='bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1'
 schema=root/'schema-profile';schema.mkdir();shutil.copyfile(imp.DB01/'canonical.schema.json',schema/'canonical.schema.json');shutil.copyfile(profile/'mapping-contract.json',schema/'mapping-contract.json');imp.DB01=schema;imp.IF01=profile/'interface-contract.json'
 key=('chinese',ver);cat={key:imp.ManifestPin(str(mp.relative_to(root)),sha(mp))}
 for dep in m['dependencies']:
  k=(dep['package_id'],dep['version'])
  for f in (root/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
   v=read(f)
   if (v['package_id'],v['version'])==k:
    assert sha(f)==dep['manifest_sha256'];cat[k]=imp.ManifestPin(str(f.relative_to(root)),sha(f))
 assert len(cat)==1+len(m['dependencies'])
 im=imp.Importer(root,mode='research',catalog=cat)
 try:
  result=im.run(key);db=im.connections[key]
  assert db.execute('select count(*) from local_registry').fetchone()==(53808,)
  for r in index.values():assert db.execute('select status from local_registry where stable_id=?',(r['knowledge_id'],)).fetchone()==('CANDIDATE',)
  for id in ('H03.R4C4.SUPP.V01391.S01','H03.R4C4.SUPP.V01840.S01'):assert db.execute('select status from local_registry where stable_id=?',(id,)).fetchone()==('HOLD',)
  for conn in im.connections.values():assert conn.execute('pragma integrity_check').fetchone()==('ok',) and not conn.execute('pragma foreign_key_check').fetchall() and conn.execute('pragma query_only').fetchone()==(1,)
 finally:im.close()
 dump(out/'r5-b032-manifest.json',m)
 (out/'r5-c4-focused-replacement-delta.jsonl').write_text(''.join(js(r)+'\n' for r in sorted(changes,key=lambda r:r['stable_id'])))
 dump(out/'r5-c4-focused-query-index.json',{'status':'RESEARCH_CANDIDATE','records':sorted(index.values(),key=lambda r:r['candidate_id']),'pending_candidates':[],'inactive_senses':['H03.R4C4.SUPP.V01391.S01','H03.R4C4.SUPP.V01840.S01'],'formal_mapping_changes':0})
 receipt={'status':'PASS_ACTUAL_CANONICAL_RESEARCH_SYNC','review_comment':7657455914,'records':53808,'replaced_records':9,'unchanged_records_except_version_rebinding':53799,'accepted_sense':29,'accepted_context':23,'remaining_semantic_review':0,'source_paths':len(required),'manifest_sha256':sha(mp),'replacement_sha256':sha(out/'r5-c4-focused-replacement-delta.jsonl'),'query_index_sha256':sha(out/'r5-c4-focused-query-index.json'),'rights':'HOLD','formal_mapping_changes':0,'new_canonical_records':0,'formal_release':False,'methodology':'M10/P02/P03/P09/P10：独立裁决按既有稳定ID执行最小替换，Sense与Claim资格分开；同样记录数不代表内容未变，使用替换集合与实际规范导入验证。','limits':['四级52语义提案限定通过，不等同全库专业、正式任务映射、听辨、学习成效或发布资格。','压力、紧张额外Sense仍HOLD，B023/B030未处理。']}
 dump(out/'r5-b032-receipt.json',receipt);print(js(receipt),flush=True)
