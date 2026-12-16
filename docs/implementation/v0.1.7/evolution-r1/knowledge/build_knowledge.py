"""Build EV02 from actual pinned source bytes. No adoption or runtime side effects."""
from pathlib import Path
import sys, subprocess, json, hashlib, base64, gzip
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"contract"))
from evolution_contract import (SCOPE, INVARIANTS, event_identity, validate_event,
    append_event, validate_experience, validate_proposal, digest, strict_json, require, ContractError)
REPO="kaicreator-mm/learn-kg"
PARENT="cfe9571e72695c6af4e74c8346ae22a1c1d311f7"
PRIOR="docs/implementation/v0.1.6/multimodal-r1/"
SOURCES=[
(209,7758122437,"27913405441110918f713c33d39163290469528abee5677b0d58a739cf1fe6de","manifest commit-vs-tree identity defects","原清单把 commit SHA 当作 tree SHA，已修复。","精确对象类型核验","校验 commit 对象的 tree 字段，不以提交号替代。","OBSERVED"),
(183,7756726643,"82b8f0651380445e5017b27b584c1c87cddc3b8a136424a971709fe192657f42","20 missing historical dependency files","恢复清单缺传递历史依赖，实际补20项；早期超时保留报告身份。","传递依赖闭包","从实际冻结来源推导全量恢复 pin。","OBSERVED"),
(183,7754874224,"10934daee1f3aac0421dcbc4dee3398d2293c21b9df9f123f0aaed95fa9ef311","57 NOT_RUN","静态10 PASS/57 NOT_RUN；SSH 中断未证明运行通过。","静态与真实运行分层","缺真实见证不计 PASS。","OBSERVED"),
(209,7758222351,"6530da874b36794253d2d9d0452627ff0cd3fa40d57f379c1eb53f540ecc1955","67_PASS_2_NA","历史累计核定67 PASS/2 NA，实际工程限定。","固定分母与原始收据","保留 exact tested tree 和封存参考。","OBSERVED"),
(183,7758635706,"ae92ebd3423203ae72cb2341b5a54107b07fa444b727ab18914a966f3ba20947","exceeded maximum nested call count","历史批次中断，未持久化结果不推定。","有限批量恢复","按原始指针分批，未落盘结果仍 UNKNOWN。","OBSERVED"),
(202,7758597424,"adf6f5bb2808a8e6a743cf7adf8d4df6ef9f70b4b7d44d9173e0e3cc71831cac","v0.1.6-internal-research","精确内部 tag 已冻结，main 未修改。","可恢复版本","使用不可变提交和明确范围。","OBSERVED")]
def sha(b): return hashlib.sha256(b).hexdigest()
def git(*args): return subprocess.check_output(["git",*args])
def gh(path): return strict_json(subprocess.check_output(["gh","api",path]))
def source_git(path,blob):
    full=PRIOR+path
    require(git("rev-parse",PARENT+":"+full).decode().strip()==blob,"source blob mismatch")
    raw=git("cat-file","blob",blob)
    return strict_json(raw),raw,dict(kind="GIT",repository=REPO,commit=PARENT,path=full,blob=blob)
def event(src, raw, source_event, fact, expected, outcome="OBSERVED", evidence_class="SECONDARY_REPORT"):
    row=dict(event_id=event_identity(src,source_event),source=src,source_event=source_event,
        evidence_sha256=sha(raw),evidence_class=evidence_class,raw_status="AVAILABLE",
        observed_fact=fact,expected=expected,outcome=outcome,cause="UNKNOWN",scope=SCOPE,learner_effect="NOT_TESTED")
    return validate_event(row)
