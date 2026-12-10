import json,pathlib,hashlib,collections,sys
root=pathlib.Path(sys.argv[1]);p=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c15';x=json.loads((root/'docs/implementation/v0.1.1/full-source/r4-course1-final-mock-evidence.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(p/'chinese.manifest.json')==x['parent_manifest_sha256']
for n in ('workbook','answers'):assert sha(root.parent/(n+'.pdf'))==x[n]['sha256']
r={}
for f in json.loads((p/'chinese.manifest.json').read_text())['files']:
 assert sha(p/f['path'])==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for s in (p/f['path']).open():
   v=json.loads(s);r[v['stable_id']]=v
assert len(r)==53221 and set(i['item'] for i in x['listening']+x['reading'])==set(range(1,41))
for i in x['reading']:
 assert r[i['target']]['kind']=='SourceMembership'
 for k in i['knowledge']:assert r[k]['kind'] in ('Claim','Construction','Sense'),k
print(json.dumps(dict(status='ACTUAL_SOURCE_ITEM_ROUTE_CHECK',reading=20,listening_located=20,knowledge_route_refs=sum(len(i['knowledge']) for i in x['reading']),distinct_targets=len(set(i['target'] for i in x['reading'])),reading_status=x['counts']['reading_status'],manifest=x['parent_manifest_sha256'],audio='ABSENT',learner_evaluation='NOT_PERFORMED'),ensure_ascii=False))
