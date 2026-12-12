"""Read-only coverage view for the exact 1000-member source-location baseline."""
import argparse,hashlib,json,pathlib,collections
P=pathlib.Path;HERE=P(__file__).resolve().parent
def read(p):return json.loads(P(p).read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def load(root):
 root=P(root)
 d=read(HERE/'r5-l4-gap-witness04.json')
 assert sha(HERE/'r5-l4-gap-witness04.json')=='97bc8e8bd0385d9071beccf30efcc44e77ab3aac492b32f351e002f5efd224d8'
 base=root/'c4-output/r4-c4-candidate-route-index.json'
 assert sha(base)==d['source_pins']['c4-output/r4-c4-candidate-route-index.json']
 rows={r['member_id']:dict(r,location_status='BASELINE_TEXTBOOK' if r['source']=='TEXTBOOK' else 'MISSING_DIRECT_LOCATION',observations=[]) for r in read(base)['members']}
 for n in ('r4-c4-gap-witness-recovery01.json','r4-c4-gap-witness-recovery02.json','r4-c4-gap-witness-recovery03.json'):
  p=root/n;assert sha(p)==d['source_pins'][n]
  for r in read(p)['records']:
   row=rows[r['member_id']];row['observations'].append(r)
   if r.get('disposition')=='DIRECT_ALIGNED':
    assert row['location_status']=='MISSING_DIRECT_LOCATION';row['location_status']='RECOVERED_DIRECT_CANDIDATE'
 for r in d['records']:
  row=rows[r['member_id']];assert row['location_status']=='MISSING_DIRECT_LOCATION';row['observations'].append(r)
  if r['decision']=='DIRECT_ALIGNED':row['location_status']='RECOVERED_DIRECT_CANDIDATE'
 missing={i for i,r in rows.items() if r['location_status']=='MISSING_DIRECT_LOCATION'}
 assert missing==set(d['remaining_member_ids'])
 return rows
def selftest(root):
 rows=load(root);c=collections.Counter(r['location_status'] for r in rows.values())
 assert c=={'BASELINE_TEXTBOOK':704,'RECOVERED_DIRECT_CANDIDATE':14,'MISSING_DIRECT_LOCATION':282}
 assert len(rows)==1000
 for r in read(HERE/'r5-l4-gap-witness04.json')['records']:
  x=rows[r['member_id']]
  assert x['historical_sense_id']==r['knowledge_id'] and x['observations'][-1]==r
  assert (x['location_status']=='RECOVERED_DIRECT_CANDIDATE')==(r['decision']=='DIRECT_ALIGNED')
 return {'status':'PASS_SOURCE_GAP_QUERY','members':len(rows),'counts':dict(c),'new_witness_queries':5,'qualification':'NONE'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=P);p.add_argument('command',choices=['selftest','summary','remaining','member']);p.add_argument('--id');a=p.parse_args()
 if a.command in ('selftest','summary'):out=selftest(a.root)
 else:
  rows=load(a.root)
  if a.command=='member':out=rows[a.id]
  else:out=[{'member_id':i,'ordinal':r['ordinal'],'historical_sense_id':r['historical_sense_id'],'observation_count':len(r['observations'])} for i,r in rows.items() if r['location_status']=='MISSING_DIRECT_LOCATION']
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
