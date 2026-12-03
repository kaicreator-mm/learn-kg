#!/usr/bin/env python3
"""GF0014 S5 bounded clause consumption, separate source rule and project decision adapter."""
import argparse,hashlib,json,pathlib,sqlite3,collections
SOURCE='bb554d91ac39dc10470e3186555ca1140c150b678190f63624ecf6f2298dffc6'
S4='b4360df5fa85999dfd8dac80ae055fff4e5884d0'
S4_FILES={'component-locators.jsonl':'2d49d0d11c7e2264d51bb43068f76613e58f06ae56d7cfc78b54dec381c4fcc3','groups.jsonl':'d042ecf73e0213fa74a0d2f1767b58dadf728dd0d1a4b3006c9134ddb4c1c547','common-memberships.jsonl':'2a30551b3d95f2ef51f87fc62f7b2677aa3da50a451c95273a5687777775b98a','frequency.jsonl':'f0beff048e948b06b81109ea16966b125efabf2396204bdc1789127e0840cacc','stroke-index.jsonl':'91e78da7240e9459756a491f3432d658b1905973bffb6e820553cf64ef538dad'}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text().splitlines() if s]
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def result(action,*rules):return dict(action=action,rules=list(rules))
def flags(e,keys):
 return all(type(e.get(k))==bool for k in keys)
def decide(kind,e):
 # Evidence supplied by caller, not automatically inferred from shapes.
 # Precedence below is bounded project adapter, not a new standard clause.
 if kind=='split':
  keys=('cross_overlap','all_noncharacter_parts','all_no_other_combinations','separated_same_base','listed_base')
  if not flags(e,keys):return result('CLARIFY')
  if e['cross_overlap']:return result('DO_NOT_SPLIT','R4.2.3')
  if e['all_noncharacter_parts'] or e['all_no_other_combinations']:return result('DO_NOT_SPLIT','R4.2.4')
  if e['listed_base']:return result('GENERALLY_RETAIN_BASE','R8.1')
  if e['separated_same_base']:return result('RECOMBINE_BASE_FRAGMENTS','R4.2.5')
  v=e.get('motivation_status')
  if v=='KNOWN_MATCH':return result('SPLIT_BY_MOTIVATION','R4.2.1')
  if v in ('ANALYSIS_NOT_POSSIBLE','KNOWN_CONFLICT'):return result('SPLIT_BY_FORM','R4.2.2')
  return result('CLARIFY')
 if kind=='group':
  keys=('position_only_stroke_change','documented_variant','simplified_traditional_correspondence','independent_and_variant_radical','motivation_analysis_not_possible','same_or_similar_shape')
  if not flags(e,keys):return result('CLARIFY')
  if e['position_only_stroke_change']:return result('DO_NOT_CREATE_NEW_COMPONENT','R5.5')
  match=[]
  for key,r in [('documented_variant','R5.1'),('simplified_traditional_correspondence','R5.2'),('independent_and_variant_radical','R5.3')]:
   if e[key]:match.append(r)
  if e['motivation_analysis_not_possible'] and e['same_or_similar_shape']:match.append('R5.4')
  return result('GROUP_CANDIDATE',*match) if match else result('NO_RULE_MATCH')
 if kind=='position':
  # §6.4.6 and §6.4.7 may overlap for semi-enclosure interior;
  # do not arbitrarily select a suffix if two source conditions match.
  layout=e.get('layout');pos=e.get('position');rep=e.get('representative')
  if not isinstance(rep,str) or not rep.strip() or not isinstance(layout,str) or not isinstance(pos,str):return result('CLARIFY')
  choices=[]
  def add(ok,suffix,r):
   if ok:choices.append((rep+suffix,r))
  add(layout in ('TOP_BOTTOM','TOP_MIDDLE_BOTTOM') and pos=='TOP','字头','R6.4.1')
  add(layout in ('TOP_BOTTOM','TOP_MIDDLE_BOTTOM') and pos=='BOTTOM','字底','R6.4.2')
  add(layout=='LEFT_RIGHT' and pos=='LEFT','字旁','R6.4.3')
  add(layout=='LEFT_RIGHT' and pos=='RIGHT','字边','R6.4.4')
  add(layout in ('ENCLOSURE','SEMI_ENCLOSURE') and pos=='OUTSIDE','字框','R6.4.5')
  add(layout in ('ENCLOSURE','SEMI_ENCLOSURE') and pos=='MIDDLE','字心','R6.4.6')
  add(layout in ('TOP_MIDDLE_BOTTOM','SEMI_ENCLOSURE') and pos=='MIDDLE','字腰','R6.4.7')
  for k,s in [('UPPER_LEFT','左角'),('UPPER_RIGHT','右角'),('LOWER_RIGHT','下角')]:add(pos==k,s,'R6.4.8')
  if not choices:return result('NO_RULE_MATCH')
  if len(choices)>1:return dict(result('CLARIFY',*[r for _,r in choices]),candidates=[n for n,_ in choices])
  return dict(result('NAME_CANDIDATE',choices[0][1]),name=choices[0][0])
 if kind=='teaching':
  if not flags(e,('structural_motivation_known','overlapping_character_component','marker_explanation_supported')):return result('CLARIFY')
  matches=[]
  if e['structural_motivation_known'] and e['overlapping_character_component']:matches.append('R8.2')
  if e['marker_explanation_supported']:matches.append('R8.3')
  return result('EXPLAIN_ONLY_KEEP_CANONICAL_BOUNDARY',*matches) if matches else result('NO_RULE_MATCH')
 return result('CLARIFY')
