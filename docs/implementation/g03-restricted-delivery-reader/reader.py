"""Exact-receipt local research delivery reader. No publication, learning state or approval authority."""
import argparse,hashlib,json,os,sys,copy
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
sys.path.insert(0,str(R))
from tools.knowledge_import.importer import Importer,ManifestPin
from tools.knowledge_import.v00_prototype import load_record
from tools.knowledge_import.restricted_admission import RestrictedAdmission,key,ref,dig
V='0.1.0-hsk-core-semantics-candidate-3';F='0.1.0-f05-s2-candidate-1'
PINS={
'docs/implementation/g03-hsk-contract-migration/selection.json':'9b5839278014ddc85d40dfc2eb7853e10b853e57696fc82b2d08c774d60e3f72',
'docs/implementation/g03-r05-admission/admission-manifest.json':'199edc5340bf9874cd6ae4d1c4d5463590b06702e97cabd3be9bab0bde2c2713',
'docs/implementation/g03-scope-adjudication/adjudication-input.json':'5e4652650fa98ee7d56f5376c04e5c3e9238bb3df77c6beb2b00865f541c10ba',
'docs/implementation/g03-r01-r05-source-rebuild/results.json':'653b421a33d8033f2b830e4236c6aa498bc848cd7c2dfa37e266ffff2ad575a4',
'docs/implementation/g03-hsk-delivery-closure/delivery-inputs.json':'f649fee0012a8551fc3dc1246fe6111530aa63f2ff3b5c4afaa9b8929fa93b26',
'docs/implementation/g03-hsk-live-s2-retest/design.json':'47f2b85db98b48a2e283d0610d2607774303c9e35b873c7098296c50ecc21be1',
'docs/implementation/g03-hsk-live-s2-retest/results.json':'263a9f7393b7c174bbc96b52eb8e35c97e7c2fd276c481bf6a2468db49d4f02d',
'docs/implementation/g03-hsk-core-semantics-r2/core.json':'4ab79488983bec57bfe90356ddb1c5001c3e1b5f9751e2fb31b6b159c4591801',
'docs/implementation/g03-hsk-core-delivery-preview/catalog.json':'7ce7e77abae00402ee02fa285bb883f40c0502e81993b9ec8d4eda4d9a77b599',
'knowledge/v0.1.0/chinese-core-semantics-v03/chinese.manifest.json':'4f6360901177cf9dc40ee3504ed51e869905912bcd01749acef030f9da2d16f2',
'knowledge/v0.1.0/common-f05-s2-v01/learning-process.manifest.json':'99ff7b6cf75121c4191f8ee521fb2eb9123abdf03ccedd3b85a8edd07bc4d6a3',
'tools/knowledge_import/importer.py':'3375388b3e3eef3b7ede1c25ac25a85851a4d1ef9644fe959331d4c7fe1f9110',
'tools/knowledge_import/v00_prototype.py':'8cd56588094433358a687102a48ab815c220f8427de6f7ab36f2c4f6b74e8b5c',
'tools/knowledge_import/restricted_admission.py':'ffce69dd83cb94fe0198bc1ca358efb18272601880e1969dd7d83f0ecac6cfb5',
'docs/implementation/db01/canonical.schema.json':'909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd',
'docs/implementation/db01/mapping-contract.json':'f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a',
'docs/implementation/if01/interface-contract.json':'2fe5d0e90f83ac81848dbbc43151a844ac15b62a2f7eff87559a7c18ad376131'}
REVIEWS={106:(7292602989,'ed09886c9087090f8e7484ae58b6b4e512b6070b9aeed780ba50255560b2c11c','COMPLEMENT_SCOPE_EVIDENCE_REVIEW=440/440'),114:(7307111609,'891995ca1449163fd231a3d803ceec355dfdd6728e19c8aa52fb84d80196bcba','VERDICT=ACCEPT_SCOPED_EXACT_S2_RECEIPT_COMPOSITION_AND_DELIVERY_CLOSURE_INPUTS'),115:(7307414097,'0fa8a1616771afd115454ca07c34a3b57b21e1a608228defec4b0f256c315e7a','VERDICT=ACCEPT_SCOPED_EXACT_V03_LIVE_SCRIPTED_S2_GRAPH_AND_DISTINCT_RETEST')}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def load(p):return json.loads((R/p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def boundary(subject,mode):
 if subject!='HSK':return 'HOLD_UNSUPPORTED_SUBJECT'
 if mode!='RESTRICTED_RESEARCH':return 'HOLD_APPROVAL_AUTHORITY_UNAVAILABLE'
 return None
class Delivery:
 def __init__(self,receipt_dir):
  self.old=self.new=None;self.foreign=[]
  for p,h in PINS.items():need(sha((R/p).read_bytes())==h,'PIN:'+p)
  for n,(id,h,marker) in REVIEWS.items():
   q=json.loads((receipt_dir/('review'+str(n)+'.json')).read_text());need(q['id']==id and sha(q['body'].encode())==h and marker in q['body'],'REVIEW:'+str(n))
  def audit(e,args):
   if e=='open' and args and isinstance(args[0],(str,bytes)) and any(x.startswith('other-subject') for x in Path(os.fsdecode(args[0])).parts):
    self.foreign.append('FOREIGN_PACKAGE_OPEN');raise RuntimeError('FOREIGN_PACKAGE_OPEN')
  sys.addaudithook(audit)
  s=load('docs/implementation/g03-hsk-contract-migration/selection.json')
  cat={tuple(z['package']):ManifestPin(z['manifest']['path'],z['manifest']['sha256']) for z in s['catalog']}
  ep=s['extension']
  self.old=Importer(R,mode='research',catalog=cat,extension=ManifestPin(ep['path'],ep['sha256']))
  try:
   for k in s['roots']:self.old._load(tuple(k),set())
   links={k:self.old._validate_refs(k) for k in self.old.packages}
   for k,v in links.items():self.old._materialize(k,v)
   self.old_counts=[len(self.old.connections),sum(len(x[3]) for x in self.old.packages.values()),sum(map(len,links.values()))]
   need(self.old_counts==[19,12601,29971],'HISTORIC_CLOSURE')
   self.gate=RestrictedAdmission(self.old,D/'g03-scope-adjudication/adjudication-input.json',D/'g03-r01-r05-source-rebuild/results.json')
   p=D/'g03-r05-admission/admission-manifest.json';need(self.gate.bind_manifest(p,PINS[p.relative_to(R).as_posix()])=='BOUND_RESTRICTED_RESEARCH_ONLY','GATE')
   self.pairs={(a,b):v for (a,b),v in self.gate.pairs.items()};need(len(self.pairs)==145,'PAIR_COUNT')
   cat2={}
   for path in PINS:
    if path.endswith('manifest.json') and ('chinese-core-semantics-v03/' in path or 'common-f05-s2-v01/' in path):
     m=load(path);cat2[(m['package_id'],m['version'])]=ManifestPin(path,PINS[path])
   self.new=Importer(R,mode='research',catalog=cat2);self.report=self.new.run(('learning-process',F))
   need([(q['records'],q['typed_refs']) for q in self.report['packages']]==[(533,1475),(14,46)],'NEW_CLOSURE')
   raw=self.new.packages[('chinese',V)][3];self.records={id:r for id,r in raw.items() if r['kind'] in ('HanCharacter','Reading','Lexeme','Sense','Construction','SkillType','ObservationSpec','LearningObject','TaskSpec','Modality')}
   self.core={g['id']:g for g in load('docs/implementation/g03-hsk-core-semantics-r2/core.json')['constructions']}
   self.catalog={b['id']:b for b in load('docs/implementation/g03-hsk-core-delivery-preview/catalog.json')['items']}
   self.design=load('docs/implementation/g03-hsk-live-s2-retest/design.json')['retest']
   need(sum(r['kind']=='TaskSpec' for r in self.records.values())==73,'TASK_COUNT')
  except BaseException:
   self.close();raise
 def close(self):
  if self.new:self.new.close()
  if self.old:self.old.close()
 def record(self,id):
  r=self.records.get(id)
  if not r:return {'status':'HOLD_NOT_IN_EXACT_CORE'}
  rr=dict(package_id='chinese',version=V,owner=r['owner'],kind=r['kind'],stable_id=id)
  v=load_record(self.new,rr)
  return dict(status='SCOPED_CORE_RESEARCH_ONLY',ref=rr,record_sha256=dig(r),payload=v,scope='EXACT_115_FINITE_TEXT_REFERENCE_NOT_OFFICIAL_MEMBERSHIP',rights='HOLD')
 def task(self,id):
  if id not in self.catalog and id!='H06.CORE.G19.READ.RETEST':return {'status':'HOLD_NOT_IN_EXACT_CORE'}
  r=self.record(id);t=r['payload'];obj=self.record(t['object_refs'][0]['stable_id'])['payload'];obs=self.record(t['observation_refs'][0]['stable_id'])['payload'];need(obs['construct_ref']==t['construct_ref'],'OBS')
  if id in self.catalog:
   b=self.catalog[id];g=self.core[b['goal']];k=b['modality'];good,bad=(g['key'],g['distractor']) if k=='READ' else (g['fill'],g['wrong']);opts=[good,bad] if int(g['id'][1:])%2 else [bad,good];v=b['task_version'];sc=b['scoring_version'];goal=b['goal'];expected=g['example']+'\n'+g['question'] if k=='READ' else g['cloze']
   need(dig(dict(id=id,modality='TEXT',prompt=t['prompt'],options=opts,task_version=v))==b['projection_sha256'],'PROJECTION_PIN')
  else:
   opts=self.design['options'];v='T1';sc='S1';goal='G19';expected=self.design['prompt']
  need(t['prompt']==expected and any(q['stable_id']=='H04.CORE.'+goal for q in obj['target_refs']),'GOAL')
  return dict(status='SCOPED_CORE_RESEARCH_ONLY',task=r['ref'],goal=goal,construct=t['construct_ref'],observation=t['observation_refs'][0],targets=obj['target_refs'],presentation=dict(id=id,modality='TEXT',prompt=t['prompt'],options=opts,task_version=v),scoring_version=sc,rights='HOLD',assessment='FINITE_SCRIPTED_ONLY')
 def reference(self,consumer,claim):
  a,b=key(consumer),key(claim)
  if b not in self.gate.records or a not in self.gate.records:return {'status':'HOLD_IDENTITY'}
  r=self.gate.records[b]
  q=dict(mode='RESTRICTED_RESEARCH',operation='EXACT_COMPOSITION_REFERENCE',ref=claim,consumer=consumer,manifest_sha256=self.gate.manifests[b[:2]],record_sha256=dig(r),conditions=r['conditions'],negative_boundary=r['negative_boundary'])
  return self.gate.lookup(q)
 def dispatch(self,subject,mode,op,**args):
  stop=boundary(subject,mode)
  if stop:return {'status':stop}
  if op=='task':return self.task(args['id'])
  if op=='record':return self.record(args['id'])
  if op=='reference':return self.reference(args['consumer'],args['claim'])
  return {'status':'HOLD_UNSUPPORTED_OPERATION'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--receipts',type=Path,required=True);p.add_argument('--request',type=Path);a=p.parse_args()
 request=json.loads(a.request.read_text()) if a.request else None
 if request and boundary(request.get('subject'),request.get('mode')):
  print(json.dumps({'status':boundary(request.get('subject'),request.get('mode'))}));return
 d=Delivery(a.receipts)
 try:
  if request:
   print(json.dumps(d.dispatch(**request),ensure_ascii=False,indent=2));return
  task_rows=[];counts=Counter();records=[]
  for id,r in sorted(d.records.items()):
   q=d.dispatch('HSK','RESTRICTED_RESEARCH','record',id=id);need(q['record_sha256']==dig(r),'CORE_RECORD');counts[r['kind']]+=1;records.append(dict(ref=q['ref'],record_sha256=q['record_sha256'],payload_sha256=dig(q['payload'])))
   if r['kind']=='TaskSpec':
    z=d.dispatch('HSK','RESTRICTED_RESEARCH','task',id=id);need('key' not in z['presentation'] and z['status']=='SCOPED_CORE_RESEARCH_ONLY','TASK');task_rows.append(dict(ref=z['task'],goal=z['goal'],presentation_sha256=dig(z['presentation']),targets_sha256=dig(z['targets']),scoring_version=z['scoring_version']))
  refs=[];states=Counter()
  for (aa,bb),v in sorted(d.pairs.items()):
   q=d.dispatch('HSK','RESTRICTED_RESEARCH','reference',consumer=ref(aa),claim=ref(bb));states[q['status']]+=1
   refs.append(dict(consumer=ref(aa),claim=ref(bb),status=q['status'],result_sha256=dig(q)))
   if q['status']=='RESTRICTED_RESEARCH_REFERENCE_ONLY':need(q['active_premise_approval']=='NOT_GRANTED' and q['condition_satisfaction']=='NOT_ESTABLISHED','PREMISE')
  ex=sorted(d.gate.excluded)[0];consumer=next(iter(sorted(d.pairs)))[0]
  guards=[d.dispatch('OTHER','RESTRICTED_RESEARCH','task',id='H06.CORE.G19.READ'),d.dispatch('HSK','APPROVED','task',id='H06.CORE.G19.READ'),d.dispatch('HSK','RESTRICTED_RESEARCH','record',id='H06.CORE.CLAIM'),d.dispatch('HSK','RESTRICTED_RESEARCH','reference',consumer=ref(consumer),claim=ref(ex))]
  need([q['status'] for q in guards]==['HOLD_UNSUPPORTED_SUBJECT','HOLD_APPROVAL_AUTHORITY_UNAVAILABLE','HOLD_NOT_IN_EXACT_CORE','HOLD_EXCLUDED_OR_NONCANDIDATE'],'GUARDS')
  need(len(task_rows)==73 and sum(q['scoring_version']=='S2' for q in task_rows)==9,'TASK_VERSIONS')
  need(not d.foreign and all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in [*d.old.connections.values(),*d.new.connections.values()]),'MEMORY')
  result=dict(status='ACTUAL_BOUNDED_RESEARCH_DELIVERY_READER',review_receipts={str(n):dict(id=id,body_sha256=h) for n,(id,h,_) in REVIEWS.items()},input_pins=PINS,old_import=d.old_counts,new_import=[2,547,1521],core_counts=dict(counts),core_index=records,task_index=task_rows,reference_results=refs,reference_status_counts=dict(states),guard_statuses=[q['status'] for q in guards],foreign_opens=0,rights='HOLD',official_membership='UNKNOWN_HOLD',active_premise='NOT_GRANTED',release='HOLD',original_p1='4_OPEN',formal='73/78',human_audio='NOT_OBSERVED',persistent_sqlite=False)
 finally:d.close()
 need(not d.old.connections and not d.new.connections,'CLOSE');result['closed_connections']=21
 save(H/'delivery-results.json',result)
 print('actual combined research reader:',dict(counts),'common/HSK historic reference lookups',dict(states),'closed21; guards4/4')
if __name__=='__main__':main()
