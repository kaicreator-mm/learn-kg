#!/usr/bin/env python3
"""S7: source observations linked by exact glyph token; never normative component assertions."""
import argparse, hashlib, json, pathlib, sqlite3, zipfile, collections

def sha(b):return hashlib.sha256(b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('r2','cells','symbols','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();assert sha(a.r2.read_bytes())=='2635d469357a3aba4c007525205a280cad51508cd5eb7c810b62bc7fb2f64e23';assert sha(a.cells.read_bytes())=='710fd54f21fa255f27ff857988e372ac323cbbb968f4e0e12f00d3e086ddf4c9'
 syms=a.symbols.read_text().strip();assert len(syms)==514 and len(syms.replace('-',''))==308
 cells=[json.loads(x) for x in a.cells.read_bytes().splitlines()];assert [x['serial'] for x in cells]==list(range(1,515))
 with zipfile.ZipFile(a.r2) as z:
  def read(n):return [json.loads(x) for x in z.read('graph/'+n+'.jsonl').splitlines()]
  mem,obs,occ=map(read,['memberships','observations','occurrences'])
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript('CREATE TABLE comp(serial INTEGER PRIMARY KEY,token TEXT);CREATE TABLE member(id TEXT PRIMARY KEY,glyph TEXT,mode TEXT,level TEXT);CREATE TABLE obs(id TEXT PRIMARY KEY,glyph TEXT,source TEXT,status TEXT);CREATE TABLE occ(id TEXT PRIMARY KEY,obs TEXT REFERENCES obs(id),path TEXT,token TEXT);CREATE TABLE example(serial INTEGER REFERENCES comp(serial),glyph TEXT,priority INTEGER,PRIMARY KEY(serial,glyph));')
 c.executemany('INSERT INTO comp VALUES(?,?)',[(i,t if t!='-' else None) for i,t in enumerate(syms,1)])
 c.executemany('INSERT INTO member VALUES(?,?,?,?)',[(m['id'],m['character'],m['mode'],str(m['level'])) for m in mem]);c.executemany('INSERT INTO obs VALUES(?,?,?,?)',[(o['id'],o['character'],o['source'],o['status']) for o in obs]);c.executemany('INSERT INTO occ VALUES(?,?,?,?)',[(o['id'],o['observation'],o['path'],o['token']) for o in occ if o['kind']=='GLYPH'])
 c.executemany('INSERT INTO example VALUES(?,?,?)',[(r['serial'],ch,int(r['priority_review'])) for r in cells for ch in r['visual_candidate']]);c.commit()
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[] and c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 # Leaf matches across the whole 1940-character HSK source graph, including non-example characters.
 links=[dict(serial=s,token=t,character=g,source=src,observation=o,occurrence=i,path=path,match_kind='TERMINAL_SELF' if path=='/' else 'LEAF_TOKEN',qualification='NAME_TOKEN_OBSERVATION_NOT_NORMATIVE') for s,t,g,src,o,i,path in c.execute('SELECT comp.serial,comp.token,obs.glyph,obs.source,obs.id,occ.id,occ.path FROM comp JOIN occ ON comp.token=occ.token JOIN obs ON occ.obs=obs.id ORDER BY comp.serial,obs.glyph,obs.source,obs.id,occ.path')]
 by_obs=collections.defaultdict(list)
 for l in links:by_obs[l['serial'],l['observation']].append(l['occurrence'])
 evidence=[]
 for s,g,q,t,o,src,status in c.execute('SELECT e.serial,e.glyph,e.priority,comp.token,obs.id,obs.source,obs.status FROM example e JOIN comp USING(serial) JOIN obs ON e.glyph=obs.glyph ORDER BY e.serial,e.glyph,obs.source,obs.id'):
  hits=by_obs[s,o];state='NO_NAME_TOKEN' if t is None else 'MATCH_OBSERVED' if hits else 'NOT_COMPARABLE' if status=='RAW_UNPARSED' else 'NO_EXACT_TOKEN_OBSERVED'
  evidence.append(dict(serial=s,character=g,priority_review=bool(q),token=t,observation=o,source=src,observation_status=status,match_state=state,occurrences=hits,qualification='SOURCE_COMPARISON_ONLY'))
 # Missing token in a source is not a contradiction. No matching by shape, no flattening across source alternatives.
 assert len({(r['serial'],r['observation']) for r in evidence})==len(evidence)
 assert all(r['occurrences'] for r in evidence if r['match_state']=='MATCH_OBSERVED')
 assert all(r['path']!='/' or r['match_kind']=='TERMINAL_SELF' for r in links)
 assert any(r['serial']==471 and r['character']=='明' and r['match_state']=='NO_NAME_TOKEN' for r in evidence)
 assert any(r['token']=='青' for r in links)==('青' in syms)
 # Non-common/multi-label glyphs: collect same literal token on two or more distinct printed HSK example characters, per source.
 proposals=[]
 for s,src,token,n in c.execute('SELECT e.serial,obs.source,occ.token,count(DISTINCT e.glyph) FROM example e JOIN comp USING(serial) JOIN obs ON e.glyph=obs.glyph JOIN occ ON occ.obs=obs.id WHERE comp.token IS NULL AND occ.path!=\'/\' GROUP BY e.serial,obs.source,occ.token HAVING count(DISTINCT e.glyph)>=2 ORDER BY e.serial,obs.source,occ.token'):
  examples=[r[0] for r in c.execute('SELECT DISTINCT e.glyph FROM example e JOIN obs ON e.glyph=obs.glyph JOIN occ ON occ.obs=obs.id WHERE e.serial=? AND obs.source=? AND occ.token=? AND occ.path!=\'/\' ORDER BY e.glyph',(s,src,token))];assert len(examples)==n
  proposals.append(dict(serial=s,source=src,token=token,examples=examples,support=n,qualification='SHARED_LITERAL_TOKEN_REVIEW_HYPOTHESIS_ONLY'))
 c.close();a.out.mkdir(parents=True,exist_ok=True);files={}
 for n,rs in [('hsk-token-observations.jsonl',links),('example-observation-comparisons.jsonl',evidence),('unresolved-token-hypotheses.jsonl',proposals)]:
  b=''.join(js(r)+'\n' for r in rs).encode();(a.out/n).write_bytes(b);files[n]=dict(rows=len(rs),sha256=sha(b))
 receipt=dict(status='ACTUAL_S7_SOURCE_OBSERVATION_LINKS',symbols_sha256=sha(a.symbols.read_bytes()),cells_sha256=sha(a.cells.read_bytes()),mapped_name_candidates=308,unmapped=206,whole_hsk_token_matches=len(links),distinct_hsk_characters=len({r['character'] for r in links}),mapped_serials_with_match=len({r['serial'] for r in links}),example_observation_states=dict(collections.Counter(r['match_state'] for r in evidence)),hypotheses=len(proposals),hypothesis_serials=len({r['serial'] for r in proposals}),files=files,sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),canonical_promotion=False,limitations='Name-derived token matches only; shared tokens are review hypotheses, not glyph identity, decomposition, or normative facts. Raw unparsed or missing token is not a negative judgment. S6 visual candidates and independent qualification remain pending.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
