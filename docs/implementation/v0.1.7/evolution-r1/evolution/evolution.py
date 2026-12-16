"""EV03: source-attested bounded dependency graph and reversible immutable candidate."""
from pathlib import Path
from collections import deque
import ast, base64, copy, gzip, hashlib, json, subprocess, sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"contract"))
from evolution_contract import (SCOPE, ContractError, require, fields, typed_ref, digest,
    strict_json, canonical, validate_proposal, event_index, hexid)

PARENT="cfe9571e72695c6af4e74c8346ae22a1c1d311f7"
PACKAGE_COMMIT="9baf4ce777849f7b85df55f99f721f376eda8d2c"
PRIOR="docs/implementation/v0.1.6/multimodal-r1/"
PKG="docs/implementation/v0.1.7/evolution-r1/knowledge/knowledge-r1.json"
PINS={
"knowledge/skill-knowledge.json":"9414b981f0b74e78620796520426a855bc0feaae",
"tasks/audio-task-candidates.json":"474837fb9d21d7be8e1cc7c2d9b431e737ca2d2b",
"resources/g05-resource-delta.json":"82e790a1e22ec6a430aef411b9761172397eaeb2",
"consumer/multimodal_runtime.py":"4b3d214a033155dd607207b9b0f2dbc7a9128618",
"release/joint-comparison-summary-r1.json":"86e245b4034c8ecd79bd56a12bef0bd5e85d6459"}
PKG_BLOB="41b7d600130bccf96ec55addb3d8e1be67b99384"
PKG_SHA="b244704efa1806b0e6cf4803693219765dde607e06117bc29170a70e7fde26da"
RAW_SHA="14308525ff20d4301a7cca5636f3dc67115fc2194a72abf35c374ff16c633a44"
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(root,*args): return subprocess.check_output(["git","-C",str(root),*args])
def blob(root,commit,path,expected):
    require(git(root,"rev-parse",commit+":"+path).decode().strip()==expected,"immutable source pin mismatch")
    raw=git(root,"cat-file","blob",expected)
    # Also reject a dirty or different inherited source file at current checkout.
    require((root/path).read_bytes()==raw,"checkout source drift")
    return raw
def raw_report(summary):
    def strings(v):
        if isinstance(v,str): yield v
        elif isinstance(v,dict):
            for x in v.values(): yield from strings(x)
        elif isinstance(v,list):
            for x in v: yield from strings(x)
    matches=[]
    for s in strings(summary):
        if len(s)<1000: continue
        try: raw=gzip.decompress(base64.b64decode(s,validate=True))
        except (ValueError,OSError,EOFError): continue
        if sha(raw)==RAW_SHA: matches.append(raw)
    require(len(matches)==1 and summary["raw_report_sha256"]==RAW_SHA,"raw report unavailable")
    r=strict_json(matches[0])
    require(r["counts"]=={"PASS":67,"N_A":2} and r["result"]=="PASS" and r["static_only"] is False,"raw report not actual pass")
    return r
def unique(rows,key):
    out={}
    for x in rows:
        k=key(x);require(k not in out,"ambiguous source identity");out[k]=x
    return out
def refkey(v): return "ref:"+digest(typed_ref(v))
def assetkey(v):
    fields(v,"asset_id sha256");hexid(v["sha256"])
    require(type(v["asset_id"]) is str and bool(v["asset_id"]),"asset identity")
    return "asset:"+digest(v)
