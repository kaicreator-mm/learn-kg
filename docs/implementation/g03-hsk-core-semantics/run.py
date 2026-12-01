"""Build actual candidate provenance mapping and source-driven core text task selection.
Original authored meanings, examples and keys; raw HSK and dictionary join never exported.
"""
import argparse,gzip,hashlib,importlib.util,json,re,sqlite3,subprocess,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];D=H.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(x,msg):
 if not x:raise ValueError(msg)
def mod(name,p,h):
 need(sha(p.read_bytes())==h,'PIN:'+p.name);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def compact(s):return re.sub(r'\s+','',s)
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--review110',type=Path,required=True);a=p.parse_args()
 review=json.loads(a.review110.read_text());need(review['id']==7303123211 and sha(review['body'].encode())=='110d655e1bf66a2240aaec751b287f3d43367ee4da6e58205375dd058d6e5ba0' and 'EXACT_DELTA_ADOPTION=AUTHORIZED_PINNED_LOCAL_RESEARCH_CONSUMER_ONLY' in review['body'],'REVIEW')
 L=mod('approved_lexical',D/'g03-hsk-semantic-consumption/lexical.py','af248782af0e2d79aecde3d3ac2945b41fa8c360c0a1f70350e8fbaf632ca956')
 P=mod('approved_finite_p',D/'process-cumulative/semantic_checks.py','a3644c39b28a24446d99f8ee38b6a67eff3041f338e1e9218bfc4d09ced16e99')
 capture=D/'g03-hsk-core-text-loop/capture.py';need(sha(capture.read_bytes())=='cb1892a0cd83c3ba5d4f3bd2485e86749c69d3cb907e7bf18c110b0fe6e4539c','CAPTURE')
 data=json.loads((H/'core.json').read_text());need(len(data['lexicon'])==77 and len(data['constructions'])==36,'CORE')
 dictionary=D/'g03-hsk-semantic-consumption/reference/cedict-20261130.txt.gz'
 lx=L.LexicalCandidates(a.stage,a.adapter,dictionary)
 senses={};extra={};grammar={};task_refs={};counts=Counter()
 try:
  # Source match + separately selected authored sense supported by exact dictionary reading and gloss fragment.
  numbered={x['word']:x for x in data['lexicon'] if 'source_numbered_form' in x}
  need(set(numbered)=={'会','等'},'NUMBERED_SCOPE')
  public_lines={w:[] for w in numbered}
  raw=gzip.decompress(dictionary.read_bytes());need(sha(raw)==L.RAW_PIN,'DICT_RAW_PIN')
  for n,line in enumerate(raw.decode('utf-8').splitlines(),1):
   if not line or line.startswith('#'):continue
   m=re.fullmatch(r'(\S+) (\S+) \[([^\]]+)\] /(.*)/$',line)
   if m and m[2] in numbered:public_lines[m[2]].append((n,line,m[3],m[4].split('/')))
  for x in data['lexicon']:
   q=lx.context(x['word']);source_rows=q['source_reference']
   rows=[r for r in q['dictionary_candidates'] if r[4]==x['pinyin'] and x['gloss_hint'].casefold() in r[7].casefold()]
   if x['word'] in numbered:
    need(not source_rows,'EXACT_FORM_PRECEDENCE')
    source_rows=lx.view.word_context(x['source_numbered_form'])
    source_rows=[r for r in source_rows if r['source_record'][9] is not None and r['source_record'][9].startswith(x['source_pos_prefix'])]
    rows=[]
    for n,line,reading,glosses in public_lines[x['word']]:
     if reading!=x['pinyin']:continue
     for i,g in enumerate(glosses,1):
      if x['gloss_hint'].casefold() not in g.casefold():continue
      for r in source_rows:rows.append((r['source_candidate_id'],'CEDICT.V1.'+str(n)+'.'+sha(line.encode())[:24],None,x['word'],reading,'EXPLICIT_NUMBERED_SOURCE_FORM_POS_CANDIDATE',i,g))
   status='SOURCE_AND_DICTIONARY_CONTEXT_CANDIDATE' if source_rows and rows else 'HOLD_CONTEXT_WITNESS' 
   senses[x['word']]=dict(id=x['id'],status=status,source_rows=[r['source_candidate_id'] for r in source_rows],dictionary_witnesses=[dict(source=r[0],entry=r[1],ordinal=r[6],reading_relation=r[5],gloss_sha256=sha(r[7].encode())) for r in rows],authored_meaning_sha256=dig([x['meaning'],x['example'],x['pinyin'],x['pos']]))
   counts[status]+=1
  for x in data['extra_senses']:
   q=lx.context(x['word']);rows=[r for r in q['dictionary_candidates'] if r[4]==x['pinyin'] and x['gloss_hint'].casefold() in r[7].casefold()]
   need(rows and q['source_reference'],'EXTRA_SENSE_WITNESS');extra[x['id']]=dict(word=x['word'],witnesses=[dict(source=r[0],entry=r[1],ordinal=r[6],gloss_sha256=sha(r[7].encode())) for r in rows],authored_meaning_sha256=dig([x['meaning'],x['example'],x['pos']]),scope='ORIGINAL_CONTEXTUAL_SENSE_NOT_POS_OR_OFFICIAL_QUALIFICATION')
  block_rows=lx.view.c.execute('SELECT b.cid,b.section,b.raw_text,n.raw_fields,n.stage_digest FROM block b JOIN node n USING(cid)').fetchall()
  for g in data['constructions']:
   witnesses=[]
   for cid,section,raw,fields,stage_digest in block_rows:
    if section!='Grammar' or json.loads(fields)['printedPage']!=str(g['page']):continue
    if compact(g['anchor']) in compact(raw):witnesses.append(dict(source_candidate_id=cid,stage_digest=stage_digest,raw_text_sha256=sha(raw.encode()),anchor=g['anchor'],page=g['page']))
   missing=[w for w in g['words'] if senses[w]['status']!='SOURCE_AND_DICTIONARY_CONTEXT_CANDIDATE']
   status='SOURCE_ANCHORED_AUTHORED_CONSTRUCTION_CANDIDATE' if witnesses and not missing else 'HOLD_SOURCE_OR_TARGET_CONTEXT'
   grammar[g['id']]=dict(status=status,witnesses=witnesses,word_ids=[senses[w]['id'] for w in g['words']],missing_words=missing,authored_rule_sha256=dig([g['pattern'],g['meaning'],g['boundary']]),sense_overrides=g.get('sense_overrides',{}))
  # Representative task context associations. Separate source task description from exercise scoring/construct.
  contexts=[('IDENTITY',2,'问答个人基本信息','能识别名片'),('OBJECT',2,'问答物品信息','能在常见的生活场景中看懂'),('EVENT',6,'问答事件情况','能看懂关于事件信息、事件原因、变化'),('TRAVEL',8,'问答出行情况','能看懂关于出行情况介绍'),('SHOPPING',8,'问答商品情况','能看懂有关商品描述'),('LEARNING',9,'介绍学习情况、学习经历','能看懂学习计划')]
  for name,page,heading,anchor in contexts:
   hits=[]
   for cid,section,raw,fields,stage_digest in block_rows:
    if section!='Task' or json.loads(fields)['printedPage']!=str(page):continue
    s=compact(raw)
    if compact(heading) in s and compact(anchor) in s:
     # Both exact anchor and heading occur, and anchor inside same task section.
     start=s.index(compact(heading));end=s.find('、',start+len(compact(heading)))
     # Explicit heading/reading anchor relation checked by next numbered heading boundary.
     tail=s[start:];next_heading=re.search(r'[一二三四五六七八九十]+、',tail[len(compact(heading)):])
     if next_heading:tail=tail[:len(compact(heading))+next_heading.start()]
     if compact(anchor) in tail:hits.append(dict(source_candidate_id=cid,stage_digest=stage_digest,heading=heading,anchor=anchor,page=page))
   task_refs[name]=hits
  # Digest of exact private witness tuples enables reproducibility without publishing raw source identities.
  evidence_digest=dig(dict(senses=senses,extra_senses=extra,grammar=grammar,task_refs=task_refs))
  lexical_counts=dict(counts);supported=sum(v['status']=='SOURCE_ANCHORED_AUTHORED_CONSTRUCTION_CANDIDATE' for v in grammar.values())
  anchors=sum(bool(v['witnesses']) for v in grammar.values())
  print('lexical authored evidence',lexical_counts,'grammar anchors',anchors,'eligible',supported,'task contexts',sum(bool(v) for v in task_refs.values()),flush=True)
  print('held authored lexical IDs',[x['id'] for x in senses.values() if x['status']!='SOURCE_AND_DICTIONARY_CONTEXT_CANDIDATE'],flush=True)
  print('held grammar IDs',[k for k,v in grammar.items() if v['status']!='SOURCE_ANCHORED_AUTHORED_CONSTRUCTION_CANDIDATE'],flush=True)
 finally:lx.close()
 # Canonical original records; source candidate context is separate from public original package.
 sys.path.insert(0,str(R));from tools.knowledge_import.importer import Importer,ManifestPin,parse
 mf=R/'knowledge/v0.1.0/chinese-core-semantics-v01/chinese.manifest.json';m=json.loads(mf.read_text());key=(m['package_id'],m['version'])
 im=Importer(R,mode='research',catalog={key:ManifestPin(mf.relative_to(R).as_posix(),sha(mf.read_bytes()))})
 def read(kind,owner,id):
  mapping=im.mapping['record_tables'][kind];fields=list(mapping['fields'])
  v=im.connections[key].execute('SELECT '+','.join('"'+k+'"' for k in fields)+' FROM "'+mapping['table']+'" WHERE package_id=? AND version=? AND stable_id=? AND kind=? AND owner=?',(*key,id,kind,owner)).fetchone()
  need(v is not None,'SQL_ID');return {k:parse(x.encode()) if mapping['fields'][k]['encoding']=='CANONICAL_JSON' else x for k,x in zip(fields,v)}
 def select(goal,modality,permission,exit):
  if exit:return 'STOP'
  if not permission:return 'REFUSE'
  if modality not in ('READ','CLOZE'):return 'HOLD_CONSTRUCT'
  if goal not in grammar or grammar[goal]['status']!='SOURCE_ANCHORED_AUTHORED_CONSTRUCTION_CANDIDATE':return 'HOLD_SOURCE_CONTEXT'
  return 'H06.CORE.'+goal+'.'+modality
 actual=[];neg=[];try_keys=[]
 try:
  report=im.run(key);need(report['packages'][0]['records']==530 and report['packages'][0]['typed_refs']==1462,'IMPORT')
  for g in data['constructions']:
   for k in ('READ','CLOZE'):
    tid=select(g['id'],k,True,False)
    if tid=='HOLD_SOURCE_CONTEXT':continue
    t=read('TaskSpec','H06',tid)
    obj=t['object_refs'][0];o=read(obj['kind'],obj['owner'],obj['stable_id'])
    need(any(x['stable_id']=='H04.CORE.'+g['id'] for x in o['target_refs']),'CONSTRUCTION_LINK')
    for word,senseid in g.get('sense_overrides',{}).items():
     need(extra[senseid]['word']==word and any(x['stable_id']=='H03.CORE.'+senseid+'.SENSE' for x in o['target_refs']) and not any(x['stable_id']=='H03.CORE.'+senses[word]['id']+'.SENSE' for x in o['target_refs']),'EXPLICIT_CONTEXT_SENSE_LINK')
    sk=t['construct_ref'];ob=t['observation_refs'][0];obs=read(ob['kind'],ob['owner'],ob['stable_id']);need(obs['construct_ref']==sk,'OBS_ID')
    good,bad=(g['key'],g['distractor']) if k=='READ' else (g['fill'],g['wrong'])
    need(good!=bad and good and bad,'ANSWER_OPTIONS')
    opts=[good,bad] if int(g['id'][1:])%2 else [bad,good]
    projection=dict(id=tid,modality='TEXT',prompt=t['prompt'],options=opts,task_version='T1')
    # Actual independent process receives only original prompt/options (no source witness or key field).
    # Scripted engine input intentionally selects a supplied answer, not empirical performance.
    raw=canon(projection)
    cp=subprocess.run([sys.executable,'-I',str(capture),good],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5)
    rec=json.loads(cp.stdout);need(rec['id']==tid and rec['received_sha256']==sha(raw) and rec['actor']=='SCRIPTED_SYNTHETIC_ENDPOINT','TRANSPORT')
    v=P.p06(dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=good,response=rec['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
    need(v['score']==1,'SCORE')
    actual.append(dict(goal=g['id'],modality=k,task=tid,construct=sk,observation=ob,projection_sha256=sha(raw),receipt=rec,stdout_sha256=sha(cp.stdout),score=v['score'],source_context_status=grammar[g['id']]['status']))
    if len(try_keys)<2:try_keys.append((projection,bad,good))
  for projection,bad,good in try_keys:
   raw=canon(projection);cp=subprocess.run([sys.executable,'-I',str(capture),bad],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=5);rec=json.loads(cp.stdout);need(rec['received_sha256']==sha(raw),'BAD_TRANSPORT')
   v=P.p06(dict(task_version='T1',observed_task_version='T1',scoring_version='S1',expected_scoring_version='S1',response_status='OBSERVED',key=good,response=rec['response'],hint_used=False,hypotheses=['PROPOSITION','RESPONSE_FORM','INSTRUCTION']))
   need(v['score']==0 and v['update']=='REQUEST_DISCRIMINATING_OBSERVATION','WRONG_SCORE');neg.append(dict(task=projection['id'],receipt=rec,score=v))
  guards=[select('G01','READ',True,True),select('G01','READ',False,False),select('G01','AUDIO',True,False),select('UNKNOWN','READ',True,False)]
  need(guards==['STOP','REFUSE','HOLD_CONSTRUCT','HOLD_SOURCE_CONTEXT'],'GUARDS')
  need(len(actual)==supported*2,'SELECTED_TASKS')
  need(all(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(x[2] for x in c.execute('PRAGMA database_list')) for c in im.connections.values()),'MEMORY')
 finally:im.close()
 need(not im.connections,'CLOSE')
 # Include only authored public task IDs, evidence aggregate/digest, never raw source rows, joined entries or private source IDs.
 out=dict(status='ACTUAL_CORE_CONTEXT_SEMANTIC_AND_SOURCE_SELECTED_TEXT_TASK_CANDIDATE',review110=7303123211,core_sha256=sha((H/'core.json').read_bytes()),manifest_sha256=sha(mf.read_bytes()),private_witness_tuple_sha256=evidence_digest,source_scope='EXACT_AUTHORED_SENSE_AND_GRAMMAR_REFERENCE_CANDIDATES',lexical_counts=lexical_counts,authored_lexemes=77,authored_lexical_senses=79,extra_contextual_sense_count=len(extra),explicit_numbered_form_candidates=sum(x['word'] in numbered and senses[x['word']]['status']=='SOURCE_AND_DICTIONARY_CONTEXT_CANDIDATE' for x in data['lexicon']),grammar_count=36,grammar_anchor_count=anchors,eligible_grammar_count=supported,task_context_anchor_count=sum(bool(v) for v in task_refs.values()),held_lexical_ids=[x['id'] for x in senses.values() if x['status']!='SOURCE_AND_DICTIONARY_CONTEXT_CANDIDATE'],held_grammar_ids=[k for k,v in grammar.items() if v['status']!='SOURCE_ANCHORED_AUTHORED_CONSTRUCTION_CANDIDATE'],import_result=report,actual_task_count=len(actual),actual=actual,wrong_response_count=len(neg),wrong=neg,guards=guards,connections_closed=True,persistent_sqlite=False,source_material_exported=False,official_membership='UNKNOWN_HOLD',professional_qualification='PENDING_INDEPENDENT_REVIEW',actual_human='NONE_SCRIPTED_ENDPOINT',open_writing='NOT_ASSESSED',audio='NOT_ASSESSED',release='HOLD')
 (H/'results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print('actual selected tasks',len(actual),'wrong captures',len(neg),'guards',guards)
if __name__=='__main__':main()
