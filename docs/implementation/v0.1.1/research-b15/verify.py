"""Verify B15 package hashes, cumulative preservation and scope before DB01 import."""
import collections, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[4]
D = pathlib.Path(__file__).resolve().parent
B14 = ROOT / "knowledge/v0.1.1/chinese-integrated-b14"
OUT = ROOT / "knowledge/v0.1.1/chinese-integrated-b15"
EOUT = ROOT / "knowledge/v0.1.1/hsk-research-b15-evidence"
B14_SHA = "cbebec5b70bc62c9cf9d3ee5876191c12829087d05ca8ffe98c1194c115228e3"
V = "0.1.1-hsk-integrated-b15"
BV = "0.1.1-hsk-integrated-b14"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

def rewrite(x):
    if isinstance(x, list):
        return [rewrite(v) for v in x]
    if isinstance(x, dict):
        if set(x) == {"package_id", "version", "kind", "owner", "stable_id"} and x["package_id"] == "chinese":
            need(x["version"] == BV, "unexpected old package ref " + x["stable_id"])
            return {**x, "version": V}
        return {k: rewrite(v) for k, v in x.items()}
    return x

def refs(x):
    if isinstance(x, dict):
        if set(x) == {"package_id", "version", "kind", "owner", "stable_id"}:
            yield x
        else:
            for v in x.values():
                yield from refs(v)
    elif isinstance(x, list):
        for v in x:
            yield from refs(v)

