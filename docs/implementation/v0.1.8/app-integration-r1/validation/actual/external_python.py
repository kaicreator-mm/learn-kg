"""AP04 external Python workflow; no private rubric, answers or internal runtime calls."""
import argparse
import copy
import hashlib
import json
import time
from pathlib import Path
from learn_kg_consumer import configured, validate_request, validate_response, verify_offer
from reference_consumer import Consumer, Progress

def main(a):
    sdk=configured(a.repo,a.restored,a.catalog,delivery_timeout=4)
    p=Progress(a.progress)
    def client(p):
        return Consumer(sdk.command,validate_request,validate_response,verify_offer,p)
    c=client(p)
    out={}
    try:
        c.open()
        assert len(c.query())==32
        row=c.query(record_id="MM02.READING.L3")[0]
        assert row["route_status"]=="READY"
        d=c.present(row)
        assert d and c.buffer.decode("utf-8")==d["prompt"]
        receipt=c.observe({k:"UNKNOWN_SYNTHETIC" for k in d["response_slots"]})
        assert receipt["scope"]=="EXACT_PRIOR_ENGINEERING_SUPPORT" and receipt["projection"]=="PROJECTED"
        assert receipt["learner_effect"]=="NOT_TESTED" and receipt["independent_credit"] is False
        assert p.value["status"]=="OBSERVED"
        out["reading"]={k:receipt[k] for k in ("scope","evaluation","outcome","projection","decision","observation_sha256")}
        # Actual pending audio delivery. Save only minimal public progress.
        audio=c.query(record_id="MM02.LISTENING.L1")[0]
        route=dict(record_id=audio["record_id"],goal=audio["goal"],role="SUPPORT")
        req=c.call("PRESENT",session=c.session,route=route);assert req["status"]=="PENDING"
        rid=req["request_id"]
        p.save("PENDING",c.session,audio["record_id"],rid)
        end=time.monotonic()+20
        while time.monotonic()<end:
            r=c.call("POLL",session=c.session,target_request_id=rid)
            if r["status"]=="DELIVERY":break
            assert r["status"]=="PENDING"
            time.sleep(.01)
        assert r["status"]=="DELIVERY"
        t=r["data"]["ticket"]
        assert len(verify_offer(r["data"]))==177120
        # A new reference client loads actual pending persisted progress. No replay.
        restarted=client(Progress(a.progress))
        assert restarted.progress.value["status"]=="INTERRUPTED" and restarted.session is None
        old=copy.deepcopy(c.session)
        c.stop();closed=c.close()
        assert closed["data"]["exposure_count"]==1
        assert closed["data"]["closure"]["connections_closed"]==19
        c=restarted
        c.open()
        assert c.session["session_id"]!=old["session_id"]
        assert c.call("ACK",session=old,ticket=t)["status"]=="REJECTED"
        assert c.call("OBSERVE",session=old,presentation=t["presentation"],response={"synthetic":"unknown"})["status"]=="REJECTED"
        # New session may proceed; no repeat of interrupted presentation.
        d=c.present(c.query(record_id="MM02.WRITING.L2")[0])
        r=c.observe({k:"UNKNOWN_SYNTHETIC" for k in d["response_slots"]})
        assert r["projection"]=="PROJECTED" and r["independent_credit"] is False
        out["writing"]={k:r[k] for k in ("scope","evaluation","outcome","projection","decision","observation_sha256")}
        assert c.close()["data"]["exposure_count"]==1
        final=json.loads(a.progress.read_text())
        assert set(final)=={"status","session","record_id","request_id"} and final["status"]=="CLOSED"
        print(json.dumps(dict(status="AP04_EXTERNAL_PYTHON_PASS",results=out,
          interrupted_pending="PASS",stale_ack_observation="REJECTED",closure=closed["data"]["closure"],
          durable_fields=sorted(final),independent_credit=False,learner_effect="NOT_TESTED"),sort_keys=True),flush=True)
    finally:
        if c.session is not None:
            try:c.stop()
            except Exception:pass
            try:c.close()
            except Exception:pass

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog","progress"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
