"""Source-backed HSK lexical candidates. Keep CC-CEDICT identity separate from HSK source identity."""
import argparse,collections,gzip,hashlib,importlib.util,json,re,sqlite3,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent;D=H.parent;R=H.parents[2]
GZIP_PIN='aba81874375dfbb580537dc1e1f19604e90781e26baed33efd9dc5e331b1fe5a'
RAW_PIN='606fe9afe9d066a15b4d19e9f469d75d3be78ff45c87245f6ea21457d27f61d8'
VIEW_PIN='06d82c470a15316e24c6c35d09fc1682a211b21508dca8e8e550d67a5a967bae'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
# Compare pinyin orthography conservatively; preserve source text. For diacritic source,
# tone marks attached to letters are extracted in order; compare only letter+tone sequence
# after exact letter equality. No inferred segmentation, sandhi or missing tone.
TONES={'\u0304':'1','\u0301':'2','\u030c':'3','\u0300':'4'}
def source_reading(s):
 letters=[];tones=[]
 for ch in unicodedata.normalize('NFD',s.lower()):
  if ch in TONES:tones.append(TONES[ch])
  elif ch=='\u0308' and letters and letters[-1]=='u':letters[-1]='ü'
  elif ch in " -’'":continue
  elif 'a'<=ch<='z' or ch=='ü':letters.append(ch)
  else:return None
 if not letters or not tones:return None
 return ''.join(letters),''.join(tones)
def dict_reading(s):
 letters=[];tones=[]
 for syl in s.lower().split():
  m=re.fullmatch(r'([a-zü:]+)([1-5])',syl)
  if not m:return None
  letters.append(m[1].replace('u:','ü'));tones.append(m[2])
 return ''.join(letters),''.join(tones)
