"""Two-stage practice presentation, not an automatic scoring or access-control system."""
import argparse,collections,hashlib,json,pathlib,sys
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='7005dfe5846c228946d90c170083a69e756c91fdbd0d4d7b32332f2f6e5b792f'
def load():
 p=HERE/'r5-l4-vocab-practice.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
 d=json.loads(p.read_text());rows={r['member_id']:r for r in d['records']};assert len(rows)==297
 return d,rows
def view(r,stage):
 out={'practice_id':r['id'],'stage':stage,'qualification':'NONE'}
 if stage=='recall':
  out.update(prompt=r['prompt'],instruction='尝试填入合适的词语；可能存在不止一种合理表达。')
 elif stage=='contrast':
  out.update(target=r['target'],contrast=r['contrast'],prompt='说明两个表达的区别，并给出适合当前词义的语境。')
 elif stage=='review':
  out.update(target=r['target'],contrast=r['contrast'],reference_distinction=r['reference_distinction'],scoring=r['scoring'],instruction='分别人工复核目标词回忆和语义区别；不自动判错或认定掌握。')
 else:raise ValueError(stage)
 return out
def selftest():
 d,rows=load();counts=collections.Counter(r['location_status'] for r in rows.values())
 assert counts=={'MISSING_DIRECT_LOCATION':280,'RECOVERED_DIRECT_CANDIDATE':16,'BASELINE_TEXTBOOK':1}
 for r in rows.values():
  a,b,c=[view(r,k) for k in ('recall','contrast','review')]
  assert r['target'] not in a['prompt'] and a['prompt'].count('____')==1
  assert not set(a)&{'target','contrast','reference_distinction','form','sense_id'}
  assert 'reference_distinction' not in b and c['reference_distinction']==r['reference_distinction']
  assert c['target']==b['target']==r['target'] and c['scoring']
  assert r['qualification']=='NONE'
 assert len(d['remaining_member_ids'])==280 and set(d['remaining_member_ids'])=={i for i,r in rows.items() if r['location_status']=='MISSING_DIRECT_LOCATION'}
 return {'status':'PASS_TWO_STAGE_PRACTICE_PRESENTATION','members':297,'recall_views':297,'contrast_views':297,'review_views':297,'prompt_repairs':3,'missing_location_members':280,'real_learner_attempts':0,'qualification':'NONE','limits':'Display separation only; manual evaluation and independent professional review remain separate.'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','summary','list','practice']);p.add_argument('--id');p.add_argument('--stage',choices=['recall','contrast','review'],default='recall');p.add_argument('--missing-only',action='store_true');a=p.parse_args()
 d,rows=load()
 if a.command=='selftest':out=selftest()
 elif a.command=='summary':out=d['counts']
 elif a.command=='list':out=[{'member_id':i,'location_status':r['location_status'],'practice_id':r['id']} for i,r in rows.items() if not a.missing_only or r['location_status']=='MISSING_DIRECT_LOCATION']
 else:out=view(rows[a.id],a.stage)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
