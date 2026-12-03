"""Build B22A source-informed HSK learning advice on B19B; no schema changes."""
import pathlib,json,hashlib,collections,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
HERE=pathlib.Path(__file__).parent
BASE=ROOT/'knowledge/v0.1.1/chinese-integrated-b19b'
DEST=ROOT/'knowledge/v0.1.1/chinese-integrated-b22a'
OLD='0.1.1-hsk-integrated-b19b'; VER='0.1.1-hsk-integrated-b22a'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ref(kind,stable_id,owner,package='chinese',version=VER):return dict(kind=kind,stable_id=stable_id,owner=owner,package_id=package,version=version)
def rebind(x):
 if isinstance(x,list):return [rebind(z) for z in x]
 if isinstance(x,dict):
  y={k:rebind(v) for k,v in x.items()}
  if set(x)=={'kind','stable_id','owner','package_id','version'} and x['package_id']=='chinese' and x['version']==OLD:y['version']=VER
  return y
 return x
def prov(p,ptr,status):return [dict(source_path=str(p.relative_to(ROOT)),source_sha256=sha(p),json_pointer=ptr,source_status=status)]
inp=HERE/'b22a-learning-strategies.json'
items=read(inp)['policies']
assert len(items)==15 and len({r['id'] for r in items})==15
if not (BASE/'chinese.manifest.json').exists():
 import subprocess
 subprocess.run([sys.executable,str(HERE/'build-b19b.py')],check=True,stdout=subprocess.DEVNULL)
old=[json.loads(s) for f in sorted(BASE.glob('*.jsonl')) for s in f.read_text().splitlines()]
assert len(old)==10616
data={r['stable_id']:rebind(r) for r in old}
assert len(data)==10616
def add(r):
 assert r['stable_id'] not in data,r['stable_id']
 data[r['stable_id']]=r
 return ref(r['kind'],r['stable_id'],r['owner'])
def rec(kind,id,owner,p,c,b,**fields):
 return dict(kind=kind,stable_id=id,owner=owner,status='CANDIDATE',conditions=c,negative_boundary=b,provenance=p,**fields)
def existing(id):
 r=data[id]
 return ref(r['kind'],id,r['owner'])
