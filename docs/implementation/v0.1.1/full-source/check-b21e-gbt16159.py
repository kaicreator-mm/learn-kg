#!/usr/bin/env python3
import hashlib,json,pathlib,sqlite3,sys
p=pathlib.Path(sys.argv[1]);d=json.loads(p.read_bytes())
r=d['rules'];c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON')
c.executescript('CREATE TABLE rule(clause TEXT PRIMARY KEY, category TEXT NOT NULL, payload TEXT NOT NULL);CREATE TABLE rel(a TEXT REFERENCES rule(clause),b TEXT REFERENCES rule(clause),kind TEXT,PRIMARY KEY(a,b,kind));')
c.executemany('INSERT INTO rule VALUES(?,?,?)',[(x['clause'],x['category'],json.dumps(x,ensure_ascii=False,sort_keys=True)) for x in r])
c.executemany('INSERT INTO rel VALUES(?,?,?)',d['related_rules']);c.commit()
assert c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not c.execute('PRAGMA foreign_key_check').fetchall()
c.execute('PRAGMA query_only=ON')
assert c.execute('SELECT count(*) FROM rule WHERE category="tone"').fetchone()==(5,)
assert c.execute('SELECT count(*) FROM rule WHERE clause LIKE "7.%"').fetchone()==(3,)
assert len(r)==len({x['id'] for x in r}) and all(4<=min(x['pdf_pages'])<=max(x['pdf_pages'])<=14 for x in r)
w={x:json.loads(c.execute('SELECT payload FROM rule WHERE clause=?',(x,)).fetchone()[0])['statement'] for x in ['5.1','6.1.2.1','6.1.2.2','6.5.2','7.1','7.3']}
c.close();print(json.dumps(dict(status='SOURCE_RULE_SQLITE_CANDIDATE',rules=len(r),terms=len(d['terms']),references=len(d['references']),relations=len(d['related_rules']),source_json_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),witnesses=w,sqlite='integrity ok; fk0; query_only; closed',canonical_promotion=False),ensure_ascii=False,sort_keys=True))
