"""AP00: deterministic source-only catalog; no learner data or scoring payload."""
import argparse,json,hashlib,subprocess,sys
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
PARENT="7f0ca97937d6d1a3b25131bd6af47a5a13772715"
TREE="6447c5c2a8a2a933f4c106c49c0407b25f2daed5"
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def git(root,*a):return subprocess.check_output(["git","-C",str(root),*a]).decode().strip()
def load(p):return json.loads(p.read_bytes())
def main(a):
    repo=a.repo.resolve(); out=a.output.resolve()
    require(not out.exists() and repo not in out.parents,"new external output required")
    require(git(repo,"rev-parse","HEAD")==PARENT and git(repo,"rev-parse","HEAD^{tree}")==TREE and not git(repo,"status","--porcelain"),"frozen source drift")
    root=repo/"docs/implementation"
    ev=root/"v0.1.7/evolution-r1"
    mm=root/"v0.1.6/multimodal-r1"
    sys.path.insert(0,str(ev/"release"))
    import finalize as f
    from multimodal_runtime import FAMILIES
    from restore_joint_inputs import MANIFEST,runtime_external_pins
    m=load(ev/"manifest.json")
    require(len(m["package_files_git_blob"])==40,"package denominator")
    for rel,h in m["package_files_git_blob"].items():require(git(repo,"hash-object",str(ev/rel))==h,"package drift")
    require(set(m["package_files_git_blob"])=={str(x.relative_to(ev)) for x in ev.rglob("*") if x.is_file() and x.name!="manifest.json"},"manifest coverage")
    r=load(ev/"release/cumulative-r1.json");require(r["counts"]=={"PASS":24} and set(r["checks"])==set(f.CASES) and sha((ev/"release/cumulative-r1.json").read_bytes())==m["validation"]["cumulative_sha256"],"terminal validation drift")
    ctx=f.load(repo);c=f.verify_candidate(ctx,f.read("evolution/candidate-r1.json"))
    pre=f.read("release/pre-validation.json");ad=f.read("release/adoption-r1.json");rb=f.read("release/rollback-r1.json")
    require(f.digest(pre)==r["validation_sha256"]==m["knowledge_state"]["validation_digest"] and f.digest(ad)==r["adoption_sha256"]==m["knowledge_state"]["adoption_digest"] and f.digest(rb)==r["rollback_sha256"]==m["knowledge_state"]["rollback_digest"],"state digest mismatch")
    args=SimpleNamespace(repo=repo,archive=a.restored/"archive.zip",inputs=a.restored/"inputs",media=a.restored/"media")
    # Inventory only: validate restored bytes and the terminal bindings; AP01 owns actual resolver contract.
    pins=f.check_inputs(args,ctx)
    prior=load(MANIFEST); ext=runtime_external_pins(prior,MANIFEST.parent.parent)
    require(len(prior["package_files_sha256"])==65 and len(ext)==48,"restore denominator")
    k=load(mm/"knowledge/skill-knowledge.json");resources=load(mm/"resources/g05-resource-delta.json")
    tasks=load(mm/"tasks/audio-task-candidates.json")
    require(len(k["records"])==32 and len(tasks["tasks"])==19 and resources["total_count"]==24 and resources["hold"]==21 and resources["internal_research_transport_admitted"]==3 and resources["formal_teaching_or_learner_admitted"]==0,"source denominator")
    by_id={x["id"]:x for x in k["records"]};require(len(by_id)==32,"duplicate record")
    legacy={kid:{"family":family,"modality":mod,"role":"SUPPORT"} for family,(kid,mod) in FAMILIES.items()}
    require(set(legacy)=={"MM02.READING.L3","MM02.WRITING.L2"},"legacy contract drift")
    cap=c["delta"]["effective_capability"];kid=c["delta"]["record_id"]
    require(kid=="MM02.LISTENING.L1" and set(cap["roles"])=={"SUPPORT","INDEPENDENT"},"effective route drift")
    rows=[]
    for id,x in sorted(by_id.items()):
        row={key:x[key] for key in ("id","level","construct","goal","method_ref","qualification","availability","learner_effect")}
        # Cases are optional in the actual phonetics/character/open-writing records.
        for key in ("positive_case_ref","negative_case_ref"):
            row[key]=x.get(key)
        row["case_reference_status"]="EXACT_PRESENT" if all(row[key] is not None for key in ("positive_case_ref","negative_case_ref")) else "NOT_AUTHORED_IN_SOURCE"
        row["record_sha256"]=f.digest(x)
        row["runtime_route"]={"status":"HOLD","reason":"NO_QUALIFIED_ROUTE_IN_SCOPED_SDK"}
        if id in legacy:row["runtime_route"]={"status":"EXACT_PRIOR_ENGINEERING_SUPPORT",**legacy[id],"independent_credit":False}
        if id==kid:row["runtime_route"]={"status":"SCOPED_ADOPTED_RESEARCH_TRANSPORT","roles":{role:{"asset_id":v["asset_id"],"sha256":v["sha256"]} for role,v in cap["roles"].items()},"candidate_sha256":c["candidate_sha256"],"baseline":"HOLD","independent_credit":False}
        rows.append(row)
    # Separate authored source coverage from executable scoped routes. No answers, rubric or stimulus.
    packages=[]
    for version,rel in [
        ("0.1.3","v0.1.3/curriculum-r1/consumer/README.md"),
        ("0.1.5","v0.1.5/decision-r1/consumer/README.md"),
        ("0.1.6","v0.1.6/multimodal-r1/consumer/README.md"),
        ("0.1.7","v0.1.7/evolution-r1/release/README.md")]:
        path=root/rel;packages.append({"version":version,"path":str(path.relative_to(repo)),"blob":git(repo,"hash-object",str(path))})
    result={"schema":"learn-kg-v018-ap00-catalog-r2","predecessor":PARENT,"tree":TREE,"source_scope":"INTERNAL_RESEARCH_ENGINEERING_ONLY","source_package_pins":40,"prior_cumulative_pass":24,"restored":{"package":65,"external":48,"archive":1,"media":3},"consumer_sources":packages,"records":rows,"counts":{"knowledge":32,"original_tasks":19,"media_total":24,"media_scoped":3,"media_hold":21,"formal_learner":0,"runtime_routes":dict(Counter(x["runtime_route"]["status"] for x in rows)),"by_level":dict(sorted(Counter(str(x["level"]) for x in rows).items())),"case_reference_status":dict(Counter(x["case_reference_status"] for x in rows))},"coverage_note":"32 MM02 design records only; not complete HSK knowledge inventory. Prior source goals and methods retain exact typed identities. Third admitted media is not an adopted listening route. No executable scope inferred from design availability.","learner_effect":"NOT_TESTED","runtime":"NOT_RUN"}
    # Record all actual cross-version source pins, not only the MM02 catalog.
    inventory={"schema":"learn-kg-v018-ap00-source-pins-r2","predecessor":PARENT,"tree":TREE,
      "release_package_git_blobs":m["package_files_git_blob"],
      "decision_package_sha256":prior["package_files_sha256"],
      "external_inputs":ext,"archive_sha256":prior["archive_sha256"],
      "media_sha256":{p.name:p.stem for p in sorted((a.restored/"media").glob("*.wav"))},
      "scope":"PINNED_RUNTIME_INPUTS_NOT_FULL_KNOWLEDGE_COVERAGE"}
    out.mkdir(parents=True)
    (out/"catalog-r2.json").write_bytes(f.canonical(result)+b"\n")
    (out/"source-pins-r2.json").write_bytes(f.canonical(inventory)+b"\n")
    require(all(sha(path.read_bytes())==h for path,h in pins.items()) and not git(repo,"status","--porcelain"),"source changed")
    print(json.dumps({"status":"PASS_AP00_EXACT_CATALOG","catalog_sha256":sha((out/"catalog-r2.json").read_bytes()),"counts":result["counts"],"restored":result["restored"],"runtime":"NOT_RUN"},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","restored","output"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
