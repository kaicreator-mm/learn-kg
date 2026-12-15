"""MM00: actual frozen predecessor restore and media disposition; no prior comparison."""
import argparse, csv, hashlib, json, pathlib, sys
from collections import Counter
P=pathlib.Path
HERE=P(__file__).resolve().parent
ROOT=HERE.parents[2]/"v0.1.5/decision-r1"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def media_dispositions():
    source=read(HERE.parent/"audio-content-evidence-r1.json")
    rows=list(csv.DictReader((HERE.parent/"audio-intake.tsv").open(),delimiter="\t"))
    a={x["asset_id"]:x for x in source["assets"]}
    assert len(a)==len(rows)==19 and len({x["sha256"] for x in rows})==19
    out=[]
    for row in rows:
        x=a[row["asset_id"]]
        assert all(x[k]==row[k] for k in ("asset_id","sha256","drive_id","role","goal_id","consumer_id"))
        assert x["rights"]=="HOLD_PENDING_REVIEW" and x["admission"]=="HOLD"
        out.append(dict(x,technical_evidence="PRIOR_ACTUAL_BYTES_HASH_DECODE_PASS",content_evidence="GEMINI_SOURCE_BOUND_CANDIDATE",rights_evidence="GENERATION_SURFACE_ACCOUNT_TERMS_SCOPE_UNKNOWN",eligibility="HOLD",required_resolution=["purpose_specific_rights_provenance","applicable_content_suitability"]+(["versioned_scoring_overlay"] if x["content_report"]=="HOLD" else [])))
    assert Counter(x["content_report"] for x in out)=={"PASS_CANDIDATE":16,"HOLD":3}
    return out
def run(archive,inputs):
    m=read(ROOT/"release/candidate-manifest.json")
    assert sha(ROOT/"release/candidate-manifest.json")=="fbdff9a75332d806b1679975c2b4c3b612ca4a86d2cb938de0018fe8e6af2a0d"
    pins={ROOT/k:v for k,v in m["package_files_sha256"].items()}
    pins.update({inputs/x["root"]/x["commit"]/x["path"]:x["sha256"] for x in m["external_inputs"]})
    pins[archive]=m["archive_sha256"]
    assert len(m["package_files_sha256"])==65 and len(m["external_inputs"])==28 and len(pins)==94
    before={str(p):sha(p) for p in pins}
    assert all(before[str(p)]==v for p,v in pins.items())
    print("PIN_CHECK_PASS 65+28+archive; opening predecessor",flush=True)
    sys.path.insert(0,str(ROOT/"consumer"))
    from decision_runtime import DecisionConsumer
    c=DecisionConsumer(archive,inputs/"aux",inputs/"history")
    with c as opened:
        assert opened is c and len(c._records)==87 and len(c._recipes)==21 and len(c._rules)==8
    assert c._prior is None and c._records is None
    closed=c.closed_receipt
    assert closed=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    print("ACTUAL_OPEN_CLOSE_PASS",json.dumps(closed,sort_keys=True),flush=True)
    after={str(p):sha(p) for p in pins}
    assert before==after
    out=media_dispositions()
    return {"schema":"learn-kg-v016-mm00-restore-disposition-1","predecessor":"97c61629d8348514e4546afe06c9e48d29f77819","package_pins":65,"external_pins":28,"archive_sha256":m["archive_sha256"],"actual_open":True,"actual_close":closed,"pinned_mutations":0,"records":87,"recipes":21,"rules":8,"audio_source_sha256":sha(HERE.parent/"audio-content-evidence-r1.json"),"media_dispositions":out,"admitted":0,"rights_hold":19,"regenerate_reported":0,"learner":"NOT_TESTED","qualification":"NO_NEW_MEDIA_ADMISSION"}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=P);p.add_argument("inputs",type=P);p.add_argument("output",type=P)
    a=p.parse_args()
    result=run(a.archive.resolve(),a.inputs.resolve())
    a.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print("MM00_ACTUAL_RESTORE",json.dumps({k:v for k,v in result.items() if k!="media_dispositions"},ensure_ascii=False))