boundary='项目原创候选建议，仅供已确认的观察与学习目标下选择活动，不是自动诊断、判分、掌握度更新或经实验验证的教学效果。'
p=prov(inp,'/scope','PROJECT_AUTHORED_SOURCE_INFORMED_SCOPE')
topic='H04.B22A.TOPIC';req='H04.B22A.REQ'
tr=add(rec('Topic',topic,'H04',p,['汉语学习场景下的有限建议。'],boundary,label='汉字、句法、交互与词义学习策略',depth=1,parent_ref=None))
add(rec('Requirement',req,'H04',p,['依据B19B非HOLD主张；明确项目原创转换。'],boundary,topic_ref=tr,scope='HSK学习活动与反馈候选',source_leads=['B19B source-backed claims'],coverage_status='BOUNDED_CANDIDATE_DELTA'))
for i,r in enumerate(items):
 k='H04.B22A.'+r['id']; p=prov(inp,f'/policies/{i}','PROJECT_AUTHORED_ADVICE_INFORMED_BY_RESEARCH')
 assert len(r['facts'])==2 and all(type(v) in (bool,str) for v in r['facts'].values())
 assert all(data[id]['kind']=='Claim' and data[id]['status']=='CANDIDATE' for id in r['sources'])
 sr=[existing(id) for id in r['sources']]
 b=r['boundary']+' '+boundary
 ctx=['仅在输入观察已经确认且与任务匹配时适用。','原创建议：'+r['reason']]
 cr=add(rec('Claim',k+'.CLAIM','H04',p,ctx,b,topic_id=topic,requirement_id=req,claim_type='PROJECT_AUTHORED_SOURCE_INFORMED_ADVICE',statement=r['reason'],source_status='PROJECT_AUTHORED_CANDIDATE_NOT_EMPIRICAL_VALIDATION',locator_refs=[],case_refs=[],validation_refs=[],supersedes_refs=[],refinement_of=None))
 cf=add(rec('ConditionSpec',k+'.COND','H04',p,['只消费显式观察字段；未知不补造。'],b,claim_refs=[cr]+sr,clauses=[dict(field=f,op='EQ',value=v) for f,v in sorted(r['facts'].items())],combination='ALL',unknown='HOLD'))
 pol=add(rec('PolicySpec',k+'.POLICY','H04',p,ctx,b,claim_refs=[cr]+sr,policy_type=r['type'],rules=[dict(condition_ref=cf,action=r['action'],reason=r['reason'],priority=1)],unknown_action='CLARIFY',effect='ADVICE_ONLY'))
 for j,source in enumerate(sr):
  add(rec('Relation',k+f'.INFORM{j+1:02d}','H04',p,['研究主张启发该项目候选建议；不等于实验证实策略。'],b,relation_type='informs_decision',from_ref=source,to_ref=pol,direction='DIRECTED',automatic_inverse=False,automatic_transitive=False,claim_refs=[cr,source],condition_refs=[cf]))
 for t in r['targets']:assert data[t]['kind'] in ('Sense','Construction')
 add(rec('Case',k+'.CASE','H04',p,['项目原创合成情境；只测试建议选择，不记录真实学习者。'],b,target_refs=[pol,cf,cr]+[existing(t) for t in r['targets']],view='FORWARD',input_spec=js({'observations':r['facts'],'scenario':r['example']}),expected_spec=js({'action':r['action'],'reason':r['reason']}),oracle_ref=None,actual_status='RECORDED_BUILDER_ONLY'))
assert all(data[r['stable_id']]==rebind(r) for r in old)
DEST.mkdir(exist_ok=True,parents=True)
manifest=read(BASE/'chinese.manifest.json')
assert sha(BASE/'chinese.manifest.json')=='841e1cde30874ed238fba5b97373146d19287f7480abca9a1567d4d47fd44e8b'
manifest['version']=VER;manifest['files']=[]

for owner in manifest['owners']:
 p=DEST/(owner+'.jsonl'); a=sorted((r for r in data.values() if r['owner']==owner),key=lambda r:r['stable_id']);p.write_text(''.join(js(r)+'\n' for r in a))
 manifest['files'].append(dict(format='JSONL_RECORDS',path=p.name,record_count=len(a),sha256=sha(p)))
p=DEST/'README.md';p.write_text('# B22A candidate successor\n\nDerived on exact B19B using build-b22a.py. Source-informed original advice candidates, not professional acceptance or redistribution authority.\n')
manifest['files'].append(dict(format='MARKDOWN',path=p.name,record_count=0,sha256=sha(p)))
mp=DEST/'chinese.manifest.json';dump(mp,manifest)
cat={('chinese',VER):ManifestPin(str(mp.relative_to(ROOT)),sha(mp))}
for d in manifest['dependencies']:
 for p in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
  m=read(p)
  if (m['package_id'],m['version'])==(d['package_id'],d['version']):
   assert sha(p)==d['manifest_sha256'];cat[(m['package_id'],m['version'])]=ManifestPin(str(p.relative_to(ROOT)),sha(p))
