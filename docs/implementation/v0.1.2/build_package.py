#!/usr/bin/env python3
"""Build the v0.1.2 HSK relation successor as an exact B15 package snapshot."""
import collections
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[3]
D = pathlib.Path(__file__).resolve().parent
B15 = ROOT / "knowledge/v0.1.1/chinese-integrated-b15"
OUT = ROOT / "knowledge/v0.1.2/chinese-integrated-b16"
V = "0.1.2-hsk-integrated-b16"
BV = "0.1.1-hsk-integrated-b15"
B15_MANIFEST_SHA = "601d23c62d3023a7584cb1362988ae9070b58950808c302faaa8d707be26b8db"
SEM_PATH = "docs/implementation/v0.1.1/basic-b10/semantic-relations.json"
COL_PATH = "docs/implementation/v0.1.1/basic-b10/collocations.json"
BUILD_PATH = "docs/implementation/v0.1.1/basic-b10/sidecar-build-results.json"
VOCAB_PATH = "docs/implementation/v0.1.2/relation-vocabulary.json"
SEM_SHA = "6ddef0132bc2b1bce0400607b590b4a1f2f308c1ec692905caff0fe193421d9f"
COL_SHA = "3a075dabdc6c6afdbef113656fe7925120fa96012dca2edac9c47534b7185d94"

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

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def sha(path):
    return sha_bytes(path.read_bytes())

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def jsonl_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def ref(kind, owner, stable_id):
    return {
        "package_id": "chinese", "version": V, "kind": kind,
        "owner": owner, "stable_id": stable_id
    }

def is_ref(x):
    return isinstance(x, dict) and set(x) == {
        "package_id", "version", "kind", "owner", "stable_id"
    }

def rewrite_refs(x):
    if isinstance(x, list):
        return [rewrite_refs(v) for v in x]
    if isinstance(x, dict):
        if is_ref(x) and x["package_id"] == "chinese":
            need(x["version"] == BV, "unexpected B15 Chinese ref " + x["stable_id"])
            return {**x, "version": V}
        return {k: rewrite_refs(v) for k, v in x.items()}
    return x

def refs(x):
    if isinstance(x, dict):
        if is_ref(x):
            yield x
        else:
            for value in x.values():
                yield from refs(value)
    elif isinstance(x, list):
        for value in x:
            yield from refs(value)

