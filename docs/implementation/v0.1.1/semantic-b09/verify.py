"""Independent structural/source/ref verification for B09 owner-research sidecars."""
import collections,hashlib,json,pathlib
D=pathlib.Path(__file__).resolve().parent;ROOT=D.parents[3];B08=ROOT/'knowledge/v0.1.1/chinese-integrated-b08';M=json.loads((B08/'chinese.manifest.json').read_text());assert hashlib.sha256((B08/'chinese.manifest.json').read_bytes()).hexdigest()=='d1eb1e928428f37c94ed3ea69a3913387ce93f6bc77b8ed455cbac847830430b'
records=[]
for f in M['files']:
 p=B08/f['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'];rows=list(map(json.loads,p.read_text().splitlines()));assert len(rows)==f['record_count'];records+=rows
idx={(r['kind'],r['stable_id']):r for r in records};assert len(idx)==len(records)
def pointer(x,p):
 for k in p[1:].split('/'):k=k.replace('~1','/').replace('~0','~');x=x[int(k)] if isinstance(x,list) else x[k]
 return x
src_cache={}
def evidence(e,contains=None):
 p=e['source'];k=(p['source_path'],p['source_sha256']);
 if k not in src_cache:
  q=ROOT/p['source_path'];assert q.is_file() and hashlib.sha256(q.read_bytes()).hexdigest()==p['source_sha256'];src_cache[k]=json.loads(q.read_text())
 x=pointer(src_cache[k],p['json_pointer']);assert isinstance(x,dict) and x.get('example')==e['text'];assert p['source_status'] in {'PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW','PROJECT_AUTHORED_CANDIDATE_WITH_LOCAL_SOURCE_PAGE_MATCH'}
 if contains is not None:assert contains in e['text'],(contains,e['text'])
def target(r,kind):
 assert set(r)=={'package_id','version','kind','owner','stable_id'} and r['package_id']=='chinese' and r['version']=='0.1.1-hsk-integrated-b08' and r['kind']==kind
 x=idx[(kind,r['stable_id'])];assert x['owner']==r['owner'];return x
sem=json.loads((D/'semantic-relations.json').read_text());col=json.loads((D/'collocations.json').read_text());assert sem['canonical_relation_vocabulary_extended'] is False and col['canonical_relation_vocabulary_extended'] is False
rels=sem['relations'];assert len(rels)==25 and len({x['id'] for x in rels})==25
for r in rels:
 a=target(r['left_ref'],'Sense');b=target(r['right_ref'],'Sense');assert a['part_of_speech'] and b['part_of_speech'];assert len(r['source_examples'])==2 and {x['side'] for x in r['source_examples']}=={'left','right'}
 for e in r['source_examples']:evidence(e)
 if r['relation_type']=='ANTONYM_PAIR_CANDIDATE':assert a['part_of_speech']=='形容词' and b['part_of_speech']=='形容词'
 if r['relation_type']=='NEAR_SYNONYM_CANDIDATE':assert r['distinction'] and '不等于同义' in r['negative_boundary']
 if r['relation_type']=='USAGE_CONTRAST_CANDIDATE':assert r['dimension'] in {'REPETITION_TIME','CHOICE_SCOPE','RECENT_TIME_FORM','CAUSE_RESULT','DEICTIC_DIRECTION','PROCESS_RESULT','CONVERSE_ACTION'}
coll=col['collocations'];assert len(coll)==22 and len({x['id'] for x in coll})==22;att=0
for x in coll:
 assert x['project_example_attestations']==len(x['examples']) and x['components'] and len(x['components'])>=2
 for c in x['components']:
  l=target(c['lexeme_ref'],'Lexeme');s=target(c['sense_ref'],'Sense');assert s['lexeme_ref']['stable_id']==l['stable_id'] and l['lemma']==c['form'] and s['part_of_speech']==c['part_of_speech']
 for e in x['examples']:evidence(e,x['phrase']);att+=1
assert att==79 and att==col['counts']['project_example_attestations']
# Validate no new relation type is silently treated as canonical IF01 vocabulary.
ifc=json.loads((ROOT/'docs/implementation/if01/interface-contract.json').read_text());allowed=set(ifc['relation_endpoints']);assert not any(x['relation_type'] in allowed for x in rels) and 'COLLOCATION_CANDIDATE' not in allowed
summary=json.loads((D/'build-results.json').read_text());assert summary['semantic_relation_candidates']==25 and summary['collocation_candidates']==22 and summary['project_example_attestations']==79
for name in ('semantic-relations.json','collocations.json'):assert hashlib.sha256((D/name).read_bytes()).hexdigest()==summary['sha256'][name]
evidence_rows=[e for r in rels for e in r['source_examples']]+[e for r in coll for e in r['examples']];result={'status':'B09_STRUCTURAL_AND_SOURCE_VERIFIED_CANDIDATE','base_records':len(records),'antonym_pairs':sum(x['relation_type']=='ANTONYM_PAIR_CANDIDATE' for x in rels),'near_synonym_pairs':sum(x['relation_type']=='NEAR_SYNONYM_CANDIDATE' for x in rels),'usage_contrasts':sum(x['relation_type']=='USAGE_CONTRAST_CANDIDATE' for x in rels),'collocations':len(coll),'project_example_attestations':att,'typed_sense_refs_resolved':len(rels)*2+sum(len(x['components'])*2 for x in coll),'source_files_hash_verified':len(src_cache),'evidence_records_verified':len(evidence_rows),'distinct_source_example_pointers_verified':len({(e['source']['source_path'],e['source']['json_pointer']) for e in evidence_rows}),'distinct_example_texts':len({e['text'] for e in evidence_rows}),'unsupported_canonical_relation_types_added':0,'rights':'HOLD','official_hsk_membership':'UNKNOWN_HOLD','independent_professional_acceptance':False}
(D/'verify-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