def main():
    b14m = B14 / "chinese.manifest.json"
    need(sha(b14m) == B14_SHA, "B14 manifest pin")
    b14_manifest = json.loads(b14m.read_text(encoding="utf-8"))
    b14_rows = []
    for f in b14_manifest["files"]:
        if f["format"] == "JSONL_RECORDS":
            p = B14 / f["path"]
            need(sha(p) == f["sha256"], "B14 shard hash " + f["path"])
            b14_rows.extend(rows(p))

    mp = OUT / "chinese.manifest.json"
    em = EOUT / "evidence.manifest.json"
    need(mp.is_file() and em.is_file(), "B15 manifests missing")
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    evmanifest = json.loads(em.read_text(encoding="utf-8"))
    need(manifest["version"] == V and manifest["status"] == "CANDIDATE" and manifest["rights"] == "HOLD", "B15 package status")
    need(evmanifest["version"] == "0.1.1-hsk-research-b15" and evmanifest["rights"] == "HOLD", "B15 evidence status")
    need(len(manifest["dependencies"]) == 3, "B15 dependency count")
    need(any(x["version"] == "0.1.1-hsk-research-b15" for x in manifest["dependencies"]), "B15 evidence dependency missing")

    b15_rows = []
    for f in manifest["files"]:
        p = OUT / f["path"]
        need(sha(p) == f["sha256"], "B15 shard hash " + f["path"])
        rr = rows(p) if f["format"] == "JSONL_RECORDS" else []
        need(len(rr) == f["record_count"], "B15 shard count " + f["path"])
        b15_rows.extend(rr)
    evidence_rows = rows(EOUT / "records.jsonl")
    need(sha(EOUT / "records.jsonl") == evmanifest["files"][0]["sha256"], "B15 evidence records hash")
    need(len(evidence_rows) == 5 and evmanifest["files"][0]["record_count"] == 5, "B15 source count")
    b15idx = {(r["kind"], r["stable_id"]): r for r in b15_rows}
    need(len(b15idx) == len(b15_rows), "B15 duplicate IDs")
    link_map = {
        "H04.B02.G14": ["H04.B15.CLAIM.P3.LE_ERROR_CATEGORIES", "H04.B15.CLAIM.P3.LE_ACQUISITION_ORDER_UNRESOLVED"],
        "H04.B02.G19": ["H04.B15.CLAIM.P3.LE_ERROR_CATEGORIES", "H04.B15.CLAIM.P3.LE_ACQUISITION_ORDER_UNRESOLVED"],
        "H04.CORE.G15": ["H04.B15.CLAIM.P3.LE_ERROR_CATEGORIES", "H04.B15.CLAIM.P3.LE_ACQUISITION_ORDER_UNRESOLVED"]
    }
    for old in b14_rows:
        key = (old["kind"], old["stable_id"])
        need(key in b15idx, "B14 record missing " + old["stable_id"])
        expected = rewrite(old)
        if old["kind"] == "Construction" and old["stable_id"] in link_map:
            expected["claim_refs"] = expected["claim_refs"] + [
                {"package_id": "chinese", "version": V, "kind": "Claim", "owner": "H04", "stable_id": claim_id}
                for claim_id in link_map[old["stable_id"]]
            ]
        need(expected == b15idx[key], "B14 semantic change outside approved 了 evidence links " + old["stable_id"])
    for construction_id, claim_ids in link_map.items():
        target = b15idx[("Construction", construction_id)]
        linked = {r["stable_id"] for r in target["claim_refs"] if r["stable_id"] in claim_ids}
        need(linked == set(claim_ids), "missing 了 evidence link " + construction_id)

    kinds = collections.Counter(r["kind"] for r in b15_rows)
    need(len(b15_rows) == 6919, "B15 total record count")
    need(kinds["Claim"] == 2158 and kinds["Locator"] == 14 and kinds["Topic"] == 207 and kinds["Requirement"] == 21, "B15 expected delta counts")
    new_sources = [r for r in evidence_rows if r["kind"] == "Source"]
    need(all(r["status"] == "HOLD" and r["rights"] == "HOLD" and r["qualification"] == "HOLD" for r in new_sources), "source qualification/rights must HOLD")
    new_locators = [r for r in b15_rows if r["stable_id"].startswith("E01.B15.LOCATOR.")]
    new_claims = [r for r in b15_rows if r["stable_id"].startswith("H04.B15.CLAIM.")]
    need(len(new_locators) == 5 and len(new_claims) == 5, "B15 locator/claim count")
    need(sum(len([x for x in b15idx[("Construction", k)]["claim_refs"] if x["stable_id"].startswith("H04.B15.CLAIM.P3.")]) for k in link_map) == 6, "B15 了 evidence construction links")
    need(not any("P5" in r["stable_id"] for r in new_claims), "P5 must remain outside HSK package")
    need(all(r["status"] == "CANDIDATE" for r in new_claims), "B15 claims must remain candidates")
    need(not any(r["kind"] in {"TaskSpec", "Goal"} for r in b15_rows), "B15 must not create TaskSpec/Goal")
    for r in b15_rows:
        if r["kind"] == "Claim":
            need(("Topic", r["topic_id"]) in b15idx and b15idx[("Topic", r["topic_id"])]["owner"] == r["owner"], "claim topic " + r["stable_id"])
            need(("Requirement", r["requirement_id"]) in b15idx and b15idx[("Requirement", r["requirement_id"])]["owner"] == r["owner"], "claim requirement " + r["stable_id"])
        for q in refs(r):
            if q["package_id"] == "chinese":
                need(q["version"] == V and (q["kind"], q["stable_id"]) in b15idx, "dangling Chinese ref " + q["stable_id"])
            elif q["package_id"] == "evidence" and q["version"] == "0.1.1-hsk-research-b15":
                eidx = {(x["kind"], x["stable_id"]): x for x in evidence_rows}
                need((q["kind"], q["stable_id"]) in eidx and eidx[(q["kind"], q["stable_id"])]["owner"] == q["owner"], "dangling B15 evidence ref " + q["stable_id"])

    source_evidence = json.loads((D / "source-evidence.json").read_text(encoding="utf-8"))
    verification = json.loads((D / "source-verification-results.json").read_text(encoding="utf-8"))
    screening = json.loads((D / "paper-screening.json").read_text(encoding="utf-8"))
    need(verification["verified_documents"] == 5 and verification["verified_pdf_pages"] == 79, "source verification denominator")
    need(verification["provider_sha256_matches_actual_download_sha256"] and verification["repeat_extraction_identical"], "source byte/page verification")
    need(len(screening["documents"]) == 5 and screening["documents"][4]["disposition"].endswith("0_1_3_KEEP_OUT_OF_HSK_DOMAIN_PACKAGE"), "P5 deferral")
    def private_locator_keys(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"file_id", "drive_path", "drive_locator", "local_download_path"}:
                    yield key
                yield from private_locator_keys(child)
        elif isinstance(value, list):
            for child in value:
                yield from private_locator_keys(child)
    need(not list(private_locator_keys(source_evidence)), "private Drive locator leaked")

    result = {
        "status": "B15_PACKAGE_VERIFIED_PRE_IMPORT",
        "b14_base_records_preserved": len(b14_rows),
        "b15_records": len(b15_rows),
        "added_records": len(b15_rows) - len(b14_rows),
        "typed_refs": sum(1 for r in b15_rows for _ in refs(r)),
        "kind_counts": dict(kinds),
        "evidence_sources": len(evidence_rows),
        "locators_added": len(new_locators),
        "research_claims_added": len(new_claims),
        "provider_hashes_match": verification["provider_sha256_matches_actual_download_sha256"],
        "verified_pdf_pages": verification["verified_pdf_pages"],
        "private_drive_ids_paths_published": False,
        "p5_hsk_claims": 0,
        "rights": "HOLD",
        "official_hsk_membership": "UNKNOWN_HOLD",
        "professional_acceptance": "NOT_PERFORMED"
    }
    (D / "verify-results.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()