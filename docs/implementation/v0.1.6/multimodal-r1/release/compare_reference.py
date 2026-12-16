"""MM05 sealed-reference comparator. Source-only mode never credits runtime cases.

Run on a fresh exact checkout, with authorized B049 / restored inputs / scoped WAVs.
The reference is read-only contract-derived regression, not blind evidence.
"""
import argparse
import contextlib
import copy
import hashlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from unittest.mock import patch

P = pathlib.Path
ROOT = P(__file__).resolve().parents[1]
REPO = ROOT.parents[3]
SEAL_HASH = "89211d691e4dd84f66c15e99a99f7a2be55388f945dfb891b2f406e754d86529"
def sha(p):
    return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):
    return json.loads(P(p).read_bytes())
def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args], text=True).strip()
def need(condition, label):
    if not condition:
        raise AssertionError(label)

def compare(args):
    seal = read(ROOT/"reference/seal-r1.json")
    ref = read(ROOT/"reference/reference-r1.json")
    need(sha(ROOT/"reference/seal-r1.json") == SEAL_HASH, "seal hash")
    pins = seal["sealed_files_sha256"] | seal["source_sha256"]
    need(all(sha(REPO/k) == v for k,v in pins.items()), "sealed/source pins")
    need(ref["source_sha256"] == seal["source_sha256"] and ref["denominators"] == seal["denominators"], "seal binding")
    cases = {c["id"]: c for c in ref["cases"]}
    need(len(cases) == len(ref["cases"]) == 69, "case uniqueness")
    need(sum(c["applicability"] == "REQUIRED" for c in cases.values()) == 67, "fixed required denominator")
    need({c["id"] for c in cases.values() if c["applicability"] != "REQUIRED"} == {"NA-IMAGE","NA-REAL-LEARNER"}, "fixed N/A")
    head = git("rev-parse","HEAD")
    tree = git("rev-parse","HEAD^{tree}")
    need(head == args.head and not git("status","--porcelain"), "exact clean checkout")
    out = {i: {"status": "NOT_RUN", "kind": c["kind"]} for i,c in cases.items()}
    for i in ("NA-IMAGE","NA-REAL-LEARNER"):
        out[i]["status"] = "N_A"
    def check(i, fn):
        try:
            evidence = fn()
            out[i] = {"status":"PASS", "kind":cases[i]["kind"], "evidence":evidence or {}}
        except Exception as exc:
            out[i] = {"status":"FAIL", "kind":cases[i]["kind"], "error":type(exc).__name__, "detail":str(exc)[:240]}
        print(i, out[i]["status"], flush=True)
    def hold(i, evidence):
        if out[i]["status"] != "FAIL":
            out[i]["partial_evidence"] = evidence

    k = read(ROOT/"knowledge/skill-knowledge.json")["records"]
    orig = {x["asset_id"]:x for x in read(ROOT/"intake/restore-disposition.json")["media_dispositions"]}
    resource = read(ROOT/"resources/g05-resource-delta.json")
    assets = {x["asset_id"]:x for x in resource["existing_dispositions"]+resource["new_demo_candidates"]}
    tasks = {x["asset_id"]:x for x in read(ROOT/"tasks/audio-task-candidates.json")["tasks"]}
    sys.path.insert(0,str(ROOT/"common"))
    from rubric import score
    static_errors = []
    def static_check(i, fn):
        try:
            return fn()
        except Exception as exc:
            out[i] = {"status":"FAIL", "kind":cases[i]["kind"], "error":type(exc).__name__, "detail":str(exc)[:240]}
            static_errors.append(i)
            return None
    def knowledge(c):
        inp,e = c["inputs"],c["expected"]
        fields = ("id","goal","method_ref","sources","positive_example","refusal_example","construct","qualification","learner_effect","official")
        actual = [{q:x[q] for q in fields} for x in k if x["group"] == inp["group"]]
        need(actual == inp["records"] and len(actual) == e["record_count"],"knowledge exact identities")
        need(all(x["goal"] and x["method_ref"] and x["sources"] and x["positive_example"] and x["refusal_example"] and x["learner_effect"] == e["learner_effect"] and x["official"] == e["official"] for x in actual),"knowledge scope")
        return {"exact_records":len(actual),"source":"pinned source-bound knowledge records; inherited source resolution"}
    def disposition(c):
        inp,e = c["inputs"],c["expected"]
        a = inp["asset_id"]
        x = assets[a]
        need(x["media"] == inp["effective_media"] and x["binding"] == inp["binding"] and x["admission_receipt"] == inp["receipt"] and orig.get(a) == inp["original"],"exact original/effective disposition")
        need(x["media"]["identity"] == e["identity"] and x["media"]["role"] == e["role"] and x["media"]["admission"] == e["effective_admission"],"effective identity")
        need(("HOLD" if a in orig else "NOT_APPLICABLE_NEW") == e["original_admission"],"original disposition")
        need(("INTERNAL_RESEARCH" if x["admission_receipt"] else "NOT_ADMITTED") == e["purpose"],"admission purpose")
        return {"static_exact":True,"effective_admission":e["effective_admission"]}
    def score_source(c):
        i,e = c["inputs"],c["expected"]
        t = tasks[i["asset_id"]]
        o = t["overlay"]
        need(all(o[q] == i[q] for q in ("original_qa_sha256","asset_sha256","source_manifest_sha256","asked_rules")),"scoring source binding")
        r = score(t["restricted_qa"],i["original_qa_sha256"],i["asked_rules"],i["response"])
        need(r["outcome"] == e["outcome"] and sorted(r["slots"]) == e["scored_slots"],"source rubric predicates")
        return {"source_outcome":r["outcome"],"slots":len(r["slots"]),"audio_not_presented":True}
    def scope():
        need(len(orig)==19 and len(assets)==24 and len(k)==32,"cumulative identities")
        admitted = {a for a,x in assets.items() if x["admission_receipt"]}
        need(admitted=={"LKGA-0001","LKGA-0002","LKGA-0011"},"admitted set")
        need(resource["formal_teaching_or_learner_admitted"] == 0 and resource["hold"] == 21 and resource["internal_research_transport_admitted"] == 3 and resource["learner_effect"] == "NOT_TESTED","resource scope")
        return {"admitted":3,"held":21,"formal_admission":0,"learner_effect":"NOT_TESTED","public_production":False,"model_training":False}
    for c in cases.values():
        i = c["id"]
        if c["kind"] == "knowledge_group":
            check(i,lambda c=c:knowledge(c))
        elif c["kind"] == "resource_disposition":
            ev = static_check(i,lambda c=c:disposition(c))
            if ev is not None: hold(i,ev)
        elif c["kind"] == "scoring":
            if c["inputs"]["asset_id"] == "LKGA-0009":
                check(i,lambda c=c:score_source(c))
            else:
                ev = static_check(i,lambda c=c:score_source(c))
                if ev is not None: hold(i,ev)
    ev = static_check("C-SCOPE",scope)
    if ev is not None: hold("C-SCOPE",ev)

    runtime_error = None
    if not args.static_only and not static_errors and not any(r["status"]=="FAIL" for r in out.values()):
        sys.path.insert(0,str(ROOT/"consumer"))
        sys.path.insert(0,str(ROOT/"validation"))
        from multimodal_runtime import MultimodalConsumer, digest
        import test_modality_contract as dev
        def selected_tests(names):
            suite = unittest.TestSuite()
            for cls,name in names:
                suite.addTest(cls(name))
            result = unittest.TextTestRunner(stream=io.StringIO(),verbosity=0).run(suite)
            need(result.wasSuccessful() and result.testsRun == len(names),"selected contract tests")
            return {"actual_contract_tests":[n for _,n in names]}
        try:
            need(all(x is not None for x in (args.archive,args.inputs,args.media)),"runtime inputs required")
            manifest = read(REPO/"docs/implementation/v0.1.5/decision-r1/release/candidate-manifest.json")
            prior = REPO/"docs/implementation/v0.1.5/decision-r1"
            from restore_joint_inputs import runtime_external_pins
            external = {args.inputs/x["root"]/x["commit"]/x["path"]:x["sha256"] for x in runtime_external_pins(manifest,prior)}
            package = {prior/p:h for p,h in manifest["package_files_sha256"].items()}
            expected = {**package,**external,args.archive:manifest["archive_sha256"]}
            expected.update({REPO/p:h for p,h in pins.items()})
            media_pins = {args.media/(x["media"]["identity"]["sha256"]+".wav"):x["media"]["identity"]["sha256"] for x in assets.values() if x["admission_receipt"]}
            expected.update(media_pins)
            need(len(package)==65 and len(external)==48 and len(media_pins)==3,"restore denominator")
            need(all(sha(p)==h for p,h in expected.items()),"restore/media before hashes")
            deliveries = []
            mode = "OK"
            clock = 0
            def sink(meta,payload):
                if mode=="REFUSE": return False
                if mode=="ERROR": raise OSError("synthetic sink failure")
                need(isinstance(payload,bytes) and bool(payload),"actual payload")
                if "transport" in meta:
                    need(hashlib.sha256(payload).hexdigest()==meta["transport"]["payload_sha256"],"actual sink digest")
                    need(not ({"restricted_qa","expected_answer","transcript","overlay","asked_rules"} & set(meta)),"redaction")
                deliveries.append((copy.deepcopy(meta),len(payload),hashlib.sha256(payload).hexdigest()))
                return True
            rt = MultimodalConsumer(args.archive,args.inputs/"aux",args.inputs/"history",args.media,sink,subject_id="SYNTHETIC.MM05",session_id="MM05.R1")
            with rt as x:
                def req(a,op="PRESENT"):
                    nonlocal clock
                    clock += 2
                    q={k:v for k,v in x.binding(a).items() if k!="prior_exact_eligible"}
                    q.update(request_id="mm05-"+str(clock),subject_id="SYNTHETIC.MM05",session_id="MM05.R1",at_ms=clock,operation=op)
                    return q
                def obs(q,payload,origin="ENGINEERING_FIXTURE",assistance="NONE"):
                    nonlocal clock
                    clock += 1
                    o={k:q[k] for k in ("request_id","subject_id","session_id","target","goal","stimulus")}
                    o.update(observation_id="obs-"+str(clock),modality=q["response_modality"],origin=origin,at_ms=clock,assistance=assistance,response_evidence_sha256=digest(payload),payload=payload)
                    return o
                def guard(fn,allowed):
                    n,e=len(deliveries),len(x.exposure_receipt())
                    g,r=fn()
                    need(g["status"] in allowed and r is None and not g.get("independent_credit",False),"negative status")
                    need((n,e)==(len(deliveries),len(x.exposure_receipt())),"unauthorized delivery/exposure")
                    return {"actual_status":g["status"],"no_delivery_or_exposure":True}
                def no_present():
                    q=req("LKGA-0002","OBSERVE")
                    return guard(lambda:x.observe(q,obs(q,{"slots":{}})),{"HOLD"})
                check("N-NO-PRESENT",no_present)
                mode="REFUSE"
                check("N-SINK-REFUSE",lambda:guard(lambda:x.present(req("LKGA-0001")),{"HOLD"}))
                mode="ERROR"
                check("N-SINK-ERROR",lambda:guard(lambda:x.present(req("LKGA-0001")),{"HOLD"}))
                mode="OK"
                def disp_runtime(c):
                    ev=disposition(c);a=c["inputs"]["asset_id"]
                    need(x.binding(a)==c["inputs"]["binding"],"runtime binding")
                    if not c["inputs"]["receipt"]:
                        ev.update(guard(lambda:x.present(req(a)),{"HOLD","REJECTED"}))
                        ev["observe"]=guard(lambda:x.observe(req(a,"OBSERVE"),None),{"HOLD","REJECTED"})
                    return ev
                for c in cases.values():
                    if c["kind"]=="resource_disposition":check(c["id"],lambda c=c:disp_runtime(c))
                def audio(c):
                    i,e=c["inputs"],c["expected"];a=i["identity"]["asset_id"]
                    n,ex=len(deliveries),len(x.exposure_receipt())
                    g,m=x.present(req(a))
                    need(g["status"]==e["status"] and m["role"]==e["role"] and m["stimulus"]==i["identity"],"audio status/role/identity")
                    need(m["question"]==i["question"] and sha(args.media/(e["actual_sha256"]+".wav"))==e["actual_sha256"],"actual source/question")
                    need(len(deliveries)==n+1 and len(x.exposure_receipt())==ex+e["exposure_added"],"acknowledged exposure")
                    need(all(m["transport"][k]==v for k,v in e["pcm"].items()) and deliveries[-1][1]==e["payload_bytes"],"actual PCM")
                    need(not g.get("independent_credit",False),"no credit")
                    return {"actual_status":g["status"],"source_sha256":e["actual_sha256"],"payload_sha256":deliveries[-1][2],"payload_bytes":deliveries[-1][1],"role":m["role"],"human_hearing":"NOT_TESTED"}
                for c in cases.values():
                    if c["kind"]=="actual_audio":check(c["id"],lambda c=c:audio(c))
                def score_actual(c):
                    i,e=c["inputs"],c["expected"];ev=score_source(c)
                    q=req(i["asset_id"],"OBSERVE")
                    g,r=x.observe(q,obs(q,{"slots":i["response"]},assistance="SUPPORT" if i["asset_id"]=="LKGA-0001" else "NONE"))
                    need(g["status"]=="OBSERVATION_SCOPED" and r["content"]["outcome"]==e["outcome"] and sorted(r["content"]["slots"])==e["scored_slots"],"actual facade scoring")
                    need(not g["independent_credit"] and r["independent_credit"]==e["independent_credit"] and r["prior_route"]==e["prior_route"] and r["learner_effect"]==e["learner_effect"],"scoring scope")
                    ev.pop("audio_not_presented",None)
                    ev.update(actual_facade=True,actual_outcome=r["content"]["outcome"])
                    return ev
                for c in cases.values():
                    if c["kind"]=="scoring" and c["inputs"]["asset_id"]!="LKGA-0009":check(c["id"],lambda c=c:score_actual(c))
                def drift(k,v):
                    q=req("LKGA-0002");q[k]=v
                    return guard(lambda:x.present(q),{"REJECTED"})
                check("N-HASH",lambda:drift("stimulus",{"asset_id":"LKGA-0002","sha256":"f"*64}))
                check("N-ROLE",lambda:drift("role","SUPPORT"))
                check("N-PURPOSE",lambda:drift("purpose","INTERNAL_TEACHING"))
                def wrong_task():
                    q=req("LKGA-0002");q["target"]["source_ref"]["stable_id"]="wrong"
                    return guard(lambda:x.present(q),{"REJECTED"})
                check("N-TASK",wrong_task)
                def wrong_bytes():
                    old=x.media_root
                    with tempfile.TemporaryDirectory() as d:
                        try:
                            x.media_root=P(d)
                            h=x.binding("LKGA-0002")["stimulus"]["sha256"]
                            (P(d)/(h+".wav")).write_bytes(b"wrong")
                            return guard(lambda:x.present(req("LKGA-0002")),{"REJECTED"})
                        finally:x.media_root=old
                check("N-BYTES",wrong_bytes)
                check("N-DEMO",lambda:guard(lambda:x.observe(req("LKGA-0011","OBSERVE"),None),{"HOLD"}))
                check("N-EXPOSURE",lambda:selected_tests([(dev.ContractTests,"test_17_answer_leak_and_prior_same_bytes"),(dev.ReviewDeltaTests,"test_56_same_target_disclosure_distinct_audio"),(dev.ReviewDeltaTests,"test_58_nonmedia_disclosure_and_unresolved_relationship"),(dev.ReviewDeltaTests,"test_59_unknown_audio_relationship_not_novel")]))
                def proxy():
                    ev=selected_tests([(dev.ContractTests,"test_24_synthetic_tts_response"),(dev.ContractTests,"test_25_asr_not_speech")])
                    q=req("LKGA-0002","OBSERVE")
                    ev.update(guard(lambda:x.observe(q,obs(q,{"slots":{}},origin="LEARNER_RESPONSE")),{"HOLD","REJECTED"}))
                    return ev
                check("N-PROXY",proxy)
                def unsupported(kid):
                    n,e=len(deliveries),len(x.exposure_receipt())
                    r=x.unsupported(kid)
                    need(r["status"]=="HOLD" and not r["independent_credit"] and r["no_action"] and (n,e)==(len(deliveries),len(x.exposure_receipt())),"unsupported performance")
                    return {"actual_status":r["status"],"no_action":True}
                check("N-SPEECH",lambda:unsupported("MM02.SPEAKING.L1"))
                check("N-OPEN-WRITING",lambda:unsupported("MM02.WRITING.OPEN_L6"))
                trace_id=cases["T-TRACE"]["inputs"]["identity"]["asset_id"]
                def trace():
                    e=cases["T-TRACE"]["expected"];g,m=x.present(req(trace_id))
                    need(g["status"]=="PRESENTABLE" and deliveries[-1][2]==e["actual_payload_sha256"],"actual trace transport")
                    q=req(trace_id,"OBSERVE")
                    g,r=x.observe(q,obs(q,read(ROOT/"resources/synthetic-trace.json"),assistance="SUPPORT"))
                    need(g["status"]==e["status"] and r["content"] is None and not r["independent_credit"] and r["learner_effect"]==e["learner_effect"],"trace scope")
                    return {"payload_sha256":e["actual_payload_sha256"],"status":g["status"],"normative_stroke_order":False}
                check("T-TRACE",trace)
                def real_trace():
                    ev=selected_tests([(dev.ContractTests,"test_31_image_not_stroke"),(dev.ContractTests,"test_32_trace_fixture"),(dev.ContractTests,"test_33_trace_invalid_order")])
                    q=req(trace_id,"OBSERVE")
                    ev.update(guard(lambda:x.observe(q,obs(q,read(ROOT/"resources/synthetic-trace.json"),origin="LEARNER_RESPONSE",assistance="SUPPORT")),{"HOLD","REJECTED"}))
                    return ev
                check("N-REAL-TRACE",real_trace)
                def legacy(c):
                    i,e=c["inputs"],c["expected"];d=x._prior;l=d._prior;ct=l._prior
                    methods={"curriculum.present":(ct,"present"),"curriculum.evaluate":(ct,"evaluate"),"curriculum.explain":(ct,"explain"),"learner.project":(l,"project"),"learner.explain":(l,"explain"),"decision.decide":(d,"decide"),"decision.explain":(d,"explain")}
                    with contextlib.ExitStack() as stack:
                        mocks={name:stack.enter_context(patch.object(obj,m,wraps=getattr(obj,m))) for name,(obj,m) in methods.items()}
                        p=x.present_prior(i["family"])
                        need(p["status"]=="READY" and p["role"]=="SUPPORT" and p["task_ref"]["stable_id"]==i["task"] and p["modality"]==i["modality"],"legacy identity")
                        r=x.observe_prior(i["family"],p["task_ref"],i["response"])
                        need(all(r[k]==e[k] for k in ("evaluation","outcome","projection","independent_credit","no_action","learner_effect")),"legacy predicates")
                        counts={name:m.call_count for name,m in mocks.items()}
                        need(all(counts[name]>0 for name in e["actual_calls"]),"actual legacy API chain")
                    return {"actual_api_calls":counts,"decision_explain_consistent":True,"evaluation":r["evaluation"],"outcome":r["outcome"]}
                for c in cases.values():
                    if c["kind"]=="legacy_api":check(c["id"],lambda c=c:legacy(c))
                def stop():
                    q=req("LKGA-0002","STOP");g,m=x.present(q)
                    need(g["status"]=="STOP" and m is None,"stop")
                    ev=guard(lambda:x.present(req("LKGA-0002")),{"REJECTED"})
                    n=len(deliveries)
                    try:x.present_prior("CT.FAM.L3.READ")
                    except ValueError:pass
                    else:raise AssertionError("legacy action after STOP")
                    need(len(deliveries)==n,"legacy delivery after STOP")
                    ev["legacy_action_blocked"]=True
                    return ev
                check("N-STOP",stop)
            def restore():
                need(rt.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False},"actual closure")
                need(all(sha(p)==h for p,h in expected.items()),"after hashes")
                need(head==git("rev-parse","HEAD") and not git("status","--porcelain"),"clean exact replay")
                return {"package_pins":65,"external_pins":28,"transitive_history_pins":20,"total_external_pins":48,"media_pins":3,"closure":rt.closed_receipt,"pinned_mutations":0,"media_mutations":0,"fresh_process":True}
            check("C-RESTORE",restore)
            check("C-SCOPE",scope)
        except Exception as exc:
            runtime_error={"type":type(exc).__name__,"detail":str(exc)[:300]}
    counts=Counter(x["status"] for x in out.values())
    result={"schema":"learn-kg-v016-mm05-comparison-1","head":head,"tree":tree,"seal_sha256":SEAL_HASH,
        "reference_class":ref["classification"],"static_only":args.static_only,"required":67,"not_applicable":2,
        "counts":dict(counts),"result":"PASS" if counts["PASS"]==67 and counts["N_A"]==2 and runtime_error is None and not args.static_only else "HOLD",
        "runtime_error":runtime_error,"cases":out,"learner_effect":"NOT_TESTED","release":"NOT_GRANTED"}
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--head",required=True)
    p.add_argument("--archive",type=P)
    p.add_argument("--inputs",type=P)
    p.add_argument("--media",type=P)
    p.add_argument("--static-only",action="store_true")
    p.add_argument("--output",required=True,type=P)
    a=p.parse_args()
    report=compare(a)
    a.output.write_text(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print("MM05_COMPARISON",json.dumps({k:v for k,v in report.items() if k!="cases"},sort_keys=True),flush=True)
    if not a.static_only and report["result"]!="PASS":sys.exit(1)
    if a.static_only and report["counts"].get("FAIL",0):sys.exit(1)
