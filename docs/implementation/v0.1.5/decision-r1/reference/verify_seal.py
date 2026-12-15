"""Verify immutable DP03 reference structure without reading target implementation."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
P=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
def read(n):return json.loads((P/n).read_text(encoding="utf-8"))
def sha(n):return hashlib.sha256((P/n).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
seal=read("seal.json");cases=read("cases.json");steps=read("steps.json");pins=read("source-pins.json")
assert seal["schema"]=="learn-kg-dp03-reference-seal-1"
assert all(sha(n)==h for n,h in seal["files_sha256"].items())
assert seal["author_base"]==pins["author_base"]=="022795cb267775d4fd3ad546b9dee3748e8d9bd0"
assert seal["author_tree"]==pins["author_tree"]=="d1d224db475cc7b852659ecc3cb8a9db47de1d0b"
assert len(cases)==seal["case_count"]==len({x["case_id"] for x in cases})
assert len(steps)==seal["step_count"]==len({x["step_id"] for x in steps})
assert sorted(s for ca in cases for s in ca["step_ids"])==sorted(x["step_id"] for x in steps)
assert dict(Counter(k for s in steps for k in s["categories"]))==seal["category_counts"]
assert len(seal["category_counts"])==18
assert all(set(s["categories"]).isdisjoint(s["category_na"]) and set(s["categories"])|set(s["category_na"])==set(seal["category_counts"]) for s in steps)
assert sum(len(s["category_na"]) for s in steps)==seal["category_na_count"]
assert len({x["family_id"] for x in cases})==7 and sum(ca["deep_core"] for ca in cases)==4
tv=Counter((v["topic"],v["view"]) for s in steps for v in s["topic_views"])
assert dict(tv)=={(x["topic"],x["view"]):x["count"] for x in seal["topic_views"]}
assert len(tv)==16
assert all(s["input_sha256"]==digest({k:s[k] for k in ("events","query","context","disclosures")}) for s in steps)
assert all(s["expected"]["status_in"] and s["expected"]["alternative_rationale"] and s["expected"]["exact_explain_replay"]=="REQUIRED" and s["expected"]["tamper_reject"]=="REQUIRED" and s["expected"]["no_mutation"]=="REQUIRED" for s in steps)
core=[s for s in steps if s["case_id"] in seal["core_cases"] and s["step_id"].endswith(".S3")]
actual=set()
for s in core:
 t=next(t for t in s["prior_observation_receipt"]["trace"] if t["event_id"]==s["followup_event_id"])
 actual.add("HOLD" if t["status"]=="HOLD" else t["outcome"])
assert actual==set(seal["core_followup_outcomes"])=={"CORRECT","INCORRECT","PARTIAL","HOLD"}
assert seal["closure"]==dict(connections_closed=19,canonical_mutations=0,persistent_sqlite=False)
assert seal["new_decision_comparison"]=="NOT_RUN" and seal["old97"]=="INHERITED_NOT_RUN" and seal["learner_effect"]=="NOT_TESTED" and seal["rights"]=="HOLD" and seal["official"]=="NONE"
print("DP03_SEAL_STRUCTURE_PASS",seal["case_count"],seal["step_count"],"categories",len(seal["category_counts"]),"topic_views",len(tv))