class LexicalCandidates:
 def __init__(self,stage,adapter,dictionary):
  p=D/'g03-hsk-source-consumption/source_view.py';need(sha(p.read_bytes())==VIEW_PIN,'VIEW_PIN')
  spec=importlib.util.spec_from_file_location('reviewed_source_view',p);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
  self.view=v.SourceView(stage,adapter);self.c=sqlite3.connect(':memory:');self.c.execute('PRAGMA foreign_keys=ON')
  try:self.build(dictionary)
  except BaseException:self.close();raise
 def close(self):
  self.c.close();self.view.close()
 def build(self,dictionary):
  b=dictionary.read_bytes();need(sha(b)==GZIP_PIN,'DICTIONARY_PIN');raw=gzip.decompress(b);need(sha(raw)==RAW_PIN,'DICTIONARY_RAW_PIN')
  lines=raw.decode('utf-8').splitlines();need('#! license=https://creativecommons.org/licenses/by-sa/4.0/' in lines and '#! date=2026-11-30T03:03:10Z' in lines,'LICENSE_VERSION')
  c=self.c;c.executescript("""
CREATE TABLE entry(id TEXT PRIMARY KEY,line INTEGER UNIQUE,traditional TEXT,simplified TEXT,reading TEXT,raw_line_sha TEXT);
CREATE TABLE gloss(entry TEXT REFERENCES entry(id),ordinal INTEGER,gloss_raw TEXT,PRIMARY KEY(entry,ordinal));
CREATE TABLE source_word(id TEXT PRIMARY KEY,surface TEXT,reading_raw TEXT,pos_raw TEXT);
CREATE TABLE candidate(source TEXT REFERENCES source_word(id),entry TEXT REFERENCES entry(id),reading_relation TEXT,PRIMARY KEY(source,entry));
CREATE INDEX source_surface ON source_word(surface);CREATE INDEX entry_simp ON entry(simplified);CREATE INDEX candidate_entry ON candidate(entry);
""")
  sources=self.view.c.execute('SELECT l.cid,l.surface,d.reading_raw,d.pos_raw FROM lex l JOIN lexical_display d USING(cid)').fetchall()
  index=collections.defaultdict(list)
  for cid,s,reading,pos in sources:index[s].append((cid,reading))
  c.executemany('INSERT INTO source_word VALUES(?,?,?,?)',sources)
  pat=re.compile(r'^(\S+) (\S+) \[([^\]]+)\] /(.*)/$');counts=collections.Counter()
  with c:
   for n,line in enumerate(lines,1):
    if not line or line.startswith('#'):continue
    m=pat.fullmatch(line);need(m is not None,'DICTIONARY_FORMAT');counts['parsed']+=1
    t,s,reading,gloss=m.groups();gs=gloss.split('/');counts['all_gloss_groups']+=len(gs)
    if s not in index:continue
    # Only exact simplified-form match, dictionary entries retain own versioned identity.
    eid='CEDICT.V1.'+str(n)+'.'+sha(line.encode())[:24]
    c.execute('INSERT INTO entry VALUES(?,?,?,?,?,?)',(eid,n,t,s,reading,sha(line.encode())))
    c.executemany('INSERT INTO gloss VALUES(?,?,?)',[(eid,i,g) for i,g in enumerate(gs,1)])
    d=dict_reading(reading)
    for cid,r in index[s]:
     a=source_reading(r)
     # Missing tone/segmentation/alternative forms not treated as a conflict or selected sense.
     relation='EXACT_LETTER_AND_EXPLICIT_TONE_SEQUENCE_CANDIDATE' if a and d and a==d else 'FORM_ONLY_READING_UNRESOLVED'
     c.execute('INSERT INTO candidate VALUES(?,?,?)',(cid,eid,relation))
   need(counts['parsed']==125497 and counts['all_gloss_groups']==199541,'DICTIONARY_COUNTS')
   need(not c.execute('PRAGMA foreign_key_check').fetchall(),'FK')
  c.execute('PRAGMA query_only=ON')
  self.dictionary_counts=dict(counts)
 def context(self,word):
  rows=self.c.execute("""SELECT s.id,e.id,e.traditional,e.simplified,e.reading,c.reading_relation,g.ordinal,g.gloss_raw
 FROM source_word s JOIN candidate c ON c.source=s.id JOIN entry e ON e.id=c.entry JOIN gloss g ON g.entry=e.id WHERE s.surface=? ORDER BY s.id,e.id,g.ordinal""",(word,)).fetchall()
  return dict(scope='DICTIONARY_CANDIDATES_NOT_HSK_QUALIFICATION',source_reference=self.view.word_context(word),dictionary_candidates=rows,selected_sense=None,official_membership='UNKNOWN_HOLD',dictionary_license='CC-BY-SA-4.0',source_rights='HOLD_NO_PUBLICATION_OR_REDISTRIBUTION')
 def summary(self):
  c=self.c;num=lambda q:c.execute(q).fetchone()[0]
  result=dict(status='ACTUAL_BULK_LEXICAL_REFERENCE_CANDIDATE_MAPPING',dictionary_sha256=GZIP_PIN,dictionary_raw_sha256=RAW_PIN,dictionary_version='2026-11-30T03:03:10Z',dictionary_license='CC-BY-SA-4.0',dictionary_total=self.dictionary_counts,source_rows=num('SELECT COUNT(*) FROM source_word'),matched_source_rows=num('SELECT COUNT(DISTINCT source) FROM candidate'),matched_distinct_forms=num('SELECT COUNT(DISTINCT s.surface) FROM source_word s JOIN candidate c ON c.source=s.id'),matched_dictionary_entries=num('SELECT COUNT(*) FROM entry'),dictionary_gloss_groups=num('SELECT COUNT(*) FROM gloss'),candidate_links=num('SELECT COUNT(*) FROM candidate'),explicit_reading_candidate_links=num("SELECT COUNT(*) FROM candidate WHERE reading_relation='EXACT_LETTER_AND_EXPLICIT_TONE_SEQUENCE_CANDIDATE'"),source_rows_with_explicit_reading_candidate=num("SELECT COUNT(DISTINCT source) FROM candidate WHERE reading_relation='EXACT_LETTER_AND_EXPLICIT_TONE_SEQUENCE_CANDIDATE'"),multiple_entry_source_rows=num('SELECT COUNT(*) FROM (SELECT source FROM candidate GROUP BY source HAVING COUNT(*)>1)'),no_selected_senses=True,rights='SEPARATE_DICTIONARY_CC_BY_SA_AND_HSK_SOURCE_HOLD',official_membership='UNKNOWN_HOLD',persistent_sqlite=False)
  result['unmatched_source_rows']=result['source_rows']-result['matched_source_rows']
  result['form_only_source_rows']=result['matched_source_rows']-result['source_rows_with_explicit_reading_candidate']
  lesson=json.loads((D/'g03-hsk-core-text-loop/lesson.json').read_text())
  contexts=[self.context(x['word']) for x in lesson['lexicon']]
  result['lesson_contexts']=len(contexts);result['lesson_contexts_with_dictionary_candidates']=sum(bool(x['dictionary_candidates']) for x in contexts)
  need(not self.context('__NO_SUCH_HSK_SOURCE_WORD__')['dictionary_candidates'],'ABSENT')
  need(all(db.execute('PRAGMA query_only').fetchone()==(1,) and not any(r[2] for r in db.execute('PRAGMA database_list')) for db in [c,self.view.c]),'MEMORY')
  need(result['source_rows']==11000,'SOURCE_COUNT')
  return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--dictionary',type=Path,required=True);a=p.parse_args()
 m=LexicalCandidates(a.stage,a.adapter,a.dictionary)
 try:out=m.summary()
 finally:m.close()
 out['connections_closed']=True
 (H/'lexical-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
