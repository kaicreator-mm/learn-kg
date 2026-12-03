#!/usr/bin/env python3
"""Focused T04 P1 response-contract check using the unchanged adapter."""
import copy
import hashlib
import json
from pathlib import Path

from query_relations import lookup_relation, NEW_VERSION

HERE = Path(__file__).resolve().parent
def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))
def sha(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()

contract = load("context-query-contract.json")
vocabulary = load("relation-vocabulary.json")
output = contract["output"]
def ref(kind, sid):
    return dict(package_id="chinese", version=NEW_VERSION, kind=kind, owner="H03", stable_id=sid)

# Deliberately small controlled fixture: verifies response shape, not linguistic qualification.
provenance = [{"source_path": "synthetic-contract-fixture.json", "source_sha256": "0"*64, "json_pointer": "/example", "source_status": "SYNTHETIC"}]
base = dict(owner="H03", status="CANDIDATE", conditions=["size context"], negative_boundary="not equivalent", provenance=provenance)
a, b, c = (ref("Sense", "TEST.SENSE."+x) for x in ("A","B","C"))
claim_ref = ref("Claim","TEST.CLAIM")
condition_ref = ref("ConditionSpec","TEST.CONDITION")
claim = dict(base, kind="Claim", stable_id=claim_ref["stable_id"], statement="Controlled fixture", source_status="SYNTHETIC")
condition = dict(base, kind="ConditionSpec", stable_id=condition_ref["stable_id"], combination="ALL", unknown="HOLD", clauses=[{"field":"semantic_dimension","op":"EQ","value":"SIZE"}], claim_refs=[claim_ref])
relation = dict(base, kind="Relation", stable_id="TEST.RELATION", relation_type="antonym_in_dimension", direction="DIRECTED", from_ref=a, to_ref=b, claim_refs=[claim_ref], condition_refs=[condition_ref], automatic_inverse=False, automatic_transitive=False)
records = [dict(kind="Sense", stable_id=x["stable_id"], owner="H03") for x in (a,b,c)] + [claim,condition,relation]
ctx = {"semantic_dimension":"SIZE"}
def run(context=ctx, source=records, endpoint=b, relation_type="antonym_in_dimension"):
    return lookup_relation(source,relation_type,a,endpoint,context,vocabulary,contract)
duplicate = dict(relation,stable_id="TEST.RELATION.CONFLICT")
results = [
    ("FOUND","CANDIDATE_CONTEXT_MATCH",run()),
    ("NO_MATCH","NOT_APPLICABLE",run(endpoint=c)),
    ("NOT_APPLICABLE","NOT_APPLICABLE",run({"semantic_dimension":"PRICE"})),
    ("HOLD_MISSING_CONTEXT","HOLD_MISSING_CONTEXT",run({})),
    ("HOLD","HOLD",run({"semantic_dimension":"UNKNOWN_TEST"})),
    ("HOLD_CONFLICT","HOLD_CONFLICT",run(source=records+[duplicate])),
    ("REJECT_INVALID_ENDPOINT","REJECT_INVALID_ENDPOINT",run(endpoint=ref("Lexeme","TEST.SENSE.B"))),
    ("REJECT_UNSUPPORTED_RELATION_TYPE","HOLD",run(relation_type="not_supported")),
]
assert output["discriminator"]=="query_status"
assert set(output["query_status_values"])==set(output["response_shapes"])=={x[0] for x in results}
assert set(output["context_result_values"])=={x[1] for x in results}
assert set(output["common_required_fields"])=={"query_status","context_result","status"}
checks=[]
for status, context_result, actual in results:
    shape=output["response_shapes"][status]
    assert actual["query_status"]==status and actual["context_result"]==context_result==shape["context_result"],actual
    required=set(shape["required_fields"])
    optional=set(shape["optional_fields"])
    assert required<=actual.keys()<=required|optional,(status,actual.keys(),required)
    assert actual["status"] in shape["status_values"]
    if status=="FOUND":
        nested=output["found_nested_required_fields"]
        assert set(actual["relation"])==set(nested["relation"])
        for item in actual["claims"]:
            assert set(item)==set(nested["claims[]"])
        for item in actual["condition_specs"]:
            assert set(item)==set(nested["condition_specs[]"])
        inv=output["found_invariants"]
        for field in inv["nonempty_arrays"]:
            assert isinstance(actual[field],list) and actual[field]
        assert actual["inverse_materialized"] is inv["inverse_materialized"] is False
        assert actual["transitive_closure"] is inv["transitive_closure"] is False
        assert actual["relation"]["direction"]==inv["relation_direction"]
        assert actual["status"]==relation["status"] and actual["claims"][0]["status"]==claim["status"]
        assert actual["relation"]["from_ref"]==a and actual["relation"]["to_ref"]==b
        assert actual["claim_refs"]==[claim_ref] and actual["condition_refs"]==[condition_ref]
        assert actual["condition_specs"][0]["claim_refs"]==[claim_ref]
        assert actual["provenance"]==actual["relation"]["provenance"]==actual["claims"][0]["provenance"]==actual["condition_specs"][0]["provenance"]==provenance
        assert actual["relation"]["negative_boundary"]==relation["negative_boundary"]
    else:
        assert set(actual)==set(output["common_required_fields"]) and actual["status"] is None
    checks.append({"query_status":status,"context_result":context_result,"shape_match":True})
print(json.dumps({"status":"PASS_SCOPED","review_issue":132,"review_comment":7371058327,"tests":len(checks),"cases":checks,"adapter_sha256":sha("query_relations.py"),"contract_sha256":sha("context-query-contract.json"),"test_sha256":sha("verify_query_output_contract.py"),"fixture":"controlled synthetic; actual adapter; no semantic qualification or SQLite retest"},ensure_ascii=False,sort_keys=True,indent=2))
