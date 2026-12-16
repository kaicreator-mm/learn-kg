"""Trusted local runtime selection; actual frozen EV05 resolver, not caller authority."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,importlib,json,subprocess,sys
from consumer_contract import (PREDECESSOR,TREE,VERSION,VIEWS,SCOPE,ContractError,require,enum,canonical,digest,version_binding)
ROOT_REL="docs/implementation/v0.1.7/evolution-r1"
MANIFEST_BLOB="8db0970f381c34731181bbb4718ec6300f8791ee"
CUMULATIVE_SHA="caca95ce5b53c79290083de4dea9886f1f5cbc037beccc0fcb53a95dafe56c48"
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args]).decode().strip()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):
    # Prior evidence contains actual elapsed floating values; use frozen strict parser after import.
    return p.read_bytes()
def verify_terminal(f,manifest,raw,pre,adopt,rollback,candidate):
    """Check pinned evidence identities; called only with locally read source docs."""
    require(sha(raw)==CUMULATIVE_SHA==manifest["validation"]["cumulative_sha256"],"terminal bytes mismatch")
    r=f.strict_json(raw);v=manifest["validation"];ks=manifest["knowledge_state"]
    require(v["fixed_required"]==v["passed"]==24 and v["exit"]==0 and v["actual_rollback"]=="PASS","incomplete manifest validation")
    require(r["counts"]=={"PASS":24} and set(r["checks"])==set(f.CASES) and all(x["status"]=="PASS" for x in r["checks"].values()),"incomplete terminal evidence")
    require(r["terminal_scope"]==SCOPE and r["learner_effect"]=="NOT_TESTED" and r["human_hearing"]=="NOT_TESTED" and r["production"] is False and r["actual_rollback_test"]=="PASS" and r["delivered_adoption"]=="VALIDATED_SCOPED","terminal scope mismatch")
    require(candidate["candidate_sha256"]==r["candidate_sha256"]==ks["candidate_sha256"],"candidate mismatch")
    for obj,rk,mk in [(pre,"validation_sha256","validation_digest"),(adopt,"adoption_sha256","adoption_digest"),(rollback,"rollback_sha256","rollback_digest")]:
        require(f.digest(obj)==r[rk]==ks[mk],"terminal receipt binding mismatch")
    require(ks["media_scope"]=={"internal_research":3,"hold":21,"formal_learner_admitted":0} and ks["independent_credit"] is False,"qualification drift")
    return r
def load_runtime(repo,restored):
    """Explicit trusted paths; no path accepted from remote commands. One frozen root per process."""
    repo=Path(repo).resolve();restored=Path(restored).resolve()
    require(repo!=restored and repo not in restored.parents,"restore must be external")
    require(git(repo,"rev-parse","HEAD")==PREDECESSOR and git(repo,"rev-parse","HEAD^{tree}")==TREE and not git(repo,"status","--porcelain"),"frozen checkout drift")
    root=repo/ROOT_REL
    require(git(repo,"hash-object",str(root/"manifest.json"))==MANIFEST_BLOB,"manifest drift")
    m=json.loads(read(root/"manifest.json"))
    pins=m["package_files_git_blob"]
    require(len(pins)==40 and set(pins)=={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p.name!="manifest.json"},"package coverage")
    for p,h in pins.items():require(git(repo,"hash-object",str(root/p))==h,"package file drift")
    # The frozen release is trusted local code. Prevent silently selecting a cached module from another checkout.
    release=root/"release"
    prior_names={"finalize":release/"finalize.py","evolution":root/"evolution/evolution.py","evolution_consumer":root/"consumer/evolution_consumer.py","evolution_contract":root/"contract/evolution_contract.py","multimodal_runtime":repo/"docs/implementation/v0.1.6/multimodal-r1/consumer/multimodal_runtime.py"}
    for name,path in prior_names.items():
        if name in sys.modules:require(Path(sys.modules[name].__file__).resolve()==path.resolve(),"mixed runtime checkout")
    sys.path.insert(0,str(release))
    try:f=importlib.import_module("finalize")
    finally:sys.path.remove(str(release))
    for name,path in prior_names.items():
        if name in sys.modules:require(Path(sys.modules[name].__file__).resolve()==path.resolve(),"mixed runtime checkout")
    a=SimpleNamespace(repo=repo,archive=restored/"archive.zip",inputs=restored/"inputs",media=restored/"media")
    ctx=f.load(repo);c=f.verify_candidate(ctx,f.read("evolution/candidate-r1.json"))
    pre=f.read("release/pre-validation.json");ad=f.read("release/adoption-r1.json");rb=f.read("release/rollback-r1.json")
    r=verify_terminal(f,m,read(root/"release/cumulative-r1.json"),pre,ad,rb,c)
    return SimpleNamespace(f=f,args=a,ctx=ctx,candidate=c,pre=pre,adoption=ad,rollback=rb,manifest=m,terminal=r)
def select(runtime,view):
    """Only enum chosen by consumer; actual local receipt is resolved every time."""
    enum(view,VIEWS)
    state=runtime.adoption if view=="ADOPTED" else runtime.rollback
    enabled=runtime.f.resolve(runtime.args,runtime.ctx,runtime.candidate,runtime.pre,state)
    require(type(enabled) is bool and enabled==(view=="ADOPTED"),"actual resolver mismatch")
    binding=dict(version=VERSION,predecessor=PREDECESSOR,view=view,candidate_sha256=runtime.candidate["candidate_sha256"] if enabled else None,state_sha256=runtime.f.digest(state))
    version_binding(binding)
    return binding,enabled
