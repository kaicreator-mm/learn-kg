"""Exact #84 receipt delta and #76 candidate-only union. No admission or register."""
import json,hashlib,subprocess,re,sys,collections
from pathlib import Path
if not __debug__:raise RuntimeError('Optimized Python unsupported')
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;S=Path(sys.argv[1])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def load(p):return json.loads(p.read_text())
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
def tree(s):return {p.split(b'\t',1)[1]:p.split(b'\t',1)[0] for p in git('ls-tree','-rz',s).split(b'\0') if p}
def receipt(id,issue,h,t,sha256):
 v=load(S/(str(id)+'.json'));body=v['body']
 assert v['id']==id and v['issue_url'].endswith('/issues/'+str(issue)) and hashlib.sha256(body.encode()).hexdigest()==sha256
 for k,x in [('EXACT_HEAD',h),('EXACT_TREE',t)]:assert re.findall('^'+k+'=(.*)$',body,re.M)==[x]
 assert git('rev-parse',h+'^{tree}').decode().strip()==t
 return body
a='91939f69214156c08542a6493c7f31d4ee736bef';b='448e1597fea5d06091f94ccffa79874fb1f5da3e';m='e99e229427d04233855af92f5ee8bd52adc91925';delta='aa1d245c32daf0bc68e46a6f9fcd24b062647bb6'
p76=receipt(7273301229,76,b,'31d682d259c5b3065fd8ba41a16224dd846b3f7c','6917030dfbe19c10453ce4e5a27567fde3ddea4a8d4ecc9aafa59a4b2139c18a')
assert 'RESULT=ACCEPT_SCOPED_CUMULATIVE_FINAL\n' in p76 and 'R75_P1_01=CLOSED\n' in p76
p84=receipt(7273358838,84,a,'55e1270817d9ee1eeb66f1f957f2545ee2738f84','8665a9a9c10b7faf521eeef706b0ca36c72b79b09698c9deb2d40c9304a5973a')
assert 'RESULT=ACCEPT_SCOPED_PARTIAL_EVIDENCE_WITH_RESIDUAL_REWORK\n' in p84 and 'P0=0 P1=0 P2=1 P3=0\n' in p84
assert 'NEW_DISTINCT_PARTIAL_RQ=10\n' in p84
assert git('show','-s','--format=%P',m).decode().split()==[delta,b]
base=tree('cfe5f7b9aa17be325c46dc273b7fe45fd469f32f');ta=tree(a);tb=tree(b);td=tree(delta);tm=tree(m)
assert len(base)==2476 and all(tm[k]==v for k,v in base.items())
assert all(tm[k]==v for k,v in tb.items()) and all(tm[k]==v for k,v in td.items())
assert set(tm)==set(tb)|set(td)
assert len(set(tm)-set(td))==13
assert {k for k,v in ta.items() if td[k]!=v}=={b'docs/implementation/g03-finite-batch-tools/build.py'}
idx=D/'g03-finite-batch-tools/review-index.json';assert sha(idx)=='b12be62b1bb24464f22f5d512b8e606c493a4e819dda287b3cb94df378e3140d'
old=load(idx);rows={r['id']:r for r in old['rows']};assert len(rows)==208 and old['counts']=={'FULL_FINITE':22,'PARTIAL':149,'NO_ACCEPTED_SUPPLEMENT':37}
report=D/'g03-h05-discourse/package-results.json';assert sha(report)=='3ff082e5cac0ffd25efe5bafe16ead43f979eb7224f3b1b61f555cdb5b91f0af'
rep=load(report);claims={};manifests=[]
for k,meta in rep['manifests'].items():
 f=R/meta['path'];assert sha(f)==meta['sha256'] and f.read_bytes()==git('show',a+':'+meta['path']);manifest=load(f);assert manifest['status']=='CANDIDATE' and manifest['rights']=='HOLD'
 manifests.append(meta)
 for z in manifest['files']:
  s=f.parent/z['path'];assert sha(s)==z['sha256'] and s.read_bytes()==git('show',a+':'+str(s.relative_to(R)))
  for line in s.read_text().splitlines():
   v=json.loads(line)
   if v['kind']=='Claim':claims[(v['owner'],v['stable_id'])]=v
