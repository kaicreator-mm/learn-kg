"""EV05: cumulative exact evidence, scoped adoption and actual rollback replay.
No original package changes, no learner/production authority.
"""
from pathlib import Path
import argparse,copy,hashlib,json,subprocess,sys,io
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"evolution"))
from evolution import load,verify_candidate,materialize,rollback,view,digest,strict_json,sha,git,require,ContractError,PARENT,canonical
sys.path.insert(0,str(ROOT/"consumer"))
from evolution_consumer import KnowledgeEvolutionConsumer
from multimodal_runtime import ROOT as MMROOT, PRIOR
sys.path.insert(0,str(MMROOT/"release"))
from restore_joint_inputs import MANIFEST,runtime_external_pins

BASE="a15ba99f2c2292c825b5cf97c841ac444bc9a7d9"
PINS={
"intake/inventory-r1.json":"ec1e70a94e12223bde0a6cb085d5567144348273",
"intake/restore-receipt-r1.json":"509d2f62f240aa807685154262bbbb192564d8d3",
"contract/validation-receipt-r1.json":"46f702955aba4c78799a14ab7ca5f3722578ddef",
"knowledge/validation-receipt-r1.json":"26b55bf5e8ad2fec25d1f4e50cce686a72cde541",
"evolution/validation-receipt-r1.json":"26148b35b52f1f268274622f87b960999823c2bd",
"consumer/validation-receipt-r1.json":"5fc39859903ab5ac8586ec99f53ea7f155f8ee60",
"consumer/actual-receipt-r1.json":"676fa64c7be681fc070699f83c204f92c98505ec",
"consumer/evolution_consumer.py":"66afb564c7c529fda8a0309242589a460bec6c82",
"consumer/test_actual.py":"bebe9f58b93f918254b75ee0520129eb2d752489",
"evolution/evolution.py":"6eea56fd8479c320922a0ddd8260519d2a31ce6b",
"evolution/test_evolution.py":"00b533917145bb20cabcd594d7a628659955d39d",
"contract/evolution_contract.py":"069cd74e4479989676dc661c7f92d890a68e29db",
"contract/test_contract.py":"a9fa8a84df437f03f91601149a2a46d64207ee4a",
"knowledge/knowledge-r1.json":"41b7d600130bccf96ec55addb3d8e1be67b99384",
"evolution/candidate-r1.json":"56e665b7d6614d2bce146dbece91e926449dc592",
"evolution/graph-r1.json":"7eb3b286ef8c70858c575cf81878ef9c20582726",
"evolution/impact-r1.json":"f2c1e6c75f7cbed1843858b88232b9705150b8c1"}
CASES=[f"E{i:02}" for i in range(1,25)]
CLOSURE={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
K="MM02.LISTENING.L1"
def exact_sources(repo,tested_head=None):
    prefix=ROOT.relative_to(repo)
    # Every inherited file, mode and blob is identical; additions only in EV05.
    def tree(ref):
        raw=git(repo,"ls-tree","-r","-z",ref)
        return dict((row.split(b"\t",1)[1].decode(),row.split(b"\t",1)[0].decode()) for row in raw.split(b"\0") if row)
    base=tree(BASE); current=tree("HEAD")
    tested=tree(tested_head) if tested_head else current
    require(all(tested.get(k)==v for k,v in base.items()),"tested inherited tree changed")
    require(all(current.get(k)==v for k,v in tested.items()),"tested source changed")
    evidence_names={"pre-validation.json","adoption-r1.json","rollback-r1.json","cumulative-r1.json","validation-receipt-r1.json"}
    require(all((k.startswith(str(prefix/"release")+"/") and Path(k).name in evidence_names) or (k.startswith(str(prefix/"experience")+"/") and k.endswith(".md")) or k==str(prefix/"manifest.json") for k in current.keys()-tested.keys()),"post-test executable or unexpected delta")
    require(all(current.get(k)==v for k,v in base.items()),"inherited tree changed")
    require(all(k.startswith(str(prefix/"release")+"/") or k.startswith(str(prefix/"experience")+"/") or k==str(prefix/"manifest.json") for k in current.keys()-base.keys()),"outside EV05 write set")
    require(not git(repo,"status","--porcelain"),"dirty checkout")
    for rel,h in PINS.items():
        file=ROOT/rel
        require(git(repo,"hash-object",str(file)).decode().strip()==h,"evidence blob drift: "+rel)
    return len(base),len(tested)
def read(rel):return strict_json((ROOT/rel).read_bytes())
def check_inputs(a,ctx):
    m=strict_json(MANIFEST.read_bytes())
    pins={PRIOR/k:v for k,v in m["package_files_sha256"].items()}
    ext=runtime_external_pins(m,MANIFEST.parent.parent)
    pins.update({a.inputs/x["root"]/x["commit"]/x["path"]:x["sha256"] for x in ext})
    pins[a.archive]=m["archive_sha256"]
    pins.update({a.repo/k:v for k,v in ctx["source_hashes"].items()})
    prev=strict_json((MMROOT/"manifest.json").read_bytes())
    require(len(prev["package_files_git_blob"])==56,"prior package denominator")
    for p,h in prev["package_files_git_blob"].items():
        require(git(a.repo,"hash-object",str(MMROOT/p)).decode().strip()==h,"prior blob drift")
    restore=read("intake/restore-receipt-r1.json")
    media={a.media/(h+".wav"):h for h in restore["media_pins"].values()}
    require(len(m["package_files_sha256"])==65 and len(ext)==48 and len(media)==3 and set(a.media.glob("*.wav"))==set(media),"restore denominator")
    pins.update(media)
    require(all(sha(p.read_bytes())==h for p,h in pins.items()),"input byte drift")
    return pins
def cumulative_pre(a,ctx,c,tested_head=None):
    tested_head=tested_head or git(a.repo,"rev-parse","HEAD").decode().strip()
    nbase,nhead=exact_sources(a.repo,tested_head)
    pins=check_inputs(a,ctx)
    k=read("knowledge/knowledge-r1.json"); kr=read("knowledge/validation-receipt-r1.json")
    cr=read("contract/validation-receipt-r1.json"); er=read("evolution/validation-receipt-r1.json")
    rt=read("consumer/actual-receipt-r1.json"); rr=read("consumer/validation-receipt-r1.json")
    inv=read("intake/inventory-r1.json")
    require(inv["actual"]["status"]=="PASS_EXACT_INPUT_INVENTORY" and inv["actual"]["external"]==48,"EV00 receipt")
    require(cr["attempts"][-1]["exit"]==0 and cr["attempts"][-1]["tests"]==32 and cr["attempts"][-1]["result"]=="PASS","EV01 receipt")
    require(kr["result"]=="PASS_SOURCE_BOUND_ONLY" and len(k["events"])==7 and len(k["experiences"])==6 and len(k["rejected_alternatives"])==3 and sha((ROOT/"knowledge/knowledge-r1.json").read_bytes())==kr["knowledge_sha256"],"EV02 receipt")
    require(er["result"]=="PASS_BOUNDED_ENGINEERING" and er["candidate_sha256"]==c["candidate_sha256"] and er["graph"]["nodes"]==214 and er["graph"]["edges"]==297,"EV03 receipt")
    for p,h in er["files"].items():require(sha((ROOT/"evolution"/p).read_bytes())==h,"EV03 artifact drift")
    require(rr["result"]=="PASS_ACTUAL_SCOPED" and sha((ROOT/"consumer/actual-receipt-r1.json").read_bytes())==rr["actual_receipt_sha256"] and rt["candidate_sha256"]==c["candidate_sha256"] and rt["head"]==rr["tested_head"] and rt["tree"]==rr["tested_tree"] and rt["counts"]=={"PASS":6} and set(rt["checks"])==set(CASES[15:21]) and all(x["status"]=="PASS" for x in rt["checks"].values()) and rt["closures"]==[CLOSURE,CLOSURE] and rt["pinned_mutations"]==rt["media_mutations"]==0,"EV04 receipt")
    require(rt["learner_effect"]=="NOT_TESTED" and rt["adoption"]=="NONE","scope drift")
    # E02–21 are cumulative, not twenty newly executed tests.
    checks={"E01":{"status":"PASS","basis":"CURRENT_CLEAN_RESTORE_AND_EXACT_INPUTS","evidence":{"package":65,"external":48,"media":3,"predecessor_blobs":56}}}
    groups=[(["E03","E04","E05"],"EV01","contract/validation-receipt-r1.json","#219/7762495125"),(["E02","E06","E07","E08","E09","E10"],"EV02","knowledge/validation-receipt-r1.json","#220/7762603789"),(CASES[10:15],"EV03","evolution/validation-receipt-r1.json","#221/7762843547"),(CASES[15:21],"EV04","consumer/actual-receipt-r1.json","#222/7763162187")]
    for ids,task,path,receipt in groups:
        for case in ids:checks[case]={"status":"PASS","basis":"INHERITED_EXACT_ACCEPTED_TASK_EVIDENCE","task":task,"receipt":receipt,"blob":PINS[path]}
    require(set(checks)==set(CASES[:21]),"fixed cumulative denominator")
    pre=dict(schema="learn-kg-v017-pre-adoption-r1",candidate_sha256=c["candidate_sha256"],head=tested_head,tree=git(a.repo,"rev-parse",tested_head+"^{tree}").decode().strip(),checks=checks,source_pins=PINS,base_blobs=nbase,tested_blobs=nhead)
    return pre,pins
def adoption(a,ctx,c,pre):
    # Recompute, rather than trusting a caller-supplied PASS object.
    expected,_=cumulative_pre(a,ctx,c,pre.get("head"))
    require(pre==expected,"validation receipt mismatch")
    return dict(schema="learn-kg-v017-adoption-r1",parent=PARENT,candidate_sha256=c["candidate_sha256"],validation_sha256=digest(pre),tested_head=pre["head"],tested_tree=pre["tree"],scope="INTERNAL_RESEARCH_ENGINEERING_ONLY",status="ADOPTED_SCOPED",learner_effect="NOT_TESTED")
def resolve(a,ctx,c,pre,state):
    expected=adoption(a,ctx,c,pre)
    if state==expected:return True
    if state==dict(schema="learn-kg-v017-rollback-r1",parent=PARENT,reverted_adoption_sha256=digest(expected),candidate_sha256=None,status="ROLLED_BACK_TO_EXACT_PARENT"):return False
    raise ContractError("unknown or altered adoption state")
def atomic_new(path,obj):
    with path.open("xb") as f:f.write(canonical(obj)+b"\n")
def replay(a,enabled,session):
    deliveries=[]
    def sink(meta,payload):
        actual=io.BytesIO(payload).read()
        require(actual==payload and bool(actual),"actual sink bytes")
        deliveries.append(dict(bytes=len(actual),sha256=sha(actual)))
        return True
    rt=KnowledgeEvolutionConsumer(a.repo,a.archive,a.inputs,a.media,sink,candidate_enabled=enabled,session_id=session)
    with rt as x:
        b=load(a.repo)["tasks"]["LKGA-0001"]["binding"]
        q={k:copy.deepcopy(v) for k,v in b.items() if k!="prior_exact_eligible"}
        q.update(request_id="ev05-replay",subject_id="SYNTHETIC.EV04",session_id=session,operation="PRESENT",at_ms=1)
        g,m=x.present(K,"SUPPORT",q)
        exp=x.exposure_receipt()
        if enabled:
            require(g["status"]=="PRESENTABLE" and m["role"]=="SUPPORT" and len(exp)==len(deliveries)==1 and deliveries[0]==dict(bytes=177120,sha256="520360276a06c158fe7bda2ea8f642d54622aa7df147d4f9a2841f336904a8a5"),"adopted actual route")
        else:require(g["status"]=="HOLD" and m is None and not exp and not deliveries and x.binding(K,"SUPPORT") is None,"rollback actual route")
    require(rt.closed_receipt==CLOSURE,"resource closure")
    return dict(status=g["status"],delivery=deliveries,exposure_count=len(exp),closure=rt.closed_receipt)
def run(a):
    require(not a.output.exists() and a.repo.resolve() not in a.output.resolve().parents,"new external output required")
    a.output.mkdir(parents=True)
    ctx=load(a.repo);c=verify_candidate(ctx,read("evolution/candidate-r1.json"))
    pre,pins=cumulative_pre(a,ctx,c)
    atomic_new(a.output/"pre-validation.json",pre)
    print("PRE_VALIDATION_PASS",len(pre["checks"]),flush=True)
    state=adoption(a,ctx,c,pre)
    forged=copy.deepcopy(pre);forged["tree"]="f"*40
    try:adoption(a,ctx,c,forged)
    except ContractError:pass
    else:raise ContractError("forged validation accepted")
    atomic_new(a.output/"adoption-r1.json",state)
    adopted=replay(a,resolve(a,ctx,c,pre,strict_json((a.output/"adoption-r1.json").read_bytes())),"EV05.ADOPTED")
    print("E22 actual adopted route",flush=True)
    back=dict(schema="learn-kg-v017-rollback-r1",parent=PARENT,reverted_adoption_sha256=digest(state),candidate_sha256=None,status="ROLLED_BACK_TO_EXACT_PARENT")
    atomic_new(a.output/"rollback-r1.json",back)
    require(rollback(ctx,c)==view(ctx),"rollback view drift")
    rolled=replay(a,resolve(a,ctx,c,pre,strict_json((a.output/"rollback-r1.json").read_bytes())),"EV05.ROLLBACK")
    print("E23 actual rollback route",flush=True)
    rebuilt=materialize(load(a.repo),a.output/"rebuilt")
    require(rebuilt==c and all((a.output/"rebuilt"/p).read_bytes()==(ROOT/"evolution"/p).read_bytes() for p in ("graph-r1.json","impact-r1.json","candidate-r1.json")),"clean rebuild drift")
    require(all(sha(p.read_bytes())==h for p,h in pins.items()) and not git(a.repo,"status","--porcelain"),"post-run mutation")
    checks=copy.deepcopy(pre["checks"])
    checks["E22"]=dict(status="PASS",basis="ACTUAL_VALIDATED_ADOPTION",evidence=adopted,forged_validation_rejected=True,adoption_sha256=digest(state))
    checks["E23"]=dict(status="PASS",basis="ACTUAL_ROLLBACK_REPLAY",evidence=rolled,rollback_sha256=digest(back))
    checks["E24"]=dict(status="PASS",basis="CURRENT_CLEAN_RESTORE_REBUILD_AND_CLOSURE",evidence=dict(rebuilt_candidate=c["candidate_sha256"],original_mutations=0,pinned_mutations=0,media_mutations=0,closures=[adopted["closure"],rolled["closure"]],handoff="release/README.md"))
    require(set(checks)==set(CASES) and all(x["status"]=="PASS" for x in checks.values()),"cumulative incomplete")
    require((ROOT/"release/README.md").is_file(),"handoff missing")
    report=dict(schema="learn-kg-v017-cumulative-r1",head=pre["head"],tree=pre["tree"],candidate_sha256=c["candidate_sha256"],checks=checks,counts={"PASS":24},validation_sha256=digest(pre),adoption_sha256=digest(state),rollback_sha256=digest(back),terminal_scope="INTERNAL_RESEARCH_ENGINEERING_ONLY",delivered_adoption="VALIDATED_SCOPED",actual_rollback_test="PASS",learner_effect="NOT_TESTED",human_hearing="NOT_TESTED",production=False)
    atomic_new(a.output/"cumulative-r1.json",report)
    print("EV05_ACTUAL_PASS",json.dumps(dict(counts=report["counts"],sha256=sha((a.output/"cumulative-r1.json").read_bytes())),sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","archive","inputs","media","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();a.repo=a.repo.resolve();run(a)
