"""HSK source-reference view over the exact reviewed HSK01 stage and DB03 adapter.
All user source content stays on the authorised host; no official membership or semantic promotion.
"""
import argparse, collections, hashlib, json, re, sqlite3
from pathlib import Path
H=Path(__file__).resolve().parent; R=H.parents[2]
STAGE_PIN='33bb0a4254af6c40ff19bcd8cdc0aa045a844bcb6afa82ac18e4438575a8c668'
ADAPTER_PIN='0c8f69deaae06766f685eec40ed14978a2db06451821ca4d1bc2e26dee60aff2'
COUNTS={'LexicalRecord':11000,'CharacterMembership':4288,'HanCharacter':3088,'SourceBlock':94,'AbilityRecord':9,'TaxonomyTopic':823,'LevelBand':11,'SourceRecord':3,'SyllabusVersion':1}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(x):return sha(canon(x))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def read(p,pin):
 b=p.read_bytes();need(sha(b)==pin,'PIN_MISMATCH:'+p.name);return b
def load(p,pin):return json.loads(read(p,pin))
def values(r):
 out={}
 for iri,terms in r['properties'].items():
  k=iri.rsplit(':',1)[-1];need(k not in out,'DUPLICATE_FIELD')
  need(len(terms)==1,'NON_SINGLETON_FIXED_SOURCE_FIELD');out[k]=terms[0]['value']
 return out
