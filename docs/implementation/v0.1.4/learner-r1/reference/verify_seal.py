"""Static precomparison reference checks. No LM04 or earlier expected access."""
from pathlib import Path
import argparse,collections,copy,json,sys
ROOT=Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1"
sys.path.insert(0,str(ROOT/"validation"))
import learner_contract as c
REF=ROOT/"reference"
BASE="0223ab32d956461e60ef3fef5041965855c2863a"
TREE="e591444a5f074142134e666c3da378a05d0c3689"
Q={"rights":"HOLD","learner_effect":"NOT_TESTED","official":"NONE"}
def read(p):return c.strict_json(p.read_bytes())
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def verify(ref):
    P=read(ROOT/"common/policy.json")
    bs=rows(ROOT/"content/bindings.jsonl");ts=rows(PRIOR/"content/tasks.jsonl");rs=rows(PRIOR/"content/rubrics.jsonl");hs=rows(ROOT/"content/hypotheses.jsonl")
    B={c.key(c.own(x)):x for x in bs};T={c.key(c.own(x)):x for x in ts};R={c.key(c.own(x)):x for x in rs};H={c.key(c.own(x)):x for x in hs}
    bm={c.key(x["task_ref"]):c.own(b) for b in bs for x in b["tasks"]}
    assert len(B)==7 and len(T)==21 and len(R)==7 and len(bm)==21 and len(H)==4
    for b in bs:
        r=R[c.key(b["rubric_ref"])];assert c.digest(r)==b["rubric_sha256"]
        for x in b["tasks"]:
            t=T[c.key(x["task_ref"])];assert c.digest(t)==x["task_sha256"] and c.digest(t["stimulus"])==x["stimulus_sha256"] and t["role"]==x["role"] and t["family_id"]==b["family_id"]
    cases=rows(ref/"cases.jsonl");steps=rows(ref/"steps.jsonl");nas=rows(ref/"not-applicable.jsonl")
    ci={x["case_id"]:x for x in cases}
    assert len(ci)==len(cases) and len({x["step_id"] for x in steps})==len(steps)
    streams={x["family_id"] for x in cases if x["case_id"].startswith("F")}
    assert streams=={x["family_id"] for x in bs}
    assert {x["family_id"] for x in cases if x["deep_core"]}=={"CT.FAM.L1.FORM","CT.FAM.L1.GRAMMAR","CT.FAM.L2.WRITE","CT.FAM.L3.READ"}
    assert len(nas)==2 and {x["category"] for x in nas}=={"T04","T10"}
    for n in nas:
        assert n["family_id"]=="CT.FAM.L1.FORM" and n["condition"]=="PARTIAL"
        r=R[c.key(n["rubric_ref"])];assert c.digest(r)==n["rubric_sha256"]
        assert len(n["roles"])==3 and {x["role"] for x in n["roles"]}=={"SUPPORT","INDEPENDENT","TRANSFER"}
        for x in n["roles"]:
            t=T[c.key(x["task_ref"])];rr=next(v for v in r["rules"] if v["task_ref"]==x["task_ref"])
            assert t["response_slots"]==x["slots"] and len(x["slots"])==1 and not x["partial_allowed"] and not rr["partial_allowed"]
    cov=collections.defaultdict(list);seen_roles=collections.defaultdict(set);first=collections.defaultdict(set)
    case_steps=collections.defaultdict(list);checkpoints=[];trace_count=0;tamper_count=0;rejected=0;alt_count=0
    for st in steps:
        sid=st["step_id"];case=st["case_id"];assert case in ci and sid.startswith(case+".")
        case_steps[case].append(sid)
        assert st["categories"] and len(st["categories"])==len(set(st["categories"]))
        for cat in st["categories"]:cov[cat].append(sid)
        q=st["query"];c.validate_query(q,P);b=B[c.key(q["binding_ref"])]
        batch=c.partition_events(st["events"],q["as_of"])
        ex=st["expected"];subject=q["subject_id"]
        if ex["status"]=="REJECTED":
            assert subject in batch["conflicts"] and ex==dict(status="REJECTED",**Q)
            rejected+=1
            assert st["tamper"] is None
        else:
            assert subject not in batch["conflicts"] and ex["query"]==q and ex["binding_sha256"]==c.digest(b)
            selected={};unknown={}
            for e in batch["accepted"]+batch["unavailable"]:
                if e["subject_id"]!=subject:continue
                k=c.key(e["task_ref"])
                if k not in bm:unknown[e["event_id"]]=e
                elif bm[k]==q["binding_ref"]:selected[e["event_id"]]=e
            assert set(t["event_id"] for t in ex["trace"])==set(selected)|set(unknown),sid
            assert ex["audit"]["invalid"]==batch["invalid"].get(subject,0) and ex["audit"]["unattributed_invalid"]==batch["unattributed_invalid"],sid
            assert ex["audit"]["duplicate"]==sum(x["count"] for x in batch["duplicate_events"] if x["subject_id"]==subject and x["event_id"] in selected),sid
            for variant in [ex]+([st["allowed_expected_alternative"]] if "allowed_expected_alternative" in st else []):
                temp=copy.deepcopy(variant)
                for tr in temp["trace"]:tr["reason"]="static contract reason sentinel"
                c.validate_snapshot(temp,P)
            if "allowed_expected_alternative" in st:
                alt_count+=1;alt=st["allowed_expected_alternative"]
                assert sid=="B01.unknown_identity" and len(unknown)==1 and set(t["event_id"] for t in alt["trace"])==set(selected)
                normalized=copy.deepcopy(ex);normalized["trace"]=[t for t in normalized["trace"] if t["event_id"] not in unknown];normalized["audit"]["reject"]-=1;normalized["audit"]["invalid"]+=1
                assert c.eq(normalized,alt)
            for tr in ex["trace"]:
                trace_count+=1;e=(selected|unknown)[tr["event_id"]];k=c.key(e["task_ref"])
                assert tr["event_sha256"]==c.digest(e) and tr["declared_task_ref"]==e["task_ref"] and tr["occurred_at"]==e["occurred_at"] and tr["available_at"]==e["available_at"] and tr["kind"]==e["kind"]
                assert tr["request_sha256"]==(c.digest(e["request"]) if e["kind"]=="ATTEMPT" else None)
                assert tr["declared_prior_exposure"]==e.get("prior_exposure")
                assert tr["stimulus_sha256"]==(c.digest(T[k]["stimulus"]) if k in T else None)
                if e["available_at"]>q["as_of"] or e["occurred_at"]>q["as_of"]:
                    assert tr["status"]=="NOT_AVAILABLE_AS_OF" and tr["observation"] is None and tr["novelty"]=="NOT_APPLICABLE"
                ob=tr["observation"]
                if ob is None:assert tr["observation_sha256"] is None;continue
                assert c.digest(ob)==tr["observation_sha256"]
                if k not in T:
                    assert "task_ref" not in ob and tr["novelty"]=="NOT_APPLICABLE";continue
                t=T[k];r=R[c.key(t["rubric_ref"])];rr=next(x for x in r["rules"] if x["task_ref"]==c.own(t))
                assert ob["task_ref"]==c.own(t) and ob["rubric_ref"]==c.own(r) and ob["role"]==t["role"] and ob["support_state"]==e["request"]["support_state"] and ob["source_refs"]==t["provenance"] and ob["response_sha256"]==c.digest(e["request"]["response"])
                if ob["evaluation_state"]=="EVALUATED":
                    seen_roles[b["family_id"]].add(t["role"])
                    for sl,decl in zip(rr["slots"],ob["slots"]):
                        assert sl["slot_id"]==decl["slot_id"]
                        value=e["request"]["response"][sl["slot_id"]]
                        norm=lambda v:v.strip() if r["normalization"]=="TRIM" else v
                        assert norm(value) in {norm(x) for x in sl["accepted" if decl["outcome"]=="CORRECT" else "known_wrong"]}
                    assert len(rr["slots"])==len(ob["slots"])
            for h in ex["hypotheses"]:
                pattern=H[c.key(h["hypothesis_ref"])]
                e=selected[h["event_id"]];assert e["request"]["response"][h["slot_id"]]==pattern["known_wrong"] and h["known_wrong"]==pattern["known_wrong"] and h["task_ref"]==pattern["task_ref"] and h["rubric_ref"]==pattern["rubric_ref"] and h["causal_status"]=="UNKNOWN"
                assert set(h["alternative_ids"])=={a["candidate_id"] for a in pattern["alternatives"]}
            if ex["evidence_class"]=="INDEPENDENT_SINGLE":
                first[b["family_id"]].update(k for k,n in ex["independent_counts"].items() if n==1)
        if st["tamper"] is not None:
            assert st["operation"]=="PROJECT_AND_TAMPERED_EXPLAIN" and st["tamper"]["expected_status"]=="REJECTED"
            tamper_count+=1
        checkpoints.append(dict(step_id=sid,case_id=case,categories=st["categories"],input_sha256=c.digest(dict(events=st["events"],query=q)),expected_sha256=c.digest(ex),alternative_sha256=c.digest(st["allowed_expected_alternative"]) if "allowed_expected_alternative" in st else None,operation=st["operation"],tamper_sha256=c.digest(st["tamper"]) if st["tamper"] else None))
    assert set(cov)=={"T%02d"%i for i in range(1,15)} and set(case_steps)==set(ci)
    assert all(seen_roles[f]=={"SUPPORT","INDEPENDENT","TRANSFER"} for f in streams)
    assert all(first[f]==({"CORRECT","INCORRECT"} if f=="CT.FAM.L1.FORM" else {"CORRECT","INCORRECT","PARTIAL"}) for f in streams)
    assert tamper_count==3 and rejected==2 and alt_count==1
    denominator=dict(case_count=len(cases),applicable_step_count=len(steps),not_applicable_count=len(nas),explain_tamper_step_count=tamper_count,rejected_projection_step_count=rejected,category_counts={k:len(v) for k,v in sorted(cov.items())},category_step_ids=dict(sorted(cov.items())),case_step_ids=dict(sorted(case_steps.items())),category_counts_overlap=True,unique_step_denominator=len(steps),not_applicable=nas,checkpoints=checkpoints)
    summary=dict(status="STATIC_PASS",case_count=len(cases),applicable_steps=len(steps),not_applicable=len(nas),families=len(streams),deep_core_paths=4,category_count=len(cov),trace_entries_checked=trace_count,tamper_steps=tamper_count,rejected_steps=rejected,predeclared_alternative_steps=alt_count,first_independent_outcomes={f:sorted(first[f]) for f in sorted(streams)},all_roles_per_family=True,joint_comparison="NOT_RUN",actual_new_evaluator="NOT_RUN",actual_learner="NOT_TESTED")
    return denominator,summary
