"""Verify exact release candidate bytes then restore and compare actual runtime."""
import argparse,hashlib,json,pathlib,sqlite3,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"release"))
import compare_joint as j
c=j.c
def read(p):return c.strict_json(p.read_bytes())
def check(root,path,h):
    p=c.checked(root,path,h)
    assert p.is_file()
    return p
def main(a):
    m=read(ROOT/"release/candidate-manifest.json")
    assert m["status"]=="INDEPENDENT_ACCEPTANCE_PENDING"
    files=m["package_files_sha256"]
    actual={str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p!=ROOT/"release/candidate-manifest.json"}
    assert actual==set(files),(sorted(actual-set(files)),sorted(set(files)-actual))
    for f,h in files.items():check(ROOT,f,h)
    assert c.sha(a.archive)==m["archive_sha256"]
    for item in m["external_inputs"]:
        check((a.aux if item["root"]=="aux" else a.history)/item["commit"],item["path"],item["sha256"])
    assert (ROOT/"manifest.json").read_bytes()==(ROOT/"content/validation-manifest.json").read_bytes()
    assert c.sha(ROOT/"reference/seal.json")==j.SEAL
    runtime=j.rt.LearnerEvidenceConsumer(a.archive,a.aux,manifest=read(ROOT/"manifest.json"),history_root=a.history)
    with runtime as x:
        handles=list(x._prior._old.connections)
        assert len(handles)==19 and len(x._contract.records)==85 and len(x._tasks)==21
        q=dict(subject_id="SYNTHETIC.RESTORE",binding_ref=next(iter(x._contract.bindings.values())),as_of=0,policy_ref=x._policy["policy_ref"])
        assert x.project([],q)["evidence_class"]=="NO_DETERMINATE_CONTENT"
    assert runtime.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    for h in handles:
        try:h.execute("select 1")
        except sqlite3.ProgrammingError:pass
        else:raise AssertionError("open handle")
    assert j.run(a.archive,a.aux,a.history,a.output)==0
    assert a.output.read_bytes()==(ROOT/"release/joint-comparison-r1.json").read_bytes()
    assert a.output.with_suffix(".negative.json").read_bytes()==(ROOT/"release/joint-comparison-r1.negative.json").read_bytes()
    print("EXACT_RELEASE_RESTORE_PASS",len(files),len(m["external_inputs"]),c.sha(a.output))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("archive","aux","history","output"):p.add_argument(k,type=pathlib.Path)
    main(p.parse_args())
