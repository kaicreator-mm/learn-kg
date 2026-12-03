#!/usr/bin/env python3
"""Finite behavioral tests for the v0.1.2 bounded relation query."""
from __future__ import annotations
import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from query_relations import lookup_relation

PACKAGE = ROOT / "knowledge/v0.1.2/chinese-integrated-b16"
def load_json(path): return json.loads(path.read_text(encoding="utf-8"))
def load_jsonl(path): return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]

records = []
for name in ("H02","H03","H04"):
    records.extend(load_jsonl(PACKAGE / f"{name}.jsonl"))
vocab = load_json(ROOT / "docs/implementation/v0.1.2/relation-vocabulary.json")
query_contract = load_json(ROOT / "docs/implementation/v0.1.2/context-query-contract.json")
by_id = {x["stable_id"]:x for x in records}
new_relations = [x for x in records if x.get("kind")=="Relation" and x.get("stable_id","").startswith("H03.V012.REL.")]
assert len(new_relations)==51
def get_condition(rel): return by_id[rel["condition_refs"][0]["stable_id"]]
def ctx_for(rel):
    clause=get_condition(rel)["clauses"][0]
    return {clause["field"]:clause["value"]}
def run(rel, context, source_records=None, relation_type=None, from_ref=None, to_ref=None):
    return lookup_relation(
        records if source_records is None else source_records,
        relation_type or rel["relation_type"],
        from_ref or rel["from_ref"],
        to_ref or rel["to_ref"],
        context,
        vocab,
        query_contract,
    )
tests=[]

def check(name, result, query_status, context_result=None):
    assert result["query_status"]==query_status,(name,result)
    if context_result is not None:
        assert result["context_result"]==context_result,(name,result)
    tests.append({"name":name,"query_status":result["query_status"],"context_result":result["context_result"]})

# 1. Exact antonym context.
ant=next(x for x in new_relations if x["relation_type"]=="antonym_in_dimension")
r=run(ant,ctx_for(ant));check("antonym_exact_context",r,"FOUND","CANDIDATE_CONTEXT_MATCH")
assert r["status"]=="CANDIDATE" and r["relation"]["negative_boundary"] and r["provenance"]
assert r["claims"] and r["condition_specs"] and r["inverse_materialized"] is False and r["transitive_closure"] is False

# 2. Symmetric relation lookup accepts reversed query endpoints but returns the same stored row.
r=run(ant,ctx_for(ant),from_ref=ant["to_ref"],to_ref=ant["from_ref"])
check("symmetric_reverse_lookup",r,"FOUND","CANDIDATE_CONTEXT_MATCH")
assert r["relation"]["stable_id"]==ant["stable_id"]

# 3. Known but different context is not applicable.
ant_clause=get_condition(ant)["clauses"][0]
allowed=query_contract["context_fields"][ant_clause["field"]]["allowed_values"]
other=next(x for x in allowed if x!=ant_clause["value"])
r=run(ant,{ant_clause["field"]:other});check("known_context_mismatch",r,"NOT_APPLICABLE","NOT_APPLICABLE")

# 4. Missing required context holds.
r=run(ant,{});check("missing_context",r,"HOLD_MISSING_CONTEXT","HOLD_MISSING_CONTEXT")

# 5. Unknown context value holds rather than guessing.
r=run(ant,{ant_clause["field"]:"__UNKNOWN__"});check("unknown_context_value",r,"HOLD","HOLD")

# 6. Near-synonym comparison is queryable only under its named comparison context.
near=next(x for x in new_relations if x["relation_type"]=="near_synonym_comparison")
r=run(near,ctx_for(near));check("near_synonym_context",r,"FOUND","CANDIDATE_CONTEXT_MATCH")

# 7. 买/卖 uses the B10 exact contrast dimension CONVERSE_ACTION.
buy_sell=next(x for x in new_relations if x["relation_type"]=="usage_contrast" and get_condition(x)["clauses"][0]["value"]=="CONVERSE_ACTION")
r=run(buy_sell,ctx_for(buy_sell));check("buy_sell_converse_action",r,"FOUND","CANDIDATE_CONTEXT_MATCH")

# 8. Ordered collocation components match in their recorded order.
coll=next(x for x in new_relations if x["relation_type"]=="collocation_component")
r=run(coll,ctx_for(coll));check("collocation_forward",r,"FOUND","CANDIDATE_CONTEXT_MATCH")

