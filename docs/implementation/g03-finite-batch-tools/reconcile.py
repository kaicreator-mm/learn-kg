"""Receipt-bound research index; never an admission manifest or release authority."""
import json,hashlib,subprocess,re,sys,collections
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(v):return hashlib.sha256(canon(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(ROOT),*a])
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def at(head,p):
 return git('show',head+':'+str(p.relative_to(ROOT)))
base=D/'g03-delivery-replan/gap-ledger.json';old=load(base);assert len(old['rows'])==208 and len({r['id'] for r in old['rows']})==208
rows={r['id']:dict(r,accepted_delta=[],active_premise='NOT_GRANTED') for r in old['rows']}
pins=[];open_p2={};receipt_dir=Path(sys.argv[1]);seen=set();body_pins=load(H/'receipt-body-pins.json')
for b in load(H/'review-batches.json'):
 issue=b['issue'];comment=b['comment'];receipt=load(receipt_dir/(str(comment)+'.json'));body=receipt['body']
 assert receipt['id']==comment and receipt['issue_url'].endswith('/issues/'+str(issue))
 assert hashlib.sha256(body.encode()).hexdigest()==body_pins[str(comment)]
 def field(k):return re.search(r'^'+re.escape(k)+r'=(.*)$',body,re.M).group(1).strip()
 assert field('EXACT_HEAD')==b['head'] and field('EXACT_TREE')==b['tree']
 assert field('RESULT') in ('ACCEPT_SCOPED','ACCEPT_SCOPED_PARTIAL_EVIDENCE_WITH_RESIDUAL_REWORK')
 assert int(field('NEW_DISTINCT_PARTIAL_RQ'))==b['new_partial']
 assert re.search(r'^P0=0 P1=0 P2='+str(b['p2'])+r' P3=0$',body,re.M)
 assert git('rev-parse',b['head']+'^{tree}').decode().strip()==b['tree']
 assert subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',b['head'],'HEAD']).returncode==0
 p=D/b['slug']/'package-results.json';assert p.read_bytes()==at(b['head'],p)
 report=load(p);records={};mp=[]
 for k,m in sorted(report['manifests'].items()):
  mf=ROOT/m['path'];assert sha(mf)==m['sha256'] and mf.read_bytes()==at(b['head'],mf)
  manifest=load(mf);assert manifest['status']=='CANDIDATE' and manifest['rights']=='HOLD' and not manifest['qualification_receipt_refs']
  for f in manifest['files']:
   shard=mf.parent/f['path'];assert sha(shard)==f['sha256'] and shard.read_bytes()==at(b['head'],shard)
   for line in shard.read_text().splitlines():
    r=json.loads(line);key=(manifest['package_id'],manifest['version'],r['kind'],r['owner'],r['stable_id']);assert key not in records;records[key]=r
  mp.append(dict(path=m['path'],sha256=m['sha256']))
 n=0;ids=[]
 for c in report['coverage']:
  q=c['rq'];assert q in rows and not c['proposed_full']
  ref=c['claim'];key=tuple(ref[k] for k in ('package_id','version','kind','owner','stable_id'));r=records[key];assert r['requirement_id']==q
  assert q.removesuffix('.RQ01') in body or issue==78 and c.get('prior_partial') is True and q in seen # #78 exact already accepted overlay only
  item=dict(issue=issue,comment=comment,head=b['head'],tree=b['tree'],claim_ref=ref,claim_sha256=dig(r),remaining=c['remaining'],scope='RESTRICTED_ACCEPTED_PARTIAL_ONLY',coverage=c)
  if rows[q]['status']=='NO_ACCEPTED_SUPPLEMENT':
   rows[q]['status']='PARTIAL';n+=1;ids.append(q);seen.add(q)
  else:assert issue==78 and c.get('prior_partial') and q in seen
  rows[q]['accepted_delta'].append(item)
 for c in report.get('H07_source_reuse',[]):
  q=c['rq'];assert rows[q]['status']=='NO_ACCEPTED_SUPPLEMENT' and q.removesuffix('.RQ01') in body and not c['full']
  rows[q]['status']='PARTIAL';n+=1;ids.append(q);seen.add(q)
  rows[q]['accepted_delta'].append(dict(issue=issue,comment=comment,head=b['head'],tree=b['tree'],scope='PRIOR_ACCEPTED_SOURCE_ONLY',remaining=c['negative'],coverage=c))
 assert n==b['new_partial'],(issue,n)
 if b['p2']:open_p2[issue]=b['p2']
 for i in b.get('closes',[]):assert i in open_p2;del open_p2[i]
 counts=collections.Counter(r['status'] for r in rows.values());assert field('CUMULATIVE_ORIGINAL208')==f"{counts['FULL_FINITE']}_FULL_{counts['PARTIAL']}_PARTIAL_{counts['NO_ACCEPTED_SUPPLEMENT']}_NO_REQUIREMENT_LEVEL_ACCEPTED_SUPPLEMENT"
 pins.append(dict(issue=issue,comment=comment,head=b['head'],tree=b['tree'],body_sha256=hashlib.sha256(body.encode()).hexdigest(),package_results_path=str(p.relative_to(ROOT)),package_results_sha256=sha(p),manifests=mp,new_ids=sorted(ids),remaining_p2=dict(open_p2)))
assert len(seen)==68 and counts=={'FULL_FINITE':22,'PARTIAL':149,'NO_ACCEPTED_SUPPLEMENT':37} and not open_p2
# New work is strictly separate. No count credit or active admission.
pending=D/'g03-h05-discourse/package-results.json';proposed=load(pending)
pending_ids=sorted(c['rq'] for c in proposed['coverage']);assert len(set(pending_ids))==len(pending_ids)==10 and all(rows[q]['status']=='NO_ACCEPTED_SUPPLEMENT' for q in pending_ids)
owners={}
for r in rows.values():
 owners.setdefault(r['owner'],collections.Counter())[r['status']]+=1
out=dict(status='AUTHOR_RECEIPT_RECONCILIATION_PENDING_INDEPENDENT_INDEX_DELTA_REVIEW',base_path=str(base.relative_to(ROOT)),base_sha256=sha(base),counts=dict(counts),owners={k:dict(v) for k,v in owners.items()},batches=pins,rows=list(rows.values()),pending=dict(path=str(pending.relative_to(ROOT)),sha256=sha(pending),ids=pending_ids,counts_not_adopted=True),formal_progress='73/78',other_applicability='89/440',active_premise='NOT_GRANTED',release='NOT_GRANTED',remaining_open=186)
save(H/'review-index.json',out)
print('INDEX',dict(counts),'NEW',len(seen),'PENDING',len(pending_ids),'OPEN_P2',open_p2)
print('UNSUPPLEMENTED',[(k,v.get('NO_ACCEPTED_SUPPLEMENT',0)) for k,v in sorted(owners.items()) if v.get('NO_ACCEPTED_SUPPLEMENT',0)])
