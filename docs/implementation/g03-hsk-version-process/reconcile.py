"""Gate-critical semantic routing. Reuse exact accepted execution without upgrading qualifications."""
import json,hashlib,sys,collections
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
work=D/'g03-delivery-replan/process-worklist.json';w=load(work)
views=R/'docs/drafts/s01/process-view-requirements.json';v=load(views)
assert len(w['process'])==108 and len(w['cq'])==26 and len(w['lc'])==12
orig={q['id']:(z,q) for z in v['views'] for q in z['requirements']}
assert len(orig)==108 and set(orig)=={z['id'] for z in w['process']}
a=D/'v01-cumulative-closeout/adjudication-input.json';assert sha(a)=='3e0c95eda40774b76c2b4e0330d86cbf476f77570a416e13711f78541d71c3a4';x=load(a)
results={}
for s in x['source_sets']:
 p=R/s['results_path'];assert sha(p)==s['results_sha256'];r=load(p)
 for i,c in enumerate(r['cases']):
  assert c['passed'] is True and c['id'] not in results
  results[c['id']]=(s,p,i,c)
assert len(results)==94
supp=D/'g03-structural-and-text-composition/execution/results.json';assert sha(supp)=='377e3cade57085f821a6b3b67abd3567285f941ae57463303ae65f75396a395e';sr=load(supp);assert len(sr['cases'])==37 and all(c['passed'] is True for c in sr['cases'])
def sp(ids):
 out=[]
 for id in ids:
  i,c=next((i,c) for i,c in enumerate(sr['cases']) if c['id']==id)
  out.append(dict(path=str(supp.relative_to(R)),sha256=sha(supp),pointer='/cases/'+str(i),id=id,actual_sha256=dig(c['actual']),receipt=7254536871))
 return out
supplement={
 'CQ04':(['SHOP.positive','SHOP.wrong_response','SHOP.prerequisite_missing','SHOP.prerequisite_hint'],'Fixed new-context composite with prerequisite join; cueing possible, independent transfer not established.'),
 'CQ22':(['SHOP.positive','SHOP.wrong_response','SHOP.prerequisite_source_sha256','SHOP.prerequisite_subject'],'Same fixed composite evidence; no general transfer or stable ability.'),
 'CQ08':(['TEXT.adapt_and_project','TEXT.unreviewed_draft','TEXT.generated_retest'],'Offline private projection only; actual A06 delivery/authority still HOLD.'),
 'CQ17':(['TEXT.no_audio_substitution','TEXT.adapt_and_project','TEXT.env_audio_device'],'Text alternative separate construct; lawful speech positive NOT_RUN.'),
 'CQ21':(['TEXT.adapt_and_project','TEXT.no_opt_in','TEXT.real_authority','TEXT.env_device','TEXT.grant_role'],'Exact synthetic environment/permission checks; real supervision and accessible listening delivery not established.')}
cq=[];seen=set();wc={z['id']:z for z in w['cq']}
for z in x['rows']:
 id=z['cq'];r=wc[id];assert z['lc']==r['lc']
 refs=[]
 for c in z['actual_cases']:
  s,p,i,t=results[c['id']];assert t['cq']==id and c['id'] not in seen and t['input_sha256']==c['input_sha256'] and dig(t['actual'])==c['actual_sha256'] and c['assertions_pass']
  seen.add(c['id']);refs.append(dict(id=c['id'],path=str(p.relative_to(R)),sha256=s['results_sha256'],pointer='/cases/'+str(i),actual_sha256=c['actual_sha256'],input_sha256=c['input_sha256'],assertions=c['oracle_assertions'],receipt=7253164193))
 new,limit=supplement.get(id,([],None))
 cq.append(dict(id=id,lc=z['lc'],route=r['route'],prior_cases=refs,prior_positive_ids=z['positive_scope_case_ids'],prior_negative_ids=z['negative_or_boundary_case_ids'],prior_scope=r['prior_author_scope']['limit'],prior_disposition='NEGATIVE_ONLY' if id=='CQ17' else 'PARTIAL_POSITIVE' if id in ('CQ04','CQ22') else 'SCOPED_POSITIVE_AND_BOUNDARY',supplemental=sp(new),supplement_limit=limit,original_positive_blocked=z['blocked_positive'],original_release_necessity='RETAIN_ORIGINAL_PENDING_INDEPENDENT_APPLICABILITY',full='NOT_GRANTED',approved=False))
