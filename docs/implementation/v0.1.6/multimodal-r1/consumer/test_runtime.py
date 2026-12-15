"""Actual MM04 engineering integration witness; no independent reference or learner."""
import argparse,copy,hashlib,io,json,pathlib,sys,tempfile
from multimodal_runtime import MultimodalConsumer,ROOT,PRIOR,PINS,sha,pinned,digest
P=pathlib.Path
def run(args):
    manifest=json.loads((PRIOR/"release/candidate-manifest.json").read_text())
    pins={PRIOR/k:v for k,v in manifest["package_files_sha256"].items()}
    pins.update({args.inputs/x["root"]/x["commit"]/x["path"]:x["sha256"] for x in manifest["external_inputs"]})
    pins[args.archive]=manifest["archive_sha256"]
    pins.update({ROOT/k:v for k,v in PINS.items()})
    assert len(manifest["package_files_sha256"])==65 and len(manifest["external_inputs"])==28
    before={str(p):sha(p.read_bytes()) for p in pins};assert all(before[str(p)]==h for p,h in pins.items())
    media_before={p.name:sha(p.read_bytes()) for p in args.media.glob("*.wav")};assert len(media_before)==3
    deliveries=[];checks=[];clock=0;mode="OK"
    def sink(meta,payload):
        if mode=="FAIL":return False
        if mode=="ERROR":raise OSError("synthetic transport error")
        assert isinstance(payload,bytes) and payload
        # Actual bytes consumed by in-memory transport endpoint, not human hearing.
        b=io.BytesIO();b.write(payload);b.seek(0);received=b.read();assert received==payload
        if "transport" in meta:
            assert sha(received)==meta["transport"]["payload_sha256"]
            assert not ({"restricted_qa","expected_answer","transcript","overlay","asked_rules"} & set(meta))
        deliveries.append({"meta_sha256":digest(meta),"payload_sha256":sha(received),"bytes":len(received),"encoding":meta.get("transport",{}).get("encoding","UTF8_TEXT")})
        return True
    rt=MultimodalConsumer(args.archive,args.inputs/"aux",args.inputs/"history",args.media,sink)
    def check(name,fn):
        out=fn();checks.append({"name":name,"result":out});print("CHECK",name,flush=True);return out
    with rt as x:
        def request(asset,op="PRESENT"):
            nonlocal clock
            clock+=2
            b=x.binding(asset);q={k:v for k,v in b.items() if k!="prior_exact_eligible"}
            q.update(request_id="mm04-"+str(clock),subject_id="SYNTHETIC.MM04",session_id="MM04.R1",operation=op,at_ms=clock)
            return q
        def obs(q,payload,origin="ENGINEERING_FIXTURE",assistance="NONE"):
            nonlocal clock
            clock+=1
            r={k:q[k] for k in ("request_id","subject_id","session_id","target","goal","stimulus")}
            r.update(observation_id="obs-"+str(clock),modality=q["response_modality"],origin=origin,at_ms=clock,assistance=assistance,response_evidence_sha256=digest(payload),payload=payload)
            return r
        def present(asset):
            q=request(asset);g,m=x.present(q);assert g["status"]=="PRESENTABLE" and m["stimulus"]==q["stimulus"]
            return {"status":g["status"],"transport":m["transport"],"role":m["role"]}
        def attempt(asset,payload,expected,assistance="NONE"):
            q=request(asset,"OBSERVE");g,r=x.observe(q,obs(q,payload,assistance=assistance));assert g["status"]=="OBSERVATION_SCOPED" and not g["independent_credit"] and not r["independent_credit"] and r["prior_route"]=="HOLD"
            assert r["content"]["outcome"]==expected
            return {"status":g["status"],"independence":g["independence"],"outcome":r["content"]["outcome"]}
        def reject_present(q,want):
            n=len(deliveries);e=len(x.exposure_receipt());g,m=x.present(q);assert g["status"]==want and m is None and len(deliveries)==n and len(x.exposure_receipt())==e
            return g["reason"]
        def no_present():
            q=request("LKGA-0002","OBSERVE");g,r=x.observe(q,obs(q,{"slots":{"姓名":"zhao ning","职业":"老师"}}));assert g["status"]=="HOLD" and r is None
            return g["reason"]
        check("observe_before_actual_transport",no_present)
        mode="FAIL";check("transport_refusal_no_exposure",lambda:reject_present(request("LKGA-0001"),"HOLD"));mode="ERROR";check("transport_error_no_exposure",lambda:reject_present(request("LKGA-0001"),"HOLD"));mode="OK"
        check("actual_listening_support",lambda:present("LKGA-0001"))
        check("support_scoped_score",lambda:attempt("LKGA-0001",{"slots":{"姓名":"lin2 an1","身份":"学生"}},"CORRECT","SUPPORT"))
        check("actual_distinct_independent_audio",lambda:present("LKGA-0002"))
        check("independent_fixture_no_credit",lambda:attempt("LKGA-0002",{"slots":{"姓名":"zhao4 ning2","职业":"老师"}},"CORRECT"))
        check("incorrect_sound",lambda:attempt("LKGA-0002",{"slots":{"姓名":"zhao3 ning2","职业":"老师"}},"INCORRECT"))
        check("unknown_hanzi_only",lambda:attempt("LKGA-0002",{"slots":{"姓名":"赵宁","职业":"老师"}},"UNKNOWN"))
        check("actual_speaking_demo",lambda:present("LKGA-0011"))
        def demo_observe():
            q=request("LKGA-0011","OBSERVE");g,r=x.observe(q,None);assert g["status"]=="HOLD" and r is None;return g["reason"]
        check("demo_no_assessment",demo_observe)
        check("held_phonetic_asset",lambda:reject_present(request("LKGA-0020"),"HOLD"))
        def drift(key,value):
            q=request("LKGA-0002");q[key]=value;return reject_present(q,"REJECTED")
        check("wrong_role",lambda:drift("role","SUPPORT"))
        check("wrong_purpose",lambda:drift("purpose","INTERNAL_TEACHING"))
        check("wrong_stimulus_hash",lambda:drift("stimulus",{"asset_id":"LKGA-0002","sha256":"f"*64}))
        q=request("LKGA-0002");q["target"]["source_ref"]["stable_id"]="wrong";check("wrong_task_identity",lambda:reject_present(q,"REJECTED"))
        def wrong_bytes():
            old=x.media_root
            with tempfile.TemporaryDirectory() as td:
                x.media_root=P(td)
                b=x.binding("LKGA-0002");(x.media_root/(b["stimulus"]["sha256"]+".wav")).write_bytes(b"wrong")
                try:return reject_present(request("LKGA-0002"),"REJECTED")
                finally:x.media_root=old
        check("actual_wrong_bytes",wrong_bytes)
        trace="MM03.TRACE.TRANSPORT.R1"
        check("actual_trace_transport",lambda:present(trace))
        def trace_check():
            q=request(trace,"OBSERVE");g,r=x.observe(q,obs(q,json.loads((ROOT/"resources/synthetic-trace.json").read_text()),assistance="SUPPORT"));assert g["status"]=="OBSERVATION_SCOPED" and r["content"] is None and not r["independent_credit"];return g["status"]
        check("trace_fixture_no_stroke_qualification",trace_check)
        def real_trace():
            q=request(trace,"OBSERVE");g,r=x.observe(q,obs(q,json.loads((ROOT/"resources/synthetic-trace.json").read_text()),origin="LEARNER_RESPONSE",assistance="SUPPORT"));assert g["status"]=="HOLD";return g["reason"]
        check("real_trace_refusal",real_trace)
        for kid in ("MM02.PHONETICS.CONTEXT_TONE","MM02.SPEAKING.L1","MM02.WRITING.OPEN_L6"):
            def held(kid=kid):
                r=x.unsupported(kid);assert r["status"]=="HOLD" and not r["independent_credit"];return r
            check("unsupported:"+kid,held)
        for family,response in [("CT.FAM.L3.READ",{"name":"周同学","class":"一班","bag":"绿书包"}),("CT.FAM.L2.WRITE",{"name":"林月","age":"19","birthday":"四月六日","sentence":"我叫林月，今年19岁。"})]:
            def prior(family=family,response=response):
                r=x.present_prior(family);assert r["status"]=="READY" and r["role"]=="SUPPORT"
                z=x.observe_prior(family,r["task_ref"],response);assert z["evaluation"]=="EVALUATED" and z["outcome"]=="CORRECT" and z["projection"]=="PROJECTED" and not z["independent_credit"] and z["no_action"]
                return z
            check("actual_prior:"+family,prior)
        events=x.exposure_receipt();assert len(events)==4 and len({e["event_id"] for e in events})==4
        q=request("LKGA-0002");q["operation"]="STOP";g,m=x.present(q);assert g["status"]=="STOP" and m is None
        check("stop_blocks_transport",lambda:reject_present(request("LKGA-0002"),"REJECTED"))
        assert len(deliveries)==6
    assert rt.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    after={str(p):sha(p.read_bytes()) for p in pins};assert before==after
    assert media_before=={p.name:sha(p.read_bytes()) for p in args.media.glob("*.wav")}
    report={"schema":"learn-kg-v016-mm04-builder-witness-1","checks":checks,"check_count":len(checks),"actual_deliveries":deliveries,"actual_exposure_events":events,"closure":rt.closed_receipt,"pinned_mutations":0,"media_mutations":0,"actual_audio_transport_count":3,"human_hearing":"NOT_TESTED","learner_effect":"NOT_TESTED","independent_reference":"NOT_ACCESSED","gpu_used":False}
    args.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print("MM04_ACTUAL_PASS",len(checks),len(deliveries),rt.closed_receipt,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("archive","inputs","media","output"):p.add_argument(k,type=P)
    run(p.parse_args())