def pointer(document, json_pointer):
    if json_pointer == "":
        return document
    need(json_pointer.startswith("/"), "invalid JSON pointer " + json_pointer)
    value = document
    for raw in json_pointer[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            value = value[int(token)]
        else:
            value = value[token]
    return value

def unique_provenance(items):
    by_key = {}
    for item in items:
        key = (item["source_path"], item["source_sha256"], item["json_pointer"], item["source_status"])
        by_key[key] = item
    return [by_key[k] for k in sorted(by_key)]

def make_prov(path, pointer_value, status):
    full = ROOT / path
    need(full.is_file(), "missing provenance source " + path)
    raw = full.read_bytes()
    document = json.loads(raw.decode("utf-8"))
    pointer(document, pointer_value)
    return {
        "source_path": path,
        "source_sha256": sha_bytes(raw),
        "json_pointer": pointer_value,
        "source_status": status,
    }

def source_example_prov(examples):
    out = []
    for example in examples:
        source = example["source"]
        out.append({
            "source_path": source["source_path"],
            "source_sha256": source["source_sha256"],
            "json_pointer": source["json_pointer"],
            "source_status": source["source_status"],
        })
    return out

def context_for_semantic(item):
    pair = (item["left_form"], item["right_form"])
    if item["relation_type"] == "ANTONYM_PAIR_CANDIDATE":
        return "antonym_in_dimension", "semantic_dimension", item["dimension"]
    if item["relation_type"] == "NEAR_SYNONYM_CANDIDATE":
        need(pair in NEAR_CONTEXT, "unmapped near-synonym pair " + repr(pair))
        return "near_synonym_comparison", "comparison_context", NEAR_CONTEXT[pair]
    if item["relation_type"] == "USAGE_CONTRAST_CANDIDATE":
        need(pair in USAGE_CONTEXT, "unmapped usage-contrast pair " + repr(pair))
        return "usage_contrast", "contrast_function", USAGE_CONTEXT[pair]
    raise ValueError("unsupported semantic candidate type " + item["relation_type"])

def main():
    b15_manifest_path = B15 / "chinese.manifest.json"
    need(sha(b15_manifest_path) == B15_MANIFEST_SHA, "B15 manifest pin mismatch")
    b15_manifest = load(b15_manifest_path)
    need(b15_manifest["package_id"] == "chinese" and b15_manifest["version"] == BV, "B15 manifest identity")
    need(b15_manifest["status"] == "CANDIDATE" and b15_manifest["rights"] == "HOLD", "B15 status/rights")
    base_rows = []
    for entry in b15_manifest["files"]:
        full = B15 / entry["path"]
        need(sha(full) == entry["sha256"], "B15 file hash " + entry["path"])
        if entry["format"] == "JSONL_RECORDS":
            rows = jsonl_rows(full)
            need(len(rows) == entry["record_count"], "B15 file count " + entry["path"])
            base_rows.extend(rows)
    base_idx = {(r["kind"], r["stable_id"]): r for r in base_rows}
    need(len(base_idx) == len(base_rows) == 6919, "B15 duplicate/record count")

    sem_full = ROOT / SEM_PATH
    col_full = ROOT / COL_PATH
    need(sha(sem_full) == SEM_SHA, "B10 semantic sidecar pin")
    need(sha(col_full) == COL_SHA, "B10 collocation sidecar pin")
    sidecar_build = load(ROOT / BUILD_PATH)
    need(sidecar_build["hashes"]["semantic-relations.json"] == SEM_SHA, "B10 semantic build hash")
    need(sidecar_build["hashes"]["collocations.json"] == COL_SHA, "B10 collocation build hash")
    semantic = load(sem_full)["relations"]
    collocations = load(col_full)["collocations"]
    need(len(semantic) == 25 and len(collocations) == 26, "B10 candidate denominator")

    vocab = load(ROOT / VOCAB_PATH)
    allowed = {
        name: set(spec["allowed_context_values"])
        for name, spec in vocab["relation_types"].items()
    }

    inherited = [rewrite_refs(r) for r in base_rows]
    idx = {(r["kind"], r["stable_id"]): r for r in inherited}
    need(len(idx) == len(inherited), "B16 inherited duplicate IDs")

    candidates = []
    for i, item in enumerate(semantic):
        relation_type, field, value = context_for_semantic(item)
        need(value in allowed[relation_type], "context value not in vocabulary " + item["id"])
        left = item["left_ref"]
        right = item["right_ref"]
        for endpoint in (left, right):
            need(endpoint["package_id"] == "chinese" and endpoint["owner"] == "H03" and endpoint["kind"] == "Sense", "semantic endpoint scope " + item["id"])
            target = idx.get(("Sense", endpoint["stable_id"]))
            need(target is not None and target["owner"] == "H03", "unresolved semantic Sense " + endpoint["stable_id"])
        candidates.append({
            "source_id": item["id"], "source_path": SEM_PATH, "source_pointer": f"/relations/{i}",
            "source_status": "B10_SIDECAR_CANDIDATE_NOT_CANONICAL_RELATION",
            "relation_type": relation_type, "context_field": field, "context_value": value,
            "from_stable_id": left["stable_id"], "to_stable_id": right["stable_id"],
            "pair_mode": "SYMMETRIC_CANONICAL_PAIR",
            "forms": [item["left_form"], item["right_form"]],
            "statement": item["distinction"], "conditions": list(item["conditions"]),
            "negative_boundary": item["negative_boundary"],
            "examples": list(item["source_examples"]),
        })

    for i, item in enumerate(collocations):
        need(len(item["components"]) == 2, "unexpected collocation component arity " + item["id"])
        value = item["pattern"]
        need(value in allowed["collocation_component"], "collocation pattern not in vocabulary " + value)
        endpoints = [component["sense_ref"] for component in item["components"]]
        for endpoint in endpoints:
            need(endpoint["package_id"] == "chinese" and endpoint["owner"] == "H03" and endpoint["kind"] == "Sense", "collocation endpoint scope " + item["id"])
            target = idx.get(("Sense", endpoint["stable_id"]))
            need(target is not None and target["owner"] == "H03", "unresolved collocation Sense " + endpoint["stable_id"])
        candidates.append({
            "source_id": item["id"], "source_path": COL_PATH, "source_pointer": f"/collocations/{i}",
            "source_status": "B10_SIDECAR_CANDIDATE_NOT_CANONICAL_RELATION",
            "relation_type": "collocation_component", "context_field": "collocation_pattern", "context_value": value,
            "from_stable_id": endpoints[0]["stable_id"], "to_stable_id": endpoints[1]["stable_id"],
            "pair_mode": "ORDERED_COMPONENTS",
            "forms": [component["form"] for component in item["components"]],
            "phrase": item["phrase"], "statement": (
                f"候选搭配「{item['phrase']}」按 sidecar 顺序关联 "
                f"{item['components'][0]['form']} → {item['components'][1]['form']}；"
                f"pattern={value}。此记录只表示项目原创示例中的候选搭配，不表示自然语料频率。"
            ),
            "conditions": list(item["conditions"]),
            "negative_boundary": item["negative_boundary"],
            "examples": list(item["examples"]),
        })

    condition_groups = collections.defaultdict(list)
    for candidate in candidates:
        condition_groups[(candidate["relation_type"], candidate["context_field"], candidate["context_value"])].append(candidate)
    need(len(condition_groups) == 32, "expected 32 distinct bounded context conditions")

    topic_id = "H03.V012.TOPIC.RELATION_CANDIDATES"
    requirement_id = "H03.V012.REQ.RELATION_CANDIDATES"
    topic_provenance = [make_prov(VOCAB_PATH, "/scope", "V012_OWNER_DESIGN_CANDIDATE_SCOPE")]
    requirement_provenance = [make_prov(VOCAB_PATH, "/record_contract", "V012_OWNER_DESIGN_CANDIDATE_CONTRACT")]
    topic = {
        "kind": "Topic", "stable_id": topic_id, "owner": "H03", "status": "CANDIDATE",
        "conditions": ["仅覆盖当前已盘点的 HSK 1–3 B09/B10 语义关系与搭配候选。"],
        "negative_boundary": "不表示官方 HSK 成员资格、HSK 全量覆盖或独立专业资格；其他具体学科不在本包。",
        "provenance": topic_provenance,
        "label": "HSK 1–3 语义关系候选与有界搭配",
        "depth": 1, "parent_ref": None,
    }
    requirement = {
        "kind": "Requirement", "stable_id": requirement_id, "owner": "H03", "status": "CANDIDATE",
        "conditions": [
            "只使用已对账的 B09/B10 25 组语义候选和 26 组搭配候选。",
            "复用 v0.1.1 的精确 Sense，不新增或合并 Lexeme/Sense/Construction。",
            "所有新增 Claim、Relation、ConditionSpec 保持 CANDIDATE；未知条件按 HOLD。",
        ],
        "negative_boundary": "本 Requirement 仅记录候选包的交付范围，不代表官方 HSK 词表、自然语料频率、专业确认、权利授权或学习效果。",
        "provenance": requirement_provenance,
        "topic_ref": ref("Topic", "H03", topic_id),
        "scope": "将已核对的 HSK 1–3 语义关系与搭配候选转为可追溯、可查询的候选 Relation/ConditionSpec 记录。",
        "source_leads": [],
        "coverage_status": "CANDIDATE_PACKAGE_BUILT_NOT_QUALIFIED",
    }

    claims = []
    relations = []
    claim_for_source = {}
    condition_for_key = {}
    for candidate in candidates:
        source_id = candidate["source_id"]
        claim_id = f"H03.V012.CLAIM.{source_id}"
        relation_id = f"H03.V012.REL.{source_id}"
        condition_key = (candidate["relation_type"], candidate["context_field"], candidate["context_value"])
        condition_id = condition_for_key.setdefault(
            condition_key,
            f"H03.V012.COND.{candidate['relation_type'].upper()}.{candidate['context_value']}"
        )
        context_text = (
            f"查询上下文 {candidate['context_field']} 必须精确等于 "
            f"{candidate['context_value']}；缺失或未知时按 HOLD。"
        )
        conditions = list(dict.fromkeys(candidate["conditions"] + [context_text]))
        negative = candidate["negative_boundary"]
        if candidate["relation_type"] == "collocation_component" and candidate["context_value"] == "VERB_RECIPIENT_CONTENT_FRAME":
            negative += " 本候选只保留 sidecar 明确列出的两个 Sense 端点；接受者/受益者角色不被补造为第三个 Sense。"
        source_prov = [make_prov(candidate["source_path"], candidate["source_pointer"], candidate["source_status"])]
        example_prov = source_example_prov(candidate["examples"])
        provenance = unique_provenance(source_prov + example_prov)
        claim_type = {
            "antonym_in_dimension": "ANTONYM_IN_DIMENSION_CANDIDATE",
            "near_synonym_comparison": "NEAR_SYNONYM_COMPARISON_CANDIDATE",
            "usage_contrast": "USAGE_CONTRAST_CANDIDATE",
            "collocation_component": "COLLOCATION_COMPONENT_CANDIDATE",
        }[candidate["relation_type"]]
        claim = {
            "kind": "Claim", "stable_id": claim_id, "owner": "H03", "status": "CANDIDATE",
            "conditions": conditions, "negative_boundary": negative, "provenance": provenance,
            "topic_id": topic_id, "requirement_id": requirement_id,
            "claim_type": claim_type, "statement": candidate["statement"],
            "source_status": "PROJECT_AUTHORED_PENDING_INDEPENDENT_REVIEW",
            "locator_refs": [], "case_refs": [], "validation_refs": [],
            "supersedes_refs": [], "refinement_of": None,
        }
        claims.append(claim)
        claim_for_source[source_id] = claim_id

        a, b = candidate["from_stable_id"], candidate["to_stable_id"]
        if candidate["pair_mode"] == "SYMMETRIC_CANONICAL_PAIR":
            a, b = sorted((a, b))
        relation = {
            "kind": "Relation", "stable_id": relation_id, "owner": "H03", "status": "CANDIDATE",
            "conditions": conditions, "negative_boundary": negative, "provenance": provenance,
            "relation_type": candidate["relation_type"],
            "from_ref": ref("Sense", "H03", a), "to_ref": ref("Sense", "H03", b),
            "claim_refs": [ref("Claim", "H03", claim_id)],
            "condition_refs": [ref("ConditionSpec", "H03", condition_id)],
            "direction": "DIRECTED", "automatic_transitive": False, "automatic_inverse": False,
        }
        relations.append(relation)

    condition_specs = []
    for (relation_type, field, value), group in sorted(condition_groups.items()):
        condition_id = condition_for_key[(relation_type, field, value)]
        claim_ids = [claim_for_source[c["source_id"]] for c in group]
        sidecar_prov = [
            make_prov(c["source_path"], c["source_pointer"], c["source_status"])
            for c in group
        ]
        condition_specs.append({
            "kind": "ConditionSpec", "stable_id": condition_id, "owner": "H03", "status": "CANDIDATE",
            "conditions": [
                f"查询上下文 {field} 必须精确等于 {value}。",
                "缺少字段或字段值未知时返回 HOLD；匹配不会提升 Relation/Claim 资格。",
            ],
            "negative_boundary": "此条件仅用于候选关系的有界查询，不表示专业资格；不生成逆向记录或传递闭包。",
            "provenance": unique_provenance(sidecar_prov),
            "claim_refs": [ref("Claim", "H03", claim_id) for claim_id in sorted(claim_ids)],
            "clauses": [{"field": field, "op": "EQ", "value": value}],
            "combination": "ALL", "unknown": "HOLD",
        })

    new_records = [topic, requirement] + sorted(claims, key=lambda r: r["stable_id"]) + condition_specs + sorted(relations, key=lambda r: r["stable_id"])
    for record in new_records:
        key = (record["kind"], record["stable_id"])
        need(key not in idx, "duplicate successor record " + record["stable_id"])
        idx[key] = record
    all_rows = inherited + new_records

    evidence_dirs = {
        "0.1.1-hsk-task-topic-b13": ROOT / "knowledge/v0.1.1/hsk-task-topic-b13-evidence",
        "0.1.1-hsk-legacy-exam-b14": ROOT / "knowledge/v0.1.1/hsk-legacy-exam-b14-evidence",
        "0.1.1-hsk-research-b15": ROOT / "knowledge/v0.1.1/hsk-research-b15-evidence",
    }
    evidence_indexes = {}
    for dependency in b15_manifest["dependencies"]:
        need(dependency["package_id"] == "evidence", "unexpected B15 dependency package")
        version = dependency["version"]
        folder = evidence_dirs.get(version)
        need(folder is not None, "unrecognized evidence dependency " + version)
        manifest_path = folder / "evidence.manifest.json"
        need(sha(manifest_path) == dependency["manifest_sha256"], "evidence manifest pin " + version)
        evidence_manifest = load(manifest_path)
        need(evidence_manifest["package_id"] == "evidence" and evidence_manifest["version"] == version, "evidence manifest identity")
        evidence_rows = []
        for entry in evidence_manifest["files"]:
            if entry["format"] == "JSONL_RECORDS":
                full = folder / entry["path"]
                need(sha(full) == entry["sha256"], "evidence shard hash " + version)
                rows = jsonl_rows(full)
                need(len(rows) == entry["record_count"], "evidence shard count " + version)
                evidence_rows.extend(rows)
        evidence_indexes[version] = {(r["kind"], r["stable_id"]): r for r in evidence_rows}
        need(len(evidence_indexes[version]) == len(evidence_rows), "duplicate evidence IDs " + version)

    for record in all_rows:
        if record["kind"] == "Claim":
            topic_target = idx.get(("Topic", record["topic_id"]))
            req_target = idx.get(("Requirement", record["requirement_id"]))
            need(topic_target is not None and topic_target["owner"] == record["owner"], "claim topic " + record["stable_id"])
            need(req_target is not None and req_target["owner"] == record["owner"], "claim requirement " + record["stable_id"])
            need(req_target["topic_ref"]["stable_id"] == topic_target["stable_id"], "claim requirement topic link " + record["stable_id"])
        for q in refs(record):
            if q["package_id"] == "chinese":
                need(q["version"] == V, "unexpected Chinese version ref " + q["stable_id"])
                target = idx.get((q["kind"], q["stable_id"]))
            elif q["package_id"] == "evidence":
                target = evidence_indexes.get(q["version"], {}).get((q["kind"], q["stable_id"]))
            else:
                raise ValueError("unexpected package ref " + q["stable_id"])
            need(target is not None and target["owner"] == q["owner"], "dangling ref " + q["stable_id"])
            need(target["kind"] == q["kind"], "wrong ref kind " + q["stable_id"])

    OUT.mkdir(parents=True, exist_ok=True)
    by_owner = {owner: [] for owner in ("H02", "H03", "H04")}
    for record in all_rows:
        by_owner[record["owner"]].append(record)
    files = []
    for owner in ("H02", "H03", "H04"):
        path = OUT / f"{owner}.jsonl"
        path.write_text(
            "".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for r in by_owner[owner]),
            encoding="utf-8",
        )
        files.append({"path": path.name, "format": "JSONL_RECORDS", "record_count": len(by_owner[owner]), "sha256": sha(path)})

    readme = """# Chinese HSK integrated candidate B16 — v0.1.2

This is a full successor snapshot of the accepted v0.1.1 B15 Chinese candidate package. It preserves all 6,919 B15 canonical records semantically and rebinds only in-package Chinese references to 0.1.2-hsk-integrated-b16.

## B09/B10 relation successor

- 11 dimension-bounded antonym candidates
- 7 near-synonym comparison candidates
- 7 usage/function contrast candidates
- 26 ordered collocation-component candidates
- 51 candidate Claims and 51 candidate Relations
- 32 shared bounded ConditionSpec records (one per distinct relation type/context value)
- 102 Sense endpoint references resolved against the exact B15 entity identities
- All candidate records retain exact sidecar and project-example provenance pointers

Symmetric relation pairs are stored once with stable-ID canonical endpoint order; query-time symmetric matching does not create inverse rows. Collocation component order is preserved. Every Relation remains DIRECTED, with automatic inverse and transitive closure disabled. Condition evaluation uses exact equality, ALL, and unknown=HOLD.

The 72-construction B12 lexical occurrence map (375 exact occurrences, 14 unmapped spans, zero ambiguous spans) is preserved as occurrence evidence and is not converted into new semantic Relations. No new Lexeme, Sense or Construction is created. No unsupported prerequisite or recommended-sequence edge is added.

All new Claims, Relations and ConditionSpecs remain CANDIDATE. The package does not establish official HSK membership, source rights, external professional acceptance, learner outcomes or natural-corpus frequency. Rights remain HOLD; official HSK membership remains UNKNOWN_HOLD. No raw PDFs, full papers, raw examination content or persistent SQLite database is included.
"""
    readme_path = OUT / "README.md"
    readme_path.write_text(readme, encoding="utf-8")
    files.append({"path": "README.md", "format": "MARKDOWN", "record_count": 0, "sha256": sha(readme_path)})

    manifest = {
        "package_id": "chinese", "version": V,
        "schema_version": "learn-kg-canonical-candidate-1",
        "status": "CANDIDATE", "rights": "HOLD",
        "owners": ["H02", "H03", "H04"],
        "dependencies": b15_manifest["dependencies"],
        "qualification_receipt_refs": [],
        "files": files,
    }
    manifest_path = OUT / "chinese.manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    counts = collections.Counter(r["kind"] for r in all_rows)
    new_counts = collections.Counter(r["kind"] for r in new_records)
    result = {
        "status": "B16_BUILT_CANDIDATE_RELATION_SUCCESSOR",
        "base_version": BV, "base_manifest_sha256": B15_MANIFEST_SHA,
        "base_records": len(base_rows), "version": V,
        "manifest_sha256": sha(manifest_path),
        "output_records": len(all_rows), "added_records": len(new_records),
        "typed_refs": sum(1 for r in all_rows for _ in refs(r)),
        "kind_counts": dict(sorted(counts.items())),
        "added_kind_counts": dict(sorted(new_counts.items())),
        "semantic_relation_candidates": len(semantic),
        "collocation_relation_candidates": len(collocations),
        "relation_type_counts": dict(sorted(collections.Counter(c["relation_type"] for c in candidates).items())),
        "condition_spec_count": len(condition_specs),
        "distinct_context_values": len(condition_groups),
        "semantic_example_attestations": sum(len(x["examples"]) for x in candidates if x["relation_type"] != "collocation_component"),
        "collocation_project_example_attestations": sum(len(x["examples"]) for x in candidates if x["relation_type"] == "collocation_component"),
        "sense_endpoint_refs": sum(2 for _ in candidates),
        "unresolved_sense_refs": 0,
        "new_lexeme_sense_construction_records": 0,
        "b12_exact_lexical_occurrences_reused_not_converted": 375,
        "b12_unmapped_spans": 14, "b12_ambiguous_spans": 0,
        "automatic_inverse": False, "automatic_transitive": False,
        "rights": "HOLD", "official_hsk_membership": "UNKNOWN_HOLD",
        "independent_external_professional_acceptance": "NOT_PERFORMED",
        "learner_outcome_validation": "NOT_TESTED",
    }
    result_path = D / "package-build-results.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

