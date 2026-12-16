"""Actual installed SDK; developer-only authored rubric probes (not independent references).
Never export source answer values or persist response contents.
"""
import argparse
import copy
import json
import time
from pathlib import Path
from learn_kg_consumer import configured, verify_offer

def main(a):
    sdk=configured(a.repo,a.restored,a.catalog,delivery_timeout=3)
    s=None;n=0;out=[]
    def call(op,**kw):
        nonlocal n
        n+=1
        if op not in ("OPEN","QUERY") and "session" not in kw:kw["session"]=s
        return sdk.command(dict(op=op,request_id="outcomes"+str(n),**kw))
    def expect(r,status):
        assert r["status"]==status,(status,r["status"],r["reason"])
        return r["data"]
    def poll(rid):
        until=time.monotonic()+20
        while time.monotonic()<until:
            r=call("POLL",target_request_id=rid)
            if r["status"]!="PENDING":return r
            time.sleep(.01)
        raise AssertionError("poll timeout")
    def present(record):
        row=expect(call("QUERY",query={"record_id":record}),"CATALOG")["rows"][0]
        route=dict(record_id=record,goal=row["goal"],role="SUPPORT")
        start=call("PRESENT",route=route);expect(start,"PENDING")
        d=expect(poll(start["request_id"]),"DELIVERY")
        return start["request_id"],d
    def author_response(ref,kind):
        # Same authored runtime rubric as prior CT05 developer tests. This
        # code executes on the owner thread and is not part of public SDK.
        session=sdk.session
        def build():
            ct=session.backend.consumer._prior._prior._prior._prior
            task=ct._task(ref)
            rule=ct._contract.rule_for(ref,task["rubric_ref"],task["role"])
            key="accepted" if kind=="CORRECT" else "known_wrong"
            return {slot["slot_id"]:slot[key][0] for slot in rule["slots"]}
        return session._submit(build).result(timeout=20)
    try:
        s=expect(call("OPEN",view="ADOPTED"),"OPENED")["session"]
        for record in ("MM02.READING.L3","MM02.WRITING.L2"):
            for kind in ("CORRECT","INCORRECT"):
                rid,d=present(record)
                assert verify_offer(d).decode("utf-8")==d["display"]["prompt"]
                t=d["ticket"];expect(call("ACK",ticket=t),"ACK_ACCEPTED")
                p=expect(poll(rid),"PRESENTED")["presentation"]
                answer=author_response(p["target"]["task_ref"],kind)
                result=expect(call("OBSERVE",presentation=p,response=answer),"OBSERVED")["result"]
                assert result["outcome"]==kind and result["independent_credit"] is False
                item=dict(record=record,outcome=kind,evaluation=result["evaluation"],projection=result["projection"],decision=result["decision"],independent_credit=False)
                out.append(item);print(json.dumps(item),flush=True)
        # The actual packet is delivered; the independent client refuses
        # corrupted and missing copies before ACK, without source mutation.
        rid,d=present("MM02.LISTENING.L1")
        assert len(verify_offer(d))==177120
        for invalid in ("",("A" if d["payload_b64"][0]!="A" else "B")+d["payload_b64"][1:]):
            altered=copy.deepcopy(d);altered["payload_b64"]=invalid
            try:verify_offer(altered)
            except ValueError:pass
            else:raise AssertionError("missing/corrupt packet accepted")
        expect(call("REFUSE",ticket=d["ticket"]),"HOLD")
        expect(poll(rid),"HOLD")
        expect(call("ACK",ticket=d["ticket"]),"REJECTED")
        result=expect(call("CLOSE"),"CLOSED");s=None
        assert result["exposure_count"]==4 and result["closure"]["connections_closed"]==19
        print(json.dumps(dict(status="ACTUAL_AUTHOR_OUTCOME_AND_PACKET_REFUSAL_PASS",outcomes=out,missing_corrupt="REJECTED",closure=result),sort_keys=True),flush=True)
    finally:
        if sdk.session is not None:
            s=sdk.session.binding
            print("CLEANUP",call("CLOSE")["status"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
