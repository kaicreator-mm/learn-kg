import json,pathlib,hashlib,subprocess,base64,collections,concurrent.futures
p=pathlib.Path('.');sha=lambda b:hashlib.sha256(b).hexdigest()
base='repos/kaicreator-mm/learn-kg/contents/docs/implementation/v0.1.1/full-source/'
def fetch(name,ref):
 r=json.loads(subprocess.check_output(['gh','api',base+name+'?ref='+ref]));b=base64.b64decode(r['content']);return json.loads(b),dict(path=name,blob_sha=r['sha'],sha256=sha(b),ref=ref)
head=subprocess.check_output(['gh','api','repos/kaicreator-mm/learn-kg/commits/main','--jq','.sha'],text=True).strip()
ix,ip=fetch('r4-l3-listening-index.json','5e2ae16c3ae5d5e76963d1b4a88bc322948ef002')
assert len(ix['items'])==210 and len(ix['assets'])==19
assets={a['id']:a for a in ix['assets']};items={(i['asset'],i['question']):i for i in ix['items']}
names=[(f'L3C{n:02d}',f'r4-l3-listening-asr-{"pilot-01" if n==1 else f"{n:02d}"}-receipt.json') for n in range(1,19) if n!=8]+[('MOCK','r4-l3-listening-asr-mock-receipt.json')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 results=list(ex.map(lambda x:fetch(x[1],head),names))
rows=[];pins=[];raw_checked=0
for (asset,name),(x,pin) in zip(names,results):
 pins.append(pin);a=assets[asset];duration=a['duration_seconds'];pauses=a['pause_candidates_seconds']
 assert x['asr_receipt']['input_sha256']==a['sha256']
 n=x['counts']['asr_segments']; rr=x['questions']; assert len(rr)==(30 if asset=='MOCK' else 10)
 rawname='mock-candidate.json' if asset=='MOCK' else 'lesson'+asset[-2:]+'-candidate.json'
 raw=p/rawname; rawseg=None
 if raw.exists():
  assert sha(raw.read_bytes())==x['candidate_sha256'];rawseg=json.loads(raw.read_text())['segments'];assert len(rawseg)==n
 for q in rr:
  k=q['q'];i=items[asset,k];assert q['source_page']==i['workbook_pdf_page'] and q['source_key']==i['source_key']
  l,h=q['segment_ids'];lo,hi=q['candidate_interval_seconds'];assert 0<=l<=h<n and 0<=lo<=hi<=duration+.1
  if rawseg is not None:
   assert [rawseg[l]['start'],rawseg[h]['end']]==[lo,hi]
   raw_checked+=1
  rec=q.get('recovery_evidence_window')
  if rec is None and q.get('recovery_window') is not None:
   w=x['recovery_windows'][q['recovery_window']];rec=w['interval']
  if rec is not None:
   assert 0<=rec[0]<=rec[1]<=duration+.1
  start=min(lo,rec[0]) if rec else lo;end=max(hi,rec[1]) if rec else hi
  # A pause is a review cue, never an inferred question boundary.
  before=[v for v in pauses if v[1]<=start and start-v[1]<=6]
  after=[v for v in pauses if v[0]>=end and v[0]-end<=6]
  b=before[-1] if before else None;c=after[0] if after else None
  row=dict(item_id=i['id'],asset=asset,q=k,part=i['part'],source_page=i['workbook_pdf_page'],competency_ref=i['competency_ref'],segment_ids=[l,h],asr_window=[lo,hi],recovery_window=rec,evidence_union=[start,end],pause_before=b,pause_after=c,playback_review_window=[round(max(0,b[1] if b else start-2),3),round(min(duration,c[0] if c else end+2),3)],semantic_status=q['semantic_status'],exact_boundary_status='NOT_VERIFIED',overlaps=[],shared_evidence=[])
  rows.append(row)
for i,r in enumerate(rows):
 for t in rows[i+1:]:
  if t['asset']!=r['asset']:break
  a,b=r['evidence_union'];c,d=t['evidence_union']
  if min(b,d)>max(a,c):
   if r['segment_ids']==t['segment_ids'] and r['asr_window']==t['asr_window']:
    r['shared_evidence'].append(t['item_id']);t['shared_evidence'].append(r['item_id'])
   else:
    r['overlaps'].append(t['item_id']);t['overlaps'].append(r['item_id'])
for r in rows:
 flags=[]
 if r['semantic_status'].startswith('HOLD'):flags.append('SEMANTIC_HOLD')
 if r['overlaps']:flags.append('CROSS_QUESTION_OVERLAP')
 if r['shared_evidence']:flags.append('SHARED_PASSAGE')
 if r['recovery_window']:flags.append('RECOVERY_EVIDENCE')
 if not r['pause_before'] or not r['pause_after']:flags.append('NO_NEARBY_PAUSE_ON_ONE_OR_BOTH_SIDES')
 r['review_flags']=flags
 r['review_priority']='P1' if any(x in flags for x in ('SEMANTIC_HOLD','CROSS_QUESTION_OVERLAP','RECOVERY_EVIDENCE')) else 'P2'
assert len(rows)==200 and len({r['item_id'] for r in rows})==200
missing=[i['id'] for i in ix['items'] if i['id'] not in {r['item_id'] for r in rows}];assert len(missing)==10 and all(i.startswith('L3C08') for i in missing)
counts=dict(source_questions=210,registered_questions=len(rows),candidate_review_windows=len(rows),raw_asr_windows_rechecked=raw_checked,semantic_holds=sum(r['semantic_status'].startswith('HOLD') for r in rows),overlap_questions=sum(bool(r['overlaps']) for r in rows),shared_passage_questions=sum(bool(r['shared_evidence']) for r in rows),recovery_questions=sum(bool(r['recovery_window']) for r in rows),both_pause_cues=sum(bool(r['pause_before'] and r['pause_after']) for r in rows),review_priority=dict(collections.Counter(r['review_priority'] for r in rows)),independent_semantic_verified=0,exact_boundaries_verified=0)
assert counts['semantic_holds']==9
result=dict(status='CUMULATIVE_PLAYBACK_WINDOW_INDEX_READY_NOT_EXACT_ALIGNMENT',source_index=ip,receipt_pins=pins,counts=counts,missing_receipts=missing,questions=rows,boundary='ASR and recovery evidence windows plus nearby acoustic pauses; 6 s pause search and 2 s fallback padding are review defaults, not calibrated boundaries. Shared passages and overlap retained. No raw transcript or answer keys in review rows. Earlier raw ASR files expired; receipt-based checks only where raw unavailable. No independent semantic or exact boundary acceptance.')
out=p/'r4-l3-listening-review-window-index.json';out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n');print(json.dumps(counts));print(sha(out.read_bytes()),len(out.read_text()))