# 9. Reversing an ordered collocation is not a match.
r=run(coll,ctx_for(coll),from_ref=coll["to_ref"],to_ref=coll["from_ref"])
check("collocation_reverse_rejected",r,"NO_MATCH","NOT_APPLICABLE")

# 10. Invalid endpoint kind is rejected.
bad=dict(ant["from_ref"]);bad["kind"]="Lexeme"
r=run(ant,ctx_for(ant),from_ref=bad);check("invalid_endpoint_kind",r,"REJECT_INVALID_ENDPOINT","REJECT_INVALID_ENDPOINT")

# 11. Unsupported legacy relation type is rejected, not guessed.
r=lookup_relation(records,"converse_in_context",ant["from_ref"],ant["to_ref"],ctx_for(ant),vocab,query_contract)
check("unsupported_legacy_relation_type",r,"REJECT_UNSUPPORTED_RELATION_TYPE","HOLD")

# 12. Missing ConditionSpec is a hold.
mut=copy.deepcopy(records);target=next(x for x in mut if x.get("stable_id")==ant["stable_id"]);target["condition_refs"]=[]
r=run(ant,ctx_for(ant),source_records=mut);check("missing_condition_spec",r,"HOLD","HOLD")

# 13. Unsupported operator fails closed.
mut=copy.deepcopy(records);cond=next(x for x in mut if x.get("stable_id")==ant["condition_refs"][0]["stable_id"]);cond["clauses"][0]["op"]="IN"
r=run(ant,ctx_for(ant),source_records=mut);check("unsupported_operator",r,"HOLD","HOLD")

# 14. Unsupported ANY combination fails closed.
mut=copy.deepcopy(records);cond=next(x for x in mut if x.get("stable_id")==ant["condition_refs"][0]["stable_id"]);cond["combination"]="ANY"
r=run(ant,ctx_for(ant),source_records=mut);check("unsupported_combination",r,"HOLD","HOLD")

# 15-16. ALL semantics: every EQ clause must match.
mut=copy.deepcopy(records);cond=next(x for x in mut if x.get("stable_id")==ant["condition_refs"][0]["stable_id"])
cond["clauses"].append(dict(cond["clauses"][0]))
r=run(ant,ctx_for(ant),source_records=mut);check("all_clauses_match",r,"FOUND","CANDIDATE_CONTEXT_MATCH")
mut=copy.deepcopy(records);cond=next(x for x in mut if x.get("stable_id")==ant["condition_refs"][0]["stable_id"])
cond["clauses"].append({"field":ant_clause["field"],"op":"EQ","value":other})
r=run(ant,ctx_for(ant),source_records=mut);check("all_clause_mismatch",r,"NOT_APPLICABLE","NOT_APPLICABLE")

# 17. Duplicate conflicting candidate rows are held, never arbitrarily selected.
mut=copy.deepcopy(records);dup=copy.deepcopy(next(x for x in mut if x.get("stable_id")==ant["stable_id"]))
dup["stable_id"]="H03.V012.REL.CONFLICT.TEST"
dup["negative_boundary"]="Conflicting synthetic negative boundary."
mut.append(dup)
r=run(ant,ctx_for(ant),source_records=mut);check("conflicting_candidates",r,"HOLD_CONFLICT","HOLD_CONFLICT")

# 18-19. Malformed stored endpoints or automatic closure flags fail closed.
mut=copy.deepcopy(records);target=next(x for x in mut if x.get("stable_id")==ant["stable_id"]);target["from_ref"]["kind"]="Lexeme"
r=run(ant,ctx_for(ant),source_records=mut);check("stored_invalid_endpoint",r,"HOLD","HOLD")
mut=copy.deepcopy(records);target=next(x for x in mut if x.get("stable_id")==ant["stable_id"]);target["automatic_inverse"]=True
r=run(ant,ctx_for(ant),source_records=mut);check("automatic_inverse_rejected",r,"HOLD","HOLD")

# 20. A valid pair with no relation of the requested type returns NO_MATCH.
coll_pair=(coll["from_ref"]["stable_id"],coll["to_ref"]["stable_id"])
sense_ids=[x["stable_id"] for x in records if x.get("kind")=="Sense"]
existing={(x["relation_type"],x["from_ref"]["stable_id"],x["to_ref"]["stable_id"]) for x in new_relations}
pair=None
for a in sense_ids[:80]:
    for b in sense_ids[-80:]:
        if a==b: continue
        if ("antonym_in_dimension",a,b) not in existing and ("antonym_in_dimension",b,a) not in existing:
            pair=(a,b);break
    if pair:break