def load(root):
    root=Path(root).resolve()
    raws={p:blob(root,PARENT,PRIOR+p,h) for p,h in PINS.items()}
    package_raw=blob(root,PACKAGE_COMMIT,PKG,PKG_BLOB)
    require(sha(package_raw)==PKG_SHA,"package digest mismatch")
    pkg=strict_json(package_raw)
    k=strict_json(raws["knowledge/skill-knowledge.json"])
    t=strict_json(raws["tasks/audio-task-candidates.json"])
    m=strict_json(raws["resources/g05-resource-delta.json"])
    summary=strict_json(raws["release/joint-comparison-summary-r1.json"])
    report=raw_report(summary)
    nodes=ast.parse(raws["consumer/multimodal_runtime.py"])
    cls=next(x for x in nodes.body if isinstance(x,ast.ClassDef) and x.name=="MultimodalConsumer")
    funcs={x.name:x for x in cls.body if isinstance(x,ast.FunctionDef)}
    # Derive consumer dependencies from the actual methods' self attributes,
    # not from an invented mapping of every goal to every consumer.
    attrs={name:sorted({x.attr for x in ast.walk(fn) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=="self"}) for name,fn in funcs.items()}
    for name,required in {"present":{"_tasks","_lookup","_deliver"},"observe":{"_tasks","_lookup"},"_lookup":{"_assets"},"binding":{"_assets"},"unsupported":{"_knowledge"},"_legacy_route":{"_knowledge"}}.items():
        require(required<=set(attrs.get(name,[])),"consumer source contract drift: "+name)
    kn=unique(k["records"],lambda x:x["id"]);ta=unique(t["tasks"],lambda x:x["asset_id"]);md=unique(m["existing_dispositions"],lambda x:x["asset_id"])
    require(len(kn)==32 and len(ta)==len(md)==19 and m["total_count"]==24 and m["hold"]==21 and m["internal_research_transport_admitted"]==3,"source inventory drift")
    return dict(root=root,knowledge=kn,tasks=ta,media=md,package=pkg,report=report,consumer_attrs=attrs,
        source_hashes={PRIOR+p:sha(raw) for p,raw in raws.items()}|{PKG:sha(package_raw)})

def graph(ctx):
    nodes={}; edges={}
    def node(key,kind,value):
        row=dict(id=key,kind=kind,value=value)
        require(key not in nodes or nodes[key]==row,"ambiguous graph node")
        nodes[key]=row;return key
    def edge(a,b,rel,source):
        require(a in nodes and b in nodes,"dangling graph endpoint")
        row=dict(dependency=a,consumer=b,relation=rel,provenance=source)
        edges[digest(row)]=row
    def ref(v):return node(refkey(v),"typed_ref",v)
    for kid,k in sorted(ctx["knowledge"].items()):
        n=node("knowledge:"+kid,"knowledge",dict(id=kid,record_sha256=digest(k)))
        for field in ("goal","positive_case_ref","method_ref","negative_case_ref"):
            if k.get(field):edge(ref(k[field]),n,field,{"blob":PINS["knowledge/skill-knowledge.json"],"record":kid,"field":field})
    for aid,t in sorted(ctx["tasks"].items()):
        m=ctx["media"].get(aid)
        require(m is not None and t["binding"]==m["binding"],"task/disposition mismatch")
        b=t["binding"]; ident=m["media"]["identity"]
        require(b["stimulus"]==ident and ident["asset_id"]==aid,"asset binding mismatch")
        tn=node("task:"+assetkey(ident),"task",dict(asset=ident,binding_sha256=digest(b)))
        mn=node("disposition:"+assetkey(ident),"disposition",dict(asset=ident,decision=m["scope_decision"],record_sha256=digest(m)))
        an=node(assetkey(ident),"asset",ident)
        edge(ref(b["goal"]),tn,"goal",{"blob":PINS["tasks/audio-task-candidates.json"],"asset":aid})
        target=b["target"]
        if set(target)=={"source_ref"}:
            edge(ref(target["source_ref"]),tn,"target_case",{"blob":PINS["tasks/audio-task-candidates.json"],"asset":aid})
        elif set(target)=={"sidecar"}:
            s=target["sidecar"];fields(s,"commit path row_id sha256")
            hexid(s["commit"],40);hexid(s["sha256"])
            sn=node("sidecar:"+digest(s),"sidecar_reference",s)
            edge(sn,tn,"target_sidecar_reference",{"blob":PINS["tasks/audio-task-candidates.json"],"asset":aid,"resolution":"REFERENCE_ONLY_OUTSIDE_INDEX"})
        else: raise ContractError("unknown target identity kind")
        edge(an,tn,"stimulus",{"blob":PINS["tasks/audio-task-candidates.json"],"asset":aid})
        edge(an,mn,"media_identity",{"blob":PINS["resources/g05-resource-delta.json"],"asset":aid})
        edge(tn,mn,"exact_binding_join",{"task_blob":PINS["tasks/audio-task-candidates.json"],"disposition_blob":PINS["resources/g05-resource-delta.json"],"asset":aid})
        for kid,k in sorted(ctx["knowledge"].items()):
            if k.get("goal")==b["goal"] and k.get("positive_case_ref")==b["target"].get("source_ref") and "source_ref" in b["target"] and k.get("construct")==b["construct"]:
                edge("knowledge:"+kid,tn,"exact_goal_case_construct_join",{"knowledge_blob":PINS["knowledge/skill-knowledge.json"],"task_blob":PINS["tasks/audio-task-candidates.json"],"record":kid,"asset":aid})
        for fn in ("present","observe"):
            cn=node("consumer:"+fn+":"+assetkey(ident),"consumer",dict(method=fn,asset=ident,source_blob=PINS["consumer/multimodal_runtime.py"]))
            edge(mn,cn,"actual_resolver_dependency",{"blob":PINS["consumer/multimodal_runtime.py"],"method":fn,"lookup":"_lookup","attributes":ctx["consumer_attrs"][fn]})
            edge(tn,cn,"actual_task_lookup",{"blob":PINS["consumer/multimodal_runtime.py"],"method":fn,"attribute":"_tasks"})
    # Index scope deliberately excludes new G05 held candidates without original
    # task records, legacy decision internals and unknown external consumers.
    return dict(nodes=sorted(nodes.values(),key=lambda x:x["id"]),edges=sorted(edges.values(),key=lambda x:(x["dependency"],x["consumer"],x["relation"],digest(x))),coverage={"knowledge":32,"original_tasks":19,"original_dispositions":19,"new_held_resources":5,"outside_index":"UNKNOWN","sidecar_targets":"REFERENCE_ONLY","runtime_behavior":"NOT_RUN"})
