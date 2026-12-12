"""Retain current provider byte identity, historical and bounded read witnesses separately."""
import json,pathlib,collections,hashlib
P=pathlib.Path;H=P(__file__).resolve().parent;R=H.parent;C=H/'canonical'
read=lambda p:json.loads(P(p).read_text())
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
raw=read(H/'current-drive-inventory-raw.json')
hist={r['sha256']:r for r in map(json.loads,(R/'r5-b047/source-handoff-roster.jsonl').open())}
w=collections.defaultdict(list)
cat=read(C/'import-catalog.json')
for x in cat['catalog']:
 p=C/x['path'];assert sha(p)==x['sha256']
 for f in read(p)['files']:
  if f['format']!='JSONL_RECORDS':continue
  q=p.parent/f['path'];assert sha(q)==f['sha256']
  for r in map(json.loads,q.open()):
   if r['kind']=='Source' and str(r.get('identifier','')).startswith('sha256:'):
    h=r['identifier'][7:];w[h].append({'type':'INHERITED_VALIDATED_SOURCE_RECORD','id':r['stable_id'],'package':x['version'],'access':r['access'],'conditions':r['conditions'],'rights':r['rights']})
for n in ('r5-b045/research-evidence.json','r5-b046/research-application.json'):
 for k,s in read(R/n)['sources'].items():w[s['sha256']].append({'type':'BOUNDED_READING_RECEIPT','path':n,'scope':s['scope'],'sha256':sha(R/n)})
h=read(H/'aux79.json')['source_sha256'];w[h].append({'type':'ACTUAL_B048_SOURCE_EXTRACTION','path':'aux79.json','sha256':sha(H/'aux79.json'),'scope':'PDF215–354,370–376,382–384,48–57, representative grammar; topic paths PDF66–78'})
for n,hs in [('r5-l4-final-text-alignment-receipt.json',['5c903efa408e5378632c3fbe25b19b5d6d2768a0e1abda1a7df2f44f97781c68']),('r5-l3-listening-index.json',['ede4c273a632c1babd3186306fa2dc7030f3d4eece066104e8d6086898693ac2','65ab339b9d9193f63819d5fbd5714fc0f6027b4ab1039f5cbc12a6c2a521cdbe'])]:
 for h in hs:w[h].append({'type':'BOUNDED_HISTORICAL_SOURCE_RECEIPT','path':n,'sha256':sha(R/n),'scope':'source identity and machine text/acoustic alignment, not human listening'})
g=collections.defaultdict(list);derived=[]
for x in raw:
 q={'path':x['Path'],'id':x['ID'],'size':x['Size'],'sha256':x['Hashes']['sha256']}
 if q['path'].startswith(('Source-Index/','R4-L3-P1-Audio-Review/')) or q['path']=='learn-kg-v0.1.0-owner-a-local.zip':derived.append(q);continue
 g[q['sha256']].append(q)
rows=[]
for h,items in sorted(g.items()):
 old=hist.get(h);paths=[x['path'] for x in items]
 if old:route=old['planned_owner_version'];reason=old['route_reason']
 elif any(p.startswith('HSK3.0/') for p in paths):route='0.1.6' if all(p.lower().endswith(('.mp3','.wav','.wma','.mp4')) for p in paths) else '0.1.1';reason='新增教材/音视频身份；保留原学科来源处理义务，媒体深化后继'
 else:route='0.1.1';reason='新增规范身份，按实际适用性核对；不以目录证明规范读取'
 rows.append({'sha256':h,'occurrences':items,'historical_index_match':bool(old),'witnesses':w[h],'evidence_state':'BOUNDED_OR_IDENTITY_WITNESS_LINKED_NOT_FULL_COVERAGE' if w[h] else 'DETAILED_RECEIPT_RECONCILIATION_REQUIRED','planned_owner_version':route,'route_reason':reason,'rights':'HOLD_OR_HISTORICAL_SCOPE'})
assert len(rows)==1587 and sum(len(r['occurrences']) for r in rows)==1678 and len(raw)==1789 and len(derived)==111
assert len(set(g)&set(hist))==1443
with (H/'current-source-ledger.jsonl').open('w') as f:
 for r in rows:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
d={'status':'CURRENT_PROVIDER_INVENTORY_RECONCILED_NOT_FULL_CONTENT_COVERAGE','snapshot':'2026-12-13','current_occurrences':len(raw),'source_occurrences':1678,'source_byte_groups':len(rows),'derived_occurrences':len(derived),'historical_matched_groups':1443,'new_groups':144,'historical_absent_groups':[{'sha256':h,'paths':hist[h]['paths'],'category':hist[h]['category_hints']} for h in sorted(set(hist)-set(g))],'linked_witness_groups':sum(bool(r['witnesses']) for r in rows),'requires_detailed_receipt_reconciliation':sum(not r['witnesses'] for r in rows),'ledger_sha256':sha(H/'current-source-ledger.jsonl'),'raw_inventory_sha256':sha(H/'current-drive-inventory-raw.json'),'limitations':['Provider hashes not recomputed for entire Drive. Source witness may be identity or bounded reading only; no full reading inferred.','Derived outputs excluded from source counts; old or new source obligations retained.','Unknown groups are not asserted unread.']}
(H/'current-source-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(d)
