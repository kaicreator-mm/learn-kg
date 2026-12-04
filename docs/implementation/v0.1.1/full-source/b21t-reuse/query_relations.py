#!/usr/bin/env python3
"""Bounded exact-pair relation lookup for Learn-KG HSK v0.1.2.

No fuzzy matching, inverse materialization, transitive closure or qualification upgrade.
"""
from __future__ import annotations
from typing import Any, Iterable

NEW_VERSION = "0.1.2-hsk-integrated-b16"
ACTIVE_STATUSES = {"CANDIDATE", "QUALIFIED"}

def _is_ref(value: Any, kind: str) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"package_id", "version", "kind", "owner", "stable_id"}
        and value.get("package_id") == "chinese"
        and value.get("version") == NEW_VERSION
        and value.get("kind") == kind
        and value.get("owner") == "H03"
        and isinstance(value.get("stable_id"), str)
        and bool(value["stable_id"])
    )

def _pair_key(a: dict, b: dict) -> tuple[str, str]:
    return tuple(sorted((a["stable_id"], b["stable_id"])))

def _evaluate_condition(condition: dict, context: dict, query_contract: dict) -> str:
    if condition.get("unknown") != "HOLD" or condition.get("combination") != "ALL":
        return "HOLD"
    clauses = condition.get("clauses")
    if not isinstance(clauses, list) or not clauses:
        return "HOLD"
    fields = query_contract["context_fields"]
    for clause in clauses:
        if not isinstance(clause, dict) or clause.get("op") != "EQ":
            return "HOLD"
        field = clause.get("field")
        if field not in fields:
            return "HOLD"
        if field not in context:
            return "HOLD_MISSING_CONTEXT"
        value = context[field]
        if not isinstance(value, str) or value not in fields[field]["allowed_values"]:
            return "HOLD"
        if value != clause.get("value"):
            return "NOT_APPLICABLE"
    return "CANDIDATE_CONTEXT_MATCH"

def _result(query_status: str, context_result: str, **extra) -> dict:
    return {"query_status": query_status, "context_result": context_result, **extra}

