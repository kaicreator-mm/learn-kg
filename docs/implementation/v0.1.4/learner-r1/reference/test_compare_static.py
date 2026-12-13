"""Test only the pure comparison boundary using authored snapshots, not runtime."""
from pathlib import Path
import copy,sys
from jsonschema.exceptions import ValidationError
from compare_reference import compare_snapshot,tamper_snapshot,c
ROOT=Path(__file__).resolve().parents[1]
P=c.strict_json((ROOT/"common/policy.json").read_bytes())
steps=[c.strict_json(x) for x in (ROOT/"reference/steps.jsonl").read_bytes().splitlines()]
def wire(x):
    a=copy.deepcopy(x)
    if a["status"]=="REJECTED":a["reason"]="synthetic refusal reason"
    else:
        for t in a["trace"]:t["reason"]="synthetic trace reason"
    return a
def reject(st,a):
    try:ok=compare_snapshot(st,a,P)
    except (ValueError,ValidationError,AssertionError,KeyError,TypeError):return
    assert not ok,"mutated snapshot unexpectedly accepted"
for st in steps:
    assert compare_snapshot(st,wire(st["expected"]),P),st["step_id"]
    if "allowed_expected_alternative" in st:
        assert compare_snapshot(st,wire(st["allowed_expected_alternative"]),P)
    if st["tamper"]:
        reject(st,tamper_snapshot(st,wire(st["expected"])))
st=next(s for s in steps if s["step_id"]=="F01.first")
a=wire(st["expected"]);a["trace"][-1]["event_sha256"]="1"*64;reject(st,a)
a=wire(st["expected"]);a["trace"][-1]["observation"]["source_refs"][0]["sha256"]="0"*64
a["trace"][-1]["observation_sha256"]=c.digest(a["trace"][-1]["observation"]);reject(st,a)
a=wire(st["expected"]);a["independent_credit"]=True;reject(st,a)
a=wire(st["expected"]);a["trace"][-1]["reason"]="";reject(st,a)
print("PURE_COMPARATOR_STATIC_PASS",len(steps),"steps; presealed alternative, 7 mutation checks; no actual runtime")
