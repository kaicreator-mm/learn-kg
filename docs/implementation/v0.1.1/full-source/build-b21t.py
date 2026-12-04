#!/usr/bin/env python3
"""Build the v0.1.2 HSK relation successor as an exact B15 package snapshot."""
import collections
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[4]
D = pathlib.Path(__file__).resolve().parent
B15 = ROOT / "knowledge/v0.1.1/chinese-integrated-b21s"
OUT = ROOT / "knowledge/v0.1.1/chinese-integrated-b21t"
V = "0.1.1-hsk-integrated-b21t"
BV = "0.1.1-hsk-integrated-b21s"
B15_MANIFEST_SHA = "81bcabd9f6a7ff4c5ac687f44dfbd73677b9b8e61285d59976ea54bdb2ade128"
SEM_PATH = "docs/implementation/v0.1.1/basic-b10/semantic-relations.json"
COL_PATH = "docs/implementation/v0.1.1/basic-b10/collocations.json"
BUILD_PATH = "docs/implementation/v0.1.1/basic-b10/sidecar-build-results.json"
VOCAB_PATH = "docs/implementation/v0.1.1/full-source/b21t-reuse/relation-vocabulary.json"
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
    import sys,shutil
    sys.path.insert(0,str(ROOT))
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
    need(len(base_idx) == len(base_rows) == 24852, "B15 duplicate/record count")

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

    # Reuse the exact reviewed context vocabulary. Do not create unapproved context values.
    new_path=D/'b21t-new-collocations.tsv'
    new=[]
    for line in new_path.read_text().splitlines():
        a,aid,b,bid,phrase,example=line.split('|')
        for form,sid in [(a,aid),(b,bid)]:
            sr=idx[('Sense',sid)]
            need(sr['status']=='CANDIDATE' and idx[('Lexeme',sr['lexeme_ref']['stable_id'])]['lemma']==form,'new exact endpoint '+sid)
        new.append(dict(forms=[a,b],from_stable_id=aid,to_stable_id=bid,phrase=phrase,example=example))
    need(len(new)==19,'new bounded collocation denominator')
    newfile=D/'b21t-new-collocations.json'
    newfile.write_text(json.dumps(new,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    for i,x in enumerate(new):
        candidates.append(dict(source_id=f'B21T.COL.{i+1:03d}',source_path=str(newfile.relative_to(ROOT)),source_pointer=f'/{i}',source_status='PROJECT_AUTHORED_BOUNDED_COLLOCATION',relation_type='collocation_component',context_field='collocation_pattern',context_value='VERB_OBJECT',from_stable_id=x['from_stable_id'],to_stable_id=x['to_stable_id'],pair_mode='ORDERED_COMPONENTS',forms=x['forms'],statement=f"限定搭配「{x['phrase']}」；原创例句：{x['example']}",conditions=['限所列动宾义项及示例。'],negative_boundary='不表示全部搭配、语料频率、任意宾语替换、词项合并或专业资格。',examples=[]))
    need(len(candidates)==70 and len({(x['relation_type'],x['from_stable_id'],x['to_stable_id'],x['context_value']) for x in candidates})==70,'candidate pairs')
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
        "conditions": ["覆盖历史HSK1–3 51组关系候选及19组新增常用动宾搭配。"],
        "negative_boundary": "不表示官方 HSK 成员资格、HSK 全量覆盖或独立专业资格；其他具体学科不在本包。",
        "provenance": topic_provenance,
        "label": "HSK 语义关系候选与有界搭配",
        "depth": 1, "parent_ref": None,
    }
    requirement = {
        "kind": "Requirement", "stable_id": requirement_id, "owner": "H03", "status": "CANDIDATE",
        "conditions": [
            "复用已对账25组语义及26组搭配，新增19组限定动宾搭配。",
            "复用 v0.1.1 的精确 Sense，不新增或合并 Lexeme/Sense/Construction。",
            "所有新增 Claim、Relation、ConditionSpec 保持 CANDIDATE；未知条件按 HOLD。",
        ],
        "negative_boundary": "本 Requirement 仅记录候选包的交付范围，不代表官方 HSK 词表、自然语料频率、专业确认、权利授权或学习效果。",
        "provenance": requirement_provenance,
        "topic_ref": ref("Topic", "H03", topic_id),
        "scope": "将已核对的 HSK 语义关系与搭配候选转为可追溯、可查询的候选 Relation/ConditionSpec 记录。",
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

    evidence_indexes={}
    for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
        em=load(f)
        for dep in b15_manifest['dependencies']:
            if em['version']==dep['version'] and em['package_id']==dep['package_id']:
                need(sha(f)==dep['manifest_sha256'],'evidence manifest pin')
                evidence_indexes[em['version']]={(r['kind'],r['stable_id']):r for ent in em['files'] if ent['format']=='JSONL_RECORDS' for r in jsonl_rows(f.parent/ent['path'])}
    need(len(evidence_indexes)==9,'evidence dependencies')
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

    readme = "# B21T integrated Chinese candidate\n\n70 exact Sense-to-Sense relation records; 51 reused and 19 new bounded collocations. Scoped IF01 v2 profile required; no schema change or version upgrade.\n"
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

    shutil.copyfile(B15/'coverage-ledger.jsonl',OUT/'coverage-ledger.jsonl')
    need(sha(OUT/'coverage-ledger.jsonl')=='8ca39a50d0064caed08d38fb4b63f85d2f20075c56b2da1cb3cca49ab4fa6286','unchanged ledger')
    # Use accepted exact contract profile only for this package; old global contract remains unchanged.
    from tools.knowledge_import import importer as imp
    import tempfile,sqlite3,importlib.util
    profile=D/'b21t-reuse'
    pins={'mapping-contract.json':'5e7cdb09110bd7cf8e48abe6bb75ad8f6804758ed5f085e79926455bbf76ada8','interface-contract.json':'bc0bca4e19b77b68b663b957169c19af84dbea9763a0fd69dccd8e533bb24ae1','relation-vocabulary.json':'441e51117cbc08386b1f6cbafdca635fe71211c1022000c8b7253e4ad7d62d64','context-query-contract.json':'8886d0f1b98eb2bc8866973ffdbcb48823796e0dc77a639379b3f0b1930d7db0','query_relations.py':'8b6fb58dc3934d433d1df2e76e4ff29330ddefe0d699a4f9cd3f8f5b28c84ff1'}
    for name,h in pins.items():need(sha(profile/name)==h,'profile pin '+name)
    catalog={('chinese',V):imp.ManifestPin(str(manifest_path.relative_to(ROOT)),sha(manifest_path))}
    for f in (ROOT/'knowledge/v0.1.1').glob('*/evidence.manifest.json'):
        em=load(f)
        if em['version'] in evidence_indexes:catalog[('evidence',em['version'])]=imp.ManifestPin(str(f.relative_to(ROOT)),sha(f))
    with tempfile.TemporaryDirectory(prefix='learnkg-b21t-profile-') as td:
        tmp=pathlib.Path(td)
        shutil.copyfile(imp.DB01/'canonical.schema.json',tmp/'canonical.schema.json')
        shutil.copyfile(profile/'mapping-contract.json',tmp/'mapping-contract.json')
        olddb,oldif=imp.DB01,imp.IF01
        try:
            imp.DB01,imp.IF01=tmp,profile/'interface-contract.json'
            im=imp.Importer(ROOT,mode='research',catalog=catalog)
        finally:imp.DB01,imp.IF01=olddb,oldif
        conns=[]
        try:
            run=im.run(('chinese',V));conns=list(im.connections.values());c=im.connections[('chinese',V)]
            # Read actual SQLite fields, reconstruct exact refs/conditions using the mapping contract.
            c.row_factory=sqlite3.Row
            def get(kind,id):
                cfg=im.mapping['record_tables'][kind]
                row=c.execute(f"select t.*,r.kind,r.owner,r.status from {cfg['table']} t join local_registry r using(package_id,version,stable_id) where t.stable_id=?",(id,)).fetchone()
                need(row is not None,'SQL record '+id)
                out={k:row[k] for k in ('stable_id','kind','owner','status')}
                for k,f in cfg['fields'].items():
                    val=row[k]
                    if f['encoding']=='CANONICAL_JSON':val=json.loads(val)
                    elif k in ('automatic_inverse','automatic_transitive'):val=val in (True,1,'true','1')
                    out[k]=val
                return out
            spec=importlib.util.spec_from_file_location('b21t_query',profile/'query_relations.py');query=importlib.util.module_from_spec(spec);spec.loader.exec_module(query)
            query.NEW_VERSION=V
            contract=load(profile/'context-query-contract.json')
            counts=collections.Counter()
            for r in relations:
                actual=get('Relation',r['stable_id']);need(actual==r,'SQL exact relation')
                records=[actual]
                for rf in [r['from_ref'],r['to_ref'],*r['claim_refs'],*r['condition_refs']]:
                    item=get(rf['kind'],rf['stable_id']);records.append(item)
                    need(c.execute('select count(*) from typed_refs where origin_id=? and target_id=?',(r['stable_id'],rf['stable_id'])).fetchone()[0]>=1,'typed edge')
                cond=records[-1];clause=cond['clauses'][0];ctx={clause['field']:clause['value']}
                for rf in cond['claim_refs']:
                    if not any(x['stable_id']==rf['stable_id'] for x in records):records.append(get('Claim',rf['stable_id']))
                typ=r['relation_type'];a,b=r['from_ref'],r['to_ref']
                def check(a,b,ctx,want):
                    out=query.lookup_relation(records,typ,a,b,ctx,vocab,contract)
                    need(out['query_status']==want,(r['stable_id'],want,out))
                    if want=='FOUND':need(out['status']=='CANDIDATE','status')
                    counts[want]+=1
                check(a,b,ctx,'FOUND');check(a,b,{},'HOLD_MISSING_CONTEXT')
                check(b,a,ctx,'NO_MATCH' if typ=='collocation_component' else 'FOUND')
                other=next(x for x in contract['context_fields'][clause['field']]['allowed_values'] if x!=clause['value'])
                check(a,b,{clause['field']:other},'NOT_APPLICABLE')
            for cc in conns:
                cc.row_factory=None
                need(cc.execute('pragma foreign_keys').fetchone()==(1,) and cc.execute('pragma query_only').fetchone()==(1,) and cc.execute('pragma integrity_check').fetchone()==('ok',) and not cc.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
        finally:im.close()
        for cc in conns:
            try:cc.execute('select 1');raise AssertionError('not closed')
            except sqlite3.ProgrammingError:pass
    receipt=dict(status='ACTUAL_B21T_SCOPED_RELATION_IMPORT',base_manifest_sha256=B15_MANIFEST_SHA,profile_source_head='2bad0870bfb2e2340519e4f5e04e2d5fbc485867',profile_pins=pins,total_chinese_records=len(all_rows),added_records=len(new_records),added_kind_counts=dict(collections.Counter(r['kind'] for r in new_records)),relation_counts=dict(collections.Counter(r['relation_type'] for r in relations)),reused_relations=51,new_collocations=19,query_checks=dict(counts),manifest_sha256=sha(manifest_path),ledger_sha256=sha(OUT/'coverage-ledger.jsonl'),packages=run['packages'],sqlite=dict(fk=0,integrity='ok',query_only=True,closed=True),professional_acceptance='NOT_PERFORMED')
    (D/'b21t-import-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(json.dumps(receipt,ensure_ascii=False,sort_keys=True))
if __name__ == "__main__":main()