def lookup_relation(
    records: Iterable[dict],
    relation_type: str,
    from_ref: dict,
    to_ref: dict,
    context: dict | None,
    vocabulary: dict,
    query_contract: dict,
) -> dict:
    """Return one exact candidate relation or a fail-closed result."""
    if relation_type not in vocabulary["relation_types"]:
        return _result("REJECT_UNSUPPORTED_RELATION_TYPE", "HOLD", status=None)

    rows = list(records)
    senses: dict[str, dict] = {}
    claims: dict[str, dict] = {}
    conditions: dict[str, dict] = {}
    duplicate_keys = set()
    relations = []
    for record in rows:
        if not isinstance(record, dict):
            continue
        kind = record.get("kind")
        stable_id = record.get("stable_id")
        target = {"Sense": senses, "Claim": claims, "ConditionSpec": conditions}.get(kind)
        if target is not None and isinstance(stable_id, str):
            if stable_id in target and target[stable_id] != record:
                duplicate_keys.add((kind, stable_id))
            else:
                target[stable_id] = record
        if kind == "Relation" and record.get("relation_type") == relation_type:
            if record.get("status") in ACTIVE_STATUSES | {"HOLD"}:
                relations.append(record)

    if not _is_ref(from_ref, "Sense") or not _is_ref(to_ref, "Sense"):
        return _result("REJECT_INVALID_ENDPOINT", "REJECT_INVALID_ENDPOINT", status=None)
    for endpoint in (from_ref, to_ref):
        sense = senses.get(endpoint["stable_id"])
        if sense is None or ("Sense", endpoint["stable_id"]) in duplicate_keys or sense.get("owner") != endpoint["owner"]:
            return _result("REJECT_INVALID_ENDPOINT", "REJECT_INVALID_ENDPOINT", status=None)
    if not isinstance(context, dict):
        context = {}

    symmetric = set(query_contract["lookup"]["symmetric_types"])
    ordered = set(query_contract["lookup"]["ordered_types"])
    if (relation_type in symmetric) == (relation_type in ordered):
        return _result("REJECT_UNSUPPORTED_RELATION_TYPE", "HOLD", status=None)

    pair = _pair_key(from_ref, to_ref) if relation_type in symmetric else (from_ref["stable_id"], to_ref["stable_id"])
    candidates = []
    for relation in relations:
        a, b = relation.get("from_ref"), relation.get("to_ref")
        if not isinstance(a, dict) or not isinstance(b, dict):
            continue
        if not isinstance(a.get("stable_id"), str) or not isinstance(b.get("stable_id"), str):
            continue
        candidate_pair = _pair_key(a, b) if relation_type in symmetric else (a["stable_id"], b["stable_id"])
        if candidate_pair == pair:
            candidates.append(relation)

    if not candidates:
        return _result("NO_MATCH", "NOT_APPLICABLE", status=None)

    matching = []
    holds = []
    for relation in candidates:
        if relation.get("status") == "HOLD":
            holds.append("HOLD")
            continue
        stored_from, stored_to = relation.get("from_ref"), relation.get("to_ref")
        if (
            not _is_ref(stored_from, "Sense")
            or not _is_ref(stored_to, "Sense")
            or stored_from["stable_id"] not in senses
            or stored_to["stable_id"] not in senses
            or ("Sense", stored_from["stable_id"]) in duplicate_keys
            or ("Sense", stored_to["stable_id"]) in duplicate_keys
            or relation.get("direction") != "DIRECTED"
            or relation.get("automatic_inverse") is not False
            or relation.get("automatic_transitive") is not False
            or not relation.get("negative_boundary")
            or not relation.get("provenance")
        ):
            holds.append("HOLD")
            continue
        if relation_type in symmetric and stored_from["stable_id"] > stored_to["stable_id"]:
            holds.append("HOLD")
            continue

        typed_condition_refs = relation.get("condition_refs")
        if not isinstance(typed_condition_refs, list) or not typed_condition_refs:
            holds.append("HOLD")
            continue
        resolved_conditions = []
        invalid = False
        for typed_ref in typed_condition_refs:
            if not _is_ref(typed_ref, "ConditionSpec"):
                invalid = True
                break
            condition_id = typed_ref["stable_id"]
            condition = conditions.get(condition_id)
            if (
                condition is None
                or ("ConditionSpec", condition_id) in duplicate_keys
                or condition.get("status") not in ACTIVE_STATUSES
                or not condition.get("provenance")
            ):
                invalid = True
                break
            resolved_conditions.append(condition)
        if invalid or not resolved_conditions:
            holds.append("HOLD")
            continue

        outcomes = [_evaluate_condition(condition, context, query_contract) for condition in resolved_conditions]
        if "HOLD_MISSING_CONTEXT" in outcomes:
            holds.append("HOLD_MISSING_CONTEXT")
            continue
        if "HOLD" in outcomes:
            holds.append("HOLD")
            continue
        if "NOT_APPLICABLE" in outcomes:
            continue
        if not all(outcome == "CANDIDATE_CONTEXT_MATCH" for outcome in outcomes):
            holds.append("HOLD")
            continue

        typed_claim_refs = relation.get("claim_refs")
        if not isinstance(typed_claim_refs, list) or not typed_claim_refs:
            holds.append("HOLD")
            continue
        resolved_claims = []
        for typed_ref in typed_claim_refs:
            if not _is_ref(typed_ref, "Claim"):
                invalid = True
                break
            claim_id = typed_ref["stable_id"]
            claim = claims.get(claim_id)
            if (
                claim is None
                or ("Claim", claim_id) in duplicate_keys
                or claim.get("status") not in ACTIVE_STATUSES
                or not claim.get("provenance")
            ):
                invalid = True
                break
            resolved_claims.append(claim)
        if invalid or not resolved_claims:
            holds.append("HOLD")
            continue

        claim_ids = {claim["stable_id"] for claim in resolved_claims}
        condition_claim_ids = set()
        for condition in resolved_conditions:
            refs = condition.get("claim_refs")
            if not isinstance(refs, list) or not refs:
                invalid = True
                break
            current_ids = set()
            for claim_ref in refs:
                if not _is_ref(claim_ref, "Claim"):
                    invalid = True
                    break
                claim_id = claim_ref["stable_id"]
                target = claims.get(claim_id)
                if (
                    target is None
                    or ("Claim", claim_id) in duplicate_keys
                    or target.get("status") not in ACTIVE_STATUSES
                    or not target.get("provenance")
                ):
                    invalid = True
                    break
                current_ids.add(claim_id)
            if invalid or not claim_ids.issubset(current_ids):
                invalid = True
                break
            condition_claim_ids.update(current_ids)
        if invalid:
            holds.append("HOLD")
            continue
        matching.append((relation, resolved_conditions, resolved_claims))

    # More than one applicable claim for the same exact pair/context is a conflict.
    if len(matching) > 1:
        return _result("HOLD_CONFLICT", "HOLD_CONFLICT", status=None)
    # Never let one valid candidate hide a malformed, held or incomplete competing candidate.
    if holds:
        outcome = "HOLD_MISSING_CONTEXT" if "HOLD_MISSING_CONTEXT" in holds else "HOLD"
        return _result(outcome, outcome, status=None)
    if len(matching) == 1:
        relation, resolved_conditions, resolved_claims = matching[0]
        return _result(
            "FOUND",
            "CANDIDATE_CONTEXT_MATCH",
            status=relation["status"],
            relation_type=relation_type,
            relation={
                "stable_id": relation["stable_id"],
                "direction": relation["direction"],
                "from_ref": relation["from_ref"],
                "to_ref": relation["to_ref"],
                "conditions": relation["conditions"],
                "negative_boundary": relation["negative_boundary"],
                "provenance": relation["provenance"],
            },
            claim_refs=relation["claim_refs"],
            condition_refs=relation["condition_refs"],
            claims=[{
                "stable_id": claim["stable_id"],
                "statement": claim["statement"],
                "status": claim["status"],
                "source_status": claim["source_status"],
                "conditions": claim["conditions"],
                "negative_boundary": claim["negative_boundary"],
                "provenance": claim["provenance"],
            } for claim in resolved_claims],
            condition_specs=[{
                "stable_id": condition["stable_id"],
                "combination": condition["combination"],
                "clauses": condition["clauses"],
                "unknown": condition["unknown"],
                "claim_refs": condition["claim_refs"],
                "negative_boundary": condition["negative_boundary"],
                "provenance": condition["provenance"],
            } for condition in resolved_conditions],
            provenance=relation["provenance"],
            inverse_materialized=False,
            transitive_closure=False,
        )
    return _result("NOT_APPLICABLE", "NOT_APPLICABLE", status=None)
