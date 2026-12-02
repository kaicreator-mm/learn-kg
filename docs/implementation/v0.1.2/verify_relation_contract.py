#!/usr/bin/env python3
"""Bounded v0.1.2 relation contract checks; no data qualification or inference."""
import hashlib, json, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[3]
BASELINE_HEAD = "1a46ca3595f01532a451b5dc580a6abceaa075e8"
OLD_MAPPING_SHA256 = "f249a50282ae762c43b41fbceb057ece7f3c528a597e2f46a9e7d206769ae62a"
SCHEMA_SHA256 = "909a5c5e2bac142eddd9375d584b7ad07c716dc03b475a5f2942ce77354cc4cd"
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha_bytes(data): return hashlib.sha256(data).hexdigest()
db=ROOT/"docs/implementation/db01"; vdir=ROOT/"docs/implementation/v0.1.2"
old_bytes=subprocess.check_output(["git","show",f"{BASELINE_HEAD}:docs/implementation/db01/mapping-contract.json"],cwd=ROOT)
assert sha_bytes(old_bytes)==OLD_MAPPING_SHA256
old=json.loads(old_bytes); new=load(db/"mapping-contract.json")
assert sha_bytes((db/"canonical.schema.json").read_bytes())==SCHEMA_SHA256
new_types={
 "antonym_in_dimension":[["Sense","Sense"]],
 "near_synonym_comparison":[["Sense","Sense"]],
 "usage_contrast":[["Sense","Sense"]],
 "collocation_component":[["Sense","Sense"]]
}
assert set(new["relations"])==set(old["relations"])|set(new_types)
for k,v in old["relations"].items(): assert new["relations"][k]==v,k
for k,v in new_types.items(): assert new["relations"][k]==v,k
vocab=load(vdir/"relation-vocabulary.json"); query=load(vdir/"context-query-contract.json")
assert set(vocab["relation_types"])==set(new_types)
assert set(query["context_fields"])=={"semantic_dimension","comparison_context","contrast_function","collocation_pattern"}
assert vocab["record_contract"]["automatic_inverse"] is False
assert vocab["record_contract"]["automatic_transitive"] is False
for name,definition in vocab["relation_types"].items():
 field=definition["required_context_field"]
 assert field in query["context_fields"]
 assert query["context_fields"][field]["used_by"]==name
 assert query["context_fields"][field]["allowed_values"]==definition["allowed_context_values"]
 assert definition["endpoints"]==[["Sense","Sense"]]
defs=load(db/"canonical.schema.json")["$defs"]
rel=defs["Relation"]["properties"]
assert rel["direction"]["const"]=="DIRECTED"
assert rel["automatic_inverse"]["const"] is False
assert rel["automatic_transitive"]["const"] is False
cond=defs["ConditionSpec"]["properties"]
assert cond["unknown"]["const"]=="HOLD"
assert "EQ" in cond["clauses"]["items"]["properties"]["op"]["enum"]
# The schema fixes the unknown behavior; EQ is the only operator this v0.1.2 query contract permits.
assert query["condition_evaluation"]["supported_operator"]==["EQ"]
def canonical_pair(a,b): return tuple(sorted((a,b)))
def symmetric_lookup(stored,asked): return canonical_pair(*stored)==canonical_pair(*asked)
def ordered_lookup(stored,asked): return tuple(stored)==tuple(asked)
assert canonical_pair("SENSE.B","SENSE.A")==("SENSE.A","SENSE.B")
assert symmetric_lookup(("SENSE.A","SENSE.B"),("SENSE.B","SENSE.A"))
assert not ordered_lookup(("SENSE.A","SENSE.B"),("SENSE.B","SENSE.A"))
def evaluate(field,allowed,context):
 if field not in context: return "HOLD_MISSING_CONTEXT"
 if context[field] not in allowed: return "NOT_APPLICABLE"
 return "CANDIDATE_CONTEXT_MATCH"
for _,definition in vocab["relation_types"].items():
 field=definition["required_context_field"]; allowed=definition["allowed_context_values"]
 assert evaluate(field,allowed,{})=="HOLD_MISSING_CONTEXT"
 assert evaluate(field,allowed,{field:"__NOT_A_VALID_CONTEXT__"})=="NOT_APPLICABLE"
 assert evaluate(field,allowed,{field:allowed[0]})=="CANDIDATE_CONTEXT_MATCH"
assert query["lookup"]["transitive_closure"] is False
assert query["lookup"]["inverse_materialization"] is False
assert query["condition_evaluation"]["unknown"]=="HOLD"
assert query["condition_evaluation"]["status_rule"].startswith("A context match never upgrades")
result={
 "status":"PASS_SCOPED","baseline_head":BASELINE_HEAD,
 "old_relation_types":len(old["relations"]),"total_relation_types":len(new["relations"]),
 "added_relation_types_count":len(new_types),
 "added_relation_types":sorted(new_types),"canonical_schema_unchanged":True,
 "symmetric_pair_tests":2,"ordered_pair_tests":1,"condition_tests_per_type":3,"total_condition_tests":12,
 "missing_context":"HOLD_MISSING_CONTEXT","mismatch":"NOT_APPLICABLE","match":"CANDIDATE_CONTEXT_MATCH",
 "inverse_materialization":False,"transitive_closure":False,
 "limits":["Contract-only checks; no v0.1.2 Relation/Claim package imported yet.",
 "No source rights, official HSK membership, learner outcomes or professional qualification inferred.",
 "A context match preserves CANDIDATE status."]
}
(vdir/"t02-contract-validation.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
