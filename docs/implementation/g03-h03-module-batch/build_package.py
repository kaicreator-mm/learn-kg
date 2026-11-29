"""Actual canonical supplement: new versions only, no replacement of current owners."""
import json,hashlib,sys,collections
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
sys.path.insert(0,str(ROOT))
from tools.knowledge_import.importer import Importer,ManifestPin
def load(p):return json.loads(p.read_text())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def rel(p):return p.relative_to(ROOT).as_posix()
V='0.1.0-g03-supplement-candidate-1'
P={k:ROOT/'knowledge/v0.1.0'/('g03-supplement-'+k) for k in ('evidence','chinese','learning-core')}
rows={k:{} for k in P}
def ref(k,o,kind,id):return dict(package_id=k,version=V,owner=o,kind=kind,stable_id=id)
def prov(p,ptr,status):return dict(source_path=rel(p),source_sha256=sha(p),json_pointer=ptr,source_status=status)
def add(k,o,kind,id,pr,cond,negative,**kw):
 r=dict(kind=kind,stable_id=id,owner=o,status='CANDIDATE',conditions=cond,negative_boundary=negative,provenance=pr,**kw)
 assert id not in rows[k],id;rows[k][id]=r;return ref(k,o,kind,id)
sources={}
def source(id,p,ptr,x):
 assert id not in sources
 title=id
 rr=add('evidence','EVIDENCE','Source','G03.SOURCE.'+id,[prov(p,ptr,'PINNED_ACTUAL_SOURCE_EVIDENCE_RECORD')],['Exact source snapshot or actual retrieval evidence; research only.'],'No publication grant or general linguistic validity from source access.',title=title,identifier=x.get('url','https://github.com/UniversalDependencies/UD_Chinese-GSDSimp'),access='ACTUAL_SOURCE_BYTES_PREVIOUSLY_CHECKED',rights='HOLD',qualification='HOLD',bibliography=canon(x),recorded_locator=rel(p)+ptr,recorded_rights='See exact source metadata; release and attribution obligations not adjudicated.')
 sources[id]=rr
def setup():
 for f in ('g03-r01-r05-source-rebuild','g03-r03-practice-source'):
  p=D/f/'results.json'
  for i,z in enumerate(load(p)['sources']):source(z['id'],p,'/sources/'+str(i),z)
 p=D/'g03-r01-h04-corpus/results.json';source('UD-ZH-GSDSIMP-R2.16',p,'/source',load(p)['source'])
 p=H/'source-results.json';source('CEDICT-20261129',p,'/dictionary',load(p)['dictionary'])
