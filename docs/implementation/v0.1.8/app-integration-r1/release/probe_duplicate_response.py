"""Targeted cumulative A15 gap: actual duplicate OBSERVE, not another full replay."""
import argparse,json,sys
from pathlib import Path
from learn_kg_consumer import configured,validate_request,validate_response,verify_offer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"examples"))
from reference_consumer import Consumer,Progress

def main(a):
    sdk=configured(a.repo,a.restored,a.catalog)
    c=Consumer(sdk.command,validate_request,validate_response,verify_offer,Progress(a.progress))
    try:
        c.open()
        row=c.query(record_id="MM02.READING.L3")[0]
        d=c.present(row)
        p=c.presented
        ans={k:"UNKNOWN_SYNTHETIC" for k in d["response_slots"]}
        r=c.call("OBSERVE",_request_id="actual-observation",session=c.session,presentation=p,response=ans)
        assert r["status"]=="OBSERVED"
        for rid in ("actual-observation","duplicate-new-request"):
            rr=c.call("OBSERVE",_request_id=rid,session=c.session,presentation=p,response=ans)
            assert rr["status"]=="REJECTED"
        result=c.close()["data"]
        assert result["exposure_count"]==1 and result["closure"]["connections_closed"]==19
        print(json.dumps(dict(status="ACTUAL_DUPLICATE_OBSERVE_REFUSED",same_request="REJECTED",new_request_same_presentation="REJECTED",accepted_exposures=1,closure=result["closure"]),sort_keys=True))
    finally:
        if c.session is not None:
            try:c.stop()
            except Exception:pass
            c.close()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog","progress"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
