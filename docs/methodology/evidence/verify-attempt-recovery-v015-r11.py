"""Read-only structural and optional live-comment snapshot validation of R11."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("--comments", type=Path, help="Actual GitHub issue 183 comments JSON")
a = p.parse_args()
read = lambda path: json.loads(path.read_text(encoding="utf-8"))
d = read(ROOT / "attempt-recovery-v015-r11.json")
source = ROOT / "attempt-recovery-v014-r5-job-pointers.json"
assert hashlib.sha256(source.read_bytes()).hexdigest() == d["r5_index_sha256"]
old = {v["job_id"]: v["comment_refs"] for v in read(source)["jobs"]}
rows = {v["job_id"]: v for v in d["jobs"]}
assert len(rows) == len(d["jobs"]) == 920 and len(old) == 762
assert {k for k,v in rows.items() if v["in_r5_index"]} == set(old)
sources = {v["comment_id"]: v for v in d["sources"]}
assert len(sources) == len(d["sources"]) == 27
assert min(sources) == 7698587459 and max(sources) == 7735376586
for k,v in rows.items():
    assert v["original_index_refs"] == old.get(k, [])
    assert set(v["supplement_comment_ids"]) <= set(sources)
    if v["lookup_status"] == "DIRECT_RECEIPT_REPORTED":
        assert v["direct_receipt_source_comment_ids"]
        assert set(v["direct_receipt_source_comment_ids"]) <= set(v["supplement_comment_ids"])
    if v["lookup_status"] == "NOT_FOUND":
        assert v["supplement_comment_ids"]
other = d["other_supplement_job_pointers"]
assert len({v["job_id"] for v in other}) == len(other) == 57
assert not set(rows) & {v["job_id"] for v in other}
assert all(v["status"] == "SUPPLEMENT_POINTER_ONLY" and v["comment_ids"] and set(v["comment_ids"]) <= set(sources) for v in other)
c = Counter((v["in_r5_index"],v["lookup_status"]) for v in rows.values())
assert c == Counter({(True,"DIRECT_RECEIPT_REPORTED"):58,(True,"NOT_FOUND"):44,(True,"NOT_DIRECTLY_CHECKED"):660,(False,"DIRECT_RECEIPT_REPORTED"):157,(False,"NOT_FOUND"):1})
assert d["accounting"] == dict(indexed_total=762,indexed_direct=58,indexed_not_found=44,indexed_not_directly_checked=660,outside_index_direct=157,outside_index_not_found=1,total_direct=215,source_comment_dispositions=535,source_comment_associations=526,request_dominant=9)
if a.comments:
    actual = {v["id"]:v["body"] for v in read(a.comments)}
    for i,v in sources.items():
        assert hashlib.sha256(actual[i].encode()).hexdigest() == v["body_sha256"]
    for k,v in rows.items():
        assert all(k in actual[i] for i in v["supplement_comment_ids"])
    for v in other:
        assert all(v["job_id"] in actual[i] for i in v["comment_ids"])
print("R11_STRUCTURAL_PASS", len(rows), "215 direct, 45 unavailable (44 indexed), 660 unchecked, 57 other pointers")
print("SOURCE_SNAPSHOT", "27 HASHES VERIFIED" if a.comments else "NOT_RUN")
