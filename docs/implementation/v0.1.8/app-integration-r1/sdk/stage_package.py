"""Stage the canonical files without editing, copying or vendoring knowledge data in Git."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
ROOT=Path(__file__).resolve().parents[1]
FILES=("sdk/pyproject.toml","sdk/learn_kg_consumer.py","sdk/prior_adapter.py","sdk/session.py",
       "bridge/loopback_http.py","contract/consumer_contract.py","contract/response_contract.py","contract/version_selector.py")
def main():
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);a=p.parse_args()
    out=a.output.resolve()
    if ROOT==out or ROOT in out.parents or out.exists():raise ValueError("new external staging directory required")
    out.mkdir(parents=True)
    report={}
    for rel in FILES:
        src=ROOT/rel;dst=out/src.name
        shutil.copyfile(src,dst)
        report[rel]=hashlib.sha256(dst.read_bytes()).hexdigest()
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
