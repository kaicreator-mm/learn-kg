#!/usr/bin/env python3
"""Consume the 1958 scheme and linked 2012 orthography source rules."""
import argparse,hashlib,json,pathlib,sqlite3,unicodedata
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
PINS={'pdf':'446d853c7183b79324e8ab07abff5a1f22e0baea79e977787aff2c32c445beb4','orthography':'d333a4cf37978400bc09545dd2befde9259aeb9ad27413c9c33fad45a535baf5'}
def main():
 p=argparse.ArgumentParser()
 for n in ('pdf','source','orthography','out'):p.add_argument('--'+n,type=pathlib.Path,required=True)
 a=p.parse_args()
 for n,h in PINS.items():assert sha(getattr(a,n).read_bytes())==h,n
 d=json.loads(a.source.read_bytes());o=json.loads(a.orthography.read_bytes());assert d['source']['sha256']==PINS['pdf']
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE letter(form TEXT PRIMARY KEY,payload TEXT);CREATE TABLE initial(form TEXT PRIMARY KEY,payload TEXT);CREATE TABLE final(form TEXT PRIMARY KEY,payload TEXT);CREATE TABLE tone(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE rule(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE orthography(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE zero_form(final TEXT PRIMARY KEY REFERENCES final(form),spelling TEXT UNIQUE,payload TEXT);CREATE TABLE witness(initial TEXT REFERENCES initial(form),final TEXT REFERENCES final(form),spelling TEXT UNIQUE,rule TEXT REFERENCES rule(id),payload TEXT,PRIMARY KEY(initial,final));CREATE TABLE cross(scheme TEXT REFERENCES rule(id),orthography TEXT REFERENCES orthography(id),kind TEXT,PRIMARY KEY(scheme,orthography,kind));')
 for table,key,rs in [('letter','upper',d['letters']),('initial','form',d['initials']),('final','form',d['finals']),('tone','id',d['tones']),('rule','id',d['rules']),('orthography','id',o['rules'])]:c.executemany('INSERT INTO '+table+' VALUES(?,?)',[(x[key],js(x)) for x in rs])
 c.executemany('INSERT INTO zero_form VALUES(?,?,?)',[(x['final'],x['spelling'],js(x)) for x in d['zero_initial_forms']]);c.executemany('INSERT INTO witness VALUES(?,?,?,?,?)',[(x['initial'],x['final'],x['spelling'],x['rule'],js(x)) for x in d['source_syllable_witnesses']]);c.executemany('INSERT INTO cross VALUES(?,?,?)',[(x['scheme'],x['orthography'],x['kind']) for x in d['cross_source']]);c.commit()
 counts={t:c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['letter','initial','final','tone','rule','orthography','zero_form','witness','cross']}
 assert counts=={'letter':26,'initial':21,'final':35,'tone':5,'rule':15,'orthography':64,'zero_form':23,'witness':15,'cross':3},counts
 assert c.execute('SELECT count(*) FROM initial WHERE form IN ("y","w")').fetchone()==(0,)
 assert c.execute('SELECT count(*) FROM final WHERE form IN ("er","ê")').fetchone()==(0,)
 assert c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall();c.execute('PRAGMA query_only=ON')
 witnesses={}
 for f in ('i','iou','uen','ün','iong','ü'):
  witnesses['zero:'+f]=c.execute('SELECT spelling FROM zero_form WHERE final=?',(f,)).fetchone()[0]
 for initial,final in [('j','ü'),('n','ü'),('l','ü'),('n','iou'),('g','uei'),('l','uen'),('zh','i')]:
  witnesses[initial+':'+final]=c.execute('SELECT spelling FROM witness WHERE initial=? AND final=?',(initial,final)).fetchone()[0]
 assert witnesses=={'zero:i':'yi','zero:iou':'you','zero:uen':'wen','zero:ün':'yun','zero:iong':'yong','zero:ü':'yu','j:ü':'ju','n:ü':'nü','l:ü':'lü','n:iou':'niu','g:uei':'gui','l:uen':'lun','zh:i':'zhi'}
 for x in d['tones']:assert unicodedata.normalize('NFC','ma'+x['mark'])==x['example']
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('letters',d['letters']),('initials',d['initials']),('finals',d['finals']),('tones',d['tones']),('rules',d['rules']),('zero-initial-forms',d['zero_initial_forms']),('source-syllable-witnesses',d['source_syllable_witnesses']),('additional-finals',d['additional_finals']),('cross-source',d['cross_source'])]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/(n+'.jsonl')).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_PINYIN1958_SOURCE_GRAPH',pins=PINS,source_sha256=sha(a.source.read_bytes()),counts=counts,additional_finals=2,witnesses=witnesses,files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Source table and attested spelling examples, not an exhaustive legal syllable inventory or HSK reading mapping; letter names and source transcriptions require professional qualification.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
