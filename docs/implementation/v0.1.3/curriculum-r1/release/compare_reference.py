"""CT06 test-only comparison. Never used by the scorer, never changes oracle."""
import argparse,collections,hashlib,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"consumer"))
import curriculum_runtime as rt
import curriculum_contract as c
SEAL="2d5f6a5076a2a8f5d92cd6c2328f3d3ae8522cfd47826a564bc748efbbf925f9"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return c.digest(rt.canonical(x))
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def run(archive,aux):
    ref=ROOT/"reference"
    assert sha(ref/"seal.json")==SEAL
    seal=c.strict_json((ref/"seal.json").read_bytes())
    for f,h in seal["pins"].items():assert sha(ROOT/f)==h
    for f,h in seal["reference_sha256"].items():assert sha(ref/f)==h
    inputs=rows(ref/"inputs.jsonl");expected=rows(ref/"expected.jsonl");na=rows(ref/"applicability.jsonl");boundary=rows(ref/"boundary.jsonl")
    assert len(inputs)==len(expected)==seal["cases"]==70 and len(na)==7 and len(boundary)==2
    assert len({i["case_id"] for i in inputs})==70 and len({digest(i["request"]) for i in inputs})==70
    assert [i["case_id"] for i in inputs]==[e["case_id"] for e in expected]
    assert dict(collections.Counter(i["category"] for i in inputs))==seal["category_counts"]
    results=[];probes=[]
    x=rt.CurriculumConsumer(archive,aux)
    with x:
        assert len(x._old.rows)==476 and len(x._old.connections)==19
        assert x._old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()==(53808,)
        for i,e in zip(inputs,expected):
            req=i["request"];assert digest(req)==e["request_sha256"]
            t=x._contract.local(e["task_ref"],"Task");r=x._contract.local(e["rubric_ref"],"Rubric")
            assert digest(t)==i["material_provenance"]["task_record_sha256"] and digest(r)==e["rubric_record_sha256"]
            assert i["material_provenance"]["task_ref"]==e["task_ref"]==c.own(t) and t["rubric_ref"]==e["rubric_ref"]==c.own(r)
            assert t["role"]==e["role"]==i["role"] and req["support_state"]==e["support_state"]
            assert t["provenance"]==i["material_provenance"]["task_provenance"]
            obs=x.evaluate(req)
            diff=[]
            for k in ("evaluation_state","response_outcome","independent_credit","learner_effect"):
                if type(obs.get(k)) is not type(e[k]) or obs.get(k)!=e[k]:diff.append(k)
            if "identity_policy" in e:
                if "task_ref" in obs or "rubric_ref" in obs or "response_sha256" in obs:diff.append("fabricated_identity")
            else:
                c.validate_observation(obs)
                for k in ("task_ref","rubric_ref","role","support_state"):
                    if obs[k]!=e[k]:diff.append(k)
                if obs["response_sha256"]!=digest(req["response"]):diff.append("response_sha256")
                if obs["source_refs"]!=t["provenance"]:diff.append("source_refs")
                actual={s["slot_id"]:s["outcome"] for s in obs["slots"]}
                if e.get("refusal_slots_policy") and not e["slot_outcomes"]:
                    if any(v!="UNKNOWN" for v in actual.values()):diff.append("refusal_slots")
                elif actual!=e["slot_outcomes"]:diff.append("slot_outcomes")
            results.append(dict(case_id=i["case_id"],family_id=i["family_id"],category=i["category"],status="MATCH" if not diff else "MISMATCH",fields=diff,request_sha256=e["request_sha256"],actual_sha256=digest(obs),expected_summary={k:e[k] for k in ("evaluation_state","response_outcome","independent_credit")},actual_summary={k:obs[k] for k in ("evaluation_state","response_outcome","independent_credit")}))
        for b in boundary:
            if b["operation"]=="present":
                p=x.present(b["task_ref"],b["context"])
                t=x._contract.local(b["task_ref"],"Task")
                ok=p.get("status")=="READY" and set(p)=={"status","task_ref","role","stimulus","prompt","response_slots","support_allowed","modality","learner_effect"} and p["task_ref"]==b["task_ref"] and p["stimulus"]==t["stimulus"] and p["prompt"]==t["prompt"]
            elif b["operation"]=="explain_or_validate_observation":
                req=next(i["request"] for i,e in zip(inputs,expected) if e["task_ref"]==b["task_ref"] and i["category"]=="CORRECT")
                ob=x.evaluate(req);bad=dict(ob,rubric_ref=b["rubric_ref"])
                refused=x.explain(req,bad)
                ok=ob["evaluation_state"]=="EVALUATED" and refused["evaluation_state"]=="REJECT_INVALID_INPUT" and refused["independent_credit"] is False
            else:raise ValueError("unknown sealed boundary")
            probes.append(dict(case_id=b["case_id"],status="MATCH" if ok else "MISMATCH"))
        coverage=x.coverage()
    assert x.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    report=dict(seal_sha256=SEAL,case_count=len(results),matched=sum(r["status"]=="MATCH" for r in results),boundary_count=len(probes),boundary_matched=sum(p["status"]=="MATCH" for p in probes),not_applicable=len(na),cases=results,boundaries=probes,close=x.closed_receipt,canonical_target=53808,teaching_records=476,consumer_coverage=coverage,learner_effect="NOT_TESTED",rights="HOLD",verdict="PASS" if all(z["status"]=="MATCH" for z in results+probes) else "HOLD")
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);p.add_argument("aux",type=pathlib.Path);p.add_argument("output",type=pathlib.Path);a=p.parse_args()
    report=run(a.archive,a.aux)
    a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print("JOINT_COMPARISON",report["matched"],"/",report["case_count"],"BOUNDARY",report["boundary_matched"],"/",report["boundary_count"],"VERDICT",report["verdict"])
    for x in report["cases"]:
        if x["status"]!="MATCH":print("MISMATCH",x["case_id"],x["fields"],x["expected_summary"],x["actual_summary"])
    print("CLOSE",report["close"])
    sys.exit(0 if report["verdict"]=="PASS" else 2)
