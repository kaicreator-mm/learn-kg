#!/usr/bin/env python3
"""Compare pinned third-party five-class codes with GF0023 printed sequence rows."""
import argparse,collections,hashlib,json,pathlib,sqlite3
PINS={'gf':'2b5555908090e7fde5ed90299258fe99d3b3612be85e3dd72ae88df513719936','third_party_blob':'41c07f0d46e08d554ff389275f833c1b9db87645','hsk':'dc0356ae961dbaf89b7354c305dcdb3845857d37afc53f5bbbf2bd7838f31ac5'}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def js(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def main():
 p=argparse.ArgumentParser()
 for k in ('gf','third-party','hsk','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
 a=p.parse_args();b=a.gf.read_bytes();assert sha(b)==PINS['gf'];gf=[json.loads(s) for s in b.splitlines()]
 b=a.third_party.read_bytes();assert blob(b)==PINS['third_party_blob'];third={}; variants=[]
 for line in b.decode().splitlines():
  i,ch,cp,n,seq,gb,idx=line.split('\t')
  if len(ch)==2 and 0xE0100<=ord(ch[1])<=0xE01EF:
   assert cp==f'U+{ord(ch[0]):04X} {ord(ch[1]):05X}' and len(seq)==int(n) and set(seq)<=set('12345');variants.append(int(i));continue
  assert len(ch)==1 and int(cp[2:],16)==ord(ch) and len(seq)==int(n) and set(seq)<=set('12345') and ch not in third
  third[ch]=(int(i),seq)
 assert len(third)==29152 and len(variants)==15
 b=a.hsk.read_bytes();assert sha(b)==PINS['hsk'];read=set();write=set()
 for line in b.decode().splitlines():
  k,chars=line.split('\t');(read if k.startswith('read:') else write).update(chars)
 assert len(read)==1940 and len(write)==700
 records=[]
 for r in gf:
  ch=r['glyph'];other=third.get(ch);state='MISSING_THIRD_PARTY' if other is None else 'EXACT_AGREE' if r['sequence']==other[1] else 'COUNT_DIFFERENT' if len(r['sequence'])!=len(other[1]) else 'ORDER_DIFFERENT'
  records.append(dict(character=ch,standard_serial=r['serial'],standard_sequence=r['sequence'],pdf_page=r['pdf_page'],column=r['column'],row=r['row'],third_party_row=other[0] if other else None,third_party_sequence=other[1] if other else None,state=state,hsk_read=ch in read,hsk_write=ch in write,qualification='NUMERIC_SOURCE_COMPARISON_NOT_TRAJECTORY_OR_COMPONENT_EQUIVALENCE'))
 c=sqlite3.connect(':memory:');c.execute('CREATE TABLE comparison(glyph TEXT PRIMARY KEY,state TEXT,r INTEGER,w INTEGER)');c.executemany('INSERT INTO comparison VALUES(?,?,?,?)',[(r['character'],r['state'],r['hsk_read'],r['hsk_write']) for r in records]);c.commit();assert c.execute('PRAGMA integrity_check').fetchone()==('ok',);c.execute('PRAGMA query_only=ON')
 def counts(w):return dict(c.execute('SELECT state,count(*) FROM comparison '+w+' GROUP BY state'))
 allc=counts('');rc=counts('WHERE r=1');wc=counts('WHERE w=1');assert sum(allc.values())==8105 and sum(rc.values())==1940 and sum(wc.values())==700
 c.close();a.out.mkdir(parents=True,exist_ok=True);diff=[r for r in records if r['state']!='EXACT_AGREE'];diff.sort(key=lambda r:(not r['hsk_write'],not r['hsk_read'],r['standard_serial']))
 b=''.join(js(r)+'\n' for r in records).encode();(a.out/'comparison.jsonl').write_bytes(b);d=''.join(js(r)+'\n' for r in diff).encode();(a.out/'differences.jsonl').write_bytes(d)
 receipt=dict(status='ACTUAL_GF0023_THIRD_PARTY_CODE_COMPARISON',pins=PINS,excluded_variation_selector_rows=variants,all=allc,hsk_read=rc,hsk_write=wc,difference_count=len(diff),hsk_differences=[r for r in diff if r['hsk_read'] or r['hsk_write']],comparison_sha256=sha(b),differences_sha256=sha(d),sqlite=dict(integrity='ok',query_only=True,closed=True),limitations='Source equality compares five-class sequence only. Does not establish stroke path order, exact stroke shape or normative visual qualification; third-party may share source lineage. No automatic canonical promotion.')
 (a.out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(js(receipt))
if __name__=='__main__':main()
