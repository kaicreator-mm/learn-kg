#!/usr/bin/env python3
"""Verify the v0.1.2 HSK B16 relation successor against DB01 and pinned sources."""
from __future__ import annotations
import collections
import hashlib
import json
import pathlib
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parents[3]
BASE = ROOT / "knowledge/v0.1.1/chinese-integrated-b15"
PACKAGE = ROOT / "knowledge/v0.1.2/chinese-integrated-b16"
RESULTS = ROOT / "docs/implementation/v0.1.2/package-build-results.json"
NEW_VERSION = "0.1.2-hsk-integrated-b16"
OLD_VERSION = "0.1.1-hsk-integrated-b15"
EXPECTED_COUNTS = {"antonym_in_dimension": 11, "near_synonym_comparison": 7, "usage_contrast": 7, "collocation_component": 26}
NEAR_CONTEXT = {
    ("觉得", "认为"): "PERSONAL_FEELING_VS_EXPLICIT_OPINION",
    ("喜欢", "爱"): "FAVOR_VS_DEEPER_AFFECTION_OR_COMMITMENT",
    ("学", "学习"): "CONCISE_COLLOQUIAL_VS_FULLER_FORMAL_ACTIVITY",
    ("说", "讲"): "GENERAL_SPEAKING_VS_EXPLAINING_OR_TEACHING",
    ("做", "干"): "GENERAL_ACTIVITY_VS_COLLOQUIAL_WORK",
    ("常常", "经常"): "REPEATED_FREQUENCY_OVERLAP_WITH_REGISTER_CONTEXT",
    ("和", "跟"): "NOUN_PHRASE_CONNECTIVE_ONLY",
}
USAGE_CONTEXT = {
    ("再", "又"): "REPETITION_TIME",
    ("还是", "或者"): "CHOICE_SCOPE",
    ("刚", "刚才"): "RECENT_TIME_FORM",
    ("因为", "所以"): "CAUSE_RESULT",
    ("来", "去"): "DEICTIC_DIRECTION",
    ("听", "听见"): "PROCESS_RESULT",
    ("买", "卖"): "CONVERSE_ACTION",
}

