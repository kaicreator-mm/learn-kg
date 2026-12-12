"""Read-only textbook context and practice, separating existing Sense and scoped Claim."""
import argparse,hashlib,json,pathlib
P=pathlib.Path;HERE=P(__file__).resolve().parent
PIN='a11870a58a75c267ce9e3ec1709452a9837e6c234d45ebb30a039e63d16311de'
def load():
 p=HERE/'r5-l4-lesson08-context.json'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==PIN
 d=json.loads(p.read_text());rows=d['records']
 by={r['member_id']:r for r in rows};assert len(by)==8
 return by
def view(r,facilitator=False):
 if facilitator:return r
 # Practice prompt and answer-independent material only.
 return {'member_id':r['member_id'],'form':r['form'],'practice':{k:v for k,v in r['practice'].items() if k!='reference'}}
def selftest():
 rows=load()
 assert sum(r['knowledge_kind']=='Sense' for r in rows.values())==7
 assert sum(r['knowledge_kind']=='Claim' for r in rows.values())==1
 for mid,r in rows.items():
  assert r['qualification']==r['practice']['qualification']=='NONE'
  assert 'reference' not in view(r)['practice'] and view(r,True)['practice']['reference']
  assert r['source']['observation']=='IMPLEMENTER_DIRECT_VISUAL_BODY_TEXT'
  assert r['practice']['material_origin']=='PROJECT_AUTHORED'
  assert (r['decision']=='MATCH_EXISTING_SENSE')==(r['knowledge_kind']=='Sense')
  assert r['source']['anchor'] and r['negative_boundary']
 return {'status':'PASS_CONTEXT_PRACTICE_QUERY','members':8,'existing_sense_witnesses':7,'existing_context_claim_corroborated':1,'practice_items':8,'learner_facilitator_projections':8,'qualification':'NONE','actual_learner_attempts':0}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['selftest','list','member','practice']);p.add_argument('--id');p.add_argument('--facilitator',action='store_true');a=p.parse_args()
 if a.command=='selftest':out=selftest()
 else:
  d=load()
  if a.command=='list':out=[{'member_id':r['member_id'],'form':r['form'],'decision':r['decision']} for r in d.values()]
  elif a.command=='member':
   r=d[a.id];out={k:v for k,v in r.items() if k!='practice'}
  else:out=view(d[a.id],a.facilitator)
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
