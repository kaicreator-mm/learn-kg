#!/usr/bin/env python3
"""Regenerate S7 observations for reviewed rows only, from exact R2 archive."""
import argparse, collections, hashlib, json, pathlib, zipfile, sqlite3
FIX={357:('肆套髭','肆套',None),375:('枉望琴疆','枉望琴噩','王'),409:('辟莘劈','辟莘臂','辛'),451:('忧耽沈','忱耽沈',None),466:('雷霜蠕','需霜蠕','雨'),514:('左雄友贼','左雄爱贼',None)}
R2='2635d469357a3aba4c007525205a280cad51508cd5eb7c810b62bc7fb2f64e23'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--r2',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();assert sha(a.r2.read_bytes())==R2
 with zipfile.ZipFile(a.r2) as z:
  def read(n):return [json.loads(x) for x in z.read('graph/'+n+'.jsonl').splitlines()]
  obs,occ=map(read,['observations','occurrences'])
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE obs(id TEXT PRIMARY KEY,glyph TEXT,source TEXT,status TEXT);CREATE TABLE occ(id TEXT PRIMARY KEY,obs TEXT REFERENCES obs(id),path TEXT,token TEXT);CREATE TABLE comp(serial INTEGER PRIMARY KEY,token TEXT);CREATE TABLE example(serial INTEGER REFERENCES comp(serial),glyph TEXT,PRIMARY KEY(serial,glyph));')
 c.executemany('INSERT INTO obs VALUES(?,?,?,?)',[(o['id'],o['character'],o['source'],o['status']) for o in obs]);c.executemany('INSERT INTO occ VALUES(?,?,?,?)',[(o['id'],o['observation'],o['path'],o['token']) for o in occ if o['kind']=='GLYPH']);c.executemany('INSERT INTO comp VALUES(?,?)',[(s,t) for s,(_,_,t) in FIX.items()]);c.commit()
 def project(i):
  c.execute('DELETE FROM example');c.executemany('INSERT INTO example VALUES(?,?)',[(s,ch) for s,r in FIX.items() for ch in r[i]]);c.commit();e=[];h=[]
  for s,g,t,o,src,status in c.execute('SELECT e.serial,e.glyph,comp.token,obs.id,obs.source,obs.status FROM example e JOIN comp USING(serial) JOIN obs ON e.glyph=obs.glyph ORDER BY e.serial,e.glyph,obs.source,obs.id'):
   hits=[x[0] for x in c.execute('SELECT id FROM occ WHERE obs=? AND token=? ORDER BY path',(o,t))] if t is not None else []
   state='NO_NAME_TOKEN' if t is None else 'MATCH_OBSERVED' if hits else 'NOT_COMPARABLE' if status=='RAW_UNPARSED' else 'NO_EXACT_TOKEN_OBSERVED'
   e.append(dict(serial=s,character=g,priority_review=True,token=t,observation=o,source=src,observation_status=status,match_state=state,occurrences=hits,qualification='SOURCE_COMPARISON_ONLY'))
  for s,src,token,n in c.execute("SELECT e.serial,obs.source,occ.token,count(DISTINCT e.glyph) FROM example e JOIN comp USING(serial) JOIN obs ON e.glyph=obs.glyph JOIN occ ON occ.obs=obs.id WHERE comp.token IS NULL AND occ.path!='/' GROUP BY e.serial,obs.source,occ.token HAVING count(DISTINCT e.glyph)>=2 ORDER BY e.serial,obs.source,occ.token"):
   ex=[x[0] for x in c.execute("SELECT DISTINCT e.glyph FROM example e JOIN obs ON e.glyph=obs.glyph JOIN occ ON occ.obs=obs.id WHERE e.serial=? AND obs.source=? AND occ.token=? AND occ.path!='/' ORDER BY e.glyph",(s,src,token))];assert len(ex)==n
   h.append(dict(serial=s,source=src,token=token,examples=ex,support=n,qualification='SHARED_LITERAL_TOKEN_REVIEW_HYPOTHESIS_ONLY'))
  return e,h
 old,oldh=project(0);new,newh=project(1);assert not c.execute('PRAGMA foreign_key_check').fetchall() and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON');c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('old-affected-comparisons.jsonl',old),('successor-affected-comparisons.jsonl',new),('old-affected-hypotheses.jsonl',oldh),('successor-affected-hypotheses.jsonl',newh)]:
  b=''.join(js(x)+'\n' for x in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 states=lambda r:dict(collections.Counter(x['match_state'] for x in r));receipt=dict(status='ACTUAL_S7_AFFECTED_SOURCE_REBUILD',source_sha256=R2,review_comment=7404840677,serials=sorted(FIX),whole_hsk_token_matches_unchanged=4343,old_affected_states=states(old),new_affected_states=states(new),old_affected_hypotheses=len(oldh),new_affected_hypotheses=len(newh),successor_total_comparisons=2880-len(old)+len(new),successor_total_hypotheses=187-len(oldh)+len(newh),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Replace affected serials only; previous non-affected S7 rows inherited, not rebuilt. Source observation and hypotheses only; no normative decomposition assertion.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
