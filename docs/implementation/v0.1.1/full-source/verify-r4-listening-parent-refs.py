import pathlib,json,hashlib,subprocess,base64,collections
p=pathlib.Path('.'); dest=p/'reconstructed-parent'; sha=lambda b:hashlib.sha256(b).hexdigest()
mb=(dest/'chinese.manifest.json').read_bytes(); assert sha(mb)=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5';m=json.loads(mb); data={}
for f in m['files']:
 b=(dest/f['path']).read_bytes();assert sha(b)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for r in map(json.loads,b.splitlines()):assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53667
prefix='repos/kaicreator-mm/learn-kg/contents/docs/implementation/v0.1.1/full-source/'
pins={'15':'da9a414','16':'4f8d3ed','17':'fb4f99c','18':'46ca03dff2f24f2567bb2b9437f9befa36a1867b','mock':'b8d80a5538835322d50b102bb05de558b0471dba'}
rows=[];sources=[]
for k,ref in pins.items():
 name=f'r4-l3-listening-asr-{k}-receipt.json'
 a=json.loads(subprocess.check_output(['gh','api',prefix+name+'?ref='+ref])); b=base64.b64decode(a['content']);x=json.loads(b)
 assert x['counts']['parent_graph_rechecked_questions']==0
 assert (x.get('parent_manifest_expected_sha256') or x['environment_recovery']['parent_manifest_expected_sha256'])==sha(mb)
 sources.append(dict(name=name,commit=ref,blob_sha=a['sha'],sha256=sha(b)))
 for q in x['questions']:
  comp=q['competency_ref']; assert data[comp]['kind']=='Competency'
  refs=q.get('refs',[]);assert len(set(refs))==len(refs)
  links=[]
  for i in refs:
   r=data[i]; assert r['kind'] in ('Sense','Construction')
   links.append(dict(id=i,kind=r['kind'],owner=r['owner']))
  rows.append(dict(asset=k,q=q['q'],semantic_status=q['semantic_status'],competency_ref=comp,refs=links,reference_status='EXACT_PARENT_ID_AND_KIND_VERIFIED',fine_grained_status='NOT_PROVIDED' if k=='mock' else 'CANDIDATE_ONLY'))
assert len(rows)==70 and len({(x['asset'],x['q']) for x in rows})==70
counts=dict(questions=70,candidate_questions=sum(not r['semantic_status'].startswith('HOLD') for r in rows),semantic_holds=sum(r['semantic_status'].startswith('HOLD') for r in rows),competency_refs=len(rows),fine_grained_refs=sum(len(r['refs']) for r in rows),mock_questions_without_fine_grained=30,independent_semantic_verified=0,exact_boundaries_verified=0)
assert counts['candidate_questions']==69 and counts['semantic_holds']==1
result=dict(status='EXACT_PARENT_REFERENCE_RECHECK_PASS',parent_manifest_sha256=sha(mb),sources=sources,counts=counts,questions=rows,boundary='Exact identity and kind only; does not establish semantic correctness, independent acceptance, exact boundaries, or mock fine-grained links. No graph increment.')
(p/'r4-l3-listening-parent-recheck-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(counts));print(sha((p/'r4-l3-listening-parent-recheck-receipt.json').read_bytes()))