assert pair
ref_a=next(x for x in records if x.get("kind")=="Sense" and x["stable_id"]==pair[0])
ref_b=next(x for x in records if x.get("kind")=="Sense" and x["stable_id"]==pair[1])
def typed_ref(x): return {"package_id":"chinese","version":"0.1.2-hsk-integrated-b16","kind":"Sense","stable_id":x["stable_id"],"owner":x["owner"]}
r=lookup_relation(records,"antonym_in_dimension",typed_ref(ref_a),typed_ref(ref_b),{"semantic_dimension":"SIZE"},vocab,query_contract)
check("valid_pair_without_relation",r,"NO_MATCH","NOT_APPLICABLE")

# 21. A well-formed typed ref that does not resolve to a Sense in this package is rejected.
missing_ref=dict(ant["from_ref"]);missing_ref["stable_id"]="H03.V012.SENSE.DOES_NOT_EXIST"
r=run(ant,ctx_for(ant),from_ref=missing_ref)
check("unresolved_input_sense",r,"REJECT_INVALID_ENDPOINT","REJECT_INVALID_ENDPOINT")

# 22. A matching candidate must not hide a competing malformed/held row.
mut=copy.deepcopy(records);held=copy.deepcopy(ant)
held["stable_id"]="H03.V012.REL.MATCH_PLUS_HOLD.TEST"
held["condition_refs"]=[]
mut.append(held)
r=run(ant,ctx_for(ant),source_records=mut)
check("matching_plus_held_candidate",r,"HOLD","HOLD")

# 23. Distinct source Claims attached to two applicable rows for one exact pair are a conflict.
conflict_pair=None
for left in new_relations:
    for right in new_relations:
        if left["stable_id"]!=right["stable_id"] and left["relation_type"]==right["relation_type"] and left["condition_refs"]==right["condition_refs"]:
            conflict_pair=(left,right);break
    if conflict_pair:break
assert conflict_pair is not None
left,right=conflict_pair
mut=copy.deepcopy(records);dup=copy.deepcopy(left)
dup["stable_id"]="H03.V012.REL.DISTINCT_SOURCE_CLAIM.CONFLICT"
dup["claim_refs"]=copy.deepcopy(right["claim_refs"])
mut.append(dup)
r=run(left,ctx_for(left),source_records=mut)
check("conflicting_source_claims",r,"HOLD_CONFLICT","HOLD_CONFLICT")

# 24. Every one of the 51 packaged candidate relations is queryable under its exact declared context.
for rel in new_relations:
    result=run(rel,ctx_for(rel))
    assert result["query_status"]=="FOUND",(rel["stable_id"],result)
tests.append({"name":"all_51_candidate_relations_queryable","query_status":"FOUND","context_result":"CANDIDATE_CONTEXT_MATCH"})

# 25. Every ordered collocation relation rejects the reversed endpoint order.
for rel in (x for x in new_relations if x["relation_type"]=="collocation_component"):
    result=run(rel,ctx_for(rel),from_ref=rel["to_ref"],to_ref=rel["from_ref"])
    assert result["query_status"]=="NO_MATCH",(rel["stable_id"],result)
tests.append({"name":"all_26_ordered_collocations_reverse_rejected","query_status":"NO_MATCH","context_result":"NOT_APPLICABLE"})

result={
 "status":"PASS_SCOPED",
 "tests":len(tests),
 "test_cases":tests,
 "invariants":{
  "exact_stable_id_lookup":True,
  "symmetric_types_match_reverse_query":True,
  "ordered_collocation_reverse_not_matched":True,
  "unknown_context_holds":True,
  "missing_context_holds":True,
  "unsupported_operator_and_combination_hold":True,
  "all_clauses_required":True,
  "conflicts_hold":True,
  "conflicting_source_claims_hold":True,
  "one_held_candidate_blocks_found":True,
  "unresolved_input_sense_rejected":True,
  "all_51_relations_queryable":True,
  "candidate_status_never_upgraded":True,
  "negative_boundary_and_provenance_returned":True,
  "inverse_materialization":False,
  "transitive_closure":False
 },
 "limits":[
  "Pure in-memory query adapter only; SQLite consumer remains T05.",
  "No fuzzy search, inference, ranking, LLM or general graph traversal.",
  "No context match upgrades CANDIDATE to QUALIFIED."
 ]
}
out=ROOT/"docs/implementation/v0.1.2/t04-query-validation.json"
out.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
