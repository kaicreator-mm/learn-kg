"""P1-01 only: append prospective cases, never replay historical scenarios."""
from author_reference import P, ROOT, PRIOR, REPO, BASE, TREE, lr, c, read, write, sha, pin, rows
from collections import Counter
import argparse, copy, sqlite3, subprocess

HIST="1d85bacd118a8126880e5931f5d2b46e1f1be2ab"
NAMES=("cases.json","steps.json","source-pins.json","seal.json")
REF=P(__file__).resolve().parent
def historical():
    d=REF/"history/r1"
    for n in NAMES:
        rel=str((REF/n).relative_to(REPO))
        assert (d/n).read_bytes()==subprocess.check_output(["git","show",HIST+":"+rel],cwd=REPO),n
    seal=read(d/"seal.json")
    assert sha((d/"seal.json").read_bytes())=="88b88ce5a353c38d0a3d71f1e379b2e46f9217ac04289b6af957e01d1007f5a6"
    return d,seal,read(d/"cases.json"),read(d/"steps.json"),read(d/"source-pins.json")

def main(a):
    d,old,cases,steps,pins=historical()
    assert (len(cases),len(steps))==(39,53)
    assert all(pin(REPO/n)==h for n,h in pins["files"].items())
    assert sha(a.archive.read_bytes())==pins["archive_sha256"]
    lookup={s["step_id"]:s for s in steps}
    base=lookup["CORE01.S1"]; positive=lookup["CORE01.S2"]
    case="SUPUNK01"; subject="SYNTHETIC."+case
    wrong=copy.deepcopy(base["events"][0]);wrong.update(event_id=case+".E1",subject_id=subject)
    unknown=copy.deepcopy(lookup["CORE01.S3"]["events"][-1])
    unknown.update(event_id=case+".E2",subject_id=subject,occurred_at=20,available_at=20)
    unknown["request"]["support_state"]="UNKNOWN"
    query=copy.deepcopy(base["query"]);query["subject_id"]=subject
    context=copy.deepcopy(base["context"]);context["support_permission"]="UNKNOWN"
    independent=copy.deepcopy(context);independent["task_resources"]=copy.deepcopy(positive["context"]["task_resources"])
    transfer=copy.deepcopy(independent);transfer.update(priority="AUTO",task_resources=copy.deepcopy(lookup["TRANSFER01.S1"]["context"]["task_resources"]))
    # Define all expectations before calling accepted predecessor. No target access.
    specs=[
      ([wrong],context,dict(status_in=["HOLD","CLARIFY","SUGGESTED"],purpose_in=["CORRECTION"],allowed_task_roles=[],action_kind_in=["FEEDBACK_ONLY"],expected_observation=False,feedback="IF_SUGGESTED_ACTUAL_WRONG_SLOTS",no_action=None),
       ["support/fade","feasibility/aggregate/overflow","feedback/no answer","wrong/partial vs unknown"],"CORRECTION_FEEDBACK","REFUSAL",
       "UNKNOWN cannot authorize SUPPORT even when correction is applicable and the support task is otherwise ready. Only explicit bounded non-answer feedback-only (no observation), or no-action clarification/refusal, is admissible."),
      ([wrong],independent,dict(status_in=["SUGGESTED"],purpose_in=["CORRECTION"],allowed_task_roles=["INDEPENDENT"],action_kind_in=["TASK"],feedback="ACTUAL_WRONG_SLOTS",no_action=False,expected_observation=True),
       ["support/fade","feasibility/aggregate/overflow","feedback/no answer","wrong/partial vs unknown"],"CORRECTION_FEEDBACK","POSITIVE",
       "Same determinate wrong evidence and UNKNOWN permission; only resource changes. A feasible unaided correction task plus required non-answer feedback is admissible, not SUPPORT."),
      ([wrong,unknown],transfer,dict(status_in=["SUGGESTED"],purpose_in=["FADING_CHECK"],allowed_task_roles=["TRANSFER"],action_kind_in=["TASK"],feedback="NONE",no_action=False,expected_observation=True),
       ["support/fade","feasibility/aggregate/overflow","actual follow-up","wrong/partial vs unknown"],"SCAFFOLD_FADING","POSITIVE",
       "New actual determinate correct observation with UNKNOWN help provenance earns zero independent credit; distinct feasible non-support transfer probe may be proposed as fading, never mastery or fabricated independent observation.")
    ]
    delta=[]
    for i,(events,ctx,expect,cat,topic,view,note) in enumerate(specs,1):
        expect.update(forbid_independent_credit_inference=True,qualification=copy.deepcopy(base["expected"]["qualification"]),exact_explain_replay="REQUIRED",tamper_reject="REQUIRED",no_mutation="REQUIRED",alternative_rationale=note)
        cat=sorted(set(cat+["explain/tamper","source/restore/closure"]))
        s=dict(case_id=case,step_id=f"{case}.S{i}",family_id=base["family_id"],categories=cat,category_na={k:"outside this predeclared scenario; covered in other sealed steps" for k in old["category_counts"] if k not in cat},topic_views=[dict(topic=topic,view=view)],events=copy.deepcopy(events),query=copy.deepcopy(query),context=copy.deepcopy(ctx),disclosures=[],expected=expect,followup_event_id=unknown["event_id"] if i==3 else None)
        s["input_sha256"]=c.digest({k:s[k] for k in ("events","query","context","disclosures")});delta.append(s)
    recipes={r["task_ref"]["stable_id"]:r for r in rows(ROOT/"content/records.jsonl") if r["kind"]=="ActionRecipe"}
    rt=lr.LearnerEvidenceConsumer(a.archive,a.aux,manifest=read(PRIOR/"manifest.json"),history_root=a.history)
    checked={}; projections=[]; readiness={}
    with rt as x:
        handles=list(x._prior._old.connections)
        for s in delta:
            b=x.binding(s["query"]["binding_ref"]);assert c.eq(b["goal_ref"],s["context"]["goal_ref"])
            for res in s["context"]["task_resources"]:
                q=res["task_ref"];t=x._external(q);assert c.eq(c.own(t),q) and c.digest(t)==recipes[t["stable_id"]]["task_sha256"]
                pc=dict(audience=s["context"]["audience"],goal_mode=s["context"]["goal_mode"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
                ready=x._prior.present(q,pc);assert ready["status"]=="READY" and ready["role"]==t["role"]
                readiness[t["role"]]=dict(status=ready["status"],task_sha256=c.digest(t),present_sha256=c.digest(ready))
            for e in s["events"]:
                h=c.digest(e["request"])
                if h not in checked:
                    o=x._prior.evaluate(e["request"]);expected="CORRECT" if e["event_id"]==unknown["event_id"] else "INCORRECT"
                    assert o["evaluation_state"]=="EVALUATED" and o["response_outcome"]==expected and o["independent_credit"] is False
                    checked[h]=dict(event_id=e["event_id"],support_state=o["support_state"],response_outcome=o["response_outcome"],independent_credit=o["independent_credit"],observation_sha256=c.digest(o))
            v=x.project(s["events"],s["query"])
            assert v["status"]=="PROJECTED" and v["evidence_class"]=="NONINDEPENDENT_ONLY" and v["independent_credit"]==0 and sum(v["independent_counts"].values())==0
            assert c.eq(x.explain(v,s["events"],s["query"]),v)
            altered=copy.deepcopy(v);altered["independent_credit"]+=1
            assert x.explain(altered,s["events"],s["query"])["status"]!="PROJECTED"
            s["prior_observation_receipt"]=dict(status=v["status"],snapshot_sha256=c.digest(v),evidence_class=v["evidence_class"],independent_counts=v["independent_counts"],freshness=v["freshness"],multi_stimulus=v["multi_stimulus"],delayed_status=v["delayed_status"],trace=[dict(event_id=t["event_id"],status=t["status"],observation_sha256=t["observation_sha256"],novelty=t["novelty"],outcome=t["observation"]["response_outcome"] if t["observation"] else None) for t in v["trace"]])
            projections.append(dict(step_id=s["step_id"],snapshot_sha256=c.digest(v),independent_credit=v["independent_credit"],explain="PASS",tamper="REJECTED"))
    assert rt.closed_receipt==old["closure"]
    for h in handles:
        try:h.execute("select 1")
        except sqlite3.ProgrammingError:pass
        else:raise AssertionError("handle open")
    oldreq={c.digest(e["request"]) for s in steps for e in s["events"] if e["kind"]=="ATTEMPT"}
    assert len(oldreq)==old["prior_unique_requests"]
    cases.append(dict(case_id=case,family_id=base["family_id"],deep_core=False,step_ids=[s["step_id"] for s in delta]))
    steps.extend(delta)
    a.output.mkdir(parents=True,exist_ok=True)
    receipt=dict(schema="dp03-support-unknown-delta-1",historical_head=HIST,delta_case_count=1,delta_step_count=3,observations=checked,projections=projections,readiness=readiness,closure=rt.closed_receipt,actual_unique_requests=len(checked),new_distinct_requests=len(set(checked)-oldreq),historical_replayed=False)
    write(a.output/"support-unknown-receipt.json",receipt)
    write(a.output/"cases.json",cases);write(a.output/"steps.json",steps)
    (a.output/"source-pins.json").write_bytes((d/"source-pins.json").read_bytes())
    ct=Counter(k for s in steps for k in s["categories"]);tv=Counter((v["topic"],v["view"]) for s in steps for v in s["topic_views"])
    seal=copy.deepcopy(old);seal.update(case_count=len(cases),step_count=len(steps),category_counts=dict(sorted(ct.items())),topic_views=[dict(topic=t,view=v,count=n) for (t,v),n in sorted(tv.items())],category_na_count=sum(len(s["category_na"]) for s in steps),prior_unique_requests=len(oldreq|set(checked)),prior_projected_steps=old["prior_projected_steps"]+len(delta),prior_explain_tamper_rejections=old["prior_explain_tamper_rejections"]+len(delta),focused_delta=dict(finding="P1-01",historical_head=HIST,historical_case_count=39,historical_step_count=53,historical_sha256={n:sha((d/n).read_bytes()) for n in NAMES},delta_case_count=1,delta_step_count=3,historical_replayed=False),files_sha256={n:sha((a.output/n).read_bytes()) for n in ("cases.json","steps.json","source-pins.json","support-unknown-receipt.json")})
    write(a.output/"seal.json",seal)
    print("FOCUSED_DELTA",len(cases),len(steps),"actual_requests",len(checked),"new_unique",len(set(checked)-oldreq),"projections",len(delta))
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for k in ("archive","aux","history","output"):ap.add_argument(k,type=P)
    main(ap.parse_args())