class SourceView:
 def __init__(self,stage,adapter):
  self.c=sqlite3.connect(':memory:');self.c.execute('PRAGMA foreign_keys=ON')
  try:self.build(stage,adapter)
  except BaseException:self.close();raise
 def close(self):self.c.close()
 def build(self,stage,adapter):
  c=self.c;s=load(stage/'manifest.json',STAGE_PIN);a=load(adapter/'adapter-manifest.json',ADAPTER_PIN)
  need(s['counts']==COUNTS and a['stage_manifest_sha256']==STAGE_PIN,'STAGE_IDENTITY')
  need(s['rights_scope']['publication']=='NOT_AUTHORIZED' and s['rights_scope']['rights']=='HOLD_NO_PUBLICATION_OR_REDISTRIBUTION','RIGHTS')
  c.executescript("""
CREATE TABLE node(cid TEXT PRIMARY KEY, graph TEXT NOT NULL, sid TEXT NOT NULL, kind TEXT NOT NULL, stage_digest TEXT NOT NULL, source_row INTEGER NOT NULL, line_digest TEXT NOT NULL, raw_fields TEXT NOT NULL, locator TEXT, UNIQUE(graph,sid,kind));
CREATE TABLE edge(origin TEXT NOT NULL,role TEXT NOT NULL,target TEXT NOT NULL,PRIMARY KEY(origin,role),FOREIGN KEY(origin) REFERENCES node(cid),FOREIGN KEY(target) REFERENCES node(cid));
CREATE TABLE lex(cid TEXT PRIMARY KEY REFERENCES node(cid),surface TEXT NOT NULL,reading_pos_raw TEXT NOT NULL,level_raw TEXT NOT NULL);
CREATE TABLE lexical_display(cid TEXT PRIMARY KEY REFERENCES lex(cid),reading_raw TEXT NOT NULL,separator TEXT NOT NULL,pos_raw TEXT,parse_status TEXT NOT NULL);
CREATE TABLE glyph_occurrence(lex_id TEXT NOT NULL REFERENCES lex(cid),position INTEGER NOT NULL,glyph_id TEXT NOT NULL REFERENCES glyph(cid),PRIMARY KEY(lex_id,position));
CREATE TABLE glyph(cid TEXT PRIMARY KEY REFERENCES node(cid),surface TEXT NOT NULL,codepoint TEXT NOT NULL);
CREATE TABLE member(cid TEXT PRIMARY KEY REFERENCES node(cid),glyph_id TEXT NOT NULL REFERENCES glyph(cid),mode TEXT NOT NULL,band TEXT NOT NULL REFERENCES node(cid));
CREATE TABLE block(cid TEXT PRIMARY KEY REFERENCES node(cid),section TEXT NOT NULL,band TEXT NOT NULL REFERENCES node(cid),raw_text TEXT NOT NULL);
CREATE TABLE ability(cid TEXT PRIMARY KEY REFERENCES node(cid),band TEXT NOT NULL REFERENCES node(cid),raw_text TEXT NOT NULL);
CREATE TABLE adapter(cid TEXT PRIMARY KEY REFERENCES node(cid),state TEXT NOT NULL,canonical_ref TEXT,record_sha256 TEXT);
CREATE INDEX lex_surface ON lex(surface); CREATE INDEX lex_level ON lex(level_raw); CREATE INDEX glyph_surface ON glyph(surface); CREATE INDEX member_glyph ON member(glyph_id,mode); CREATE INDEX block_section ON block(section,band); CREATE INDEX edge_target ON edge(target,role);
""")
  ids={};pending=[];rows=[];counts=collections.Counter()
  with c:
   for name,meta in s['private_outputs'].items():
    raw=read(stage/name,meta['sha256']);need(len(raw)==meta['bytes'],'FILE_SIZE')
    n=0
    for line in raw.splitlines():
     x=json.loads(line);p=x['provenance'];r=x['raw_rdf'];v=x['candidate'];cid=v['candidate_id'];kind=r['kind'];f=values(r)
     need(x['rights_scope']==s['rights_scope'] and v['candidate_status']=='HOLD' and v['normalized_knowledge_id'] is None and v['semantic_qualification']=='NOT_RUN','SOURCE_SCOPE')
     key=(r['graph'],r['stable_id'],kind);need(key not in ids,'DUPLICATE_SOURCE');ids[key]=cid
     c.execute('INSERT INTO node VALUES(?,?,?,?,?,?,?,?,?)',(cid,*key,dig(x),p['row_number_one_based'],p['raw_line_sha256'],canon(f).decode(),canon(v['source_locator']).decode()))
     for role,t in v['typed_links'].items():pending.append((cid,role,(t['graph'],t['source_entity_id'],t['source_rdf_kind'])))
     rows.append((cid,kind,f,v.get('codepoint')));n+=1;counts[kind]+=1
    need(n==meta['rows'],'ROW_COUNT')
   need(dict(counts)==COUNTS,'KIND_COUNTS')
   c.executemany('INSERT INTO edge VALUES(?,?,?)',[(cid,role,ids[k]) for cid,role,k in pending])
   need(len(pending)==51269,'EDGE_COUNT')
   byedge={(cid,role):ids[k] for cid,role,k in pending}
   for cid,kind,f,cp in rows:
    if kind=='LexicalRecord':c.execute('INSERT INTO lex VALUES(?,?,?,?)',(cid,f['headwordRaw'],f['readingPosRaw'],f['levelRaw']))
    elif kind=='HanCharacter':c.execute('INSERT INTO glyph VALUES(?,?,?)',(cid,f['glyph'],cp))
   # A reversible display split of the existing source strings; not normalized pronunciation/POS or senses.
   glyph_ids={surface:cid for cid,surface in c.execute('SELECT cid,surface FROM glyph')}
   for cid,surface,raw in c.execute('SELECT cid,surface,reading_pos_raw FROM lex').fetchall():
    m=re.fullmatch(r'(.*?)(\s+)([\u4e00-\u9fff（].*)',raw)
    if m:
     reading,sep,pos=m.groups();status='SOURCE_DISPLAY_SPLIT_ONLY'
    else:reading,sep,pos,status=raw,'',None,'NO_EXPLICIT_POS_SUFFIX_OR_UNPARSED'
    need(reading+sep+(pos or '')==raw,'READING_POS_ROUNDTRIP')
    c.execute('INSERT INTO lexical_display VALUES(?,?,?,?,?)',(cid,reading,sep,pos,status))
    for i,ch in enumerate(surface):
     if ch in glyph_ids:c.execute('INSERT INTO glyph_occurrence VALUES(?,?,?)',(cid,i,glyph_ids[ch]))
   for cid,kind,f,_ in rows:
    if kind=='CharacterMembership':c.execute('INSERT INTO member VALUES(?,?,?,?)',(cid,byedge[cid,'character'],f['mode'],byedge[cid,'levelBand']))
    elif kind=='SourceBlock':c.execute('INSERT INTO block VALUES(?,?,?,?)',(cid,f['blockKind'],byedge[cid,'levelBand'],f['rawText']))
    elif kind=='AbilityRecord':c.execute('INSERT INTO ability VALUES(?,?,?)',(cid,byedge[cid,'levelBand'],f['rawText']))
   # Reuse exact adapter mapping, not a new canonical projection.
   for name,h in a['pins'].items():read(adapter/name,h)
   bindings=load(adapter/'bindings.json',a['pins']['bindings.json']);deferred=load(adapter/'deferred.json',a['pins']['deferred.json'])
   def check_ref(ref):
    cid=ref['stage_candidate_id'];t=c.execute('SELECT graph,sid,kind,stage_digest,source_row,line_digest FROM node WHERE cid=?',(cid,)).fetchone()
    need(t==(ref['graph'],ref['source_entity_id'],ref['source_rdf_kind'],ref['stage_record_sha256'],ref['source_row'],ref['source_line_sha256']),'ADAPTER_SOURCE_TUPLE')
    return cid
   for z in bindings.values():c.execute('INSERT INTO adapter VALUES(?,?,?,?)',(check_ref(z['source_ref']),'CANONICAL_HOLD',canon(z['canonical_ref']).decode(),z['record_sha256']))
   for z in deferred:c.execute('INSERT INTO adapter VALUES(?,?,?,?)',(check_ref(z['source_ref']),'DEFERRED',None,None))
   need(c.execute('SELECT COUNT(*) FROM adapter').fetchone()==(19317,),'ADAPTER_PARTITION')
   need(not c.execute('PRAGMA foreign_key_check').fetchall(),'FOREIGN_KEY')
  c.execute('PRAGMA query_only=ON')
  need(c.execute('PRAGMA query_only').fetchone()==(1,) and not any(r[2] for r in c.execute('PRAGMA database_list')),'MEMORY')
 def lookup(self,kind,query):
  # exact raw strings; no normalization, no same-form conflation.
  sql={
   'word':'SELECT n.cid,l.surface,l.reading_pos_raw,l.level_raw,n.locator,a.state,a.canonical_ref,d.reading_raw,d.separator,d.pos_raw,d.parse_status FROM lex l JOIN node n USING(cid) JOIN adapter a USING(cid) JOIN lexical_display d USING(cid) WHERE l.surface=? ORDER BY n.cid',
   'character':'SELECT g.cid,g.surface,g.codepoint,m.cid,m.mode,m.band,a.state FROM glyph g LEFT JOIN member m ON m.glyph_id=g.cid JOIN adapter a ON a.cid=g.cid WHERE g.surface=? ORDER BY m.cid',
   'level':'SELECT l.cid,l.surface,l.reading_pos_raw,l.level_raw,a.state FROM lex l JOIN adapter a USING(cid) WHERE l.level_raw=? ORDER BY l.cid',
   'section':'SELECT b.cid,b.section,b.band,n.locator,b.raw_text,a.state FROM block b JOIN node n USING(cid) JOIN adapter a USING(cid) WHERE b.section=? ORDER BY b.cid',
   'ability':'SELECT b.cid,b.band,b.raw_text,a.state FROM ability b JOIN adapter a USING(cid) WHERE b.band=? ORDER BY b.cid'}
  need(kind in sql,'UNSUPPORTED_QUERY')
  return self.c.execute(sql[kind],(query,)).fetchall()
 def word_context(self,word):
  # The local application can consume exact source references with literal glyph identities, not an inferred segmentation.
  out=[]
  for r in self.lookup('word',word):
   cid=r[0];edges=self.c.execute('SELECT e.role,n.cid,n.kind FROM edge e JOIN node n ON n.cid=e.target WHERE e.origin=? ORDER BY e.role',(cid,)).fetchall()
   occurrences=self.c.execute('SELECT o.position,g.cid,g.surface,g.codepoint FROM glyph_occurrence o JOIN glyph g ON g.cid=o.glyph_id WHERE o.lex_id=? ORDER BY o.position',(cid,)).fetchall()
   out.append(dict(source_candidate_id=cid,source_record=r,source_edges=edges,literal_glyph_occurrences=occurrences,scope='SOURCE_REFERENCE_ONLY',meaning='UNKNOWN',official_membership='UNKNOWN_HOLD',rights='HOLD_NO_PUBLICATION_OR_REDISTRIBUTION'))
  return out
 def summary(self,lesson):
  c=self.c
  groups=lambda sql:dict(c.execute(sql))
  vocab=[x['word'] for x in lesson['lexicon']]
  char=list(dict.fromkeys(ch for x in lesson['lexicon'] for ch in x['characters']))
  v=[self.lookup('word',w) for w in vocab];contexts=[self.word_context(w) for w in vocab];need(sum(map(len,contexts))==sum(map(len,v)),'CONTEXT_COUNT');g=[self.lookup('character',ch) for ch in char]
  # Actual complete browse of each distinct raw level and section, preserving duplicate source rows.
  labels=groups('SELECT level_raw,COUNT(*) FROM lex GROUP BY level_raw')
  sec=groups('SELECT section,COUNT(*) FROM block GROUP BY section')
  need(sum(len(self.lookup('level',x)) for x in labels)==11000,'LEVEL_QUERY_COVERAGE')
  need(sum(len(self.lookup('section',x)) for x in sec)==94,'SECTION_QUERY_COVERAGE')
  ability_bands=groups('SELECT band,COUNT(*) FROM ability GROUP BY band')
  need(sum(len(self.lookup('ability',x)) for x in ability_bands)==9,'ABILITY_QUERY_COVERAGE')
  need(not self.lookup('word','__NO_SUCH_HSK_SOURCE_WORD__'),'ABSENT_QUERY')
  # Exact literal candidate links for reviewed lesson, not semantic equivalence.
  candidate_ids=[r[0] for rr in v for r in rr]
  need(len(candidate_ids)==len(set(candidate_ids)),'DUPLICATE_QUERY_HIT')
  # Safe aggregate only: no source literal, source/canonical ID, raw path, or private source digest beyond accepted manifest pins.
  return dict(status='ACTUAL_HSK_SOURCE_REFERENCE_VIEW_ONLY',stage_manifest_sha256=STAGE_PIN,adapter_manifest_sha256=ADAPTER_PIN,records=groups('SELECT kind,COUNT(*) FROM node GROUP BY kind'),edges=c.execute('SELECT COUNT(*) FROM edge').fetchone()[0],adapter_states=groups('SELECT state,COUNT(*) FROM adapter GROUP BY state'),reading_pos_display=groups('SELECT parse_status,COUNT(*) FROM lexical_display GROUP BY parse_status'),literal_glyph_occurrences=c.execute('SELECT COUNT(*) FROM glyph_occurrence').fetchone()[0],lexical_rows_with_literal_glyph=c.execute('SELECT COUNT(DISTINCT lex_id) FROM glyph_occurrence').fetchone()[0],lesson_context_rows=sum(map(len,contexts)),raw_level_groups=len(labels),level_query_rows=sum(labels.values()),section_groups=len(sec),section_query_rows=sum(sec.values()),ability_query_rows=sum(ability_bands.values()),lesson_literal_word_queries=len(v),lesson_word_queries_with_hits=sum(bool(x) for x in v),lesson_word_hit_rows=sum(map(len,v)),lesson_character_queries=len(g),lesson_character_queries_with_hits=sum(bool(x) for x in g),lesson_character_member_rows=sum(len([r for r in x if r[3] is not None]) for x in g),distinct_lexical_surfaces=c.execute('SELECT COUNT(DISTINCT surface) FROM lex').fetchone()[0],lexical_surfaces_with_multiple_rows=c.execute('SELECT COUNT(*) FROM (SELECT surface FROM lex GROUP BY surface HAVING COUNT(*)>1)').fetchone()[0],query_only=True,persistent_sqlite=False,standard_authority='UNKNOWN_HOLD',rights='HOLD_NO_PUBLICATION_OR_REDISTRIBUTION',normalized_semantics='NOT_GRANTED',lesson_membership='LITERAL_SOURCE_CANDIDATES_ONLY',source_text_exported=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 lesson_path=R/'docs/implementation/g03-hsk-core-text-loop/lesson.json';lesson=load(lesson_path,'757f946b70897957917a21a1338abf7cd21d2988ff48143c25119f9f0c5ef76d')
 v=SourceView(args.stage,args.adapter)
 try:result=v.summary(lesson)
 finally:v.close()
 try:v.c.execute('SELECT 1')
 except sqlite3.ProgrammingError:result['connection_closed']=True
 else:raise ValueError('NOT_CLOSED')
 args.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('HSK source view',sum(result['records'].values()),'records',result['edges'],'edges; adapter',result['adapter_states'],'lesson literal hits',result['lesson_word_queries_with_hits'],result['lesson_character_queries_with_hits'])
if __name__=='__main__':main()
