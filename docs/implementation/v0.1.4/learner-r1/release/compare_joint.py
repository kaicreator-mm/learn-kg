"""LM05 actual joint evaluation. Frozen LM03 comparison, no adaptation."""
import argparse,collections,hashlib,json,pathlib,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"consumer"),str(ROOT/"reference")]
import learner_runtime as rt
import compare_reference as cmp
import verify_seal as vs
c=rt.c
SEAL="39762ae05a3a62e86d9e1996bf53f550a4cf7f043c05f96b146725321ec3da50"
def read(p):return c.strict_json(p.read_bytes())
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def diff(a,b,p=""):
    if c.eq(a,b):return []
    if type(a)!=type(b):return [p or "/"]
    if isinstance(a,dict):
        return [q for k in sorted(set(a)|set(b)) for q in (diff(a[k],b[k],p+"/"+k) if k in a and k in b else [p+"/"+k])]
    if isinstance(a,list):
        if len(a)!=len(b):return [p+"/length"]
        return [q for i,(x,y) in enumerate(zip(a,b)) for q in diff(x,y,p+"/"+str(i))]
    return [p or "/"]
def run(archive,aux,history,output):
    ref=ROOT/"reference"
    assert c.sha(ref/"seal.json")==SEAL
    vs.verify(ref)
    denominator=read(ref/"denominator.json");steps=rows(ref/"steps.jsonl")
    assert len(steps)==97 and len({x["step_id"] for x in steps})==97
    assert denominator["case_count"]==21 and denominator["not_applicable_count"]==2 and len(denominator["category_counts"])==14
    results=[];negative=[];explain_count=0;tamper_count=0
    consumer=rt.LearnerEvidenceConsumer(archive,aux,history_root=history)
    handles=[]
    with consumer as x:
        handles=list(x._prior._old.connections)
        assert len(handles)==19 and len(x._contract.records)==85 and len(x._tasks)==21
        for s in steps:
            item=dict(step_id=s["step_id"],case_id=s["case_id"],categories=s["categories"],input_sha256=c.digest(dict(events=s["events"],query=s["query"])),expected_sha256=c.digest(s["expected"]),actual_sha256=None,comparison="NOT_RUN",explain="NOT_APPLICABLE",tamper="NOT_APPLICABLE")
            actual=None;explained=None;tampered=None
            try:
                actual=x.project(s["events"],s["query"])
                item["actual_sha256"]=c.digest(actual)
                match=cmp.compare_snapshot(s,actual,x._policy)
                item["comparison"]="PASS" if match else "FAIL"
                if not match:
                    opts=[s["expected"]]+([s["allowed_expected_alternative"]] if "allowed_expected_alternative" in s else [])
                    item["mismatch_paths"]=min((diff(cmp.expected_semantic(v),cmp.semantic(actual)) for v in opts),key=len)
                if actual["status"]=="PROJECTED":
                    explain_count+=1
                    explained=x.explain(actual,s["events"],s["query"])
                    c.validate_snapshot(explained,x._policy)
                    item["explain_sha256"]=c.digest(explained)
                    item["explain"]="PASS" if c.eq(actual,explained) else "FAIL"
                if s["tamper"] is not None:
                    tamper_count+=1
                    if actual["status"]=="PROJECTED":
                        changed=cmp.tamper_snapshot(s,actual)
                        tampered=x.explain(changed,s["events"],s["query"])
                        c.validate_snapshot(tampered,x._policy)
                        item["tamper_sha256"]=c.digest(tampered)
                        item["tamper"]="PASS" if tampered["status"]=="REJECTED" else "FAIL"
                    else:item["tamper"]="FAIL"
                item["status"]="PASS" if item["comparison"]=="PASS" and item["explain"] in ("PASS","NOT_APPLICABLE") and item["tamper"] in ("PASS","NOT_APPLICABLE") else "FAIL"
            except Exception as e:
                item["status"]="FAIL";item["exception"]=type(e).__name__+": "+str(e)
            if item["status"]!="PASS":
                negative.append(dict(step_id=s["step_id"],actual=actual,explained=explained,tampered=tampered,result=item))
            results.append(item)
    assert consumer.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    for h in handles:
        try:h.execute("select 1")
        except sqlite3.ProgrammingError:pass
        else:raise AssertionError("actual handle not closed")
    categories={}
    for k in sorted(denominator["category_counts"]):
        chosen=[r for r in results if k in r["categories"]]
        assert len(chosen)==denominator["category_counts"][k]
        categories[k]=dict(applicable=len(chosen),passed=sum(r["status"]=="PASS" for r in chosen))
    passed=sum(r["status"]=="PASS" for r in results)
    case_ids={r["case_id"] for r in results};passed_cases={r for r in case_ids if all(x["status"]=="PASS" for x in results if x["case_id"]==r)}
    report=dict(profile="LM05_ACTUAL_SEALED_JOINT",seal_sha256=SEAL,base="1c1527450e548bdfa1bba9e188be18728c96002f",predecessor=c.BASE,predecessor_manifest_sha256=c.BASE_MANIFEST,canonical=53808,teaching=476,curriculum=35,learner_records=85,package_pins=49,auxiliary_pins=10,selected_history_files=14,case_count=len(case_ids),passed_cases=len(passed_cases),applicable_steps=len(results),passed_steps=passed,not_applicable=denominator["not_applicable"],categories=categories,actual_explain_calls=explain_count,actual_tamper_checks=tamper_count,close=consumer.closed_receipt,saved_handles_verified=len(handles),results=results,failed_steps=[x["step_id"] for x in negative],status="PASS" if passed==97 and len(passed_cases)==21 and tamper_count==3 else "HOLD",learner_effect="NOT_TESTED",rights="HOLD",official="NONE")
    output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    output.with_suffix(".negative.json").write_text(json.dumps(negative,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print("ACTUAL_JOINT",report["status"],passed,"/97",len(passed_cases),"/21","explain",explain_count,"tamper",tamper_count,"failed",report["failed_steps"],"close",report["close"])
    for r in results:
        if r["status"]!="PASS":print("FAILED",r["step_id"],r.get("mismatch_paths"),r.get("exception"),r["comparison"],r["explain"],r["tamper"])
    return 0 if report["status"]=="PASS" else 2
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("archive","aux","history","output"):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();sys.exit(run(a.archive,a.aux,a.history,a.output))
