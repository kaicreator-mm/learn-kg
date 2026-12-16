"""Verify fixed candidate evidence ledger and exact Git blob inventory.
Run with a recursive GitHub tree JSON for the same candidate commit, or local Git.
Formal acceptance remains an explicit separate disposition, never inferred here.
"""
import argparse,json,subprocess,hashlib
from pathlib import Path
PREFIX="docs/implementation/v0.1.8/app-integration-r1/"
def require(ok,reason):
    if not ok:raise ValueError(reason)
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def tree(args):
    if args.tree_json:
        t=json.loads(args.tree_json.read_bytes())
        require(t["truncated"] is False,"truncated source tree")
        return {x["path"][len(PREFIX):]:x["sha"] for x in t["tree"] if x["type"]=="blob" and x["path"].startswith(PREFIX)}
    raw=subprocess.check_output(["git","-C",str(args.repo),"ls-tree","-r",args.ref,"--",PREFIX])
    out={}
    for row in raw.decode().splitlines():
        meta,path=row.split("\t",1);mode,kind,sha=meta.split()
        if kind=="blob":out[path[len(PREFIX):]]=sha
    return out
def main(a):
    current=tree(a)
    m=json.loads(a.manifest.read_bytes());l=json.loads(a.ledger.read_bytes())
    require(current.get("manifest.json")==blob(a.manifest.read_bytes()),"manifest not exact tree")
    require(current.get("release/cumulative-candidate.json")==blob(a.ledger.read_bytes()),"ledger not exact tree")
    require(m["status"]==l["status"]=="CANDIDATE_NOT_RELEASED" and not m["release"] and not l["release"],"candidate only")
    pins=m["package_files_git_blob"]
    require(set(pins)==set(current)-{"manifest.json"},"manifest denominator")
    require(all(current[k]==v for k,v in pins.items()),"exact source blob drift")
    checks=l["checks"];require(l["fixed_total"]==20 and len(checks)==20 and [x["id"] for x in checks]==[f"A{i:02d}" for i in range(1,21)],"fixed ledger denominator")
    counts={s:sum(x["state"]==s for x in checks) for s in ("ACCEPTED","ACTUAL_CANDIDATE_EVIDENCE","PENDING_FORMAL_CLOSURE")}
    require(counts=={"ACCEPTED":3,"ACTUAL_CANDIDATE_EVIDENCE":16,"PENDING_FORMAL_CLOSURE":1},"unexpected formal credit")
    require(all(x["evidence"] in current for x in checks),"missing evidence paths")
    require(all(x.get("acceptance") for x in checks[:3]) and all(x.get("review_pending") for x in checks[3:]),"acceptance separation")
    require(m["sdk"]["sha256"]=="9305361356ceb4aeb6b15945c5b57640ca100bd39ac9bb282768e98f99a19890","wheel pin")
    print(json.dumps(dict(status="CANDIDATE_LEDGER_AND_MANIFEST_PASS",files=len(pins),counts=counts,total=20,formal_release=False),sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--tree-json",type=Path);p.add_argument("--repo",type=Path);p.add_argument("--ref",default="HEAD")
    p.add_argument("--manifest",type=Path,required=True);p.add_argument("--ledger",type=Path,required=True)
    a=p.parse_args();require(bool(a.tree_json)!=bool(a.repo),"choose exact tree or local Git");main(a)
