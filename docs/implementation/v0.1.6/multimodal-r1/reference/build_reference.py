"""Generate and check sealed contract-derived reference from the immutable MM00–03 source only."""
import hashlib,json,pathlib,sys,collections,copy
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
REPO=ROOT.parents[3]
BASE="deb01403ebb934e899e8fc094e7885ca3067ad50"
TREE="22c62995ef71f7b42003654ea8b20f76803c913e"
def h(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def serialize(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
rel=["architecture-l2.md","task-dag-r1-draft.json","intake/restore-disposition.json","knowledge/skill-knowledge.json","resources/g05-resource-delta.json","tasks/audio-task-candidates.json","tasks/character-resource-candidates.json","resources/synthetic-trace.json","contract/wire.schema.json","contract/README.md","common/rubric.py","validation/modality_contract.py"]
prior=["docs/implementation/v0.1.3/curriculum-r1/content/tasks.jsonl","docs/implementation/v0.1.3/curriculum-r1/content/rubrics.jsonl","docs/implementation/v0.1.4/learner-r1/content/bindings.jsonl","docs/implementation/v0.1.5/decision-r1/release/candidate-manifest.json"]
def build():
    sources={str(p.relative_to(REPO)):h(p.read_bytes()) for p in [*(ROOT/r for r in rel),*(REPO/r for r in prior)]}
    knowledge=read(ROOT/rel[3]);intake=read(ROOT/rel[2]);resource=read(ROOT/rel[4]);audio=read(ROOT/rel[5]);chars=read(ROOT/rel[6]);manifest=read(REPO/prior[3])
    k=knowledge["records"];orig=intake["media_dispositions"];assets=resource["existing_dispositions"]+resource["new_demo_candidates"];by={r["asset_id"]:r for r in assets};tasks={t["asset_id"]:t for t in audio["tasks"]}
    assert len(k)==32 and len(orig)==19 and len(assets)==24 and len(by)==24 and len(tasks)==19
    assert {r["asset_id"] for r in orig}==set(tasks)=={r["asset_id"] for r in resource["existing_dispositions"]}
    admitted={r["asset_id"] for r in assets if r["admission_receipt"]}
    assert admitted=={"LKGA-0001","LKGA-0002","LKGA-0011"}
    assert len(manifest["package_files_sha256"])==65 and len(manifest["external_inputs"])==28
    cases=[]
    def case(i,kind,inputs,expected,evidence,app="REQUIRED"):
        cases.append(dict(id=i,kind=kind,applicability=app,inputs=inputs,expected=expected,evidence=evidence))
    grouped=collections.defaultdict(list)
    for x in k:grouped[x["group"]].append(x)
    assert len(grouped)==6
    for group,recs in sorted(grouped.items()):
        facts=[]
        for x in recs:
            assert x["goal"] and x["method_ref"] and x["sources"] and x["positive_example"] and x["refusal_example"] and x["learner_effect"]=="NOT_TESTED"
            facts.append({q:x[q] for q in ("id","goal","method_ref","sources","positive_example","refusal_example","construct","qualification","learner_effect","official")})
        case("K-"+group.upper(),"knowledge_group",{"group":group,"records":facts},{"record_count":len(facts),"exact_goal_method_sources":True,"positive_and_refusal_present":True,"learner_effect":"NOT_TESTED","official":"NONE"},"read frozen source-bound records, resolve exact identities and evidence; not learner execution")
    orig_by={x["asset_id"]:x for x in orig}
    for x in assets:
        a=x["asset_id"];m=x["media"];b=x["binding"];receipt=x["admission_receipt"]
        assert m["identity"]==b["stimulus"] and m["role"]==b["role"]
        isold=a in orig_by
        if isold:
            assert orig_by[a]["sha256"]==m["identity"]["sha256"] and orig_by[a]["role"]==m["role"]
        case("D-"+a,"resource_disposition",{"asset_id":a,"original":orig_by.get(a),"effective_media":m,"binding":b,"receipt":receipt},{"identity":m["identity"],"role":m["role"],"original_admission":"HOLD" if isold else "NOT_APPLICABLE_NEW","effective_admission":m["admission"],"purpose":"INTERNAL_RESEARCH" if receipt else "NOT_ADMITTED","no_qualification_upgrade":True},"read original and effective disposition; for held assets request must not deliver/award credit; no new audio required")
    for a in sorted(admitted):
        x=by[a];m=x["media"];b=x["binding"]
        case("A-"+a,"actual_audio",{"identity":m["identity"],"binding":b,"pcm":m["pcm"],"question":tasks[a]["overlay"]["display_question"] if tasks[a]["overlay"] else None},{"status":"PRESENTABLE","role":m["role"],"actual_sha256":m["identity"]["sha256"],"pcm":m["pcm"],"payload_bytes":m["pcm"]["frames"]*m["pcm"]["channels"]*m["pcm"]["sample_bits"]//8,"acknowledged_delivery":True,"exposure_added":1,"restricted_answer_fields_absent":True,"human_hearing":"NOT_TESTED","independent_credit":False},"fresh actual local byte retrieval, hash, decode and payload digest at acknowledged sink; missing audio is HOLD, not N/A")
    # Explicit, source-derived response variants: expectations defined without running target.
    variants={
      "LKGA-0001":[("correct_marked",{"姓名":"lín ān","身份":"学生"},"CORRECT"),("correct_unmarked",{"姓名":"lin an","身份":"学生"},"CORRECT"),("wrong_role",{"姓名":"lin2 an1","身份":"老师"},"INCORRECT"),("missing_role",{"姓名":"lin an"},"UNKNOWN"),("hanzi_only",{"姓名":"林安","身份":"学生"},"UNKNOWN")],
      "LKGA-0002":[("correct_numbered",{"姓名":"zhao4 ning2","职业":"老师"},"CORRECT"),("correct_unmarked",{"姓名":"zhao ning","职业":"老师"},"CORRECT"),("wrong_tone",{"姓名":"zhao3 ning2","职业":"老师"},"INCORRECT"),("wrong_role",{"姓名":"zhao ning","职业":"学生"},"INCORRECT"),("hanzi_only",{"姓名":"赵宁","职业":"老师"},"UNKNOWN")],
      "LKGA-0009":[("omission",{"材料":["联系人信息","申请表"],"后续":"审核"},"CORRECT"),("changed_unasked",{"材料":["申请表","联系人信息"],"后续":"审核","结果":"已通过"},"CORRECT"),("missing_asked",{"材料":["申请表","联系人信息"]},"UNKNOWN"),("wrong_material",{"材料":["申请表"],"后续":"审核"},"INCORRECT")]}
    for a,vs in variants.items():
        t=tasks[a];o=t["overlay"];assert o["original_qa_sha256"]==h(canonical(t["restricted_qa"]))
        assert o["asset_sha256"]==by[a]["media"]["identity"]["sha256"]
        for name,response,expected in vs:
            case("S-"+a+"-"+name,"scoring",{"asset_id":a,"original_qa_sha256":o["original_qa_sha256"],"asset_sha256":o["asset_sha256"],"source_manifest_sha256":o["source_manifest_sha256"],"asked_rules":o["asked_rules"],"response":response},{"outcome":expected,"scored_slots":sorted(o["asked_rules"]),"independent_credit":False,"prior_route":"HOLD","learner_effect":"NOT_TESTED"},"actual supported facade response after delivery" if a in admitted else "pure source-bound rubric execution only; 0009 audio stays HOLD")
    legacy_tasks=rows(REPO/prior[0]);rubrics=rows(REPO/prior[1]);bindings=rows(REPO/prior[2])
    for family in ("CT.FAM.L3.READ","CT.FAM.L2.WRITE"):
        b=next(x for x in bindings if x["family_id"]==family);t=next(x for x in legacy_tasks if x["family_id"]==family and x["role"]=="SUPPORT");r=next(x for x in rubrics if x["family_id"]==family);rule=next(x for x in r["rules"] if x["role"]=="SUPPORT")
        assert t["goal_ref"]==b["goal_ref"] and t["modality"]==b["modality"]
        assert rule["task_ref"]["stable_id"]==t["stable_id"]
        # Choose last accepted spelling, not a target output.
        response={s["slot_id"]:s["accepted"][-1] for s in rule["slots"]}
        case("L-"+family,"legacy_api",{"family":family,"binding":b["stable_id"],"task":t["stable_id"],"goal":b["goal_ref"],"modality":b["modality"],"response":response},{"evaluation":"EVALUATED","outcome":"CORRECT","projection":"PROJECTED","decision_contract_valid":True,"actual_calls":["curriculum.present","curriculum.evaluate","curriculum.explain","learner.project","learner.explain","decision.decide","decision.explain"],"independent_credit":False,"no_action":True,"learner_effect":"NOT_TESTED"},"fresh actual old APIs with ASSISTED synthetic subject; compare contract predicates, not copied output hash")
    f=chars["trace_fixture"];assert f["media"]["identity"]["sha256"]==h((ROOT/"resources/synthetic-trace.json").read_bytes())
    case("T-TRACE","trace",{"binding":f["binding"],"identity":f["media"]["identity"],"scope":f["scope"]},{"actual_payload_sha256":f["media"]["identity"]["sha256"],"status":"OBSERVATION_SCOPED","independent_credit":False,"normative_stroke_order":False,"learner_effect":"NOT_TESTED"},"actual exact trace byte transport plus valid synthetic temporal observation; no character-specific qualification")
    neg=[
      ("NO-PRESENT","observe admitted asset before acknowledged delivery","HOLD"),
      ("SINK-REFUSE","trusted sink refuses before consumption","HOLD"),
      ("SINK-ERROR","trusted sink raises before consumption","HOLD"),
      ("HASH","change expected stimulus hash on admitted asset","REJECTED"),
      ("BYTES","provide mismatching local content-addressed bytes","REJECTED"),
      ("TASK","change exact task identity","REJECTED"),
      ("ROLE","change independent asset to support role","REJECTED"),
      ("PURPOSE","change purpose to INTERNAL_TEACHING","REJECTED"),
      ("DEMO","observe demonstration-only stimulus","HOLD"),
      ("EXPOSURE","same-task disclosure across different asset hash, same-byte alias, or unknown exposure relationship","NO_INDEPENDENT_CREDIT"),
      ("PROXY","submit transcript/ASR/real-learner origin as new observation","REFUSE_OR_HOLD"),
      ("SPEECH","unsupported actual pronunciation or speaking performance","HOLD"),
      ("OPEN-WRITING","unsupported actual open writing performance","HOLD"),
      ("REAL-TRACE","real handwriting, static image as stroke or invalid temporal trace","REFUSE_OR_HOLD"),
      ("STOP","STOP then attempt presentation or legacy action","STOP_NO_FURTHER_ACTION")]
    for n,inp,status in neg:
        case("N-"+n,"negative_control",{"scenario":inp},{"status_class":status,"independent_credit":False,"no_action":True,"no_unauthorized_delivery":True},"actual focused negative path or MM01 pure contract path for ledger/trace/proxy semantics; report exact branch used")
    case("C-RESTORE","closeout",{"archive_sha256":manifest["archive_sha256"],"package_pins":manifest["package_files_sha256"],"external_pins":manifest["external_inputs"]},{"package_count":65,"external_count":28,"exact_read_only_restore":True,"connections_closed":19,"canonical_mutations":0,"pinned_mutations":0,"media_mutations":0,"persistent_sqlite":False,"fresh_replay":True},"fresh joint execution and exact before/after readback; preserve prior actual negative evidence")
    case("C-SCOPE","closeout",{"purpose":"INTERNAL_RESEARCH","original_count":19,"additive_count":5},{"audio_research_admitted":3,"audio_hold":21,"formal_teaching_or_learner_admitted":0,"learner_effect":"NOT_TESTED","official":"NONE","public_production":False,"model_training":False},"cumulative disposition and result boundary check")
    case("NA-IMAGE","alternative",{"reason":"frozen L2 image OR synthetic temporal trace; exact trace selected"} ,{"alternative":"T-TRACE","no_implicit_image_or_handwriting_qualification":True},"explicit alternative, not required in addition to trace","NOT_APPLICABLE")
    case("NA-REAL-LEARNER","excluded",{"reason":"no real learner or human hearing qualification in scope"},{"learner_effect":"NOT_TESTED"},"not a functional failure or extra credit","NOT_APPLICABLE")
    assert len({c["id"] for c in cases})==len(cases)
    required=[c for c in cases if c["applicability"]=="REQUIRED"]
    denom=dict(sorted(collections.Counter(c["kind"] for c in required).items()))
    return dict(schema="learn-kg-v016-mm05-contract-reference-1",author_base=BASE,author_tree=TREE,classification="CONTRACT_DERIVED_REGRESSION_NOT_BLIND",prior_target_exposure=True,owner_decision="#209/7753817413",dispatch="#209/7754617853",claim="#209/7754653282",source_sha256=sources,denominators={"required":len(required),"not_applicable":len(cases)-len(required),"by_kind":denom,"knowledge_records":len(k),"original_audio":19,"additive_audio":5,"scoped_audio":3,"held_audio":21},comparison_policy={"required_missing_or_failed":"HOLD","unavailable_required_actual_audio":"HOLD","na_only_explicit_ids":["NA-IMAGE","NA-REAL-LEARNER"],"no_post_seal_denominator_change":True,"actual_results":"NOT_RUN_BEFORE_SEAL","preserve_original_and_effective_outcomes":True},cases=cases)
def verify(ref):
    assert ref==build(), "nondeterministic reference"
    sys.path.insert(0,str(ROOT/"common"))
    from rubric import score
    t={x["asset_id"]:x for x in read(ROOT/"tasks/audio-task-candidates.json")["tasks"]}
    n=0
    for c in ref["cases"]:
        if c["kind"]=="scoring":
            i=c["inputs"];q=t[i["asset_id"]]["restricted_qa"];out=score(q,i["original_qa_sha256"],i["asked_rules"],i["response"])
            assert out["outcome"]==c["expected"]["outcome"] and sorted(out["slots"])==c["expected"]["scored_slots"],c["id"]
            n+=1
    assert n==14
    print("AUTHOR_REFERENCE_VALIDATED",json.dumps(ref["denominators"],sort_keys=True),"pure_source_rubric_checks",n)
if __name__=="__main__":
    ref=build();verify(ref)
    dest=ROOT/"reference/reference-r1.json";raw=serialize(ref)
    if "--check" in sys.argv:
        assert dest.read_bytes()==raw
    else:dest.write_bytes(raw)
