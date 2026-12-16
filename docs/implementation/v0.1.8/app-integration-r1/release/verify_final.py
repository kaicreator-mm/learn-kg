"""AP05 final deterministic A20 gate. No learner or public release claim."""
import argparse,hashlib,json
from pathlib import Path
from verify_candidate import blob,tree,require
def main(a):
    current=tree(a)
    m=json.loads(a.manifest.read_bytes());l=json.loads(a.ledger.read_bytes())
    meta=json.loads(a.ordered_metadata.read_bytes())
    require(m["status"]==l["status"]=="SCOPED_FINAL_CANDIDATE" and not m["release"] and not l["release"],"scope")
    require(current.get("manifest.json")==blob(a.manifest.read_bytes()),"exact manifest")
    require(current.get("release/cumulative-final.json")==blob(a.ledger.read_bytes()),"exact final ledger")
    pins=m["package_files_git_blob"]
    require(set(pins)==set(current)-{"manifest.json"} and all(current[k]==v for k,v in pins.items()),"all exact blobs")
    checks=l["checks"]
    require(l["fixed_total"]==len(checks)==20 and [x["id"] for x in checks]==[f"A{i:02d}" for i in range(1,21)],"fixed20")
    require(all(x["state"]=="ACCEPTED" and x.get("acceptance") for x in checks[:18]),"A01–18 acceptance")
    require(checks[18]["state"]=="CONDITIONAL_ACCEPTED_AWAITING_MERGE" and checks[18]["acceptance"]=="#230/7769988047","A19 conditional")
    require(checks[19]["state"]=="PENDING_EXACT_FINAL_GATE","A20 honest premerge state")
    require(all(x["evidence"] in current for x in checks),"evidence file")
    for x in checks:
        for key in ("corrected_lifecycle_evidence","supplemental_evidence"):
            if key in x:require(x[key] in current,"supplement")
    require(l["ordered_merges"]==m["ordered_merges"],"ordered ledger binding")
    expected=[("AP00","66ccedae533f661fe94ef37612cf258f8a0a9df7","36384397fa1de7d44e0b8b4c6cb53deeaefe69b6"),("AP01","113945652b31a9dbcf4550e1517652b2f639e430",None),("AP03","2403bd46424f5157f856c4afe8e3a8277602f168",None),("AP02","14165b5a7e70e8125c0cee63851eeb65e02f2105","2eef8a07e6a37e00047f26585013180594310a81"),("AP04","7b454737837dde9455f4b005d76612f35787e192","379da3d8737741b66ca0ff206a2fa80301dd9305")]
    previous=None
    for node,sha,t in expected:
        x=meta[node];require(l["ordered_merges"][node]==sha==x["sha"],"merge identity")
        if t:require(x["tree"]==t,"merge tree")
        if previous:require(x["parents"][0]==previous,"ordered first parent")
        previous=sha
    require(m["sdk"]["sha256"]=="2623c68beec3a81ac3fed33d331fa912037f7ea07e054504631a535ff10d7bf6" and m["sdk"]["bytes"]==16950,"corrected wheel")
    require(m["sdk"]["corrected_actual_receipt"] in current,"wheel receipt")
    require(m["p1_acceptance"]=="#234/7772370157","P1 disposition")
    require(l["learner_effect"]=="NOT_TESTED" and l["native"]=="OUT_OF_SCOPE","qualification")
    print(json.dumps(dict(status="A20_EXACT_FINAL_GATE_PASS",files=len(pins),checks=20,accepted_prior=18,conditional_A19="SATISFIED_BY_EXACT_ORDERED_MERGE",A20="GATE_PASS_SUBJECT_TO_EXACT_POST_MERGE_READBACK",formal_public_release=False),sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tree-json",type=Path);p.add_argument("--repo",type=Path);p.add_argument("--ref",default="HEAD")
    p.add_argument("--manifest",type=Path,required=True);p.add_argument("--ledger",type=Path,required=True);p.add_argument("--ordered-metadata",type=Path,required=True)
    a=p.parse_args();require(bool(a.tree_json)!=bool(a.repo),"one tree source");main(a)