def sha(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def load_jsonl(path): return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
def is_ref(x): return isinstance(x, dict) and set(x) == {"package_id", "version", "kind", "stable_id", "owner"}
def walk_refs(value):
    if isinstance(value, dict):
        if is_ref(value): yield value
        else:
            for v in value.values(): yield from walk_refs(v)
    elif isinstance(value, list):
        for v in value: yield from walk_refs(v)
def normalize_old(value):
    if isinstance(value, dict):
        if is_ref(value):
            value = dict(value)
            if value["package_id"] == "chinese" and value["version"] == NEW_VERSION:
                value["version"] = OLD_VERSION
            return value
        return {k: normalize_old(v) for k, v in value.items()}
    if isinstance(value, list): return [normalize_old(v) for v in value]
    return value
def pointer(document, ptr):
    if ptr == "": return document
    assert isinstance(ptr, str) and ptr.startswith("/"), ptr
    value = document
    for raw in ptr[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value
def prov_key(p):
    return (p["source_path"], p["source_sha256"], p["json_pointer"], p["source_status"])
def semantic_context(item):
    pair = (item["left_form"], item["right_form"])
    if item["relation_type"] == "ANTONYM_PAIR_CANDIDATE":
        return "antonym_in_dimension", "semantic_dimension", item["dimension"]
    if item["relation_type"] == "NEAR_SYNONYM_CANDIDATE":
        assert pair in NEAR_CONTEXT, pair
        return "near_synonym_comparison", "comparison_context", NEAR_CONTEXT[pair]
    if item["relation_type"] == "USAGE_CONTRAST_CANDIDATE":
        assert pair in USAGE_CONTEXT, pair
        return "usage_contrast", "contrast_function", USAGE_CONTEXT[pair]
    raise AssertionError(item["relation_type"])

def main():
    schema = load(ROOT / "docs/implementation/db01/canonical.schema.json")
    manifest_path = PACKAGE / "chinese.manifest.json"
    manifest = load(manifest_path)
    base_manifest = load(BASE / "chinese.manifest.json")
    Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/manifest"}).validate(manifest)
    assert manifest["package_id"] == "chinese" and manifest["version"] == NEW_VERSION
    assert manifest["status"] == "CANDIDATE" and manifest["rights"] == "HOLD"
    assert manifest["qualification_receipt_refs"] == []
    assert manifest["dependencies"] == base_manifest["dependencies"]

    records, record_index, file_checks = {}, {}, []
    validators = {}
    for entry in manifest["files"]:
        raw = (PACKAGE / entry["path"]).read_bytes()
        assert sha(raw) == entry["sha256"], entry["path"]
        if entry["format"] == "MARKDOWN":
            raw.decode("utf-8", errors="strict")
            assert entry["record_count"] == 0
            continue
        assert entry["format"] == "JSONL_RECORDS"
        rows = load_jsonl(PACKAGE / entry["path"])
        assert len(rows) == entry["record_count"], entry["path"]
        records[pathlib.Path(entry["path"]).stem] = rows
        file_checks.append({"path": entry["path"], "sha256": entry["sha256"], "record_count": len(rows)})
        for row in rows:
            kind = row["kind"]
            if kind not in validators:
                validators[kind] = Draft202012Validator({"$defs": schema["$defs"], "$ref": f"#/$defs/{kind}"})
            validators[kind].validate(row)
            key = ("chinese", NEW_VERSION, kind, row["stable_id"], row["owner"])
            assert key not in record_index, key
            record_index[key] = row

    all_records = records["H02"] + records["H03"] + records["H04"]
    all_refs = list(walk_refs(all_records))
    local_refs = [r for r in all_refs if r["package_id"] == "chinese"]
    external_refs = [r for r in all_refs if r["package_id"] != "chinese"]
    assert (len(all_records), len(all_refs), len(local_refs), len(external_refs)) == (7055, 10591, 10329, 262)
    for r in local_refs:
        assert r["version"] == NEW_VERSION
        assert (r["package_id"], r["version"], r["kind"], r["stable_id"], r["owner"]) in record_index, r
    deps = {(d["package_id"], d["version"]) for d in manifest["dependencies"]}
    assert all((r["package_id"], r["version"]) in deps for r in external_refs)

    base_records = {name: load_jsonl(BASE / f"{name}.jsonl") for name in ("H02", "H03", "H04")}
    for name in ("H02", "H03", "H04"):
        current = {x["stable_id"]: x for x in records[name]}
        old = {x["stable_id"]: x for x in base_records[name]}
        assert set(old) <= set(current), name
        for sid, old_record in old.items():
            assert normalize_old(current[sid]) == old_record, f"unexpected inherited delta {name}:{sid}"

    h03 = records["H03"]
    new_rows = [x for x in h03 if ".V012." in x["stable_id"]]
    new_counts = collections.Counter(x["kind"] for x in new_rows)
    assert new_counts == collections.Counter({"Topic": 1, "Requirement": 1, "Claim": 51, "ConditionSpec": 32, "Relation": 51})
    new_claims = {x["stable_id"]: x for x in new_rows if x["kind"] == "Claim"}
    new_conditions = {x["stable_id"]: x for x in new_rows if x["kind"] == "ConditionSpec"}
    new_relations = {x["stable_id"]: x for x in new_rows if x["kind"] == "Relation"}
    topic = next(x for x in new_rows if x["kind"] == "Topic")
    requirement = next(x for x in new_rows if x["kind"] == "Requirement")
    assert topic["stable_id"] == "H03.V012.TOPIC.RELATION_CANDIDATES"
    assert requirement["stable_id"] == "H03.V012.REQ.RELATION_CANDIDATES"
    assert requirement["topic_ref"]["stable_id"] == topic["stable_id"]
    assert all(x["status"] == "CANDIDATE" for x in new_rows)
    assert all(x["topic_id"] == topic["stable_id"] and x["requirement_id"] == requirement["stable_id"] for x in new_claims.values())
    assert all(x["unknown"] == "HOLD" and x["combination"] == "ALL" for x in new_conditions.values())

    relation_counts = collections.Counter(x["relation_type"] for x in new_relations.values())
    assert dict(relation_counts) == EXPECTED_COUNTS
    assert all(x["direction"] == "DIRECTED" and x["automatic_inverse"] is False and x["automatic_transitive"] is False for x in new_relations.values())

    semantic_path = "docs/implementation/v0.1.1/basic-b10/semantic-relations.json"
    collocation_path = "docs/implementation/v0.1.1/basic-b10/collocations.json"
    semantic_doc, collocation_doc = load(ROOT / semantic_path), load(ROOT / collocation_path)
    semantic_sha, collocation_sha = sha((ROOT / semantic_path).read_bytes()), sha((ROOT / collocation_path).read_bytes())
    expected_groups = collections.defaultdict(list)
    expected_sidecar_provenance = collections.defaultdict(list)
    source_ids = set()
    for i, item in enumerate(semantic_doc["relations"]):
        relation_type, field, value = semantic_context(item)
        source_id = item["id"]
        source_ids.add(source_id)
        expected_groups[(relation_type, field, value)].append(source_id)
        relation = new_relations["H03.V012.REL." + source_id]
        claim = new_claims["H03.V012.CLAIM." + source_id]
        expected_pair = sorted([item["left_ref"]["stable_id"], item["right_ref"]["stable_id"]])
        assert [relation["from_ref"]["stable_id"], relation["to_ref"]["stable_id"]] == expected_pair
        condition_id = f"H03.V012.COND.{relation_type.upper()}.{value}"
        assert relation["condition_refs"][0]["stable_id"] == condition_id
        assert relation["claim_refs"][0]["stable_id"] == claim["stable_id"]
        assert claim["claim_type"] == {
            "antonym_in_dimension":"ANTONYM_IN_DIMENSION_CANDIDATE",
            "near_synonym_comparison":"NEAR_SYNONYM_COMPARISON_CANDIDATE",
            "usage_contrast":"USAGE_CONTRAST_CANDIDATE",
        }[relation_type]
        assert claim["statement"] == item["distinction"]
        sidecar_prov = {"source_path": semantic_path, "source_sha256": semantic_sha, "json_pointer": f"/relations/{i}", "source_status": "B10_SIDECAR_CANDIDATE_NOT_CANONICAL_RELATION"}
        expected_sidecar_provenance[(relation_type, field, value)].append(sidecar_prov)
        assert sidecar_prov in relation["provenance"] and sidecar_prov in claim["provenance"]
        assert relation["provenance"] == claim["provenance"]
        assert relation["conditions"] == claim["conditions"] and relation["negative_boundary"] == claim["negative_boundary"]
        assert new_conditions[condition_id]["clauses"] == [{"field": field, "op": "EQ", "value": value}]

    for i, item in enumerate(collocation_doc["collocations"]):
        source_id = item["id"]
        source_ids.add(source_id)
        relation_type, field, value = "collocation_component", "collocation_pattern", item["pattern"]
        expected_groups[(relation_type, field, value)].append(source_id)
        relation = new_relations["H03.V012.REL." + source_id]
        claim = new_claims["H03.V012.CLAIM." + source_id]
        components = item["components"]
        assert relation["from_ref"]["stable_id"] == components[0]["sense_ref"]["stable_id"]
        assert relation["to_ref"]["stable_id"] == components[1]["sense_ref"]["stable_id"]
        condition_id = f"H03.V012.COND.{relation_type.upper()}.{value}"
        assert relation["condition_refs"][0]["stable_id"] == condition_id
        assert relation["claim_refs"][0]["stable_id"] == claim["stable_id"]
        sidecar_prov = {"source_path": collocation_path, "source_sha256": collocation_sha, "json_pointer": f"/collocations/{i}", "source_status": "B10_SIDECAR_CANDIDATE_NOT_CANONICAL_RELATION"}
        expected_sidecar_provenance[(relation_type, field, value)].append(sidecar_prov)
        assert sidecar_prov in relation["provenance"] and sidecar_prov in claim["provenance"]
        assert relation["provenance"] == claim["provenance"]
        assert relation["conditions"] == claim["conditions"] and relation["negative_boundary"] == claim["negative_boundary"]
        assert new_conditions[condition_id]["clauses"] == [{"field": field, "op": "EQ", "value": value}]

    assert len(source_ids) == 51
    assert len(new_conditions) == len(expected_groups) == 32
    for key, source_group in expected_groups.items():
        relation_type, field, value = key
        condition_id = f"H03.V012.COND.{relation_type.upper()}.{value}"
        condition = new_conditions[condition_id]
        expected_claims = sorted("H03.V012.CLAIM." + sid for sid in source_group)
        assert [r["stable_id"] for r in condition["claim_refs"]] == expected_claims
        assert {prov_key(x) for x in condition["provenance"]} == {prov_key(x) for x in expected_sidecar_provenance[key]}
        for sid in source_group:
            relation = new_relations["H03.V012.REL." + sid]
            claim = new_claims["H03.V012.CLAIM." + sid]
            assert relation["condition_refs"][0]["stable_id"] == condition_id
            assert claim["status"] == relation["status"] == condition["status"] == "CANDIDATE"
            assert claim["stable_id"] in expected_claims

    # Every provenance pointer is exact and hash-pinned; no synthetic typed Source/Locator is added.
    provenance_paths = {}
    for row in new_rows:
        for p in row["provenance"]:
            source = ROOT / p["source_path"]
            assert source.is_file(), p
            actual = sha(source.read_bytes())
            assert actual == p["source_sha256"], (p["source_path"], actual, p["source_sha256"])
            pointer(load(source), p["json_pointer"])
            provenance_paths[p["source_path"]] = p["source_sha256"]

    h04_relations = [x for x in records["H04"] if x["kind"] == "Relation"]
    assert len(h04_relations) == 245 and {x["relation_type"] for x in h04_relations} == {"scope_topic"}
    assert not any(x["relation_type"] in {"necessary_prerequisite", "recommended_sequence"} for x in new_relations.values())
    b12 = load(ROOT / "docs/implementation/v0.1.1/basic-b12/construction-lexical-map.json")
    assert len(b12["mappings"]) == 72
    assert sum(len(x["lexical_occurrences"]) for x in b12["mappings"]) == 375
    assert sum(len(x["unmapped_spans"]) for x in b12["mappings"]) == 14
    assert sum(len(x["ambiguous_spans"]) for x in b12["mappings"]) == 0

    build = load(RESULTS)
    assert build["status"] == "B16_BUILT_CANDIDATE_RELATION_SUCCESSOR"
    assert build["version"] == NEW_VERSION and build["manifest_sha256"] == sha(manifest_path.read_bytes())
    assert build["output_records"] == 7055 and build["typed_refs"] == 10591 and build["added_records"] == 136
    assert build["added_kind_counts"] == {"Claim":51,"ConditionSpec":32,"Relation":51,"Requirement":1,"Topic":1}
    assert build["relation_type_counts"] == EXPECTED_COUNTS
    assert build["condition_spec_count"] == 32 and build["distinct_context_values"] == 32
    assert build["semantic_example_attestations"] == 50 and build["collocation_project_example_attestations"] == 86
    assert build["rights"] == "HOLD" and build["official_hsk_membership"] == "UNKNOWN_HOLD"

    result = {
        "status": "PASS_SCOPED",
        "package_version": NEW_VERSION,
        "records": len(all_records),
        "typed_refs": len(all_refs),
        "local_refs_rebound": len(local_refs),
        "external_dependency_refs": len(external_refs),
        "new_records": dict(sorted(new_counts.items())),
        "new_relations_by_type": dict(sorted(relation_counts.items())),
        "condition_groups": len(new_conditions),
        "source_example_attestations": {"semantic_relation_examples":50,"collocation_examples":86,"total":136},
        "source_files_hash_verified": len(provenance_paths),
        "existing_B15_records_preserved": True,
        "existing_H04_scope_topic_relations": 245,
        "B12_exact_map": {"constructions":72,"occurrences":375,"unmapped":14,"ambiguous":0},
        "new_lexemes": 0,
        "new_senses": 0,
        "all_new_records_candidate": True,
        "automatic_inverse": False,
        "automatic_transitive": False,
        "unknown_condition": "HOLD",
        "rights": "HOLD",
        "official_hsk_membership": "UNKNOWN_HOLD",
        "learner_outcome_validation": "NOT_TESTED",
        "sqlite_consumer": "NOT_RUN",
        "limits": [
            "Package structure, provenance and exact endpoint mappings verified; this is not independent semantic qualification.",
            "Project-authored examples do not establish natural-corpus frequency.",
            "No HSK prerequisite or recommended-sequence edge is inferred.",
            "SQLite consumer acceptance is recorded separately by T05."
        ]
    }
    out = ROOT / "docs/implementation/v0.1.2/package-verification.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
