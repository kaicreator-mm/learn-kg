#!/usr/bin/env python3
"""Scoped successor to S8A, preserving old evidence and excluding unresolved glyph."""
import argparse,hashlib,json,pathlib,sqlite3,collections
PINS={'component-view.jsonl':'e8d8bb40560176946cc59b59783035bc263fa3afd990698872dc3c67c56147d5','example-view.jsonl':'916d83663ae3d18badfdfe464ad5d1fbea22a830c051a12242dbb0da24caa679','memberships.tsv':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5'}
BLOBS={'b21e-r4b-gf0014-s6b3-first.txt':'f4272838d1690afaaf5c1fabb9ffdb96d668d9ae','b21e-r4b-gf0014-s6b3-tail.txt':'8a0d9ed45398319f6d50a510392a330290a90405','b21e-r4b-gf0014-s6b3-transcription-deltas.jsonl':'f54964e0f537525e7fb9bda46377adb0466e4426','b21e-gf0023-semantics.json':'094e83773e90a2418dc26db5d18b2c1f67ac1557'}
FIX={357:('肆套髭','肆套',19,25),375:('枉望琴疆','枉望琴噩',20,6),409:('辟莘劈','辟莘臂',21,3),451:('忧耽沈','忱耽沈',22,8),466:('雷霜蠕','需霜蠕',22,23),514:('左雄友贼','左雄爱贼',23,34)}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def parse(b):return [json.loads(x) for x in b.splitlines()]
def main():
 p=argparse.ArgumentParser()
 for k in ('sources','base-view','memberships','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();src={}
 for n,h in BLOBS.items():
  b=(a.sources/n).read_bytes();assert blob(b)==h,n;src[n]=b
 def view(n):
  b=(a.base_view/n).read_bytes();assert sha(b)==PINS[n],n;return parse(b)
 components=view('component-view.jsonl');old_edges=view('example-view.jsonl');assert len(components)==514 and len(old_edges)==1488
 rows=(src[next(iter(BLOBS))]+src['b21e-r4b-gf0014-s6b3-tail.txt']).decode().split();assert len(rows)==514
 old_delta=parse(src['b21e-r4b-gf0014-s6b3-transcription-deltas.jsonl']);assert len(old_delta)==211
 b=a.memberships.read_bytes();assert sha(b)==PINS['memberships.tsv'];mem=[]
 for line in b.decode().splitlines():
  k,chars=line.split('\t');mode,level=k.split(':')
  mem.extend((f'{k}:{i}',ch,mode,level) for i,ch in enumerate(chars,1))
 assert len(mem)==2640
 new=[];delta=[]
 for s,old in enumerate(rows,1):
  if s in FIX:
   prior,revised,page,row=FIX[s];assert old==prior
   removed=[x for x in prior if x not in revised];added=[x for x in revised if x not in prior]
   delta.append(dict(serial=s,pdf_page=page,table_row=row,prior=prior,successor_active_candidate=revised,removed=removed,added=added,held_glyph=removed[0] if s==357 else None,qualification='HOLD_EXACT_GLYPH' if s==357 else 'CORRECTED_CANDIDATE_PENDING_DELTA_ACCEPTANCE',review_comment=7404840677,prior_delta=next(x for x in old_delta if x['serial']==s)))
   for i,ch in enumerate(prior,1):
    if ch in revised:new.append(dict(next(x for x in old_edges if x['serial']==s and x['character']==ch)))
    elif s!=357:new.append(dict(serial=s,character=added[0],source_order=i,pdf_page=page,table_row=row,qualification='SOURCE_CANDIDATE_NOT_DECOMPOSITION',review_priority=True))
  else:new.extend(x for x in old_edges if x['serial']==s)
 assert len(new)==1487 and [x for x in new if x['serial'] not in FIX]==[x for x in old_edges if x['serial'] not in FIX]
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE comp(serial INTEGER PRIMARY KEY,payload TEXT);CREATE TABLE example(serial INTEGER REFERENCES comp(serial),glyph TEXT,ord INTEGER,PRIMARY KEY(serial,glyph),UNIQUE(serial,ord));CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);')
 c.executemany('INSERT INTO comp VALUES(?,?)',[(x['serial'],js(x)) for x in components]);c.executemany('INSERT INTO member VALUES(?,?,?,?)',mem)
 def load(rs):
  c.execute('DELETE FROM example');c.executemany('INSERT INTO example VALUES(?,?,?)',[(x['serial'],x['character'],x['source_order']) for x in rs]);c.commit()
 def links():
  return [dict(serial=s,character=g,membership_id=i,mode=m,level=l) for s,g,i,m,l in c.execute('SELECT e.serial,e.glyph,m.id,m.mode,m.level FROM example e JOIN member m ON e.glyph=m.glyph ORDER BY e.serial,e.ord,m.id')]
 load(old_edges);before=links();assert collections.Counter(x['mode'] for x in before)=={'read':925,'write':335}
 load(new);after=links();assert [x for x in before if x['serial'] not in FIX]==[x for x in after if x['serial'] not in FIX]
 for s,(_,revised,_,_) in FIX.items():assert ''.join(x[0] for x in c.execute('SELECT glyph FROM example WHERE serial=? ORDER BY ord',(s,)))==revised
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 assert c.execute("SELECT count(*) FROM example WHERE serial=514 AND glyph='爱'").fetchone()==(1,)
 assert c.execute("SELECT count(*) FROM example WHERE serial=514 AND glyph='友'").fetchone()==(0,)
 assert c.execute("SELECT count(*) FROM example WHERE serial=357 AND glyph='髭'").fetchone()==(0,)
 c.close()
 sem=json.loads(src['b21e-gf0023-semantics.json']);t=next(x for x in sem['terms'] if x['id']=='T3.5');t['representation_forms']=['跟随式','笔画式','序号式'];t['table_forms_clause_5_1']=['跟随式','序号式'];t['representation_boundary']='术语列出三种表示；表实际提供两种。数字只表示五类主笔形顺序，不替代精确形态或轨迹。'
 # Preserve baseline terms and all numeric tables, amend only the accepted P2 scope.
 a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('component-view.jsonl',components),('example-view.jsonl',new),('hsk-member-links.jsonl',after),('review-delta.jsonl',delta)]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 b=(json.dumps(sem,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();(a.out/'gf0023-semantics-successor.json').write_bytes(b);files['gf0023-semantics-successor.json']=dict(sha256=sha(b))
 oldset={js(x) for x in before};newset={js(x) for x in after}
 receipt=dict(status='ACTUAL_REVIEW_REMEDIATION_CANDIDATE',review_comment=7404840677,old_edges=1488,active_candidate_edges=len(new),corrected_rows=5,held_serial=357,held_glyph='髭',unaffected_edges=sum(x['serial'] not in FIX for x in new),old_member_links=dict(collections.Counter(x['mode'] for x in before)),new_member_links=dict(collections.Counter(x['mode'] for x in after)),member_links_added=[json.loads(x) for x in sorted(newset-oldset)],member_links_removed=[json.loads(x) for x in sorted(oldset-newset)],old_delta_rows=211,successor_delta_rows=len(delta),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Active examples remain source candidates; absence is not negative component evidence. Existing S7 example comparison/hypothesis rows for six serials superseded pending affected-source rebuild; all independent accepted non-example scopes unchanged.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
