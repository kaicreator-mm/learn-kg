"""Focused integrity and semantic coverage check for P1-01; no runtime comparison."""
from author_support_unknown import historical, HIST, NAMES, REF
from author_reference import c, P, read, sha
import subprocess, sys

def verify(p):
    d,old,oldcases,oldsteps,pins=historical()
    subprocess.run([sys.executable,str(REF/"verify_seal.py"),str(p)],check=True)
    seal=read(p/"seal.json");cases=read(p/"cases.json");steps=read(p/"steps.json")
    receipt=read(p/"support-unknown-receipt.json")
    assert cases[:39]==oldcases and steps[:53]==oldsteps
    assert (p/"source-pins.json").read_bytes()==(d/"source-pins.json").read_bytes()
    assert seal["focused_delta"]==dict(finding="P1-01",historical_head=HIST,historical_case_count=39,historical_step_count=53,historical_sha256={n:sha((d/n).read_bytes()) for n in NAMES},delta_case_count=1,delta_step_count=3,historical_replayed=False)
    assert len(cases)==40 and len(steps)==56 and cases[-1]["step_ids"]==[s["step_id"] for s in steps[53:]]
    a,b,z=steps[53:]
    assert all(s["context"]["support_permission"]=="UNKNOWN" and "support/fade" in s["categories"] for s in (a,b,z))
    assert a["events"]==b["events"] and a["query"]==b["query"] and a["disclosures"]==b["disclosures"]
    assert {k:v for k,v in a["context"].items() if k!="task_resources"}=={k:v for k,v in b["context"].items() if k!="task_resources"}
    role=lambda s: [r["task_ref"]["stable_id"].split(".")[-1] for r in s["context"]["task_resources"]]
    assert role(a)==["SUPPORT"] and role(b)==["INDEPENDENT"] and role(z)==["TRANSFER"]
    assert a["expected"]["allowed_task_roles"]==[] and a["expected"]["action_kind_in"]==["FEEDBACK_ONLY"] and a["expected"]["expected_observation"] is False
    assert a["expected"]["status_in"]==["HOLD","CLARIFY","SUGGESTED"] and a["expected"]["feedback"]=="IF_SUGGESTED_ACTUAL_WRONG_SLOTS"
    assert b["expected"]["allowed_task_roles"]==["INDEPENDENT"] and b["expected"]["purpose_in"]==["CORRECTION"] and b["expected"]["status_in"]==["SUGGESTED"] and b["expected"]["feedback"]=="ACTUAL_WRONG_SLOTS"
    assert z["expected"]["allowed_task_roles"]==["TRANSFER"] and z["expected"]["purpose_in"]==["FADING_CHECK"] and z["expected"]["status_in"]==["SUGGESTED"]
    e=z["events"][-1];assert z["events"][:-1]==a["events"] and e["request"]["support_state"]=="UNKNOWN" and z["followup_event_id"]==e["event_id"]
    obs=receipt["observations"][c.digest(e["request"])]
    assert obs["event_id"]==e["event_id"] and obs["support_state"]=="UNKNOWN" and obs["response_outcome"]=="CORRECT" and obs["independent_credit"] is False
    trace=z["prior_observation_receipt"]["trace"][-1];assert trace["observation_sha256"]==obs["observation_sha256"] and trace["status"]=="EVALUATED" and trace["outcome"]=="CORRECT"
    assert receipt["historical_head"]==HIST and receipt["historical_replayed"] is False and receipt["actual_unique_requests"]==2 and receipt["new_distinct_requests"]==1
    assert receipt["delta_case_count"]==1 and receipt["delta_step_count"]==3 and receipt["closure"]==old["closure"]
    assert set(receipt["readiness"])=={"SUPPORT","INDEPENDENT","TRANSFER"} and all(v["status"]=="READY" for v in receipt["readiness"].values())
    assert len(receipt["projections"])==3
    for s,r in zip((a,b,z),receipt["projections"]):
        v=s["prior_observation_receipt"]
        assert v["evidence_class"]=="NONINDEPENDENT_ONLY" and sum(v["independent_counts"].values())==0
        assert r==dict(step_id=s["step_id"],snapshot_sha256=v["snapshot_sha256"],independent_credit=0,explain="PASS",tamper="REJECTED")
    assert seal["prior_unique_requests"]==old["prior_unique_requests"]+1 and seal["prior_projected_steps"]==old["prior_projected_steps"]+3 and seal["prior_explain_tamper_rejections"]==old["prior_explain_tamper_rejections"]+3
    assert seal["families"]==old["families"] and seal["core_cases"]==old["core_cases"] and seal["core_followup_outcomes"]==old["core_followup_outcomes"]
    print("P1_01_FOCUSED_SEAL_PASS 39/53 immutable + 1/3 delta; unknown permission, unknown evidence, zero independent credit")
if __name__=="__main__":
    verify(P(sys.argv[1]) if len(sys.argv)>1 else REF)
