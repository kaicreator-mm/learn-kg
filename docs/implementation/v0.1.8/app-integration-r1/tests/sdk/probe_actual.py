"""Actual AP02 SDK probe; uses immutable predecessor and restored inputs."""
import argparse
import json
import time
import hashlib
from pathlib import Path
from session import SDK
from response_contract import offer

def main(a):
    sdk=SDK.configured(a.repo,a.restored,a.catalog,delivery_timeout=.8)
    n=0;s=None;results=[]
    def call(op,**kw):
        nonlocal n
        n+=1
        if op not in ("OPEN","QUERY") and "session" not in kw:kw["session"]=s
        r=sdk.command(dict(op=op,request_id="probe"+str(n),**kw))
        return r
    def expect(r,status):
        assert r["status"]==status,(status,r["status"],r["reason"])
        return r["data"]
    def route(id,role="SUPPORT"):
        rows=expect(call("QUERY",query={"record_id":id}),"CATALOG")["rows"]
        assert len(rows)==1
        return dict(record_id=id,goal=rows[0]["goal"],role=role)
    def poll(rid):
        end=time.monotonic()+25
        while time.monotonic()<end:
            r=call("POLL",target_request_id=rid)
            if r["status"]!="PENDING":return r
            time.sleep(.01)
        raise AssertionError("poll timeout")
    def run(id,role):
        r=call("PRESENT",route=route(id,role));expect(r,"PENDING")
        rid=r["request_id"]
        data=expect(poll(rid),"DELIVERY");raw=offer(data);t=data["ticket"]
        if t["encoding"]=="UTF8_TEXT":
            assert raw.decode("utf-8")==data["display"]["prompt"]
            ans={k:"UNKNOWN_SYNTHETIC" for k in data["display"]["response_slots"]}
        else:ans={"synthetic":"unknown"}
        wrong=dict(t,payload_sha256="f"*64)
        expect(call("ACK",ticket=wrong),"REJECTED")
        expect(call("ACK",ticket=t),"ACK_ACCEPTED")
        expect(call("ACK",ticket=t),"REJECTED")
        p=expect(poll(rid),"PRESENTED")
        ob=expect(call("OBSERVE",presentation=p["presentation"],response=ans),"OBSERVED")["result"]
        assert ob["independent_credit"] is False and ob["learner_effect"]=="NOT_TESTED"
        results.append(dict(id=id,role=role,encoding=t["encoding"],payload_bytes=len(raw),
            payload_sha256=hashlib.sha256(raw).hexdigest(),exposure_count=p["exposure_count"],
            result_scope=ob["scope"],outcome=ob.get("outcome", (ob.get("content") or {}).get("outcome"))))
        print(json.dumps(results[-1]),flush=True)
    try:
        s=expect(call("OPEN",view="ADOPTED"),"OPENED")["session"]
        rows=expect(call("QUERY",query={}),"CATALOG")["rows"]
        assert len(rows)==32 and sum(r["route_status"]=="READY" for r in rows)==3
        run("MM02.READING.L3","SUPPORT")
        run("MM02.WRITING.L2","SUPPORT")
        run("MM02.LISTENING.L1","SUPPORT")
        run("MM02.LISTENING.L1","INDEPENDENT")
        old=s
        r=call("PRESENT",route=route("MM02.LISTENING.L1"));expect(r,"PENDING")
        t=expect(poll(r["request_id"]),"DELIVERY")["ticket"]
        sw=expect(call("SWITCH",view="ROLLBACK"),"OPENED")
        s=sw["session"]
        expect(call("ACK",session=old,ticket=t),"REJECTED")
        expect(call("PRESENT",route=route("MM02.LISTENING.L1")),"HOLD")
        run("MM02.READING.L3","SUPPORT")
        expect(call("STOP"),"STOP")
        c=expect(call("CLOSE"),"CLOSED")
        s=None
        print(json.dumps(dict(status="ACTUAL_SDK_PROBE_PASS",results=results,
            previous_closure=sw["previous_closure"],closure=c,learner_effect="NOT_TESTED")),flush=True)
    finally:
        if sdk.session is not None:
            s=sdk.session.binding
            print("CLEANUP",call("CLOSE")["status"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
