#!/usr/bin/env python3
"""Verify the v0.1.2 HSK relation package without qualifying candidate data."""
from __future__ import annotations
import collections
import hashlib
import json
import pathlib
import sys
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[3]
BASE = ROOT / "knowledge/v0.1.1/chinese-integrated-b15"
PACKAGE = ROOT / "knowledge/v0.1.2/chinese-integrated-r01"
RESULTS = ROOT / "docs/implementation/v0.1.2/package-build-results.json"
NEW_VERSION = "0.1.2-hsk-semantic-r01"
OLD_VERSION = "0.1.1-hsk-integrated-b15"
NEW_TYPES = {"antonym_in_dimension", "near_synonym_comparison", "usage_contrast", "collocation_component"}
EXPECTED_COUNTS = {"antonym_in_dimension": 11, "near_synonym_comparison": 7, "usage_contrast": 7, "collocation_component": 26}
NEAR_CONTEXT = {"B09.NEAR.001":"PERSONAL_FEELING_VS_EXPLICIT_OPINION","B09.NEAR.002":"FAVOR_VS_DEEPER_AFFECTION_OR_COMMITMENT","B09.NEAR.003":"CONCISE_COLLOQUIAL_VS_FULLER_FORMAL_ACTIVITY","B09.NEAR.004":"GENERAL_SPEAKING_VS_EXPLAINING_OR_TEACHING","B09.NEAR.005":"GENERAL_ACTIVITY_VS_COLLOQUIAL_WORK","B09.NEAR.006":"REPEATED_FREQUENCY_OVERLAP_WITH_REGISTER_CONTEXT","B09.NEAR.007":"NOUN_PHRASE_CONNECTIVE_ONLY"}