def main():
 p=argparse.ArgumentParser()
 for k in ('pdf','s4','semantics','graph','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();assert sha(a.pdf.read_bytes())==SOURCE and blob(a.s4.read_bytes())==S4
 d=json.loads(a.semantics.read_bytes());assert d['source_sha256']==SOURCE and d['parent_s4_blob']==S4
 for n,h in S4_FILES.items():assert sha((a.graph/n).read_bytes())==h,n
 terms=d['terms'];rules=d['rules'];refs=d['references']
 expected={'4.1',*[f'4.2.{i}' for i in range(1,6)],*[f'5.{i}' for i in range(1,6)],*[f'6.{k}.{i}' for k in (1,2,3) for i in (1,2)],*[f'6.4.{i}' for i in range(1,11)],*[f'7.{i}' for i in range(1,4)],*[f'7.4.{i}' for i in range(1,8)],*[f'8.{i}' for i in range(1,6)]}
 assert len(rules)==len(expected)==42 and {r['clause'] for r in rules}==expected
 assert len(terms)==10 and {r['clause'] for r in terms}=={f'3.{i}' for i in range(1,11)}
 assert len(refs)==5 and all(t['reference'] is None or t['reference'] in {r['id'] for r in refs} for t in terms)
 assert all(4<=page<=9 for r in terms+rules for page in r['pdf_pages'])
 components=rows(a.graph/'component-locators.jsonl');groups=rows(a.graph/'groups.jsonl');common=rows(a.graph/'common-memberships.jsonl');freq=rows(a.graph/'frequency.jsonl');stroke=rows(a.graph/'stroke-index.jsonl')
 assert len(components)==len(freq)==len(stroke)==514 and len(groups)==441 and len(common)==311
 cm={r['serial']:r for r in components};roles=[]
 for g in groups:
  serials=g['serials'];assert serials==sorted(serials) and all(cm[s]['group']==g['group'] for s in serials)
  for i,s in enumerate(serials):roles.append(dict(serial=s,group=g['group'],role='PRIMARY' if i==0 else 'VARIANT',primary_serial=serials[0],rule='R7.4.3' if i==0 else 'R7.4.4',qualification='DERIVED_FROM_S4_ORDER_CANDIDATE'))
 assert len(roles)==514 and sum(r['role']=='PRIMARY' for r in roles)==441
 # Actual scoped witnesses; source illustrative examples + project counterexamples.
 tests=[]
 def test(id,kind,inp,action,rule_ids=(),name=None):
  tests.append(dict(id=id,kind=kind,input=inp,expected_action=action,expected_rules=list(rule_ids),expected_name=name))
 split=dict(cross_overlap=False,all_noncharacter_parts=False,all_no_other_combinations=False,separated_same_base=False,listed_base=False,motivation_status='KNOWN_MATCH')
 for id,change,act,ids in [
 ('split_motivation',{},'SPLIT_BY_MOTIVATION',['R4.2.1']),
 ('split_form_unanalyzable',{'motivation_status':'ANALYSIS_NOT_POSSIBLE'},'SPLIT_BY_FORM',['R4.2.2']),
 ('split_form_conflict',{'motivation_status':'KNOWN_CONFLICT'},'SPLIT_BY_FORM',['R4.2.2']),
 ('split_unknown_is_not_form',{'motivation_status':'UNKNOWN'},'CLARIFY',[]),
 ('split_cross',{'cross_overlap':True},'DO_NOT_SPLIT',['R4.2.3']),
 ('split_all_noncharacter',{'all_noncharacter_parts':True},'DO_NOT_SPLIT',['R4.2.4']),
 ('split_no_other_combinations',{'all_no_other_combinations':True},'DO_NOT_SPLIT',['R4.2.4']),
 ('split_recombine',{'separated_same_base':True},'RECOMBINE_BASE_FRAGMENTS',['R4.2.5']),
 ('split_listed_base',{'listed_base':True},'GENERALLY_RETAIN_BASE',['R8.1']),
 ('split_missing',{'cross_overlap':None},'CLARIFY',[]),
 ('split_wrong_type',{'all_noncharacter_parts':'false'},'CLARIFY',[])]:
  test(id,'split',dict(split,**change),act,ids)
 group=dict(position_only_stroke_change=False,documented_variant=False,simplified_traditional_correspondence=False,independent_and_variant_radical=False,motivation_analysis_not_possible=False,same_or_similar_shape=False)
 for id,change,act,ids in [
 ('group_variant',{'documented_variant':True},'GROUP_CANDIDATE',['R5.1']),
 ('group_simplified',{'simplified_traditional_correspondence':True},'GROUP_CANDIDATE',['R5.2']),
 ('group_independent_variant',{'independent_and_variant_radical':True},'GROUP_CANDIDATE',['R5.3']),
 ('group_shape_and_unknown_motivation',{'motivation_analysis_not_possible':True,'same_or_similar_shape':True},'GROUP_CANDIDATE',['R5.4']),
 ('group_shape_alone',{'same_or_similar_shape':True},'NO_RULE_MATCH',[]),
 ('group_positional_stroke',{'position_only_stroke_change':True},'DO_NOT_CREATE_NEW_COMPONENT',['R5.5']),
 ('group_missing',{'documented_variant':None},'CLARIFY',[]),
 ('group_two_reasons',{'documented_variant':True,'simplified_traditional_correspondence':True},'GROUP_CANDIDATE',['R5.1','R5.2'])]:
  test(id,'group',dict(group,**change),act,ids)
 for i,(layout,pos,rep,name,rule) in enumerate([
 ('TOP_BOTTOM','TOP','青','青字头','R6.4.1'),('TOP_MIDDLE_BOTTOM','BOTTOM','弄','弄字底','R6.4.2'),
 ('LEFT_RIGHT','LEFT','段','段字旁','R6.4.3'),('LEFT_RIGHT','RIGHT','既','既字边','R6.4.4'),
 ('ENCLOSURE','OUTSIDE','围','围字框','R6.4.5'),('ENCLOSURE','MIDDLE','巡','巡字心','R6.4.6'),
 ('TOP_MIDDLE_BOTTOM','MIDDLE','寒','寒字腰','R6.4.7'),('LEFT_RIGHT','UPPER_LEFT','餐','餐左角','R6.4.8'),
 ('LEFT_RIGHT','UPPER_RIGHT','黎','黎右角','R6.4.8'),('LEFT_RIGHT','LOWER_RIGHT','临','临下角','R6.4.8')]):
  test('position_'+str(i),'position',dict(layout=layout,position=pos,representative=rep),'NAME_CANDIDATE',[rule],name)
 test('position_ambiguous','position',dict(layout='SEMI_ENCLOSURE',position='MIDDLE',representative='某'),'CLARIFY',['R6.4.6','R6.4.7'])
 test('position_uncovered','position',dict(layout='LEFT_MIDDLE_RIGHT',position='MIDDLE',representative='某'),'NO_RULE_MATCH')
 test('position_missing','position',dict(layout='LEFT_RIGHT',position='LEFT'),'CLARIFY')
 for id,x,act,ids in [
 ('teach_overlap',dict(structural_motivation_known=True,overlapping_character_component=True,marker_explanation_supported=False),'EXPLAIN_ONLY_KEEP_CANONICAL_BOUNDARY',['R8.2']),
 ('teach_marker',dict(structural_motivation_known=True,overlapping_character_component=False,marker_explanation_supported=True),'EXPLAIN_ONLY_KEEP_CANONICAL_BOUNDARY',['R8.3']),
 ('teach_no_motivation',dict(structural_motivation_known=False,overlapping_character_component=True,marker_explanation_supported=False),'NO_RULE_MATCH',[]),
 ('teach_missing',dict(overlapping_character_component=True),'CLARIFY',[])]:
  test(id,'teaching',x,act,ids)
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
 c.executescript('CREATE TABLE ref(id TEXT PRIMARY KEY,title TEXT);CREATE TABLE term(id TEXT PRIMARY KEY,reference TEXT REFERENCES ref(id),payload TEXT);CREATE TABLE rule(id TEXT PRIMARY KEY,clause TEXT UNIQUE,payload TEXT);CREATE TABLE component(serial INTEGER PRIMARY KEY,group_id INTEGER,name TEXT);CREATE TABLE role(serial INTEGER PRIMARY KEY REFERENCES component(serial),primary_serial INTEGER REFERENCES component(serial),role TEXT,rule TEXT REFERENCES rule(id));CREATE TABLE witness(id TEXT PRIMARY KEY,payload TEXT);')
 c.executemany('INSERT INTO ref VALUES(?,?)',[(r['id'],r['title']) for r in refs])
 c.executemany('INSERT INTO term VALUES(?,?,?)',[(r['id'],r['reference'],js(r)) for r in terms])
 c.executemany('INSERT INTO rule VALUES(?,?,?)',[(r['id'],r['clause'],js(r)) for r in rules])
 c.executemany('INSERT INTO component VALUES(?,?,?)',[(r['serial'],r['group'],r['name']) for r in components])
 c.executemany('INSERT INTO role VALUES(?,?,?,?)',[(r['serial'],r['primary_serial'],r['role'],r['rule']) for r in roles])
 c.executemany('INSERT INTO witness VALUES(?,?)',[(r['id'],js(r)) for r in tests]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',)
 c.execute('PRAGMA query_only=ON')
 assert c.execute("SELECT count(*) FROM role WHERE role='PRIMARY'").fetchone()==(441,)
 assert c.execute("SELECT count(*) FROM role WHERE role='VARIANT'").fetchone()==(73,)
 assert c.execute('SELECT serial,primary_serial FROM role WHERE serial IN (69,70,71,72) ORDER BY serial').fetchall()==[(69,69),(70,69),(71,69),(72,69)]
 assert c.execute("SELECT count(*) FROM term JOIN ref ON term.reference=ref.id").fetchone()==(9,)
 actual=[]
 for (s,) in c.execute('SELECT payload FROM witness ORDER BY id'):
  t=json.loads(s);r=decide(t['kind'],t['input'])
  assert r['action']==t['expected_action'] and r['rules']==t['expected_rules'] and r.get('name')==t['expected_name'],(t,r)
  for rule in r['rules']:assert c.execute('SELECT id FROM rule WHERE id=?',(rule,)).fetchone()==(rule,)
  actual.append(dict(t,actual=r,status='BUILDER_WITNESS_PASS'))
 c.close()
 a.out.mkdir(parents=True,exist_ok=True)
 files={}
 for n,rs in [('terms.jsonl',terms),('references.jsonl',refs),('rules.jsonl',rules),('component-roles.jsonl',roles),('rule-witnesses.jsonl',actual)]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/n).write_bytes(b);files[n]={'rows':len(rs),'sha256':sha(b)}
 receipt=dict(status='ACTUAL_S5_CLAUSE_GRAPH_AND_BOUNDED_RULE_WITNESSES',source_sha256=SOURCE,s4_blob=S4,semantic_input_sha256=sha(a.semantics.read_bytes()),terms=10,normative_references=5,leaf_clause_rules=42,source_reference_term_links=9,component_roles={'primary':441,'variant':73},witnesses=len(actual),witness_kinds=dict(collections.Counter(t['kind'] for t in actual)),action_counts=dict(collections.Counter(t['actual']['action'] for t in actual)),rules_exercised=sorted({r for t in actual for r in t['actual']['rules']}),files=files,sqlite={'fk':0,'integrity':'ok','query_only':True,'closed':True},limitations='Source paraphrases and project adapter only; actual synthetic evidence inputs, not automated glyph or etymology inference. Only bounded split/group/position/teaching subset executable. Full name selection, writing and speech, data ordering or teaching efficacy not tested as algorithms. Rules 6.4.6/7 overlap preserved. S4 candidate transcriptions retained; no independent professional acceptance or canonical promotion.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':main()
