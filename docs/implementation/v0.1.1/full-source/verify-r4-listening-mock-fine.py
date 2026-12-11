import json,pathlib,hashlib,subprocess,base64,collections
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest(); read=lambda f:json.loads(f.read_text())
dest=p/'reconstructed-parent';mb=(dest/'chinese.manifest.json').read_bytes()
assert sha(mb)=='5500e7f9585a7284d522e8b5009cfdaac9cf4a07e261d787e83c3c20ee5315b5'
data={}
for f in json.loads(mb)['files']:
 b=(dest/f['path']).read_bytes();assert sha(b)==f['sha256']
 if f['format']=='JSONL_RECORDS':
  for r in map(json.loads,b.splitlines()):assert r['stable_id'] not in data;data[r['stable_id']]=r
assert len(data)==53667
base='repos/kaicreator-mm/learn-kg/contents/docs/implementation/v0.1.1/full-source/'
def get(name,ref):
 a=json.loads(subprocess.check_output(['gh','api',base+name+'?ref='+ref]));b=base64.b64decode(a['content']);return json.loads(b),sha(b)
old,oldsha=get('r4-l3-listening-asr-mock-receipt.json','b8d80a5538835322d50b102bb05de558b0471dba')
raw=p/'mock-candidate.json';rec=p/'mock-q06-recovery.json'
assert sha(raw.read_bytes())==old['candidate_sha256'] and sha(rec.read_bytes())==old['recovery_sha256']
segs=read(raw)['segments'];rs=read(rec)['segments'];ix=read(p/'listening-mock.json')
assert sha((p/'workbook.pdf').read_bytes())==ix['source_pins']['workbook_sha256']
assert ix['source_pins']['parent_manifest_sha256']==sha(mb)
key={x['question']:x for x in ix['items']};oldrows={x['q']:x for x in old['questions']}
spec=read(p/'mock-fine-spec.json');assert [x[0] for x in spec]==list(range(1,31))
# Membership is exact direct reference only; not a grade inference from a lexical spelling.
members=collections.defaultdict(list)
for r in data.values():
 if r['kind']=='SourceMembership':
  fields={x['name']:x['value'] for x in r['raw_fields']}
  if fields.get('level'):
   for v in r['semantic_refs']:
    if v['package_id']=='chinese':members[v['stable_id']].append(dict(id=r['stable_id'],level=fields['level'],section=r['section']))
rows=[]
for q,refs in spec:
 o=oldrows[q];i=key[q];assert o['source_key']==i['source_key'] and o['competency_ref']==i['competency_ref'] and data[o['competency_ref']]['kind']=='Competency'
 assert len({r[0] for r in refs})==len(refs) and len(refs)>0
 links=[]
 for k,reason,*mode in refs:
  r=data[k];assert r['kind'] in ('Sense','Construction')
  label=data[r['lexeme_ref']['stable_id']]['lemma'] if r['kind']=='Sense' else r['pattern']
  links.append(dict(stable_id=k,kind=r['kind'],label=label,interpretation=reason,evidence_class=mode[0] if mode else 'DIRECT_CANDIDATE',source_membership_refs=members[k]))
 rows.append(dict(q=q,part=o['part'],source_page=o['source_page'],competency_ref=o['competency_ref'],segment_ids=o['segment_ids'],recovery_segment_ids=o.get('recovery_segment_ids'),links=links,semantic_status=o['semantic_status'],boundary=o['boundary'],reference_status='EXACT_PARENT_ID_KIND_VERIFIED'))
counts=dict(questions=len(rows),links=sum(len(r['links']) for r in rows),kinds=dict(collections.Counter(x['kind'] for r in rows for x in r['links'])),evidence_classes=dict(collections.Counter(x['evidence_class'] for r in rows for x in r['links'])),links_with_direct_source_membership=sum(bool(x['source_membership_refs']) for r in rows for x in r['links']),independent_semantic_verified=0,exact_boundaries_verified=0)
result=dict(status='MOCK_FINE_GRAINED_CANDIDATE_LINKS_VERIFIED_PARENT_IDENTITY',parent_manifest_sha256=sha(mb),source_receipt_commit='b8d80a5538835322d50b102bb05de558b0471dba',source_receipt_sha256=oldsha,counts=counts,questions=rows,boundary='Candidate associations from ASR evidence review, not independent semantic acceptance. Normalized and partial matches remain candidates, not exact form matches. Direct source membership does not establish exhaustive level or sub-sense coverage. No canonical graph increment or transcript publication.')
out=p/'r4-l3-listening-mock-fine-receipt.json';out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(counts));print(sha(out.read_bytes()),len(out.read_text()))