def impact(g,start):
    ids={n["id"] for n in g["nodes"]}
    require(start in ids,"unknown impact root")
    adj={}
    for e in g["edges"]:
        require(e["dependency"] in ids and e["consumer"] in ids,"dangling edge")
        adj.setdefault(e["dependency"],[]).append(e)
    paths={start:[]};q=deque([start])
    while q:
        u=q.popleft()
        for e in adj.get(u,[]):
            v=e["consumer"]
            if v not in paths:
                paths[v]=paths[u]+[e];q.append(v)
    return dict(root=start,direct=sorted(x for x,p in paths.items() if len(p)==1),transitive=sorted(x for x,p in paths.items() if len(p)>1),paths={x:paths[x] for x in sorted(paths) if x!=start},coverage=copy.deepcopy(g["coverage"]),interpretation="POTENTIAL_DEPENDENCY_IMPACT_NOT_RUNTIME_CHANGE",outside_index="UNKNOWN")

def attest(ctx,proposal,parent):
    require(parent==PARENT,"parent is not frozen predecessor")
    old=ctx["knowledge"].get(proposal.get("record_id"))
    pkg=ctx["package"]
    p=validate_proposal(proposal,parent=parent,old_record=old,events=pkg["events"])
    require(p["record_id"]=="MM02.LISTENING.L1","outside R1 slice")
    require(p["evidence_event_ids"]==pkg["proposal"]["evidence_event_ids"],"irrelevant evidence reference")
    events=event_index(pkg["events"])
    ev=events[p["evidence_event_ids"][0]]
    require(ev["source"]==dict(kind="GIT",repository="kaicreator-mm/learn-kg",commit=PARENT,path=PRIOR+"release/joint-comparison-summary-r1.json",blob=PINS["release/joint-comparison-summary-r1.json"]) and ev["evidence_sha256"]==ctx["source_hashes"][ev["source"]["path"]] and ev["source_event"]=="verified-actual-comparison","unattested success event")
    cap=p["effective_capability"]
    for role,row in cap["roles"].items():
        aid=row["asset_id"];t=ctx["tasks"].get(aid);m=ctx["media"].get(aid)
        require(t is not None and m is not None,"unresolved actual asset")
        b=t["binding"];receipt=m["admission_receipt"];ident=m["media"]["identity"]
        require(b==m["binding"] and b["stimulus"]==ident and b["goal"]==cap["goal"] and b["target"].get("source_ref")==cap["case"] and b["construct"]==cap["construct"] and b["role"]==role and b["purpose"]=="INTERNAL_RESEARCH","actual task identity/role mismatch")
        require(m["scope_decision"]=="ADMITTED_INTERNAL_RESEARCH_TRANSPORT_ONLY" and m["media"]["admission"]=="ADMITTED_SCOPED" and receipt is not None and receipt["decision"]=="ADMITTED_SCOPED","held asset")
        require(ident==dict(asset_id=aid,sha256=row["sha256"]) and receipt["identity"]==ident and receipt["role"]==role and receipt["goal"]==b["goal"] and receipt["target"]==b["target"] and receipt["purpose"]==b["purpose"] and receipt["media_sha256"]==digest(m["media"]) and row["receipt_sha256"]==digest(receipt),"actual receipt mismatch")
        case=ctx["report"]["cases"].get("A-"+aid)
        require(case is not None and case["kind"]=="actual_audio" and case["status"]=="PASS","actual transport absent")
        w=case["evidence"]
        require(w==pkg["actual_transport_witnesses"].get(aid) and w["role"]==role and w["source_sha256"]==row["sha256"] and w["actual_status"]=="PRESENTABLE" and w["human_hearing"]=="NOT_TESTED","actual transport mismatch")
    return p