assert seen==set(results) and sum(c['assertions'] for z in cq for c in z['prior_cases'])==146
assert sorted(z['lc'] for z in cq if z['lc'])==w['lc']
proc=D/'g03-p05-p08-execution/results.json';assert sha(proc)=='90c80bd6f9c502d81316546825cbd9d99a7bb2cb9d7065d327b14cfa939c9f4b';p=load(proc)
assert len(p['cases'])==366 and all(z['match'] is True for z in p['cases']) and len(p['sequences'])==6 and sum(len(z['steps']) for z in p['sequences'])==58
lookup={(z['group'],z['id']):(i,z) for i,z in enumerate(p['cases'])};assert len(lookup)==366
mapping={}
for line in (H/'process-map.tsv').read_text().splitlines():
 q,g,ids,res=line.split('\t');assert q not in mapping
 refs=[]
 for subject in ('ZH','MATH'):
  for suffix in ids.split(','):
   i,z=lookup[g,subject+':'+suffix];assert z['match'] is True
   refs.append(dict(group=g,id=z['id'],pointer='/cases/'+str(i),actual_sha256=dig(z['actual']),input_sha256=z['input_sha256'],status=z['actual']['status']))
 mapping[q]=dict(receipt=7273301229,path=str(proc.relative_to(R)),sha256=sha(proc),cases=refs,semantic_residual=res)
assert len(mapping)==16
# Route-level evidence is not individual requirement evidence for the remaining 92.
prows=[]
for r in w['process']:
 q=r['id'];owner=r['owner'];z,oq=orig[q];assert r['scope']==oq['scope'] and r['topic_refs']==z['professional_topic_refs']
 pr=dict(id=q,owner=owner,scope=oq['scope'],original_owner_scope=z['original_scope'],negative_boundary=z['negative_boundary'],professional_topic_refs=r['topic_refs'],related_CQ=[a['id'] for a in cq if owner in a['route']],necessity='RETAIN_PENDING_INDEPENDENT_APPLICABILITY',approved=False,full='NOT_GRANTED')
 if q in mapping:pr.update(disposition='EXACT_FINITE_PROCESS_EVIDENCE_PENDING_REQUIREMENT_APPLICABILITY',evidence=mapping[q])
 else:pr.update(disposition='OWNER_ROUTE_ONLY_NOT_INDIVIDUAL_PREDICATE_ADJUDICATED',remaining='Resolve original requirement-specific positive/negative/unknown predicates and exact source/consumed tuple; owner CQ route is not evidence of this individual requirement.')
 prows.append(pr)
seq=[]
for i,s in enumerate(p['sequences']):
 seq.append(dict(id=s['id'],pointer='/sequences/'+str(i),receipt=7273301229,steps=[dict(index=j,status=z['actual']['status'],command_sha256=z['command_sha256'],actual_sha256=dig(z['actual'])) for j,z in enumerate(s['steps'])],scope='Exact synthetic sequence only; no durable real session or actual learner effects.'))
out=dict(status='AUTHOR_EXACT_EVIDENCE_AND_RESIDUAL_MAP_PENDING_INDEPENDENT_REVIEW',sources={str(f.relative_to(R)):sha(f) for f in (work,views,a,supp,proc)},process=prows,cq=cq,lc=[dict(id=z['lc'],cq=z['id'],full='NOT_GRANTED',same_evidence_not_additive=True) for z in cq if z['lc']],sequences=seq,counts=dict(process_total=108,process_specific_new_mapping=16,process_owner_route_only=92,cq=26,lc=12,prior_V01_cases=94,prior_V01_assertions=146,supplement_referenced_occurrences=sum(len(z['supplemental']) for z in cq),supplement_distinct_cases=len({r['id'] for z in cq for r in z['supplemental']}),process_case_reference_occurrences=sum(len(z['cases']) for z in mapping.values()),process_case_distinct=len({(c['group'],c['id']) for z in mapping.values() for c in z['cases']}),sequence_cases=6,sequence_commands=58,full_CQ=0,full_LC=0),original_four_P1='OPEN',release='NOT_GRANTED',active_premise='NOT_GRANTED',formal='73/78')
save('process-cq-map.json',out);print('MAP',out['counts'])
