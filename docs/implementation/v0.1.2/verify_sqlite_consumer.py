#!/usr/bin/env python3
"""T05 actual importer + read-only SQLite consumer verification for v0.1.2."""
from __future__ import annotations

import collections
import hashlib
import json
import pathlib
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
D = ROOT / "docs/implementation/v0.1.2"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(D))

from tools.knowledge_import.importer import Importer, ManifestPin
from query_relations import lookup_relation

PACKAGE = "chinese"
VERSION = "0.1.2-hsk-integrated-b16"
ROOT_MANIFEST = "knowledge/v0.1.2/chinese-integrated-b16/chinese.manifest.json"
ROOT_MANIFEST_SHA = "a14eec8c73a8accf9a27b71b7b3a18255b295029d63121ccb0b06858ae55f451"

PINS = {
    ("chinese", VERSION): (ROOT_MANIFEST, ROOT_MANIFEST_SHA),
    ("evidence", "0.1.1-hsk-task-topic-b13"): (
        "knowledge/v0.1.1/hsk-task-topic-b13-evidence/evidence.manifest.json",
        "a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254",
    ),
    ("evidence", "0.1.1-hsk-legacy-exam-b14"): (
        "knowledge/v0.1.1/hsk-legacy-exam-b14-evidence/evidence.manifest.json",
        "677bd76b8744713affbdae56c7b4707d6be760b45336c8f39d69866c37bc8a39",
    ),
    ("evidence", "0.1.1-hsk-research-b15"): (
        "knowledge/v0.1.1/hsk-research-b15-evidence/evidence.manifest.json",
        "8e586b7db0642bb86257977fb2b7a8bf902329d042b1a4e5d93540d3bc864644",
    ),
}


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_hashes():
    folder = ROOT / "knowledge/v0.1.2/chinese-integrated-b16"
    paths = [
        folder / "chinese.manifest.json",
        folder / "H02.jsonl",
        folder / "H03.jsonl",
        folder / "H04.jsonl",
        folder / "README.md",
        D / "package-build-results.json",
        D / "package-verification.json",
    ]
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def schema_has_type(node, wanted):
    if not isinstance(node, dict):
        return False
    declared = node.get("type")
    if declared == wanted or (isinstance(declared, list) and wanted in declared):
        return True
    for key in ("anyOf", "oneOf", "allOf"):
        for child in node.get(key, []):
            if schema_has_type(child, wanted):
                return True
    return False


def fetch_kind(connection, mapping, schema, kind):
    spec = mapping["record_tables"][kind]
    table = spec["table"]
    fields = list(spec["fields"])
    columns = ["package_id", "version", "stable_id", "kind", "owner", *fields]
    sql = (
        "SELECT " + ",".join('"' + x + '"' for x in columns) +
        f' FROM "{table}" WHERE package_id=? AND version=?'
    )
    out = []
    for row in connection.execute(sql, (PACKAGE, VERSION)):
        record = dict(zip(columns, row))
        for field in fields:
            value = record[field]
            prop = schema["$defs"][kind]["properties"][field]
            if spec["fields"][field]["encoding"] == "CANONICAL_JSON":
                record[field] = json.loads(value)
            elif isinstance(prop.get("const"), bool) or prop.get("type") == "boolean":
                record[field] = json.loads(value)
        status = connection.execute(
            "SELECT status FROM local_registry WHERE package_id=? AND version=? AND stable_id=?",
            (PACKAGE, VERSION, record["stable_id"]),
        ).fetchone()
        need(status is not None, "SQLite row lacks local_registry status: " + record["stable_id"])
        record["status"] = status[0]
        out.append(record)
    return out