def main():
 setup()
 work=load(D/'g03-scope-adjudication/adjudication-input.json')
 original={t['requirement_id']:t for t in work['topic_rows']}
 rps={};coverage=[]
 def emit(c,p,ptr,prior,source_ids,loc,case_texts,actual=None):
  o=c['id'].split('.')[0];k='chinese' if o.startswith('H') else 'learning-core'
  q=c['rq'];t=original[q];assert t['owner']==o;rp=ROOT/t['requirement_source']
  assert sha(rp)==t['requirement_sha256']
  i=next(i for i,z in enumerate(load(rp)['records']) if z['requirement_id']==q)
  req=load(rp)['records'][i];tp=t['d3_id']
  condition=c.get('conditions') or [c['condition']]
  if isinstance(condition,str):condition=[condition]
  condition=list(dict.fromkeys(condition+['Supplement candidate only; original current owner unchanged.']))
  neg=c['negative'];pr=[prov(p,ptr,'EXACT_PRIOR_SCOPED_REVIEW' if prior else 'AUTHOR_CANDIDATE_PENDING_REVIEW')]
  if not prior:
   sp=H/'source-results.json'
   zz=load(p)['record'] if ptr=='/record' else load(p)[int(ptr[1:])]
   pr += [prov(sp,'/facts/'+w,'EXACT_SOURCE_LOOKUP_AUTHOR_ANALYSIS_NOT_FULL_SOURCE_SUPPORT') for w in zz['words']]
   if 'UD-ZH-GSDSIMP-R2.16' in source_ids:pr.append(prov(sp,'/corpus','ACTUAL_PINNED_CORPUS_METADATA'))
  if q not in rps:
   tr=add(k,o,'Topic',tp,[prov(rp,'/records/'+str(i),'ORIGINAL_REQUIREMENT')],['Original topic identity projected in new supplemental version.'],req['negative_boundary'],label=req['label'],depth=3,parent_ref=None)
   qr=add(k,o,'Requirement',q,[prov(rp,'/records/'+str(i),'ORIGINAL_REQUIREMENT')],['Original requirement retained; not automatically qualified.'],req['negative_boundary'],topic_ref=tr,scope=req['research_requirement'],source_leads=req['source_leads'],coverage_status='AUTHOR_PROPOSED_COMPLETE_PENDING_INDEPENDENT_REVIEW' if actual else 'PARTIAL_CANDIDATE_HOLD_REMAINING')
   rps[q]=qr
  cid=c['id'];cr=ref(k,o,'Claim',cid)
  lrs=[]
  for j,src in enumerate(source_ids):
   lr=add(k,o,'Locator',cid+'.LOC.'+str(j),pr,condition,neg,source_ref=sources[src],location=loc,attribution='VERIFIED' if prior else 'RECORDED_NOT_REVERIFIED',verification='Exact cited prior independent source scope only' if prior else 'Author pinned actual source evidence; semantic review pending')
   lrs.append(lr)
   add(k,o,'Relation',cid+'.EVIDENCE.'+str(j),pr,condition,neg,relation_type='evidence_for',from_ref=lr,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False)
  cs=[];vs=[]
  for view in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE'):
   v=case_texts[view.lower()];caseid=cid+'.'+view
   vr=ref(k,o,'Validation',caseid+'.VALIDATION') if actual else None
   cp=pr
   if actual:
    rr=actual[view];cp=pr+[prov(H/'source-results.json','/cases/'+str(rr[0]),'ACTUAL_AUTHOR_METHOD_CHECK')]
    assert rr[1]['fixture_input'] is not None
    inp=canon(dict(case_id=rr[1]['id'],input=rr[1]['fixture_input'],description=v))
    exp=canon(rr[1]['author_expected'])
   else:inp=v;exp='Design only: apply exact statement and conditions; preserve negative boundary; no actual result.'
   cc=add(k,o,'Case',caseid,cp,condition,neg,target_refs=[cr],view=view,input_spec=inp,expected_spec=exp,oracle_ref=vr,actual_status='RECORDED_BUILDER_ONLY' if actual else 'NOT_RUN')
   cs.append(cc)
   add(k,o,'Relation',caseid+'.EXAMPLE',cp,condition,neg,relation_type='example_of',from_ref=cc,to_ref=cr,claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False)
   if actual:
    vr=add(k,o,'Validation',caseid+'.VALIDATION',cp,condition,neg,target_refs=[cr],case_refs=[cc],method='Fixed source-derived author method check; independent reviewer to derive fresh oracle.',oracle_identity='AUTHOR_EXPECTED_NOT_INDEPENDENT',input_digest=dig(rr[1]['fixture_input']),result_digest=dig(rr[1]['actual']),run_status='BUILDER_RUN')
    vs.append(vr)
  add(k,o,'Claim',cid,pr,condition,neg,topic_id=tp,requirement_id=q,claim_type=c.get('type','SCOPED_PROFESSIONAL_PREDICATE'),statement=c['statement'],source_status='EXACT_PRIOR_ACCEPTED_PARTIAL_REVIEW_SCOPE_NOT_QUALIFIED' if prior else 'AUTHOR_SOURCE_BOUND_CANDIDATE_NOT_INDEPENDENTLY_ACCEPTED',locator_refs=lrs,case_refs=cs,validation_refs=vs,supersedes_refs=[],refinement_of=None)
  coverage.append(dict(id=cid,requirement=q,prior_scoped=prior,source_artifact=rel(p),source_sha256=sha(p),source_pointer=ptr,original_requirement_sha256=sha(rp),record=cr,remaining=c['remaining'],disposition='PROPOSED_COMPLETE_FINITE_REQUIREMENT_PENDING_REVIEW' if actual else 'PARTIAL_REQUIREMENT_OPEN',view_status='FOUR_AUTHOR_RUN' if actual else 'DESIGN_ONLY'))
 for f in ('g03-r01-r05-source-rebuild','g03-r03-practice-source','g03-r01-h04-corpus'):
  p=D/f/'results.json';data=load(p)
  for i,c in enumerate(data['claims']):
   if c.get('requirement_pin'):assert c['requirement_pin']==original[c['rq']]['requirement_sha256']
   src=c.get('source',c.get('source_id'));loc=c.get('locator',canon(c.get('queries',[])))
   emit(c,p,'/claims/'+str(i),True,[src],loc,c['views'])
 assert len(coverage)==30
 p=H/'design.json';data=load(p);sr=load(H/'source-results.json')
 ix={r['id']:(i,r) for i,r in enumerate(sr['cases'])}
 for i,z in enumerate(data):
  active_p,active_ptr=p,'/'+str(i)
  if z['topic']=='H03.05.03':
   active_p=H/'idiom-correction.json';active_ptr='/record';z=load(active_p)['record']
  q=z['topic']+'.RQ01';c=dict(id=z['topic']+'.R4.C01',rq=q,statement=z['knowledge']+' 操作规则：'+z['rule'],condition=z['conditions'],negative=z['contrast'],remaining=z['gap'] or 'No further finite requirement predicate proposed; independent review required; no population/rights claim.')
  actual={v:ix[z['topic']+'.'+v] for v in ('FORWARD','REVERSE','INTERVENTION','COUNTEREXAMPLE')} if not z['gap'] else None
  views=dict(forward=z['positive'],reverse='从所给证据回查候选和适用条件：'+z['rule'],intervention='应用规则：'+z['rule'],counterexample=z['contrast'])
  # Exact actual view descriptions rather than falsely mapping general teaching prose.
  if actual:
   views=dict(forward='固定研究词形计数与总词项，计算频率。',reverse='从计数反查所有具有同计数的选定词形。',intervention='换计划词形，仍用固定分母计算。',counterexample='换成句数分母时拒绝。') if z['topic'].endswith('06.01') else dict(forward='精确固定元数据的语料描述。',reverse='按固定语体、选择范围、标注约束反查已核验元数据身份，排除不合条件候选。',intervention='请求发布原文，权利 HOLD。',counterexample='用书面语料推出口语可接受性，拒绝。')
  ids=['UD-ZH-GSDSIMP-R2.16'] if actual else ['CEDICT-20261129']+(['UD-ZH-GSDSIMP-R2.16'] if z['topic'] in ('H03.05.01','H03.06.03','H03.06.04') else [])
  emit(c,active_p,active_ptr or '/',False,ids,'Source-results.json facts for '+canon(z['words'])+'; author analysis distinct from source fields; exact metadata and locators.',views,actual)
 assert len(coverage)==52 and sum(z['prior_scoped'] for z in coverage)==30
 assert len({z['requirement'] for z in coverage if z['id'].startswith('H03')})==22
 # Actual local sense pair for the reviewed contextual trade converse, no new relation type.
 k='chinese';o='H03';id='H03.04.02.R4.C01';cr=ref(k,o,'Claim',id);pr=rows[k][id]['provenance'];cond=['Same transaction; roles explicitly identified.'];neg='No global inverse or sense equivalence.'
 senses=[]
 for tag,lemma,gloss in [('BUY','买','在指定交易中作为付款取得物品一方的行为'),('SELL','卖','在指定交易中作为收款交付物品一方的行为')]:
  lr=add(k,o,'Lexeme','H03.G03.'+tag+'.LEXEME',pr,cond,neg,lemma=lemma,form_refs=[],reading_refs=[],claim_refs=[cr])
  senses.append(add(k,o,'Sense','H03.G03.'+tag+'.SENSE',pr,cond,neg,lexeme_ref=lr,gloss=gloss,part_of_speech='VERB',domain='FIXED_TRANSACTION',claim_refs=[cr]))
 add(k,o,'Relation','H03.G03.BUY_TO_SELL',pr,cond,neg,relation_type='converse_in_context',from_ref=senses[0],to_ref=senses[1],claim_refs=[cr],condition_refs=[],direction='DIRECTED',automatic_transitive=False,automatic_inverse=False)
 # Exact source-backed typed lexical records; sense grouping is an
 # authored finite representation, not an exhaustive dictionary ontology.
 cp=H/'lexical-contexts.json'
 for i,z in enumerate(load(cp)):
  rid=z['id'];word=z['lemma'];reading=z['reading']
  assert reading in {r['reading'] for r in sr['facts'][word]['dictionary_entries']}
  cr=ref(k,o,'Claim',z['topic']+'.R4.C01')
  pr=[prov(cp,'/'+str(i),'ORIGINAL_CONTEXT_AND_SENSE_REPRESENTATION'),prov(H/'source-results.json','/facts/'+word,'PINNED_DICTIONARY_READING')]
  cond=['Exact finite context and dictionary reading; original written examples.']
  neg='Not exhaustive sense inventory, automatic word segmentation, acoustic identity or universal usage.'
  rd=add(k,o,'Reading','H03.G03.'+rid+'.READING',pr,cond,neg,notation=reading,system='PINYIN_NUMBERED_CEDICT',tone=' '.join(t[-1] for t in reading.split()),reading_scope='EXACT_DICTIONARY_READING',claim_refs=[cr])
  lx=add(k,o,'Lexeme','H03.G03.'+rid+'.LEXEME',pr,cond,neg,lemma=word,form_refs=[],reading_refs=[rd],claim_refs=[cr])
  add(k,o,'Sense','H03.G03.'+rid+'.SENSE',pr,cond,neg,lexeme_ref=lx,gloss=z['sense'],part_of_speech=z['pos'],domain='FINITE_ORIGINAL_CONTEXT',claim_refs=[cr])
  add(k,o,'ConditionSpec','H03.G03.'+rid+'.CONTEXT',pr,cond,neg,claim_refs=[cr],combination='ALL',clauses=[dict(field='lemma',op='EQ',value=word),dict(field='context',op='EQ',value=z['context'])],unknown='HOLD')
 manifests={}
 for k in ('evidence','chinese','learning-core'):
  folder=P[k];folder.mkdir(exist_ok=True)
  p=folder/'records.jsonl';p.write_text(''.join(canon(x)+'\n' for x in rows[k].values()))
  m=dict(schema_version='learn-kg-canonical-candidate-1',package_id=k,version=V,status='CANDIDATE',rights='HOLD',owners=sorted({r['owner'] for r in rows[k].values()}),dependencies=[] if k=='evidence' else [dict(package_id='evidence',version=V,manifest_sha256=sha(manifests['evidence']))],files=[dict(path=p.name,sha256=sha(p),format='JSONL_RECORDS',record_count=len(rows[k]))],qualification_receipt_refs=[])
  mf=folder/(k+'.manifest.json');save(mf,m);manifests[k]=mf
 catalog={(k,V):ManifestPin(rel(p),sha(p)) for k,p in manifests.items()}
 results=[]
 for k in ('chinese','learning-core'):
  im=Importer(ROOT,mode='research',catalog=catalog)
  try:
   r=im.run((k,V));assert all(c.execute('PRAGMA query_only').fetchone()==(1,) and c.execute('PRAGMA database_list').fetchone()[2]=='' for c in im.connections.values())
   results.append(r)
   if k=='chinese':
    from tools.knowledge_import.v00_prototype import load_record
    tests=[];ctx=load(cp);db=im.connections[(k,V)]
    def resolve(word,context):
     if type(word)is not str or not word or context is not None and type(context)is not str:return 'HOLD'
     # Scan only exact declared local contexts. Conditions are actually
     # consumed through the SQL materialized records.
     candidates=[]
     for z in ctx:
      sid=z['id'];rr='H03.G03.'+sid
      lx=load_record(im,ref(k,o,'Lexeme',rr+'.LEXEME'))
      sense=load_record(im,ref(k,o,'Sense',rr+'.SENSE'))
      rd=load_record(im,lx['reading_refs'][0])
      cc=load_record(im,ref(k,o,'ConditionSpec',rr+'.CONTEXT'))
      assert sense['lexeme_ref']['stable_id']==rr+'.LEXEME'
      if lx['lemma']!=word:continue
      match=all(dict(lemma=word,context=context).get(a['field'])==a['value'] for a in cc['clauses'])
      candidates.append(dict(id=sid,reading=rd['notation'],sense=sense['gloss'],context_match=match))
     if not candidates:return 'HOLD_UNKNOWN_WORD'
     selected=[v for v in candidates if v['context_match']]
     return dict(status='EXACT_FIXED_CONTEXT' if len(selected)==1 else 'HOLD_CONTEXT',candidates=candidates,selected=selected[0]['id'] if len(selected)==1 else None)
    def test(id,x,expected):
     assert x==expected,(id,x,expected);tests.append(dict(id=id,actual=x,author_expected=expected,passed=True))
    for z in ctx:
     a=resolve(z['lemma'],z['context'])
     test(z['id']+'.exact',a['selected'],z['id'])
     test(z['id']+'.reading',next(v['reading'] for v in a['candidates'] if v['context_match']),z['reading'])
     test(z['id']+'.isolated',resolve(z['lemma'],None)['status'],'HOLD_CONTEXT')
     test(z['id']+'.changed',resolve(z['lemma'],z['context']+' ')['status'],'HOLD_CONTEXT')
    test('unknown',resolve('UNKNOWN',None),'HOLD_UNKNOWN_WORD')
    test('bad_input',resolve(None,None),'HOLD')
    # Actual reverse query by reading with fixed source-backed lexeme refs.
    def reverse_reading(notation):
     out=[]
     for z in ctx:
      lr=load_record(im,ref(k,o,'Lexeme','H03.G03.'+z['id']+'.LEXEME'))
      if load_record(im,lr['reading_refs'][0])['notation']==notation:out.append(lr['lemma'])
     return sorted(set(out))
    test('reverse.quan',reverse_reading('quan2 li4'),['权利','权力'])
    test('reverse.hang',reverse_reading('hang2'),['行'])
    save(H/'lexical-results.json',dict(status='ACTUAL_FIXED_SQL_CONTEXT_CHECKS_AUTHOR_ONLY',cases=tests,scope='Finite exact context only; no arbitrary language recognizer or exhaustive sense identity.',context_sha256=sha(cp)))
  finally:im.close()
 save(H/'package-results.json',dict(status='ACTUAL_CANONICAL_CANDIDATE_IMPORT_PASS_PENDING_INDEPENDENT_REVIEW',version=V,manifests={k:dict(path=rel(p),sha256=sha(p),records=len(rows[k])) for k,p in manifests.items()},imports=results,claim_coverage=coverage,counts=dict(records=sum(map(len,rows.values())),claims=52,prior_accepted_partial=30,new_H03=22,case_designs=208,author_executed_views=8,lexical_sql_checks=len(load(H/'lexical-results.json')['cases']),proposed_full_RQ=2,independent_full_RQ=0),registered_owner_replacement='NOT_PERFORMED',consumption='NO_CURRENT_CONSUMER_REBOUND',rights='HOLD'))
 print('PACKAGES',[(k,len(v)) for k,v in rows.items()],'CLAIMS',len(coverage),'VIEWS',208,'ACTUAL_VIEW_CHECKS',8)
if __name__=='__main__':main()