def candidate(ctx,proposal=None,parent=PARENT):
    p=attest(ctx,ctx["package"]["proposal"] if proposal is None else proposal,parent)
    g=graph(ctx);i=impact(g,"knowledge:"+p["record_id"])
    body=dict(schema="learn-kg-v017-candidate-r1",parent=parent,scope=SCOPE,proposal=p,proposal_sha256=digest(p),
      source_hashes=copy.deepcopy(ctx["source_hashes"]),graph_sha256=digest(g),impact=i,
      delta={"record_id":p["record_id"],"operation":"ADD_EFFECTIVE_CAPABILITY","old_record_sha256":p["old_record_sha256"],"effective_capability":p["effective_capability"]},
      status="PROPOSED_NOT_ADOPTED",runtime="NOT_RUN",learner_effect="NOT_TESTED")
    return {**body,"candidate_sha256":digest(body)}
def verify_candidate(ctx,c):
    require(type(c) is dict and "candidate_sha256" in c,"invalid candidate")
    require(c==candidate(ctx,c.get("proposal"),c.get("parent")),"candidate identity or content drift")
    return copy.deepcopy(c)
def view(ctx,c=None):
    # Immutable old record remains byte-equivalent; overlay is separate.
    if c is None:return dict(parent=PARENT,candidate_sha256=None,records=copy.deepcopy(ctx["knowledge"]),effective_capabilities={})
    c=verify_candidate(ctx,c)
    return dict(parent=PARENT,candidate_sha256=c["candidate_sha256"],records=copy.deepcopy(ctx["knowledge"]),effective_capabilities={c["delta"]["record_id"]:copy.deepcopy(c["delta"]["effective_capability"])})
def rollback(ctx,c):
    verify_candidate(ctx,c)
    return view(ctx)
def materialize(ctx,output):
    out=Path(output).resolve()
    require(not out.exists(),"output already exists")
    require(ctx["root"]!=out and ctx["root"] not in out.parents,"output must be outside source checkout")
    g=graph(ctx);c=candidate(ctx)
    out.mkdir(parents=True)
    for name,value in (("graph-r1.json",g),("candidate-r1.json",c),("impact-r1.json",c["impact"])):
        (out/name).write_bytes(canonical(value)+b"\n")
    return c
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    c=materialize(load(a.repo),a.output)
    print(json.dumps(dict(status="PASS_EV03_CANDIDATE",candidate_sha256=c["candidate_sha256"],direct=len(c["impact"]["direct"]),transitive=len(c["impact"]["transitive"]),runtime="NOT_RUN"),sort_keys=True))