def build():
    events=[]; experiences=[]
    for issue,c,h,marker,fact,lesson,action,outcome in SOURCES:
        x=gh(f"repos/{REPO}/issues/comments/{c}")
        require(x["id"]==c and x["issue_url"].endswith("/"+str(issue)),"comment locator")
        raw=x["body"].encode("utf-8")
        require(sha(raw)==h and marker in x["body"],"source drift or missing claim")
        e=event(dict(kind="ISSUE_COMMENT",repository=REPO,issue=issue,comment=c),raw,"historical-feedback",fact,"原始事实、范围和负结果可追溯",outcome)
        events=append_event(events,e)
        experiences.append(validate_experience(dict(experience_id="EXP-"+str(c),event_ids=[e["event_id"]],lesson=lesson,action=action,applicability="HSK 工程建设与版本恢复",limitation="二手历史回执不证明原始作业结果或真实学习效果",status="CANDIDATE"),events))
    knowledge,_,_=source_git("knowledge/skill-knowledge.json","9414b981f0b74e78620796520426a855bc0feaae")
    tasks,_,_=source_git("tasks/audio-task-candidates.json","474837fb9d21d7be8e1cc7c2d9b431e737ca2d2b")
    media,_,_=source_git("resources/g05-resource-delta.json","82e790a1e22ec6a430aef411b9761172397eaeb2")
    summary,raw,src=source_git("release/joint-comparison-summary-r1.json","86e245b4034c8ecd79bd56a12bef0bd5e85d6459")
    # Find the actual raw encoded report by its pinned digest, not a guessed field.
    def strings(v):
        if isinstance(v,str): yield v
        elif isinstance(v,dict):
            for x in v.values(): yield from strings(x)
        elif isinstance(v,list):
            for x in v: yield from strings(x)
    recovered=[]
    for value in strings(summary):
        if len(value)<1000: continue
        try:
            packed=base64.b64decode(value,validate=True)
            report=gzip.decompress(packed)
        except (ValueError,OSError,EOFError): continue
        if sha(report)==summary["raw_report_sha256"]: recovered.append(report)
    require(len(recovered)==1,"exact raw actual receipt absent")
    report=strict_json(recovered[0])
    require(summary["raw_report_sha256"]=="14308525ff20d4301a7cca5636f3dc67115fc2194a72abf35c374ff16c633a44" and report["counts"]=={"PASS":67,"N_A":2} and report["result"]=="PASS" and report["static_only"] is False,"actual receipt result")
    e=event(src,raw,"verified-actual-comparison","实际原始收据解压、哈希、67 PASS/2 NA 与非静态结果均匹配。","原始工程收据及精确资产绑定可复核","PASS","ENGINEERING_OBSERVED")
    events=append_event(events,e)
    old=next(x for x in knowledge["records"] if x["id"]=="MM02.LISTENING.L1")
    by_task={x["asset_id"]:x for x in tasks["tasks"]}
    by_media={x["asset_id"]:x for x in media["existing_dispositions"]}
    require(len(knowledge["records"])==32 and len(by_task)==19 and len(by_media)==19 and media["hold"]==21 and media["internal_research_transport_admitted"]==3,"inventory drift")
    def exact_role(a,role):
        m=by_media[a]; t=by_task[a]; b=m["binding"]; receipt=m["admission_receipt"]
        require(b==t["binding"] and b["goal"]==old["goal"] and b["target"]["source_ref"]==old["positive_case_ref"],"task goal/case mismatch")
        require(b["construct"]=="LISTENING" and b["role"]==role and b["purpose"]=="INTERNAL_RESEARCH","construct/role/purpose mismatch")
        require(m["scope_decision"]=="ADMITTED_INTERNAL_RESEARCH_TRANSPORT_ONLY" and m["media"]["admission"]=="ADMITTED_SCOPED" and receipt["decision"]=="ADMITTED_SCOPED" and receipt["identity"]==m["media"]["identity"] and receipt["role"]==role and receipt["goal"]==b["goal"] and receipt["target"]==b["target"] and receipt["purpose"]==b["purpose"] and receipt["media_sha256"]==digest(m["media"]),"actual admission receipt mismatch")
        return dict(asset_id=a,sha256=m["media"]["identity"]["sha256"],role=role,receipt_sha256=digest(receipt))
    roles={"SUPPORT":exact_role("LKGA-0001","SUPPORT"),"INDEPENDENT":exact_role("LKGA-0002","INDEPENDENT")}
    witnesses={}
    for role,row in roles.items():
        asset=row["asset_id"]
        case=report["cases"]["A-"+asset]; ev=case["evidence"]
        require(case["kind"]=="actual_audio" and case["status"]=="PASS" and ev["actual_status"]=="PRESENTABLE" and ev["role"]==role and ev["source_sha256"]==row["sha256"] and ev["human_hearing"]=="NOT_TESTED","actual transport witness mismatch")
        require(type(ev["payload_bytes"]) is int and ev["payload_bytes"]>0 and len(ev["payload_sha256"])==64,"missing transport evidence")
        witnesses[asset]=ev
    rejected=[]
    for asset,role in [("LKGA-0003","SUPPORT"),("LKGA-0011","SUPPORT")]:
        try: exact_role(asset,role)
        except ContractError as err: rejected.append(dict(asset_id=asset,role=role,status="REJECTED",reason=str(err)))
        else: raise ContractError("unexpected alternative accepted")
    require(by_media["LKGA-0003"]["scope_decision"]=="HOLD_NOT_TARGETED" and by_media["LKGA-0011"]["binding"]["goal"]==old["goal"] and by_media["LKGA-0011"]["binding"]["role"]=="DEMONSTRATION_ONLY","negative evidence drift")
    cap=dict(scope=SCOPE,construct="LISTENING",goal=old["goal"],case=old["positive_case_ref"],roles=roles,learner_effect="NOT_TESTED",independent_credit=False)
    proposal=dict(proposal_id="EV-L1-ROUTE",operation="ADD_EFFECTIVE_CAPABILITY",parent=PARENT,record_id=old["id"],old_record_sha256=digest(old),old_availability=old["availability"],effective_capability=cap,evidence_event_ids=[e["event_id"]],expected_effect="研究路由由历史知识 HOLD 变为调用已有实际 MM04 支架/独立音频运输；原始知识和资格不变。",invariants=list(INVARIANTS),migration="ADD_OVERLAY_ONLY",rollback="RESOLVE_EXACT_PARENT",scope=SCOPE)
    proposal=validate_proposal(proposal,parent=PARENT,old_record=old,events=events)
    bad=dict(proposal); bad["effective_capability"]={**cap,"independent_credit":True}
    try: validate_proposal(bad,parent=PARENT,old_record=old,events=events)
    except ContractError as err: rejected.append(dict(asset_id=None,status="REJECTED",reason=str(err),operation="PROMOTE_LEARNER_CREDIT"))
    else: raise ContractError("credit promotion accepted")
    require(len(events)==7 and len(experiences)==6 and len(rejected)==3,"fixed EV02 source inventory")
    return dict(schema="learn-kg-v017-ev02-knowledge-r1",parent=PARENT,events=events,experiences=experiences,proposal=proposal,rejected_alternatives=rejected,actual_prior_report_sha256=sha(recovered[0]),actual_transport_witnesses=witnesses,old_record_sha256=digest(old),current_candidate_status="PROPOSED_NOT_ADOPTED",runtime="NOT_RUN",learner_effect="NOT_TESTED")
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(); p.add_argument("--output",type=Path,required=True); a=p.parse_args()
    # Caller chooses scratch output; this builder never overwrites a frozen input.
    require(not a.output.exists(),"output already exists")
    result=build()
    a.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(status="PASS_EV02_SOURCE_BOUND",events=len(result["events"]),experiences=len(result["experiences"]),rejected=len(result["rejected_alternatives"]),proposal=result["proposal"]["proposal_id"],sha256=sha(a.output.read_bytes()),runtime=result["runtime"]),sort_keys=True))
