"""Pure reference comparison helper; never imports or executes a learner runtime."""
from pathlib import Path
import copy,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"validation"))
import learner_contract as c
def semantic(x):
    o=copy.deepcopy(x)
    if o["status"]=="REJECTED":
        assert type(o.pop("reason")) is str and x["reason"]
    else:
        for t in o["trace"]:
            r=t.pop("reason");assert type(r) is str and r
        o["content_counts"].sort(key=c.canonical)
        for h in o["hypotheses"]:h["alternative_ids"].sort()
        o["hypotheses"].sort(key=c.canonical)
    return o
def expected_semantic(x):
    o=copy.deepcopy(x)
    if o["status"]=="PROJECTED":
        o["content_counts"].sort(key=c.canonical)
        for h in o["hypotheses"]:h["alternative_ids"].sort()
        o["hypotheses"].sort(key=c.canonical)
    return o
def compare_snapshot(step,actual,policy):
    c.validate_snapshot(actual,policy)
    got=semantic(actual)
    opts=[step["expected"]]
    if "allowed_expected_alternative" in step:opts.append(step["allowed_expected_alternative"])
    return any(c.eq(got,expected_semantic(x)) for x in opts)
def tamper_snapshot(step,actual):
    spec=step["tamper"];assert spec is not None
    v=copy.deepcopy(actual);keys=spec["path"].strip("/").split("/")
    t=v
    for k in keys[:-1]:t=t[int(k)] if isinstance(t,list) else t[k]
    k=keys[-1];t[int(k) if isinstance(t,list) else k]=spec["replacement"]
    assert not c.eq(v,actual)
    return v
