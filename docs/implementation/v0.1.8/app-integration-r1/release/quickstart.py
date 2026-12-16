"""Runnable A19 quickstart: installed SDK + existing public reference client."""
import argparse,json,sys
from pathlib import Path
from learn_kg_consumer import configured,validate_request,validate_response,verify_offer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"examples"))
from reference_consumer import Consumer,Progress

def main(a):
    if a.progress.exists():raise ValueError("use a fresh scratch progress file")
    sdk=configured(a.repo,a.restored,a.catalog)
    c=Consumer(sdk.command,validate_request,validate_response,verify_offer,Progress(a.progress))
    try:
        c.open()
        rows=c.query()
        row=c.query(level=3,construct="READING")[0]
        assert row["record_id"]=="MM02.READING.L3" and row["route_status"]=="READY"
        d=c.present(row)
        assert d and c.buffer.decode("utf-8")==d["prompt"]
        r=c.observe({k:"UNKNOWN_SYNTHETIC" for k in d["response_slots"]})
        assert r["projection"]=="PROJECTED" and r["independent_credit"] is False
        assert r["learner_effect"]=="NOT_TESTED"
        close=c.close()["data"]
        assert close["closure"]==dict(connections_closed=19,canonical_mutations=0,persistent_sqlite=False)
        saved=json.loads(a.progress.read_text())
        assert set(saved)=={"status","session","record_id","request_id"} and saved["status"]=="CLOSED"
        print(json.dumps(dict(status="A19_QUICKSTART_PASS",catalog=len(rows),
            executable=sum(row["route_status"]=="READY" for row in rows),
            feedback={k:r[k] for k in ("evaluation","outcome","projection","decision","reason")},
            closure=close["closure"],progress_fields=sorted(saved),scope="INTERNAL_RESEARCH_ENGINEERING_ONLY",
            learner_effect="NOT_TESTED"),sort_keys=True))
    finally:
        if c.session is not None:
            try:c.stop()
            except Exception:pass
            c.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog","progress"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