def seal(ref,build):
    denom,summary=verify(ref)
    if build:
        write(ref/"denominator.json",denom);write(ref/"static-receipt.json",summary)
    else:
        assert c.eq(read(ref/"denominator.json"),denom) and c.eq(read(ref/"static-receipt.json"),summary)
    pins=[ROOT/"architecture-l2.md",ROOT/"task-dag-frozen-r1.json",ROOT/"common/policy.json",ROOT/"common/rules.jsonl",ROOT/"contract/README.md",ROOT/"validation/learner_contract.py",ROOT/"intake/selected-evidence.json",ROOT/"intake/restore-receipt.json",ROOT/"content/bindings.jsonl",ROOT/"content/knowledge.jsonl",ROOT/"content/hypotheses.jsonl",ROOT/"content/validation-manifest.json",PRIOR/"content/tasks.jsonl",PRIOR/"content/rubrics.jsonl",PRIOR/"content/units.jsonl",PRIOR/"scope/coverage-scope.json",PRIOR/"contract/curriculum-response.schema.json",PRIOR/"contract/curriculum-observation.schema.json",PRIOR/"release/candidate-manifest-r2.json"]
    pins+=sorted((ROOT/"contract").glob("learner-*.schema.json"))
    repo=ROOT.parents[3]
    manifest=dict(schema="learn-kg-lm03-reference-seal-1",role="INDEPENDENT_NON_LM04_IMPLEMENTER_REFERENCE_AUTHOR",base=BASE,base_tree=TREE,claim="#178/7681075488",dependency="#177/7680239067",predecessor=c.BASE,predecessor_tree=c.TREE,predecessor_manifest_sha256=c.BASE_MANIFEST,source_pins={str(p.relative_to(repo)):c.sha(p) for p in pins},sealed_files={n:c.sha(ref/n) for n in ["cases.jsonl","steps.jsonl","not-applicable.jsonl","denominator.json","static-receipt.json","author_cases.py","verify_seal.py","comparison-contract.md","compare_reference.py","test_compare_static.py","README.md"]},case_count=denom["case_count"],applicable_steps=denom["applicable_step_count"],not_applicable=denom["not_applicable_count"],joint_comparison="NOT_RUN",learner_effect="NOT_TESTED",rights="HOLD",official="NONE")
    if build:write(ref/"seal.json",manifest)
    else:assert c.eq(read(ref/"seal.json"),manifest)
    print(json.dumps(summary,ensure_ascii=False,sort_keys=True))
    print("REFERENCE_SEAL_SHA256",c.sha(ref/"seal.json"))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--build",action="store_true");a.add_argument("--reference",type=Path,default=REF);v=a.parse_args();seal(v.reference,v.build)
