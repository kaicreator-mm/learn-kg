"""Validate real current goal/case bindings against CT00 restore and pinned source bytes.
No evaluation execution, no independent reference expectations.
"""
import pathlib,sys,json,hashlib,collections,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
REPO=ROOT.parents[3]
sys.path.insert(0,str(ROOT/"validation"))
import curriculum_contract as c
from build_content import main as build
def read(p):return json.loads(p.read_bytes())
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(restore):
    scope=read(ROOT/"scope/coverage-scope.json")
    prior=ROOT.parents[1]/"v0.1.2/teaching-knowledge-r1"
    intake=ROOT/"intake"
    assert read(restore/"restore-receipt.json")==read(intake/"restore-receipt.json")
    assert digest(intake/"restore-receipt.json")==scope["restore_receipt_sha256"]
    registry={c.key(r):r for r in read(restore/"canonical-index.json")}
    teaching={}
    for p in prior.rglob("*.jsonl"):
        for r in rows(p):
            if r.get("schema_version")=="learn-kg-teaching-1":
                assert c.key(r) not in teaching;teaching[c.key(r)]=r
    assert len(teaching)==476
    def external(ref):return teaching.get(c.key(ref),registry.get(c.key(ref)))
    def provenance(s):
        path=REPO/s["path"]
        if not path.is_file() or digest(path)!=s["sha256"]:return False
        if s["expected_id"]=="L1_TEACHING_TASK_FLOW":
            return s["commit"]=="ee67b3639cd9a26c28cfeaa6e650aafd54369e1d" and s["locator"] in path.read_text()
        if s["commit"]!="e2763d702cc71c3e6d93331d2744122ba3afef0d":return False
        i=int(s["locator"].split("/")[-1])
        return read(path)["rows"][i]["id"]==s["expected_id"] and read(path)["rows"][i]["selected"]
    unit,task,rubric=(rows(ROOT/"content"/(k+".jsonl")) for k in ("units","tasks","rubrics"))
    flow=rows(ROOT/"common/flows.jsonl")
    allrows=unit+task+rubric+flow
    contract=c.Contract(allrows,external,provenance)
    assert len(unit)==6 and len(task)==21 and len(rubric)==7 and len(flow)==1
    chosen={r["family_id"]:r for r in scope["rows"] if r["selected"]}
    assert set(chosen)=={t["family_id"] for t in task}
    for u in unit:
        expected=[r for r in chosen.values() if r["unit_id"]==u["stable_id"]]
        assert set(c.key(x) for x in u["goal_refs"])=={c.key(r["goal_refs"][0]) for r in expected}
        assert set(c.key(x) for x in u["teaching_case_refs"])=={c.key(r["case_ref"]) for r in expected}
    for t in task:
        row=chosen[t["family_id"]]
        assert t["goal_ref"]==row["goal_refs"][0]
        rule=contract.rule_for(c.own(t),t["rubric_ref"],t["role"])
        assert len(rule["slots"])==len(t["response_slots"])
        assert t["support_allowed"]==(t["role"]=="SUPPORT")
        assert t["conditions"][0]=="goal_mode="+row["conditions"][0]["value"]
        assert external(row["method_ref"])["goal_refs"]==row["goal_refs"]
        # Confirm that scope-bound sources themselves are exact frozen bytes.
        for p in row["source_refs"]+[e["source_ref"] for e in row["research"]]:
            f=restore/"aux"/p["commit"]/p["path"];assert digest(f)==p["sha256"]
    # Strict same-slot/role lookup. Distinct complete vectors are contract-tested.
    for t in task:
        other=next(x for x in c.ROLES if x!=t["role"])
        try:contract.rule_for(c.own(t),t["rubric_ref"],other)
        except ValueError:pass
        else:raise AssertionError("wrong role accepted")
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);build(tmp)
        for k in ("units","tasks","rubrics"):
            assert (tmp/(k+".jsonl")).read_bytes()==(ROOT/"content"/(k+".jsonl")).read_bytes()
    print("ACTUAL_SCOPE_CONTRACT_PASS",len(contract.records),"units",len(unit),"tasks",len(task),"rubrics",len(rubric),"role_rejections",len(task),"slots",sum(len(t["response_slots"]) for t in task))
if __name__=="__main__":main(pathlib.Path(sys.argv[1]))