# Explicit per-RQ receipt decision, not substring match.
decisions=re.findall(r'^- (H05\.\d{2}\.\d{2}\.RQ01) ACCEPT_PARTIAL (\d+/\d+)：(.+)$',p84,re.M)
assert len(decisions)==10 and len({q for q,_,_ in decisions})==10
dr={q:(score,scope) for q,score,scope in decisions};assert set(dr)=={z['rq'] for z in rep['coverage']}
for z in rep['coverage']:
 q=z['rq'];assert rows[q]['status']=='NO_ACCEPTED_SUPPLEMENT' and z['proposed_full'] is False
 ref=z['claim'];c=claims[(ref['owner'],ref['stable_id'])];assert c['requirement_id']==q
 rows[q]['status']='PARTIAL';rows[q]['accepted_delta'].append(dict(issue=84,comment=7273358838,head=a,tree='55e1270817d9ee1eeb66f1f957f2545ee2738f84',scope='RESTRICTED_ACCEPTED_PARTIAL_ONLY',claim_ref=ref,claim_sha256=dig(c),remaining=z['remaining'],coverage=z,receipt_decision=dict(rq=q,decision='ACCEPT_PARTIAL',checked=dr[q][0],scope=dr[q][1])))
counts=collections.Counter(r['status'] for r in rows.values());assert counts=={'FULL_FINITE':22,'PARTIAL':159,'NO_ACCEPTED_SUPPLEMENT':27}
assert 'CUMULATIVE_ORIGINAL208=22_FULL_159_PARTIAL_27_NO_REQUIREMENT_LEVEL_ACCEPTED_SUPPLEMENT\n' in p84
pending=collections.Counter(r['owner'] for r in rows.values() if r['status']=='NO_ACCEPTED_SUPPLEMENT');assert pending=={'H01':4,'H05':1,'H06':12,'H07':10}
dag=load(D/'task-dag.json');by={x['id']:x for x in dag['tasks']};assert len(by)==78
remaining=[x for x in by.values() if x['status'] in ('READY','PLANNED')];assert [x['id'] for x in remaining]==['G03','G04','V02','G05','REL01'] or set(x['id'] for x in remaining)=={'G03','G04','V02','G05','REL01'}
assert len(by['G03']['depends_on'])==22
out=dict(status='AUTHOR_RECONCILIATION_DELTA_PENDING_INDEPENDENT_REVIEW',base_index_sha256=sha(idx),counts=dict(counts),uncovered_by_owner=dict(pending),new_batch=dict(issue=84,comment=7273358838,head=a,receipt_sha256=hashlib.sha256(p84.encode()).hexdigest(),manifests=manifests,structured_decisions=[dict(rq=q,decision='ACCEPT_PARTIAL',checked=s,scope=t) for q,s,t in decisions]),process_union=dict(issue=76,comment=7273301229,head=b,receipt_sha256=hashlib.sha256(p76.encode()).hexdigest(),merge=m,added_paths=13,scope='LIMITED_P05_P08_CANDIDATE_EXECUTION_ONLY',extra_p1='CLOSED'),rows=list(rows.values()),gate_ready_set=[dict(id=x['id'],registered_status=x['status'],depends_on=x['depends_on'],acceptance=x['acceptance'],effective_status='BLOCKED_ORIGINAL_PREDICATES' if x['id']=='G03' else 'WAIT_PREDECESSOR') for x in remaining],formal_progress='73/78',complement='89/440',original_open=186,original_p1=4,new_tool_p2='AUTHOR_FIXED_PENDING_INDEPENDENT_DELTA',active_premise='NOT_GRANTED',release='NOT_GRANTED')
(H/'adoption-index.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('ADOPT',dict(counts),'UNSUPPLEMENTED',dict(pending),'UNION',len(ta),len(tb),len(tm),'READY',[(x['id'],x['status']) for x in remaining])
