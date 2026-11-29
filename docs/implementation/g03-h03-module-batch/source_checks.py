"""Exact dictionary/corpus snapshot and finite source/method checks.
Not a lexical acceptability oracle or a learner assessment."""
import sys,json,hashlib,gzip,re,collections,sqlite3
from fractions import Fraction
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];D=H.parent
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dig(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def main():
 src,ud=map(Path,sys.argv[1:3]);assert sha(src)=='62acf9c12741c663265943b055ce5268de5417dbd06b63f9e91508ccf88ef27d'
 design=load(H/'design.json')
 words={w for z in design for w in z['words']}
 entries=collections.defaultdict(list);meta={};total=0
 for n,line in enumerate(gzip.open(src,'rt',encoding='utf8'),1):
  l=line.rstrip('\r\n')
  if l.startswith('#!'):
   k,v=l[3:].split('=',1);meta[k]=v
  if l.startswith('#') or not l:continue
  m=re.fullmatch(r'(\S+) (\S+) \[(.*?)\] /(.*)/',l);assert m,n
  tr,si,py,gloss=m.groups();total+=1
  if si in words:entries[si].append((n,tr,py,gloss,hashlib.sha256(l.encode()).hexdigest()))
 assert total==int(meta['entries'])==125492 and meta['date']=='2026-11-29T02:31:55Z'
 assert words-set(entries)=={'喝水'}
 pins=load(D/'g03-r01-h04-corpus/results.json')['source']['files']
 for p,h in pins.items():assert sha(ud/p)==h
 corpus=dict(source='UD_Chinese-GSDSimp',tag='r2.16',commit='9b1fc1d388b8f4ac7cf12a704995618571454b80',files=pins,genre='wiki',selection='ALL_PUBLISHED_TRAIN_DEV_TEST_NOT_PROBABILITY_SAMPLE',annotation='BASIC_DEPENDENCY_INTEGER_TOKENS_ONLY',collection_time='UNKNOWN',sample_frame='UNKNOWN',annotation_license='CC BY-SA 4.0',underlying_text_rights='HOLD',population_inference='NOT_AUTHORIZED')
 c=sqlite3.connect(':memory:');c.executescript('CREATE TABLE token(s TEXT,i INTEGER,word TEXT,head INTEGER,rel TEXT,PRIMARY KEY(s,i));')
 count=collections.Counter();sent_count=collections.Counter();sentences=set();adj=0;obj=collections.Counter()
 for p in sorted(x for x in pins if x.endswith('.conllu')):
  for b in (ud/p).read_text().strip().split('\n\n'):
   sid=next(l.split(' = ',1)[1] for l in b.splitlines() if l.startswith('# sent_id = '));assert sid not in sentences;sentences.add(sid)
   rows=[l.split('\t') for l in b.splitlines() if l and not l.startswith('#') and l.split('\t')[0].isdigit()]
   by={r[0]:r for r in rows}
   c.executemany('INSERT INTO token VALUES(?,?,?,?,?)',[(sid,int(r[0]),r[1],int(r[6]),r[7]) for r in rows])
   count.update(r[1] for r in rows);sent_count.update(set(r[1] for r in rows))
   adj+=sum(a[1]=='召开' and z[1]=='会议' for a,z in zip(rows,rows[1:]))
   obj.update(r[1] for r in rows if r[6] in by and by[r[6]][1]=='召开' and r[7]=='obj')
 c.commit();N=sum(count.values());assert N==123291 and len(sentences)==4997
 assert c.execute('SELECT COUNT(*),COUNT(DISTINCT s) FROM token').fetchone()==(N,4997)
 c.execute('PRAGMA query_only=ON')
 cases=[]
 def check(id,x,y,fixture_input=None):
  assert canon(x)==canon(y),(id,x,y);cases.append(dict(id=id,actual=x,author_expected=y,passed=True,fixture_input=fixture_input))
 facts={}
 for word in sorted(words):
  q=c.execute('SELECT COUNT(*),COUNT(DISTINCT s) FROM token WHERE word=?',(word,)).fetchone()
  check('corpus.count.'+word,list(q),[count[word],sent_count[word]])
  facts[word]=dict(token_count=q[0],sentence_count=q[1],ppm=str(Fraction(q[0]*1000000,N)),dictionary_entries=[dict(line=n,traditional=tr,reading=py,row_sha256=h) for n,tr,py,gloss,h in entries[word]],dictionary_status='ENTRY_FOUND' if entries[word] else 'NO_EXACT_ENTRY_NOT_UNGRAMMATICAL')
 # Check particular dictionary fields, not all authored grammatical analyses.
 anchors=[('作者','author'),('读者','reader'),('科学家','scientist'),('老虎','tiger'),('老师','teacher'),('吃饭','to make a living'),('行','commercial firm'),('行','to walk'),('苹果','American tech company'),('花','to spend'),('花','flower'),('美化','to make more beautiful'),('看看','pretty soon'),('看一看','to have a look'),('研究','to research'),('研究','research'),('锁','a lock'),('锁','to lock'),('马上','on horseback'),('立刻','immediately'),('立即','immediately'),('高','high'),('低','low'),('水果','fruit'),('苹果','apple'),('猫','cat'),('动物','animal'),('头','head'),('权利','entitlement'),('权力','authority'),('召开','conference or meeting'),('一举两得','two birds with one stone'),('画蛇添足','superfluous'),('四面楚歌','isolated'),('咖啡','loanword'),('沙发','Internet slang'),('派对','loanword'),('您','courteous'),('爸爸','(coll.)'),('去世','to die'),('死亡','death'),('银行','bank'),('行走','to walk'),('花费','time or money')]
 evidence=[]
 for word,anchor in anchors:
  hits=[(n,h) for n,tr,py,g,h in entries[word] if anchor in g]
  check('dictionary.anchor.'+str(len(evidence)),bool(hits),True)
  evidence.append(dict(word=word,anchor_sha256=hashlib.sha256(anchor.encode()).hexdigest(),rows=[dict(line=n,row_sha256=h) for n,h in hits]))
 def readings(word):return sorted({e[2] for e in entries[word]})
 check('reading.quan',readings('权利'),readings('权力'));check('reading.quan.exact',readings('权利'),['quan2 li4'])
 check('reading.mai',[readings('买'),readings('卖')],[['mai3'],['mai4']])
 check('reading.xing',readings('行'),['hang2','heng2','xing2'])
 check('reading.mai.no_tone',re.sub('[1-5]','',readings('买')[0]),re.sub('[1-5]','',readings('卖')[0]))
 query=c.execute("SELECT COUNT(*) FROM token a JOIN token b ON a.s=b.s AND b.i=a.i+1 WHERE a.word='召开' AND b.word='会议'").fetchone()[0]
 check('collocation.adjacent',query,adj)
 query=dict(c.execute("SELECT b.word,COUNT(*) FROM token a JOIN token b ON a.s=b.s AND b.head=a.i WHERE a.word='召开' AND b.rel='obj' GROUP BY b.word"))
 check('collocation.object',query,dict(obj))
 # Actual four view executions for corpus frequency and metadata only.
 # Exact provenance pins prevent mixed denominators, versions or corpus identities.
 def freq(x):
  if type(x)is not dict or set(x)!={'source','version','unit','word','n','N'}:return 'HOLD'
  if (x['source'],x['version'],x['unit'])!=('UD_Chinese-GSDSimp','r2.16','INTEGER_TOKEN') or x['word'] not in facts:return 'HOLD'
  if type(x['n'])is not int or type(x['N'])is not int or x['N']!=N or x['n']!=facts[x['word']]['token_count']:return 'HOLD'
  return dict(rate=str(Fraction(x['n'],x['N'])),ppm=str(Fraction(x['n']*1000000,x['N'])),unit=x['unit'],time='UNKNOWN',sense_frequency='NOT_ESTABLISHED')
 def query_word(w):return dict(source='UD_Chinese-GSDSimp',version='r2.16',unit='INTEGER_TOKEN',word=w,n=count[w],N=N)
 x=query_word('研究')
 check('H03.06.01.FORWARD',freq(x),dict(rate=str(Fraction(count['研究'],123291)),ppm=str(Fraction(count['研究']*1000000,123291)),unit='INTEGER_TOKEN',time='UNKNOWN',sense_frequency='NOT_ESTABLISHED'),x)
 # reverse returns all matched selected forms, not unique word identity
 target=facts['研究']['token_count']
 reverse=[w for w in sorted(words) if c.execute('SELECT COUNT(*) FROM token WHERE word=?',(w,)).fetchone()[0]==target]
 check('H03.06.01.REVERSE',reverse,sorted(w for w in words if count[w]==target),dict(source='UD_Chinese-GSDSimp',version='r2.16',unit='INTEGER_TOKEN',count=target,selected_forms=sorted(words)))
 check('H03.06.01.INTERVENTION',freq(query_word('计划'))['ppm'],str(Fraction(count['计划']*1000000,123291)),query_word('计划'))
 check('H03.06.01.COUNTEREXAMPLE',freq(dict(x,N=4997)),'HOLD',dict(x,N=4997))
 for field,v in [('source','OTHER'),('version','r2.17'),('unit','SENTENCE'),('n',True),('N',True),('n',x['n']+1),('word','UNKNOWN')]:
  check('frequency.reject.'+field+str(v),freq(dict(x,**{field:v})),'HOLD')
 def admit(x,request):
  if type(x)is not dict or canon(x)!=canon(corpus):return 'HOLD_METADATA'
  if request=='FIXED_CORPUS_DESCRIPTION':return dict(scope='FIXED_CORPUS_ONLY',sampling='NOT_PROBABILITY_SAMPLE',time='UNKNOWN',rights='HOLD')
  if request=='PUBLISH_RAW':return 'HOLD_RIGHTS'
  if request in ('POPULATION_FREQUENCY','SPEECH_ACCEPTABILITY'):return 'HOLD_EXTRAPOLATION'
  return 'HOLD_PURPOSE'
 check('H03.06.02.FORWARD',admit(corpus,'FIXED_CORPUS_DESCRIPTION'),dict(scope='FIXED_CORPUS_ONLY',sampling='NOT_PROBABILITY_SAMPLE',time='UNKNOWN',rights='HOLD'),dict(metadata=corpus,request='FIXED_CORPUS_DESCRIPTION'))
 # Reverse: find the exact eligible recorded metadata identity for requested
 # fixed scope; not a population inference or invented corpus search.
 constraints=dict(genre='wiki',selection='ALL_PUBLISHED_TRAIN_DEV_TEST_NOT_PROBABILITY_SAMPLE',annotation='BASIC_DEPENDENCY_INTEGER_TOKENS_ONLY')
 candidates=[corpus,dict(corpus,tag='UNVERIFIED',genre='spoken')]
 def reverse_metadata(constraints,candidates):
  return [dict(source=z['source'],tag=z['tag'],commit=z['commit']) for z in candidates if all(z.get(k)==v for k,v in constraints.items()) and admit(z,'FIXED_CORPUS_DESCRIPTION')!='HOLD_METADATA']
 check('H03.06.02.REVERSE',reverse_metadata(constraints,candidates),[dict(source=corpus['source'],tag='r2.16',commit=corpus['commit'])],dict(constraints=constraints,candidates=candidates))
 check('metadata.wrong_genre',admit(dict(corpus,genre='spoken'),'FIXED_CORPUS_DESCRIPTION'),'HOLD_METADATA')
 check('H03.06.02.INTERVENTION',admit(corpus,'PUBLISH_RAW'),'HOLD_RIGHTS',dict(metadata=corpus,request='PUBLISH_RAW'))
 check('H03.06.02.COUNTEREXAMPLE',admit(corpus,'SPEECH_ACCEPTABILITY'),'HOLD_EXTRAPOLATION',dict(metadata=corpus,request='SPEECH_ACCEPTABILITY'))
 for k,v in [('tag','r2.17'),('sample_frame','GENERAL_POPULATION'),('annotation_license','PUBLIC_DOMAIN'),('underlying_text_rights','AUTHORIZED'),('collection_time','2026')]:
  check('metadata.reject.'+k,admit(dict(corpus,**{k:v}),'FIXED_CORPUS_DESCRIPTION'),'HOLD_METADATA')
 check('metadata.population',admit(corpus,'POPULATION_FREQUENCY'),'HOLD_EXTRAPOLATION')
 c.close()
 save(H/'source-results.json',dict(status='AUTHOR_SOURCE_AND_FINITE_METHOD_CHECKS',dictionary=dict(url='https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz',sha256=sha(src),metadata=meta,rights='CC BY-SA 4.0; attribution and release obligations pending; no raw gloss collection published'),corpus=corpus,counts=dict(sentences=4997,tokens=N),facts=facts,anchors=evidence,collocation=dict(adjacent=adj,obj=dict(obj)),cases=cases,proposed_full_RQ=['H03.06.01.RQ01','H03.06.02.RQ01'],full_RQ_independent_pass=0))
 print('SOURCE_CHECKS',len(cases),'WORDS',len(words),'ANCHORS',len(evidence),'DICT',total,'CORPUS',N)
if __name__=='__main__':main()
