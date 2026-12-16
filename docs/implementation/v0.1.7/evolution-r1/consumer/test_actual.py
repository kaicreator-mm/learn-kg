"""Actual EV04 engineering run. Six fixed obligations E16-E21; no adoption."""
import argparse,copy,hashlib,io,json,sys,tempfile,subprocess
from pathlib import Path
from evolution_consumer import KnowledgeEvolutionConsumer
from evolution import load, sha
from multimodal_runtime import digest, ROOT as MMROOT, PRIOR
sys.path.insert(0,str(MMROOT/"release"))
from restore_joint_inputs import runtime_external_pins, MANIFEST

K="MM02.LISTENING.L1"
P=Path
CLOSURE={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}

def run(a):
    ctx=load(a.repo)
    manifest=json.loads(MANIFEST.read_bytes())
    pins={PRIOR/k:v for k,v in manifest["package_files_sha256"].items()}
    pins.update({a.inputs/x["root"]/x["commit"]/x["path"]:x["sha256"] for x in runtime_external_pins(manifest,MANIFEST.parent.parent)})
    pins[a.archive]=manifest["archive_sha256"]
    pins.update({a.repo/k:v for k,v in ctx["source_hashes"].items()})
    media={p:sha(p.read_bytes()) for p in a.media.glob("*.wav")}
    assert len(media)==3 and len(runtime_external_pins(manifest,MANIFEST.parent.parent))==48
    assert all(sha(p.read_bytes())==h for p,h in pins.items())
    checks={}; deliveries=[]; closures=[]; modes={"sink":"OK"};clock=0
    def sink(meta,payload):
        if modes["sink"]=="REFUSE":return False
        if modes["sink"]=="ERROR":raise OSError("fixture sink error")
        b=io.BytesIO();b.write(payload);b.seek(0);actual=b.read()
        assert actual==payload and actual
        if "transport" in meta:
            assert sha(actual)==meta["transport"]["payload_sha256"]
            assert not ({"restricted_qa","expected_answer","transcript","overlay","asked_rules","locator","path"}&set(meta))
        deliveries.append(dict(payload_sha256=sha(actual),bytes=len(actual),meta_sha256=digest(meta),encoding=meta.get("transport",{}).get("encoding","UTF8_TEXT")))
        return True
    def req(b,session,operation="PRESENT"):
        nonlocal clock
        clock+=2
        q={k:copy.deepcopy(v) for k,v in b.items() if k!="prior_exact_eligible"}
        q.update(request_id="ev04-"+str(clock),subject_id="SYNTHETIC.EV04",session_id=session,operation=operation,at_ms=clock)
        return q
    def obs(q,payload,origin="ENGINEERING_FIXTURE",assistance="NONE"):
        nonlocal clock
        clock+=1
        o={k:copy.deepcopy(q[k]) for k in ("request_id","subject_id","session_id","target","goal","stimulus")}
        o.update(observation_id="obs-"+str(clock),modality=q["response_modality"],origin=origin,at_ms=clock,assistance=assistance,response_evidence_sha256=digest(payload),payload=payload)
        return o
    def check(case,value):
        assert case not in checks
        checks[case]=dict(status="PASS",evidence=value)
        print("CHECK",case,flush=True)
    def consumer(enabled,session):
        return KnowledgeEvolutionConsumer(a.repo,a.archive,a.inputs,a.media,sink,candidate_enabled=enabled,session_id=session)
    def legacy(x):
        family="CT.FAM.L3.READ"; r=x.present_prior(family)
        assert r["status"]=="READY" and r["role"]=="SUPPORT"
        z=x.observe_prior(family,r["task_ref"],{"name":"周同学","class":"一班","bag":"绿书包"})
        assert z["evaluation"]=="EVALUATED" and z["outcome"]=="CORRECT" and z["projection"]=="PROJECTED" and not z["independent_credit"] and z["no_action"]
        return z
    base=consumer(False,"EV04.BASELINE")
    with base as x:
        b=ctx["tasks"]["LKGA-0001"]["binding"];q=req(b,"EV04.BASELINE")
        n=len(deliveries);g,m=x.present(K,"SUPPORT",q)
        assert x.binding(K,"SUPPORT") is None and g["status"]=="HOLD" and m is None and len(deliveries)==n and x.exposure_receipt()==[]
        check("E16",dict(status=g["status"],reason=g["reason"],delivery_delta=0,exposure_count=0))
        old_legacy=legacy(x)
    closures.append(base.closed_receipt);assert base.closed_receipt==CLOSURE
    cand=consumer(True,"EV04.CANDIDATE")
    with cand as x:
        session="EV04.CANDIDATE"
        def q(role,op="PRESENT"):return req(x.binding(K,role),session,op)
        def refused(role,request,want):
            n=len(deliveries);before=x.exposure_receipt()
            g,m=x.present(K,role,request)
            assert g["status"] in want and m is None and len(deliveries)==n and x.exposure_receipt()==before
            return dict(status=g["status"],reason=g["reason"],delivery_delta=0,exposure_delta=0)
        def deliver(role,asset):
            before=len(x.exposure_receipt());n=len(deliveries)
            request=q(role);g,m=x.present(K,role,request)
            assert g["status"]=="PRESENTABLE" and m["stimulus"]==request["stimulus"] and m["role"]==role
            assert len(deliveries)==n+1 and len(x.exposure_receipt())==before+1
            w=ctx["package"]["actual_transport_witnesses"][asset]
            assert deliveries[-1]["bytes"]==w["payload_bytes"] and deliveries[-1]["payload_sha256"]==w["payload_sha256"]
            assert x.exposure_receipt()[-1]["stimulus"]==request["stimulus"]
            return dict(asset_id=asset,role=role,status=g["status"],transport=m["transport"],payload_bytes=deliveries[-1]["bytes"],exposure_delta=1)
        request=q("INDEPENDENT","OBSERVE")
        payload={"slots":{"姓名":"zhao4 ning2","职业":"老师"}}
        g,z=x.observe(K,"INDEPENDENT",request,obs(request,payload))
        assert g["status"]=="HOLD" and z is None
        negatives={"observe_before_delivery":g["reason"]}
        modes["sink"]="REFUSE";negatives["sink_refusal"]=refused("SUPPORT",q("SUPPORT"),{"HOLD"})
        modes["sink"]="ERROR";negatives["sink_error"]=refused("SUPPORT",q("SUPPORT"),{"HOLD"})
        modes["sink"]="OK"
        wrong=q("SUPPORT");wrong["stimulus"]["sha256"]="f"*64
        negatives["wrong_identity"]=refused("SUPPORT",wrong,{"REJECTED"})
        # Only point the existing facade at isolated scratch bytes for the negative
        # test. Never alter the restored media or source package.
        old=x._prior.media_root
        with tempfile.TemporaryDirectory() as td:
            x._prior.media_root=P(td)
            try:
                negatives["missing_bytes"]=refused("SUPPORT",q("SUPPORT"),{"HOLD","REJECTED"})
                b=x.binding(K,"SUPPORT")
                (P(td)/(b["stimulus"]["sha256"]+".wav")).write_bytes(b"wrong")
                negatives["wrong_bytes"]=refused("SUPPORT",q("SUPPORT"),{"REJECTED"})
            finally:x._prior.media_root=old
        check("E17",deliver("SUPPORT","LKGA-0001"))
        check("E18",deliver("INDEPENDENT","LKGA-0002"))
        q1=q("INDEPENDENT","OBSERVE");g,z=x.observe(K,"INDEPENDENT",q1,obs(q1,payload))
        assert g["status"]=="OBSERVATION_SCOPED" and not g["independent_credit"] and not z["independent_credit"] and z["prior_route"]=="HOLD" and z["content"]["outcome"]=="CORRECT" and z["learner_effect"]=="NOT_TESTED" and z["no_action"]
        check("E19",dict(status=g["status"],outcome=z["content"]["outcome"],independent_credit=False,prior_route=z["prior_route"],learner_effect=z["learner_effect"]))
        q1=q("INDEPENDENT","OBSERVE");g,z=x.observe(K,"INDEPENDENT",q1,obs(q1,payload,origin="LEARNER_RESPONSE"))
        assert g["status"]=="HOLD" and z is None
        negatives["real_learner_refusal"]=g["reason"]
        new_legacy=legacy(x);assert old_legacy==new_legacy
        check("E21",dict(baseline=old_legacy,candidate=new_legacy,equal=True))
        exposure=x.exposure_receipt();assert len(exposure)==2 and len({e["event_id"] for e in exposure})==2
        stop=q("INDEPENDENT");stop["operation"]="STOP";g,z=x.present(K,"INDEPENDENT",stop);assert g["status"]=="STOP" and z is None
        after=req(ctx["tasks"]["LKGA-0002"]["binding"],session)
        negatives["after_stop"]=refused("INDEPENDENT",after,{"REJECTED"})
        assert x.exposure_receipt()==exposure
        check("E20",negatives)
    closures.append(cand.closed_receipt);assert cand.closed_receipt==CLOSURE
    assert set(checks)=={"E16","E17","E18","E19","E20","E21"}
    assert all(sha(p.read_bytes())==h for p,h in pins.items()) and media=={p:sha(p.read_bytes()) for p in a.media.glob("*.wav")}
    report=dict(schema="learn-kg-v017-ev04-actual-r1",head=subprocess.check_output(["git","-C",str(a.repo),"rev-parse","HEAD"]).decode().strip(),tree=subprocess.check_output(["git","-C",str(a.repo),"rev-parse","HEAD^{tree}"]).decode().strip(),candidate_sha256=cand.candidate_sha256,checks=checks,counts={"PASS":6},actual_deliveries=deliveries,actual_exposures=exposure,closures=closures,pinned_mutations=0,media_mutations=0,learner_effect="NOT_TESTED",human_hearing="NOT_TESTED",adoption="NONE",gpu_used=False)
    a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("EV04_ACTUAL_PASS",json.dumps(dict(count=6,report_sha256=sha(a.output.read_bytes()),closures=closures),sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","archive","inputs","media","output"):p.add_argument("--"+k,type=P,required=True)
    a=p.parse_args()
    assert not a.output.exists()
    run(a)
