"""Small standard-library mechanical preflight. Not a knowledge or qualification validator."""
import argparse, hashlib, json, pathlib, re
P=pathlib.Path
def need(ok,message):
 if not ok: raise ValueError(message)
def digest(s):return isinstance(s,str) and bool(re.fullmatch(r'[0-9a-f]{64}',s))
def unique(rows,field):
 ids=[r[field] for r in rows];need(all(isinstance(i,str) and i for i in ids) and len(set(ids))==len(ids),f'DUPLICATE_OR_EMPTY_{field}');return set(ids)
def check(s,root=None):
 need(bool(s['slice_id'] and s['goal'] and s['parent']['revision']) and digest(s['parent']['sha256']),'PARENT_OR_GOAL')
 sources=unique(s['sources'],'id');targets=unique(s['targets'],'id');records=unique(s['records'],'id')
 need(sources and targets and records and s['evidence'] and s['method_patterns'],'EMPTY_SLICE')
 for r in s['sources']:need(digest(r['sha256']) and bool(r['locator']),'SOURCE_PIN_OR_LOCATION')
 for r in s['records']:
  need(r['source_id'] in sources and r['target_id'] in targets,'RECORD_ENDPOINT')
  need(bool(r['scope']) and r['status'] in ('CANDIDATE','HOLD','ACCEPTED_SCOPED'),'SCOPE_OR_STATUS')
 unique(s['relations'],'id')
 for r in s['relations']:need(r['from'] in records and r['to'] in records and bool(r['type'] and r['scope']),'RELATION_ENDPOINT_OR_SCOPE')
 unique(s['exercises'],'id')
 for r in s['exercises']:need(r['target_id'] in targets and bool(r['input'] and r['output'] and r['evaluation']),'EXERCISE_CONTRACT')
 for c in s['coverage']:
  need(bool(c['name']) and isinstance(c['covered'],int) and isinstance(c['denominator'],int) and 0<=c['covered']<=c['denominator'],'COVERAGE')
 for e in s['evidence']:
  need(digest(e['sha256']) and e['path'] and e['kind'],'EVIDENCE')
  if root is not None:
   p=(P(root)/e['path']).resolve();need(p.is_relative_to(P(root).resolve()) and p.is_file(),'EVIDENCE_PATH')
   need(hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],'EVIDENCE_DIGEST')
 need(s['qualification']['professional'] in ('NOT_PERFORMED','HOLD','ACCEPTED_SCOPED') and s['qualification']['learner_effect'] in ('NOT_PERFORMED','HOLD','OBSERVED_SCOPED') and s['qualification']['public_release'] in ('HOLD','AUTHORIZED_SCOPED'),'QUALIFICATION')
 return {'status':'PASS_MECHANICAL_PREFLIGHT','records':len(records),'targets':len(targets),'relations':len(s['relations']),'exercises':len(s['exercises']),'evidence':len(s['evidence']),'boundary':'No semantic, independent professional, learner-effect or release qualification conferred.'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('slice',type=P);p.add_argument('--evidence-root',type=P);a=p.parse_args()
 print(json.dumps(check(json.loads(a.slice.read_text()),a.evidence_root),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
