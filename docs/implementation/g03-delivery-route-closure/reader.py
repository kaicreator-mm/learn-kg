"""Standalone read-only reference entry for the exact #121 local candidate."""
import argparse,hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin,parse
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def load(p):return json.loads(p.read_text())
def ident(r):return tuple(r[k] for k in ('package_id','version','kind','owner','stable_id'))
def need(x,msg):
 if not x:raise ValueError(msg)
def hold(s):return dict(status=s)
class Reader:
 def __init__(self):
  self.im=None
  need(sha(R/'delivery-manifest.json')=='fcc94255c72cd4dc5e7aadcd6a6d2e465b06111a94a34cc8372f2a79ca9f35a4','MANIFEST')
  need(sha(R/'selection.json')=='4f4d1029ab9281b84895eb385df8f51f60568c89cd13027903d1f67f473f92da','SELECTION')
  need(sha(R/'route-rebind.json')=='546d434faabce21431e5517dbe15c89a99eb40a3cd20c58e0d131d3b48ed47c4','ROUTES')
  m=load(R/'delivery-manifest.json');s=load(R/'selection.json')
  for p,x in m['files'].items():need(sha(R/p)==x['sha256'],'PAYLOAD')
  self.records={ident(x['ref']):x for x in s['canonical_index']}
  self.offers={ident(x['ref']):x for x in s['offers']}
  self.references={}
  for f in ('common','process','hsk-source-linked'):
   for l in (R/('references/'+f+'.jsonl')).read_bytes().splitlines():
    x=json.loads(l);k=ident(x['ref']);need(k not in self.references,'DUP');self.references[k]=x
  self.pairs={(ident(x['consumer']),ident(x['claim'])):x for x in s['pairs']}
  need((len(self.records),len(self.offers),len(self.references),len(self.pairs))==(520,73,1294,145),'COUNT')
  cat={}
  for x in m['canonical_manifests']:
   p=R/x['path'];v=load(p);cat[(v['package_id'],v['version'])]=ManifestPin(x['path'],x['sha256'])
  self.im=Importer(R,mode='research',catalog=cat)
  try:
   self.report=self.im.run(('learning-process','0.1.0-f05-s2-candidate-1'))
   need([(x['records'],x['typed_refs']) for x in self.report['packages']]==[(533,1475),(14,46)],'IMPORT')
  except BaseException:self.close();raise
 def close(self):
  if self.im:self.im.close()
 def sql(self,r):
  k=(r['package_id'],r['version']);spec=self.im.mapping['record_tables'][r['kind']];f=spec['fields'];names=list(f);cols=','.join('"'+n+'"' for n in names)
  row=self.im.connections[k].execute('SELECT '+cols+' FROM "'+spec['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*k,r['stable_id'],r['kind'],r['owner'])).fetchone()
  need(row is not None,'SQL_IDENTITY')
  return {n:parse(v.encode()) if f[n]['encoding']=='CANONICAL_JSON' else v for n,v in zip(names,row)}
 def record(self,r):
  k=ident(r)
  if k not in self.records:return hold('HOLD_NOT_IN_EXACT_CORE')
  x=self.records[k];p=self.sql(r);need(dig(p)==x['payload_sha256'],'CORE_PROJECTION')
  return dict(status='SCOPED_CORE_RESEARCH_ONLY',ref=r,payload=p,rights='HOLD')
 def task(self,r):
  k=ident(r)
  if k not in self.offers:return hold('HOLD_NOT_IN_EXACT_CORE')
  x=self.offers[k];t=self.record(r)['payload'];ob=self.sql(t['object_refs'][0]);obs=self.sql(t['observation_refs'][0]);p=x['presentation']
  need(t['prompt']==p['prompt'] and dig(p)==x['presentation_sha256'] and dig(ob['target_refs'])==x['targets_sha256'] and obs['construct_ref']==t['construct_ref'],'TASK_BINDING')
  return dict(status='SCOPED_CORE_RESEARCH_ONLY',task=r,goal=x['goal'],presentation=p,scoring_version=x['scoring_version'],construct=t['construct_ref'],observation=t['observation_refs'][0],targets=ob['target_refs'],assessment='FINITE_SCRIPTED_ONLY',rights='HOLD')
 def reference(self,r):
  x=self.references.get(ident(r))
  if x is None:return hold('HOLD_REFERENCE_NOT_SELECTED')
  return dict(status='LOCAL_NONEXECUTABLE_REFERENCE_ONLY',reference=x,condition_satisfaction='NOT_ESTABLISHED',active_premise='NOT_GRANTED')
 def pair(self,c,r):
  x=self.pairs.get((ident(c),ident(r)))
  if x is None:return hold('HOLD_PAIR_NOT_ADMITTED')
  q=self.references[ident(r)];need(q['canonical_sha256']==x['canonical_sha256'],'PAIR_DIGEST')
  return dict(status='RESTRICTED_RESEARCH_REFERENCE_ONLY',consumer=c,claim=r,statement=q['statement'],conditions=q['conditions'],negative_boundary=q['negative_boundary'],canonical_sha256=q['canonical_sha256'],condition_satisfaction='NOT_ESTABLISHED',active_premise_approval='NOT_GRANTED',rights='HOLD')
 def dispatch(self,q):
  if q.get('subject')!='HSK':return hold('HOLD_UNSUPPORTED_SUBJECT')
  if q.get('mode')!='RESTRICTED_RESEARCH':return hold('HOLD_APPROVAL_AUTHORITY_UNAVAILABLE')
  op=q.get('op')
  if op=='record':return self.record(q['ref'])
  if op=='task':return self.task(q['ref'])
  if op=='reference':return self.reference(q['ref'])
  if op=='pair':return self.pair(q['consumer'],q['ref'])
  return hold('HOLD_UNSUPPORTED_OPERATION')
def main():
 p=argparse.ArgumentParser();p.add_argument('--request',type=Path);a=p.parse_args()
 request=load(a.request) if a.request else None
 if request is not None:
  if request.get('subject')!='HSK':
   print(json.dumps(hold('HOLD_UNSUPPORTED_SUBJECT'),sort_keys=True));return
  if request.get('mode')!='RESTRICTED_RESEARCH':
   print(json.dumps(hold('HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'),sort_keys=True));return
 d=Reader()
 try:
  if request is not None:print(json.dumps(d.dispatch(request),ensure_ascii=False,sort_keys=True));return
  records=[d.record(x['ref']) for x in d.records.values()]
  tasks=[d.task(x['ref']) for x in d.offers.values()]
  refs=[d.reference(x['ref']) for x in d.references.values()]
  pairs=[d.pair(x['consumer'],x['claim']) for x in d.pairs.values()]
  need(all(x['status']=='SCOPED_CORE_RESEARCH_ONLY' for x in records+tasks),'RECORD')
  need(all(x['status']=='LOCAL_NONEXECUTABLE_REFERENCE_ONLY' and x['active_premise']=='NOT_GRANTED' for x in refs),'REF')
  need(all(x['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY' and x['active_premise_approval']=='NOT_GRANTED' and x['condition_satisfaction']=='NOT_ESTABLISHED' for x in pairs),'PAIR')
  t=tasks[0]['task'];c=pairs[0]['consumer'];r=pairs[0]['claim']
  missing=dict(r,stable_id='UNSELECTED')
  q=lambda **x:d.dispatch(dict(subject='HSK',mode='RESTRICTED_RESEARCH',**x))
  guards=[d.dispatch(dict(subject='OTHER',mode='RESTRICTED_RESEARCH',op='task',ref=t)),d.dispatch(dict(subject='HSK',mode='APPROVED',op='task',ref=t)),q(op='pair',consumer=c,ref=missing),q(op='record',ref=missing),q(op='execute',ref=t)]
  need([x['status'] for x in guards]==['HOLD_UNSUPPORTED_SUBJECT','HOLD_APPROVAL_AUTHORITY_UNAVAILABLE','HOLD_PAIR_NOT_ADMITTED','HOLD_NOT_IN_EXACT_CORE','HOLD_UNSUPPORTED_OPERATION'],'GUARDS')
  need(sum(t['scoring_version']=='S2' for t in tasks)==9,'VERSIONS')
  cs=list(d.im.connections.values());need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not c.execute('PRAGMA foreign_key_check').fetchall() and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in cs),'MEMORY')
  result=dict(status='ACTUAL_STANDALONE_LOCAL_REFERENCE_READER',records=len(records),tasks=len(tasks),references=len(refs),pairs=len(pairs),guards=[x['status'] for x in guards],core_import=d.report,persistent_sqlite=False,active_premise='NOT_GRANTED',release='HOLD',outputs=dict(records_sha256=dig(records),tasks_sha256=dig(tasks),references_sha256=dig(refs),pairs_sha256=dig(pairs)))
 finally:d.close()
 need(not d.im.connections,'CLOSE');result['closed_connections']=2
 print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__':main()