im=Importer(ROOT,mode='research',catalog=cat);conns=[]
try:
 run=im.run(('chinese',VER));conns=list(im.connections.values());conn=im.connections[('chinese',VER)]
 assert len(im.packages[('chinese',VER)][3])==len(data)
 # Bounded witness for this batch's one-rule ALL/EQ policies; not a general runtime evaluator.
 outcomes=[]
 def evaluate(policy_id, facts):
  rules,unknown_action,effect=conn.execute('select rules,unknown_action,effect from record_policyspec where stable_id=?',(policy_id,)).fetchone()
  rules=json.loads(rules);assert effect=='ADVICE_ONLY' and len(rules)==1
  rule=rules[0]
  cid=rule['condition_ref']['stable_id']
  clauses,combo,unknown=conn.execute('select clauses,combination,unknown from record_conditionspec where stable_id=?',(cid,)).fetchone()
  clauses=json.loads(clauses);assert combo=='ALL' and unknown=='HOLD' and all(c['op']=='EQ' for c in clauses)
  if any(c['field'] not in facts or facts[c['field']] is None or type(facts[c['field']]) is not type(c['value']) for c in clauses):return unknown_action
  if not all(facts[c['field']]==c['value'] for c in clauses):return 'NO_MATCH'
  return rule['action']
 for r in items:
  k='H04.B22A.'+r['id'];pid=k+'.POLICY'
  inp_case,exp_case=conn.execute('select input_spec,expected_spec from record_case where stable_id=?',(k+'.CASE',)).fetchone()
  inp_case=json.loads(inp_case);exp_case=json.loads(exp_case)
  assert inp_case['observations']==r['facts'] and exp_case=={'action':r['action'],'reason':r['reason']}
  facts=inp_case['observations']
  first=sorted(facts)[0]
  mismatch=dict(facts);mismatch[first]=not facts[first] if type(facts[first]) is bool else '__OTHER__'
  missing=dict(facts);del missing[first]
  wrongtype=dict(facts);wrongtype[first]='false' if type(facts[first]) is bool else False
  for variant,obs,expected in [('match',facts,r['action']),('mismatch',mismatch,'NO_MATCH'),('missing',missing,'CLARIFY'),('wrong_type',wrongtype,'CLARIFY')]:
   actual=evaluate(pid,obs);assert actual==expected,(pid,variant,expected,actual)
   outcomes.append(dict(policy=pid,variant=variant,expected=expected,actual=actual))
  rels=conn.execute('select from_ref,to_ref,relation_type from record_relation where stable_id like ?',(k+'.INFORM%',)).fetchall()
  assert {json.loads(a)['stable_id'] for a,b,c in rels}==set(r['sources'])
  assert all(json.loads(b)['stable_id']==pid and c=='informs_decision' for a,b,c in rels)
  assert conn.execute('select count(*) from local_registry where stable_id=? and status=?',(pid,'CANDIDATE')).fetchone()==(1,)
 assert len(outcomes)==60
 for c in conns:
  assert c.execute('pragma foreign_keys').fetchone()==(1,) and c.execute('pragma query_only').fetchone()==(1,) and c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
finally:im.close()
for c in conns:
 try:c.execute('select 1');raise AssertionError('not closed')
 except sqlite3.ProgrammingError:pass
old_ids={r['stable_id'] for r in old}
added=[r for r in data.values() if r['stable_id'] not in old_ids]
receipt={'status':'ACTUAL_CANDIDATE_ADVICE_IMPORT_AND_BOUNDED_WITNESS_VERIFIED','baseline_records_preserved_after_version_rebind':len(old),'added_records':len(added),'added_by_kind':dict(collections.Counter(r['kind'] for r in added)),'policies_verified':15,'observations_verified':60,'advice_witness_scope':'Builder-only one-rule ALL/EQ over SQLite imported records; missing/ill-typed CLARIFY; mismatch NO_MATCH; not general runtime or learner effect','outcomes':outcomes,'manifest_sha256':sha(mp),'packages':run['packages'],'total_records':sum(r['records'] for r in run['packages']),'fk_violations':0,'integrity_check':'ok','query_only':True,'connections_closed':True,'persistent_sqlite':False,'authority':'UNKNOWN_HOLD','rights':'HOLD','professional_acceptance':'NOT_PERFORMED'}
dump(HERE/'b22a-import-receipt.json',receipt);print(json.dumps({k:v for k,v in receipt.items() if k!='outcomes'},ensure_ascii=False))