def assert_typed_ref(connection, origin_id, pointer, target):
    expected = (
        target["package_id"], target["version"], target["stable_id"],
        target["kind"], target["owner"],
    )
    typed = connection.execute(
        """SELECT target_package,target_version,target_id,expected_kind,expected_owner
           FROM typed_refs
           WHERE origin_package=? AND origin_version=? AND origin_id=? AND field_pointer=?""",
        (PACKAGE, VERSION, origin_id, pointer),
    ).fetchone()
    local = connection.execute(
        """SELECT target_package,target_version,target_id,expected_kind,expected_owner
           FROM local_ref_targets
           WHERE origin_package=? AND origin_version=? AND origin_id=? AND field_pointer=?""",
        (PACKAGE, VERSION, origin_id, pointer),
    ).fetchone()
    need(typed is not None and tuple(typed) == expected, "typed_refs mismatch " + origin_id + pointer)
    need(local is not None and tuple(local) == expected, "local_ref_targets mismatch " + origin_id + pointer)


def main():
    # Rebuild and verify twice against the exact checked-in package inputs.
    before = package_hashes()
    subprocess.run([sys.executable, str(D / "build_package.py")], cwd=ROOT, check=True, capture_output=True, text=True)
    subprocess.run([sys.executable, str(D / "verify_package.py")], cwd=ROOT, check=True, capture_output=True, text=True)
    after = package_hashes()
    need(before == after, "rebuild or structural verification was not byte-identical")

    catalog = {
        key: ManifestPin(path, digest)
        for key, (path, digest) in PINS.items()
    }
    importer = Importer(ROOT, mode="research", catalog=catalog)
    root_key = (PACKAGE, VERSION)
    import_summary = importer.run(root_key)
    package_summary = {tuple(x["package"]): x for x in import_summary["packages"]}
    root_summary = package_summary[root_key]
    need(root_summary["records"] == 7055, "actual importer root record count")
    need(root_summary["typed_refs"] == 10591, "actual importer root typed-ref count")
    need(import_summary["persistent_sqlite"] is False, "importer unexpectedly persisted SQLite")

    connections = dict(importer.connections)
    connection_checks = {}
    for key, connection in connections.items():
        need(connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1, "foreign keys disabled " + str(key))
        need(connection.execute("PRAGMA query_only").fetchone()[0] == 1, "query_only disabled " + str(key))
        need(connection.execute("PRAGMA integrity_check").fetchone() == ("ok",), "integrity check " + str(key))
        need(connection.execute("PRAGMA foreign_key_check").fetchall() == [], "foreign key violations " + str(key))
        db_list = connection.execute("PRAGMA database_list").fetchall()
        need(all(not row[2] for row in db_list), "SQLite database is not in-memory " + str(key))
        connection_checks["/".join(key)] = {
            "integrity_check": "ok",
            "foreign_key_violations": 0,
            "foreign_keys": True,
            "query_only": True,
            "database_paths": [row[2] for row in db_list],
        }

    connection = connections[root_key]
    mapping = importer.mapping
    schema = importer.schema
    vocab = load(D / "relation-vocabulary.json")
    query_contract = load(D / "context-query-contract.json")

    # Reconstruct query inputs from SQLite record tables, not from JSONL files.
    relations = fetch_kind(connection, mapping, schema, "Relation")
    claims = fetch_kind(connection, mapping, schema, "Claim")
    conditions = fetch_kind(connection, mapping, schema, "ConditionSpec")
    senses = fetch_kind(connection, mapping, schema, "Sense")
    records = relations + claims + conditions + senses
    by_id = {(r["kind"], r["stable_id"]): r for r in records}
    candidate_relations = [
        r for r in relations
        if r["stable_id"].startswith("H03.V012.REL.")
    ]
    need(len(candidate_relations) == 51, "SQLite candidate Relation count")
    relation_counts = collections.Counter(r["relation_type"] for r in candidate_relations)
    need(relation_counts == collections.Counter({
        "antonym_in_dimension": 11,
        "near_synonym_comparison": 7,
        "usage_contrast": 7,
        "collocation_component": 26,
    }), "SQLite relation type counts")

    # Verify every new endpoint and typed relation/claim/condition link in SQLite.
    typed_ref_checks = 0
    for relation in candidate_relations:
        for field in ("from_ref", "to_ref"):
            target = relation[field]
            need(target["kind"] == "Sense" and target["owner"] == "H03", "wrong endpoint kind/owner")
            assert_typed_ref(connection, relation["stable_id"], "/" + field, target)
            sense = connection.execute(
                """SELECT owner,kind FROM record_sense
                   WHERE package_id=? AND version=? AND stable_id=?""",
                (target["package_id"], target["version"], target["stable_id"]),
            ).fetchone()
            need(sense == ("H03", "Sense"), "endpoint Sense did not resolve in SQLite")
            typed_ref_checks += 1
        need(len(relation["claim_refs"]) == 1 and len(relation["condition_refs"]) == 1, "unexpected relation ref cardinality")
        assert_typed_ref(connection, relation["stable_id"], "/claim_refs/0", relation["claim_refs"][0])
        assert_typed_ref(connection, relation["stable_id"], "/condition_refs/0", relation["condition_refs"][0])
        typed_ref_checks += 2
        condition = by_id.get(("ConditionSpec", relation["condition_refs"][0]["stable_id"]))
        claim = by_id.get(("Claim", relation["claim_refs"][0]["stable_id"]))
        need(condition is not None and claim is not None, "SQLite evidence records did not resolve")
        need(condition["status"] == "CANDIDATE" and claim["status"] == "CANDIDATE", "new evidence status changed")
        need(relation["claim_refs"][0] in condition["claim_refs"], "ConditionSpec does not link the Relation Claim")

    condition_claim_ref_count = 0
    for condition in conditions:
        if condition["stable_id"].startswith("H03.V012.COND."):
            condition_claim_ref_count += len(condition["claim_refs"])
        for i, claim_ref in enumerate(condition["claim_refs"]):
            assert_typed_ref(connection, condition["stable_id"], f"/claim_refs/{i}", claim_ref)
            typed_ref_checks += 1
    need(condition_claim_ref_count == 51, "shared ConditionSpec Claim ref count")

    before_query_changes = connection.total_changes
    positive = 0
    symmetric_reverse = 0
    ordered_reverse_negative = 0
    for relation in candidate_relations:
        condition = by_id[("ConditionSpec", relation["condition_refs"][0]["stable_id"])]
        clause = condition["clauses"][0]
        context = {clause["field"]: clause["value"]}
        result = lookup_relation(
            records, relation["relation_type"], relation["from_ref"], relation["to_ref"],
            context, vocab, query_contract,
        )
        need(result["query_status"] == "FOUND", "SQLite positive lookup " + relation["stable_id"])
        need(result["context_result"] == "CANDIDATE_CONTEXT_MATCH", "SQLite context match " + relation["stable_id"])
        need(result["status"] == "CANDIDATE", "SQLite query upgraded candidate " + relation["stable_id"])
        need(result["relation"]["negative_boundary"] and result["provenance"], "SQLite query omitted negative boundary/provenance")
        need(result["claims"] and result["condition_specs"], "SQLite query omitted Claim/ConditionSpec")
        positive += 1

        if relation["relation_type"] in query_contract["lookup"]["symmetric_types"]:
            reverse = lookup_relation(
                records, relation["relation_type"], relation["to_ref"], relation["from_ref"],
                context, vocab, query_contract,
            )
            need(reverse["query_status"] == "FOUND", "SQLite symmetric reverse lookup")
            symmetric_reverse += 1
        else:
            reverse = lookup_relation(
                records, relation["relation_type"], relation["to_ref"], relation["from_ref"],
                context, vocab, query_contract,
            )
            need(reverse["query_status"] == "NO_MATCH", "SQLite ordered reverse lookup matched")
            ordered_reverse_negative += 1

    # Representative context and negative cases, evaluated over SQLite-loaded records.
    representatives = {}
    for relation in candidate_relations:
        representatives.setdefault(relation["relation_type"], relation)
    mismatch = missing = unknown = 0
    for relation_type, relation in representatives.items():
        condition = by_id[("ConditionSpec", relation["condition_refs"][0]["stable_id"])]
        clause = condition["clauses"][0]
        field = clause["field"]
        allowed = query_contract["context_fields"][field]["allowed_values"]
        alternative = next(x for x in allowed if x != clause["value"])

        result = lookup_relation(records, relation_type, relation["from_ref"], relation["to_ref"], {field: alternative}, vocab, query_contract)
        need(result["query_status"] == "NOT_APPLICABLE", "SQLite context mismatch did not fail closed")
        mismatch += 1

        result = lookup_relation(records, relation_type, relation["from_ref"], relation["to_ref"], {}, vocab, query_contract)
        need(result["query_status"] == "HOLD_MISSING_CONTEXT", "SQLite missing context did not HOLD")
        missing += 1

        result = lookup_relation(records, relation_type, relation["from_ref"], relation["to_ref"], {field: "__UNKNOWN__"}, vocab, query_contract)
        need(result["query_status"] == "HOLD", "SQLite unknown context did not HOLD")
        unknown += 1

    sample = representatives["antonym_in_dimension"]
    invalid = dict(sample["from_ref"])
    invalid["kind"] = "Lexeme"
    result = lookup_relation(records, "antonym_in_dimension", invalid, sample["to_ref"], {"semantic_dimension": "SIZE"}, vocab, query_contract)
    need(result["query_status"] == "REJECT_INVALID_ENDPOINT", "SQLite invalid endpoint accepted")

    result = lookup_relation(records, "converse_in_context", sample["from_ref"], sample["to_ref"], {"semantic_dimension": "SIZE"}, vocab, query_contract)
    need(result["query_status"] == "REJECT_UNSUPPORTED_RELATION_TYPE", "unsupported relation type accepted")

    unresolved = dict(sample["from_ref"])
    unresolved["stable_id"] = "H03.V012.SENSE.DOES_NOT_EXIST"
    result = lookup_relation(records, "antonym_in_dimension", unresolved, sample["to_ref"], {"semantic_dimension": "SIZE"}, vocab, query_contract)
    need(result["query_status"] == "REJECT_INVALID_ENDPOINT", "unresolved input Sense accepted")

    # Competing held candidates and conflicting Claims must never be hidden by a valid row.
    held_rows = list(records)
    held = dict(sample)
    held["stable_id"] = "H03.V012.REL.SQLITE.MATCH_PLUS_HOLD.TEST"
    held["condition_refs"] = []
    held_rows.append(held)
    sample_condition = by_id[("ConditionSpec", sample["condition_refs"][0]["stable_id"])]
    sample_clause = sample_condition["clauses"][0]
    held_context = {sample_clause["field"]: sample_clause["value"]}
    result = lookup_relation(held_rows, "antonym_in_dimension", sample["from_ref"], sample["to_ref"], held_context, vocab, query_contract)
    need(result["query_status"] == "HOLD", "valid SQLite candidate hid a held competitor")

    conflict_pair = None
    for left in candidate_relations:
        for right in candidate_relations:
            if left["stable_id"] != right["stable_id"] and left["relation_type"] == right["relation_type"] and left["condition_refs"] == right["condition_refs"]:
                conflict_pair = (left, right)
                break
        if conflict_pair:
            break
    need(conflict_pair is not None, "no shared ConditionSpec group for conflict test")
    left, right = conflict_pair
    conflicting_rows = list(records)
    conflicting = dict(left)
    conflicting["stable_id"] = "H03.V012.REL.SQLITE.CONFLICTING_SOURCE_CLAIM.TEST"
    conflicting["claim_refs"] = right["claim_refs"]
    conflicting_rows.append(conflicting)
    condition = by_id[("ConditionSpec", left["condition_refs"][0]["stable_id"])]
    conflict_context = {condition["clauses"][0]["field"]: condition["clauses"][0]["value"]}
    result = lookup_relation(conflicting_rows, left["relation_type"], left["from_ref"], left["to_ref"], conflict_context, vocab, query_contract)
    need(result["query_status"] == "HOLD_CONFLICT", "conflicting SQLite source Claims not held")

    # Unrelated exact Sense endpoints must not acquire an inferred edge.
    ant_relations = [r for r in candidate_relations if r["relation_type"] == "antonym_in_dimension"]
    left = ant_relations[0]["from_ref"]
    right = ant_relations[1]["from_ref"]
    result = lookup_relation(records, "antonym_in_dimension", left, right, {"semantic_dimension": "SIZE"}, vocab, query_contract)
    need(result["query_status"] == "NO_MATCH", "unrelated pair inferred")

    after_query_changes = connection.total_changes
    need(after_query_changes == before_query_changes, "SQLite query path mutated the database")
    need(connection.execute("PRAGMA query_only").fetchone()[0] == 1, "query_only changed during consumption")

    counts = {
        "local_registry": connection.execute(
            "SELECT COUNT(*) FROM local_registry WHERE package_id=? AND version=?", root_key
        ).fetchone()[0],
        "typed_refs": connection.execute(
            "SELECT COUNT(*) FROM typed_refs WHERE origin_package=? AND origin_version=?", root_key
        ).fetchone()[0],
        "local_ref_targets": connection.execute(
            "SELECT COUNT(*) FROM local_ref_targets WHERE origin_package=? AND origin_version=?", root_key
        ).fetchone()[0],
        "external_dependency_refs": connection.execute(
            """SELECT COUNT(*) FROM typed_refs
               WHERE origin_package=? AND origin_version=?
               AND NOT (target_package=? AND target_version=?)""",
            (*root_key, *root_key),
        ).fetchone()[0],
        "relations": connection.execute(
            "SELECT COUNT(*) FROM record_relation WHERE package_id=? AND version=?", root_key
        ).fetchone()[0],
        "claims": connection.execute(
            "SELECT COUNT(*) FROM record_claim WHERE package_id=? AND version=?", root_key
        ).fetchone()[0],
        "condition_specs": connection.execute(
            "SELECT COUNT(*) FROM record_conditionspec WHERE package_id=? AND version=?", root_key
        ).fetchone()[0],
    }
    need(counts["local_registry"] == 7055, "SQLite registry count")
    need(counts["typed_refs"] == 10591 and counts["local_ref_targets"] == 10329 and counts["external_dependency_refs"] == 262, "SQLite typed-ref counts")
    need(counts["relations"] == 296 and counts["condition_specs"] == 32, "SQLite record table counts")

    # All databases are closed by the existing importer; no file-backed DB remains.
    connection_objects = list(connections.values())
    importer.close()
    closed = True
    for c in connection_objects:
        try:
            c.execute("SELECT 1").fetchone()
            closed = False
        except sqlite3.ProgrammingError:
            pass
    need(closed, "Importer did not close every SQLite connection")

    result = {
        "status": "T05_SQLITE_CONSUMER_PASS_SCOPED",
        "import_mode": "research_candidate_only",
        "package_version": VERSION,
        "imported_package_count": len(import_summary["packages"]),
        "imported_packages": import_summary["packages"],
        "root_sqlite_counts": counts,
        "connection_checks": connection_checks,
        "candidate_relation_counts": dict(sorted(relation_counts.items())),
        "positive_candidate_queries": positive,
        "symmetric_reverse_queries": symmetric_reverse,
        "ordered_reverse_negative_queries": ordered_reverse_negative,
        "context_mismatch_cases": mismatch,
        "missing_context_hold_cases": missing,
        "unknown_context_hold_cases": unknown,
        "wrong_endpoint_rejected": True,
        "unresolved_input_sense_rejected": True,
        "held_competitor_blocks_found": True,
        "conflicting_source_claims_hold": True,
        "shared_condition_claim_refs": condition_claim_ref_count,
        "unsupported_relation_type_rejected": True,
        "unrelated_pair_no_match": True,
        "typed_ref_checks": typed_ref_checks,
        "query_database_mutations": 0,
        "all_connections_closed": True,
        "persistent_sqlite": False,
        "rebuild_byte_identical": True,
        "qualification_upgrade": False,
        "inverse_materialization": False,
        "transitive_closure": False,
        "rights": "HOLD",
        "official_hsk_membership": "UNKNOWN_HOLD",
        "independent_external_professional_acceptance": "NOT_PERFORMED",
        "learner_outcome_validation": "NOT_TESTED",
    }
    out = D / "t05-sqlite-consumer-verification.json"
    out.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
