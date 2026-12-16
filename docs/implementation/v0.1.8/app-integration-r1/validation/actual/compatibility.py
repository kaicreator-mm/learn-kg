"""A17: compare original public prior consumer with actual external SDK receipts."""
import argparse
import json
from pathlib import Path
from version_selector import load_runtime, select

def main(a):
    r=load_runtime(a.repo,a.restored)
    _,enabled=select(r,"ADOPTED")
    expected=json.loads(a.python_log.read_text().splitlines()[-1])["results"]
    emitted={}
    def sink(meta,payload):
        assert isinstance(payload,bytes) and payload
        return True
    consumer=r.f.KnowledgeEvolutionConsumer(r.args.repo,r.args.archive,r.args.inputs,r.args.media,
        sink,candidate_enabled=enabled,subject_id="SYNTHETIC.EV04",session_id="AP04.COMPATIBILITY")
    keys=("scope","evaluation","outcome","projection","decision","observation_sha256")
    with consumer as x:
        for name,family in (("reading","CT.FAM.L3.READ"),("writing","CT.FAM.L2.WRITE")):
            p=x.present_prior(family)
            assert p["status"]=="READY"
            result=x.observe_prior(family,p["task_ref"],{k:"UNKNOWN_SYNTHETIC" for k in p["response_slots"]})
            actual={k:result[k] for k in keys}
            assert actual==expected[name],(name,"public receipt drift")
            assert result["independent_credit"] is False
            emitted[name]=actual
    assert consumer.closed_receipt==dict(connections_closed=19,canonical_mutations=0,persistent_sqlite=False)
    print(json.dumps(dict(status="AP04_PRIOR_COMPATIBILITY_PASS",exact_public_fields=list(keys),
        routes=emitted,closure=consumer.closed_receipt),sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","python-log"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