def sha(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def load_jsonl(path): return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
def is_ref(x): return isinstance(x, dict) and {"package_id","version","kind","stable_id","owner"} <= set(x)
def walk_refs(value):
    if isinstance(value, dict):
        if is_ref(value):
            yield value
        else:
            for v in value.values():
                yield from walk_refs(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk_refs(v)
def collect_source_objects(value, out):
    if isinstance(value, dict):
        if {"source_path","source_sha256","json_pointer"} <= set(value):
            out.append({"source_path":value["source_path"],"source_sha256":value["source_sha256"],"json_pointer":value["json_pointer"],"source_status":value.get("source_status","PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW")})
        else:
            for v in value.values(): collect_source_objects(v,out)
    elif isinstance(value,list):
        for v in value: collect_source_objects(v,out)
def expected_provenance(sidecar_path, sidecar_sha, pointer, entry):
    values=[{"source_path":sidecar_path,"source_sha256":sidecar_sha,"json_pointer":pointer,"source_status":"PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW"}]
    collect_source_objects(entry,values)
    return sorted({(x["source_path"],x["source_sha256"],x["json_pointer"],x["source_status"]):x for x in values}.values(),key=lambda x:(x["source_path"],x["json_pointer"],x["source_sha256"]))
def normalize_old(value):
    if isinstance(value, dict):
        if is_ref(value):
            value = dict(value)
            if value["package_id"] == "chinese" and value["version"] == NEW_VERSION:
                value["version"] = OLD_VERSION
            return value
        return {k: normalize_old(v) for k,v in value.items()}
    if isinstance(value, list): return [normalize_old(v) for v in value]
    return value

manifest_path = PACKAGE / "chinese.manifest.json"
manifest = load(manifest_path)
base_manifest = load(BASE / "chinese.manifest.json")
assert manifest["package_id"] == "chinese"
assert manifest["version"] == NEW_VERSION
assert manifest["status"] == "CANDIDATE"
assert manifest["rights"] == "HOLD"
assert manifest["qualification_receipt_refs"] == []
assert manifest["dependencies"] == base_manifest["dependencies"]

schema = load(ROOT / "docs/implementation/db01/canonical.schema.json")
validators = {}
records = {}
record_index = {}
file_checks = []
for entry in manifest["files"]:
    path = PACKAGE / entry["path"]
    raw = path.read_bytes()
    assert sha(raw) == entry["sha256"], entry["path"]
    rows = load_jsonl(path)
    assert len(rows) == entry["record_count"], entry["path"]
    records[path.stem] = rows
    file_checks.append({"path": entry["path"], "sha256": entry["sha256"], "record_count": len(rows)})
    for row in rows:
        kind = row["kind"]
        if kind not in validators:
            wrapper = {"$ref": f"#/$defs/{kind}", "$defs": schema["$defs"]}
            validators[kind] = Draft202012Validator(wrapper)
        errors = list(validators[kind].iter_errors(row))
        if errors:
            raise AssertionError(f"{path.name}:{row.get('stable_id')} schema: {errors[0].message}")
        key = ("chinese", NEW_VERSION, kind, row["stable_id"], row["owner"])
        assert key not in record_index, f"duplicate record {key}"
        record_index[key] = row

all_records = records["H02"] + records["H03"] + records["H04"]
all_refs = list(walk_refs(all_records))
local_refs = [r for r in all_refs if r["package_id"] == "chinese"]
external_refs = [r for r in all_refs if r["package_id"] != "chinese"]
assert len(all_records) == 7072
assert len(all_refs) == 10590
assert len(local_refs) == 10328
assert len(external_refs) == 262
for r in local_refs:
    assert r["version"] == NEW_VERSION, r
    key = (r["package_id"], r["version"], r["kind"], r["stable_id"], r["owner"])
    assert key in record_index, f"unresolved local ref {key}"
deps = {(d["package_id"], d["version"]) for d in manifest["dependencies"]}
for r in external_refs:
    assert (r["package_id"], r["version"]) in deps, r

base_records = {name: load_jsonl(BASE / f"{name}.jsonl") for name in ("H02","H03","H04")}
new_by_id = {x["stable_id"]: x for x in records["H03"]}
for name in ("H02","H04"):
    current = {x["stable_id"]: x for x in records[name]}
    old = {x["stable_id"]: x for x in base_records[name]}
    assert set(current) == set(old), name
    for sid, old_record in old.items():
        assert normalize_old(current[sid]) == old_record, f"unexpected base delta {name}:{sid}"
old_h03 = {x["stable_id"]: x for x in base_records["H03"]}
new_h03 = {x["stable_id"]: x for x in records["H03"]}
for sid, old_record in old_h03.items():
    assert sid in new_h03
    assert normalize_old(new_h03[sid]) == old_record, f"unexpected base delta H03:{sid}"

new_claims = [x for x in records["H03"] if x["stable_id"].startswith("H03.V012.CLAIM.")]
new_conditions = [x for x in records["H03"] if x["stable_id"].startswith("H03.V012.COND.")]
new_relations = [x for x in records["H03"] if x["stable_id"].startswith("H03.V012.REL.")]
assert (len(new_claims),len(new_conditions),len(new_relations)) == (51,51,51)
counts = collections.Counter(x["relation_type"] for x in new_relations)
assert dict(counts) == EXPECTED_COUNTS
assert all(x["status"] == "CANDIDATE" for x in new_claims + new_conditions + new_relations)
assert all(x["source_status"] == "PROJECT_AUTHORED_CANDIDATE_PENDING_REVIEW" for x in new_claims)
assert all(not x["locator_refs"] for x in new_claims)
assert all(x["unknown"] == "HOLD" and x["combination"] == "ALL" for x in new_conditions)
assert all(x["direction"] == "DIRECTED" and x["automatic_inverse"] is False and x["automatic_transitive"] is False for x in new_relations)

claims = {x["stable_id"]:x for x in new_claims}
conditions = {x["stable_id"]:x for x in new_conditions}
vocab = load(ROOT / "docs/implementation/v0.1.2/relation-vocabulary.json")
query = load(ROOT / "docs/implementation/v0.1.2/context-query-contract.json")
semantic_path = ROOT / "docs/implementation/v0.1.1/basic-b10/semantic-relations.json"
collocation_path = ROOT / "docs/implementation/v0.1.1/basic-b10/collocations.json"
semantic = load(semantic_path); collocations = load(collocation_path)
semantic_sha = sha(semantic_path.read_bytes()); collocation_sha = sha(collocation_path.read_bytes())
semantic_by_id = {x["id"]:x for x in semantic["relations"]}
collocation_by_id = {x["id"]:x for x in collocations["collocations"]}
relation_by_id = {x["stable_id"].replace("H03.V012.REL.",""):x for x in new_relations}
for sidecar_id, item in semantic_by_id.items():
    rel = relation_by_id[sidecar_id]
    if item["relation_type"] == "ANTONYM_PAIR_CANDIDATE":
        expected_type, field, value = "antonym_in_dimension", "semantic_dimension", item["dimension"]
    elif item["relation_type"] == "NEAR_SYNONYM_CANDIDATE":
        expected_type, field, value = "near_synonym_comparison", "comparison_context", NEAR_CONTEXT[sidecar_id]
    else:
        expected_type, field, value = "usage_contrast", "contrast_function", item["dimension"]
    assert rel["relation_type"] == expected_type
    expected_pair = sorted([item["left_ref"]["stable_id"],item["right_ref"]["stable_id"]])
    assert [rel["from_ref"]["stable_id"],rel["to_ref"]["stable_id"]] == expected_pair
    assert rel["condition_refs"][0]["stable_id"] == "H03.V012.COND." + sidecar_id
    assert rel["claim_refs"][0]["stable_id"] == "H03.V012.CLAIM." + sidecar_id
    cond = conditions[rel["condition_refs"][0]["stable_id"]]
    assert cond["clauses"] == [{"field":field,"op":"EQ","value":value}]
    prov = expected_provenance("docs/implementation/v0.1.1/basic-b10/semantic-relations.json",semantic_sha,f"/relations/{semantic['relations'].index(item)}",item)
    claim = claims[rel["claim_refs"][0]["stable_id"]]
    assert rel["provenance"] == claim["provenance"] == cond["provenance"] == prov
for sidecar_id, item in collocation_by_id.items():
    rel = relation_by_id[sidecar_id]
    components = item["components"]
    assert rel["relation_type"] == "collocation_component"
    assert rel["from_ref"]["stable_id"] == components[0]["sense_ref"]["stable_id"]
    assert rel["to_ref"]["stable_id"] == components[1]["sense_ref"]["stable_id"]
    cond = conditions[rel["condition_refs"][0]["stable_id"]]
    assert cond["clauses"] == [{"field":"collocation_pattern","op":"EQ","value":item["pattern"]}]
    prov = expected_provenance("docs/implementation/v0.1.1/basic-b10/collocations.json",collocation_sha,f"/collocations/{collocations['collocations'].index(item)}",item)
    claim = claims[rel["claim_refs"][0]["stable_id"]]
    assert rel["provenance"] == claim["provenance"] == cond["provenance"] == prov
semantic_examples = sum(len(x.get("source_examples",[])) for x in semantic["relations"])
collocation_examples = sum(len(x.get("examples",[])) for x in collocations["collocations"])
assert (semantic_examples,collocation_examples)==(50,86)
for rel in new_relations:
    assert rel["relation_type"] in NEW_TYPES
    assert rel["from_ref"]["kind"] == "Sense" and rel["to_ref"]["kind"] == "Sense"
    assert rel["from_ref"]["owner"] == "H03" and rel["to_ref"]["owner"] == "H03"
    assert rel["negative_boundary"] and rel["conditions"] and rel["provenance"]
    assert len(rel["claim_refs"]) == 1 and len(rel["condition_refs"]) == 1
    claim_ref = rel["claim_refs"][0]
    condition_ref = rel["condition_refs"][0]
    claim = claims[claim_ref["stable_id"]]
    condition = conditions[condition_ref["stable_id"]]
    assert condition["claim_refs"][0]["stable_id"] == claim["stable_id"]
    assert claim["status"] == condition["status"] == rel["status"] == "CANDIDATE"
    field = vocab["relation_types"][rel["relation_type"]]["required_context_field"]
    clause = condition["clauses"][0]
    assert clause["field"] == field and clause["op"] == "EQ"
    assert clause["value"] in query["context_fields"][field]["allowed_values"]
    if rel["relation_type"] in query["lookup"]["symmetric_types"]:
        assert rel["from_ref"]["stable_id"] < rel["to_ref"]["stable_id"]
    else:
        assert rel["relation_type"] == "collocation_component"

# Every provenance pointer is exact and hash-pinned to a file in this repository.
provenance_paths = {}
for row in new_claims + new_conditions + new_relations:
    for p in row["provenance"]:
        source = ROOT / p["source_path"]
        assert source.is_file(), p
        actual = sha(source.read_bytes())
        assert actual == p["source_sha256"], (p["source_path"], actual, p["source_sha256"])
        assert p["json_pointer"].startswith("/")
        provenance_paths[p["source_path"]] = p["source_sha256"]

# Existing H04 relation scope remains unchanged; no prerequisite/sequence relation is added.
h04_relations = [x for x in records["H04"] if x["kind"] == "Relation"]
assert len(h04_relations) == 245
assert {x["relation_type"] for x in h04_relations} == {"scope_topic"}
assert not any(x["relation_type"] in {"necessary_prerequisite","recommended_sequence"} for x in new_relations)

# The B12 map remains an exact example map, not a source of new semantic Relation records.
b12 = load(ROOT / "docs/implementation/v0.1.1/basic-b12/construction-lexical-map.json")
assert len(b12["mappings"]) == 72
assert sum(len(x["lexical_occurrences"]) for x in b12["mappings"]) == 375
assert sum(len(x["unmapped_spans"]) for x in b12["mappings"]) == 14
assert sum(len(x["ambiguous_spans"]) for x in b12["mappings"]) == 0

build_results = load(RESULTS)
assert build_results["status"] == "BUILT_CANDIDATE"
assert build_results["new_package_version"] == NEW_VERSION
assert build_results["new_relations_by_type"] == EXPECTED_COUNTS
assert build_results["source_example_attestations"] == {"semantic_relation_examples":50,"collocation_examples":86,"total":136}
assert build_results["package_totals"] == {"records":7072,"typed_refs":10590,"H02_records":1752,"H03_records":4479,"H04_records":841}
assert build_results["manifest_sha256"] == sha(manifest_path.read_bytes())
assert build_results["source_file_sha256"] == dict(sorted(provenance_paths.items()))
assert build_results["source_files_verified"] == len(provenance_paths)

result = {
    "status":"PASS_SCOPED",
    "package_version":NEW_VERSION,
    "records":len(all_records),
    "typed_refs":len(all_refs),
    "local_refs_rebound":len(local_refs),
    "external_dependency_refs":len(external_refs),
    "new_records":{"Claim":len(new_claims),"ConditionSpec":len(new_conditions),"Relation":len(new_relations)},
    "new_relations_by_type":dict(sorted(counts.items())),
    "source_example_attestations":{"semantic_relation_examples":semantic_examples,"collocation_examples":collocation_examples,"total":semantic_examples+collocation_examples},
    "source_files_hash_verified":len(provenance_paths),
    "existing_B15_shards_preserved":True,
    "existing_H04_scope_topic_relations":245,
    "B12_exact_map":{"constructions":72,"occurrences":375,"unmapped":14,"ambiguous":0},
    "new_lexemes":0,
    "new_senses":0,
    "all_new_records_candidate":True,
    "automatic_inverse":False,
    "automatic_transitive":False,
    "unknown_condition":"HOLD",
    "rights":"HOLD",
    "official_hsk_membership":"UNKNOWN_HOLD",
    "learner_outcome_validation":"NOT_TESTED",
    "sqlite_consumer":"NOT_RUN",
    "limits":[
        "Package structure and schema validated; not an independent semantic qualification.",
        "Project-authored examples do not establish natural-corpus frequency.",
        "No HSK prerequisite or recommended-sequence edge is inferred.",
        "No SQLite consumer is run by this package verifier."
    ]
}
out = ROOT / "docs/implementation/v0.1.2/package-verification.json"
out.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
