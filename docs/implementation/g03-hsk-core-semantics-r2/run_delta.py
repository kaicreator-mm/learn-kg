"""Narrow R111 remediation: exact successor package, changed semantic witnesses and nine affected tasks only."""
import argparse,copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent;OLD=D/'g03-hsk-core-semantics'
P0=R/'knowledge/v0.1.0/chinese-core-semantics-v01';P1=R/'knowledge/v0.1.0/chinese-core-semantics-v02'
V0='0.1.0-hsk-core-semantics-candidate-1';V1='0.1.0-hsk-core-semantics-candidate-2'
HELD={('G03','CLOZE'),('G08','READ'),('G21','READ'),('G21','CLOZE'),('G25','READ'),('G25','CLOZE'),('G28','CLOZE'),('G33','CLOZE'),('G36','CLOZE')}
PINS={'docs/implementation/g03-hsk-core-semantics/core.json':'b7e3c5bca2623858239780064fb008a8220ccf3905e0655a5782032b6351017d','docs/implementation/g03-hsk-core-semantics/results.json':'1425acdc5c1732463f2a53b64194fc983fe280296e2b668e219c34a3b5aadbd7','knowledge/v0.1.0/chinese-core-semantics-v01/chinese.manifest.json':'37c299617b427ae0adc5da0a7d52260e68f993b866133a48895b5914b778d7fa','knowledge/v0.1.0/chinese-core-semantics-v01/H02.jsonl':'42922bb60d24f167596118cb42f08877dcd200fdc3dce47c1cb14d425c6594c2','knowledge/v0.1.0/chinese-core-semantics-v01/H03.jsonl':'67a2146b7ec65f939cbb65f4edb587ce34c62e4d0851aa8c126e90e641d11404','knowledge/v0.1.0/chinese-core-semantics-v01/H04.jsonl':'ceef983ee19eb632f4123ef4da3b951d5afcfb1af1248cdccb6fc6af5ab87851','knowledge/v0.1.0/chinese-core-semantics-v01/H06.jsonl':'7c92f9d16a20830e357192718612b656be1f0fe01d35d06641667782114125be'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def load(p):return json.loads(p.read_text())
def need(x,msg):
 if not x:raise ValueError(msg)
def mod(name,p,h):
 need(sha(p.read_bytes())==h,'PIN:'+p.name);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def records(p):
 m=load(p/'chinese.manifest.json');r={}
 for f in m['files']:
  b=(p/f['path']).read_bytes();need(sha(b)==f['sha256'],'SHARD')
  rr=[json.loads(x) for x in b.splitlines()];need(len(rr)==f['record_count'],'COUNT')
  for a in rr:need(a['stable_id'] not in r,'ID');r[a['stable_id']]=a
 return r
def normalize(a,version,source,sourcehash):
 # No arbitrary field stripping: check all exact provenance fields except the mechanically changed file path/hash;
 # and replace only this package version in typed references. Source pointer remains checked.
 a=copy.deepcopy(a)
 for p in a['provenance']:
  need(p['source_path']==source and p['source_sha256']==sourcehash,'PROVENANCE')
  p['source_path']='CORE';p['source_sha256']='CORE'
 def walk(x):
  if isinstance(x,dict):
   if set(x)=={'package_id','version','owner','kind','stable_id'} and x['package_id']=='chinese':
    need(x['version']==version,'REF_VERSION');x['version']='CORE'
   for v in x.values():walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
 walk(a);return a
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--review111',type=Path,required=True);a=p.parse_args()
 review=load(a.review111);need(review['id']==7303876507 and sha(review['body'].encode())=='56d7f9cb9c439c009468dd7333fa9b6726aa629e280eacc9f1b3bb68ebee3213' and 'TEXT_TASK_FULL_SCOPED_PEDAGOGICAL_CREDIT=63/72' in review['body'],'REVIEW')
 for path,h in PINS.items():need(sha((R/path).read_bytes())==h,'BASE_PIN')
 old=load(OLD/'core.json');new=load(H/'core.json')
 lo={x['id']:x for x in old['lexicon']};ln={x['id']:x for x in new['lexicon']}
 go={x['id']:x for x in old['constructions']};gn={x['id']:x for x in new['constructions']}
 need(set(lo)==set(ln) and {i for i in lo if lo[i]!=ln[i]}=={'L025','L050'},'LEXICAL_DELTA')
 need(new['extra_senses'][:-1]==old['extra_senses'] and new['extra_senses'][-1]['id']=='L041.TEMPORAL','NEW_SENSE')
 changed_g={'G01','G03','G07','G08','G21','G28','G33','G36'}
 need(set(go)==set(gn) and {i for i in go if go[i]!=gn[i]}==changed_g,'GRAMMAR_DELTA')
 def task(g,k):
  return (g['example']+'\n'+g['question'],g['key'],g['distractor']) if k=='READ' else (g['cloze'],g['fill'],g['wrong'])
 changed_prompts={(i,k) for i in go for k in ('READ','CLOZE') if task(go[i],k)!=task(gn[i],k)}
 need(changed_prompts=={('G03','CLOZE'),('G08','READ'),('G28','CLOZE'),('G33','CLOZE'),('G36','CLOZE')},'PROMPT_DELTA')
 base=records(P0);succ=records(P1);need(len(base)==530 and len(succ)==531 and set(base)<set(succ),'PACKAGE_DELTA')
 oldhash=sha((OLD/'core.json').read_bytes());newhash=sha((H/'core.json').read_bytes())
 before={i:normalize(v,V0,(OLD/'core.json').relative_to(R).as_posix(),oldhash) for i,v in base.items()}
 after={i:normalize(v,V1,(H/'core.json').relative_to(R).as_posix(),newhash) for i,v in succ.items()}
 expected={'H03.CORE.L025.SENSE','H03.CORE.L050.SENSE','H04.CORE.G01','H04.CORE.G07','H06.CORE.G21.READ.OBJECT','H06.CORE.G21.CLOZE.OBJECT'}|{'H06.CORE.'+i+'.'+k for i,k in changed_prompts}
 actual_changes={i for i in base if before[i]!=after[i]}
 need(actual_changes==expected and set(succ)-set(base)=={'H03.CORE.L041.TEMPORAL.SENSE'},'SEMANTIC_RECORD_DELTA')
 # Changed content only; source anchor identity and dictionary evidence for unaffected original content inherited.
 L=mod('approved_lexical',D/'g03-hsk-semantic-consumption/lexical.py','af248782af0e2d79aecde3d3ac2945b41fa8c360c0a1f70350e8fbaf632ca956')
 P=mod('approved_finite_p',D/'process-cumulative/semantic_checks.py','a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99')
 cap=D/'g03-hsk-core-text-loop/capture.py';need(sha(cap.read_bytes())=='cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c','CAPTURE')
 dictionary=D/'g03-hsk-semantic-consumption/reference/cedict-20261130.txt.gz'
 lx=L.LexicalCandidates(a.stage,a.adapter,dictionary);witness=[]
 try:
  for x in [ln['L025'],ln['L050'],new['extra_senses'][-1]]:
   q=lx.context(x['word']);matches=[r for r in q['dictionary_candidates'] if r[4]==x['pinyin'] and x['gloss_hint'].casefold() in r[7].casefold()]
   need(q['source_reference'] and matches,'SENSE_WITNESS:'+x['id'])
   witness.append(dict(id=x['id'],source=[r['source_candidate_id'] for r in q['source_reference']],entry=[(r[0],r[1],r[6],sha(r[7].encode())) for r in matches],meaning_sha256=dig([x['meaning'],x['example'],x['pos']])))
 finally:lx.close()
 private_digest=dig(witness)
 sys.path.insert(0,str(R));from tools.knowledge_import.importer import Importer,ManifestPin,parse
 mf=P1/'chinese.manifest.json';m=load(mf);key=(m['package_id'],m['version']);need(key==('chinese',V1),'VERSION')
 im=Importer(R,mode='research',catalog={key:ManifestPin(mf.relative_to(R).as_posix(),sha(mf.read_bytes()))})
 def read(kind,owner,id):
  mapping=im.mapping['record_tables'][kind];fields=list(mapping['fields'])
  v=im.connections[key].execute('SELECT '+','.join('"'+k+'"' for k in fields)+' FROM "'+mapping['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*key,id,kind,owner)).fetchone()
  need(v is not None,'SQL_ID');return {k:parse(x.encode()) if mapping['fields'][k]['encoding']=='CANONICAL_JSON' else x for k,x in zip(fields,v)}
 results=[]
 try:
  ir=im.run(key);need(ir['packages'][0]['records']==531 and ir['packages'][0]['typed_refs']==1464,'IMPORT')
  # Check the changed records' SQL representations; unchanged semantics compared above, no full task replay.
  for i in sorted(actual_changes|{'H03.CORE.L041.TEMPORAL.SENSE'}):
   r=succ[i];fields=im.mapping['record_tables'][r['kind']]['fields']
   need(read(r['kind'],r['owner'],i)=={k:r[k] for k in fields},'SQL_DELTA')
  for i,k in sorted(HELD):
   g=gn[i];tid='H06.CORE.'+i+'.'+k;t=read('TaskSpec','H06',tid)
   prompt,good,bad=task(g,k);need(t['prompt']==prompt and good!=bad,'PROJECTION')
   o=read('LearningObject','H06',t['object_refs'][0]['stable_id']);obs=t['observation_refs'][0]
   need(read('ObservationSpec','H06',obs['stable_id'])['construct_ref']==t['construct_ref'],'OBS')
   ids={r['stable_id'] for r in o['target_refs']}
   if i=='G21':need('H03.CORE.L041.TEMPORAL.SENSE' in ids and 'H03.CORE.L041.SENSE' not in ids,'TEMPORAL_TARGET')
   if i=='G25':need('H03.CORE.L050.SENSE' in ids,'HEN_TARGET')
   projection=dict(id=tid,modality='TEXT',prompt=prompt,options=[good,bad] if int(i[1:])%2 else [bad,good],task_version='T2')
   captures=[]
   for response,expected_score in [(good,1),(bad,0)]:
    raw=canon(projection);cp=subprocess.run([sys.executable,'-I',str(cap),response],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
    q=json.loads(cp.stdout);need(q['id']==tid and q['received_sha256']==sha(raw) and q['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT' and q['response']==response,'CAPTURE')
    v=P.p06(dict(task_version='T2',observed_task_version='T2',scoring_version='S2',expected_scoring_version='S2',response_status='OBSERVED',key=good,response=q['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
    need(v['score']==expected_score and (expected_score or v['update']=='REQUEST_DISCRIMINATING_OBSERVATION'),'SCORE')
    captures.append(dict(receipt=q,stdout_sha256=sha(cp.stdout),result=v))
   results.append(dict(task=dict(package_id='chinese',version=V1,owner='H06',kind='TaskSpec',stable_id=tid),construct=t['construct_ref'],observation=obs,projection=projection,projection_sha256=dig(projection),captures=captures))
  need(len(results)==9,'DELTA_TASKS')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSE')
 # No active professional consumption: held items explicitly excluded until independent delta acceptance.
 held_ids=sorted('H06.CORE.'+i+'.'+k for i,k in HELD)
 out=dict(status='R111_THREE_FINDINGS_REMEDIATION_CANDIDATE_PENDING_INDEPENDENT_DELTA_REVIEW',review111=7303876507,base_manifest_sha256=PINS['knowledge/v0.1.0/chinese-core-semantics-v01/chinese.manifest.json'],successor_manifest_sha256=sha(mf.read_bytes()),successor_core_sha256=newhash,findings=['R111-P1-01','R111-P1-02','R111-P2-01'],unchanged_semantic_records=len(base)-len(actual_changes),changed_semantic_records=sorted(actual_changes),added_semantic_records=sorted(set(succ)-set(base)),mechanical_version_provenance_rebind=True,prior_unaffected_task_credit=63,prior_unaffected_credit_status='REUSE_PROPOSED_EXACT_DELTA_NOT_NEW_APPROVAL',held_task_ids=held_ids,held_active_sense_ids=['H03.CORE.L050.SENSE','H03.CORE.L041.TEMPORAL.SENSE'],held_active_scope='NO_NEW_PROFESSIONAL_CONSUMPTION_UNTIL_INDEPENDENT_SUCCESSOR_ACCEPTANCE',changed_source_witness_ids=[x['id'] for x in witness],private_changed_witness_sha256=private_digest,import_result=ir,actual_affected_tasks=results,actual_positive_count=9,actual_negative_count=9,connections_closed=True,source_material_exported=False,actual_human='NONE_SCRIPTED_ENDPOINT',official_membership='UNKNOWN_HOLD',release='HOLD')
 (H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('531/1464; 519 unchanged semantics, 11 changed, 1 added; actual 9 positive +9 negative; 63 previous credits not replayed')
if __name__=='__main__':main()
