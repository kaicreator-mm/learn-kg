"""Read-only candidate delivery verification, no oracle input to runtime."""
import argparse,collections,hashlib,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"consumer"))
import curriculum_runtime as rt
import curriculum_contract as c
def read(p):return c.strict_json(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(archive,aux):
    delivery=read(ROOT/"release/candidate-manifest-r2.json")
    actual={str(p.relative_to(ROOT)):sha(p) for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p!=ROOT/"release/candidate-manifest-r2.json"}
    assert actual==delivery["package_files_sha256"]
    assert sha(ROOT/"reference/seal.json")==delivery["reference_seal_sha256"]
    assert sha(ROOT/"release/joint-comparison-r2.json")==delivery["joint_report_sha256"]
    report=read(ROOT/"release/joint-comparison-r2.json")
    assert (report["matched"],report["case_count"],report["boundary_matched"],report["boundary_count"],report["not_applicable"],report["verdict"])==(70,70,2,2,7,"PASS")
    assert (report["canonical_target"],report["teaching_records"])==(53808,476)
    assert report["close"]=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
    old=read(ROOT/"release/hold-receipt-r1.json")
    assert old["status"]=="HOLD" and old["cases"]=={"matched":69,"total":70}
    assert old["report_sha256"]==sha(ROOT/"release/joint-comparison-r1.json")
    assert old["comparator_sha256"]==sha(ROOT/"release/compare_reference.py")
    prior=rt.PRIOR
    for f,h in delivery["prior_files_sha256"].items():assert sha(prior/f)==h
    manifest=read(ROOT/"manifest.json")
    coverage=read(ROOT/"release/coverage-candidate-r2.json")
    assert len(coverage["rows"])==len({r["id"] for r in coverage["rows"]})==24
    assert collections.Counter(r["candidate_status"] for r in coverage["rows"])=={"DEMONSTRATED":7,"NOT_STARTED":16,"SOURCE_GAP":1}
    assert collections.Counter(r["effective_status"] for r in coverage["rows"])=={"PARTIAL":7,"NOT_STARTED":16,"SOURCE_GAP":1}
    residual=read(ROOT/"release/residual-handoff-r2.json")
    inherited=read(prior/"release/residual-handoff-r2.json")
    assert residual["inherited_residual"]==inherited and len(inherited["current_hsk_unmet"])==42
    x=rt.CurriculumConsumer(archive,aux,manifest=manifest)
    with x:
        units=[r for r in x._contract.records.values() if r["kind"]=="Unit"]
        tasks=[r for r in x._contract.records.values() if r["kind"]=="Task"]
        assert len(units)==6 and len(tasks)==21 and len(x._contract.records)==35
        for u in units:assert x.unit(c.own(u))["status"]=="CANDIDATE"
        for t in tasks:
            row=x._selected[t["family_id"]]
            ctx=dict(audience="ADULT",goal_mode=row["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
            assert x.present(c.own(t),ctx)["status"]=="READY"
        assert len(x._old.rows)==476 and len(x._old.connections)==19
        assert x._old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()==(53808,)
        assert x.coverage()==report["consumer_coverage"]
    assert x.closed_receipt==report["close"]
    print("DELIVERY_MANIFEST_ACTUAL_RESTORE_PASS",len(actual),"files",len(units),"units",len(tasks),"presentations",x.closed_receipt)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);p.add_argument("aux",type=pathlib.Path);a=p.parse_args();verify(a.archive,a.aux)
