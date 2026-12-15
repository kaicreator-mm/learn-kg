"""G05 exact source-bound incremental disposition; no network, learner credit or model development."""
import copy,json,pathlib,sys
from build_resources import HERE,ROOT,read,put,ref,digest
from modality_contract import valid
PINS={"existing_rows":"956fef73695dbdb551bee32608e66549e3c5a85105d52bb474be0fed9e49d2af","new_rows":"b8094dac9a7f24a11f9a4fc861949186d813af05a6d80f97e6f6c5f3a9d0cc2c","targeted_audio":"83ff9a1a6f2b97fbf8735c510d2e9f31a9510aa3951753ef461154daa05d3f46"}
OFFERED={"LKGA-0001","LKGA-0002","LKGA-0011"}
def build():
    r=read(HERE/"g05-return-projection.json")
    assert all(digest(r[k])==h for k,h in PINS.items())
    prior=read(HERE/"audio-candidates.json");tasks=read(ROOT/"tasks/audio-task-candidates.json")
    assets={x["media"]["identity"]["asset_id"]:x for x in prior["assets"]}
    by_task={x["asset_id"]:x for x in tasks["tasks"]}
    evidence={x[0]:x for x in r["existing_rows"]};targeted={x["asset_id"]:x for x in r["targeted_audio"]}
    assert len(assets)==len(evidence)==19 and set(assets)==set(evidence) and set(targeted)==OFFERED
    policy={"kind":"CONTROLLER_SCOPE_LIMITED_INTERNAL_RESEARCH_USE_DECISION",
        "basis":"Owner directed generation for this private research project and continuation after G05 return; reported personal consumer Gemini built-in TTS, original scripts, stock synthetic voices, no evidence of copied audio or enterprise/API contract.",
        "official_sources":[{"url":"https://policies.google.com/terms?hl=en-US","effective":"2026-07-30","finding":"Google does not claim ownership of original generated content; users remain responsible for applicable law, third-party rights and service restrictions, including no model development using generated content."},{"url":"https://policies.google.com/terms/service-specific?hl=en","finding":"Gemini Apps lists Google ToS and Generative AI Prohibited Use Policy; Gemini Business is distinct."},{"url":"https://policies.google.com/terms/generative-ai?hl=en-US","finding":"Former standalone AI terms no longer generally apply since 2024-05-22; preserve original report citation and record correction."},{"url":"https://policies.google.com/terms/generative-ai/use-policy?hl=en-US","finding":"Applicable generative AI use restrictions retained."}],
        "checked_date":"2026-12-15","purpose":"INTERNAL_RESEARCH","allowed":"Private, noncommercial deterministic content retrieval/decode/presentation and bounded scripted task transport for the exact selected assets; no real learner administration.",
        "excluded":["PUBLIC_OR_COMMERCIAL_REDISTRIBUTION","MODEL_TRAINING_OR_DEVELOPMENT","REAL_LEARNER_OR_OFFICIAL_ASSESSMENT","GENERAL_PHONETIC_QUALIFICATION"],
        "limitations":"Source reports consumer surface/account category, not independently audited account contract; model/tier unknown, no evidence of distinct enterprise agreement; no claim of ownership, blanket license, legal opinion, human legal or native-speaker expert sign-off. Source HOLD and pending-human-review recommendation preserved; controller makes only the frozen L2 internal engineering scope decision, not public/production clearance. Revoke if contrary provenance/terms evidence appears.",
        "scope_authority":"Frozen L2 #202/7738563524 requires purpose-specific evidence, not an open redistribution license for private use; Owner current continue instruction and prior permission to generate original audio.",
        "content_basis":"G05 reports direct auditory suitability for these three, exact actual source bytes verified by controller, name-format corrections already implemented. No independently repeated acoustic or professional phonetic judgment.",
        "source_evidence_sha256":r["source_files"]["existing_audio_evidence.jsonl"]["sha256"]}
    disposition=[]
    for k,old in assets.items():
        m=copy.deepcopy(old["media"]);row=evidence[k];m["surface"]=r["surface_reported"];m["provenance_sha256"]=row[2]
        entry={"asset_id":k,"media":m,"binding":by_task[k]["binding"],"source_row_sha256":row[1],"source_provenance_sha256":row[2],"original_admission":old["media"]["admission"],"original_report_rights":"HOLD_PENDING_REVIEW","admission_receipt":None,"scope_decision":"HOLD_NOT_TARGETED"}
        if k in OFFERED:
            t=targeted[k]
            m.update(content="PASS_SCOPED",phonetics="PASS_SCOPED",rights="PASS_SCOPED",admission="ADMITTED_SCOPED",content_evidence_sha256=row[1],observed_transcript_sha256=t["transcript_sha256"])
            receipt={k1:m[k1] for k1 in ("identity","target","goal","role","provenance_sha256","content_evidence_sha256")}
            receipt.update(media_sha256=digest(m),purpose="INTERNAL_RESEARCH",rights_evidence_sha256=digest({"policy":policy,"asset_id":k,"source":row[1],"provenance":row[2],"role":m["role"]}),decision="ADMITTED_SCOPED")
            valid("admission",receipt)
            entry.update(admission_receipt=receipt,scope_decision="ADMITTED_INTERNAL_RESEARCH_TRANSPORT_ONLY",source_suitability=t["reported_suitability"])
        valid("media",m);valid("task_binding",entry["binding"]);disposition.append(entry)
    plan=read(HERE/"g05-generation-plan.json");jobs={x["job_id"]:x for x in plan["jobs"]}
    knowledge={x["id"]:x for x in read(ROOT/"knowledge/skill-knowledge.json")["records"]}
    new=[]
    assert set(jobs)=={x["asset_id"] for x in r["new_rows"]}
    for x in r["new_rows"]:
        k=x["asset_id"];j=jobs[k];know=knowledge[j["knowledge_id"]]
        assert j["knowledge_record_sha256"]==digest(know) and x["script"]==j["script"] and digest(x["script"])==x["script_sha256"]==x["transcript_sha256"]
        assert x["bytes"]==44+2*x["frames"] and x["clipped"]==0
        target={"source_ref":ref("multimodal","0.1.6-multimodal-r1","MM03","TaskSpec",k+".DEMO")}
        m=dict(identity={"asset_id":k,"sha256":x["sha256"]},target=target,goal=j["goal_ref"],role="DEMONSTRATION_ONLY",origin="AI_SYNTHETIC_ORIGINAL",modality="AUDIO",locator="drive:"+x["drive_id"],pcm={"sample_rate":24000,"channels":1,"sample_bits":16,"frames":x["frames"]},source_script_sha256=x["script_sha256"],generation_result_sha256=x["result_sha256"],content_evidence_sha256=r["source_files"]["generation_results.jsonl"]["sha256"],observed_transcript_sha256=x["transcript_sha256"],voice=x["voice"],provider="Google Gemini built-in TTS",surface=r["surface_reported"],model="UNKNOWN",provenance_sha256=x["provenance_sha256"],availability="AVAILABLE",technical="PASS",content="PASS_CANDIDATE",phonetics="HOLD",rights="HOLD",admission="HOLD")
        b={q:m[q] for q in ("target","goal","role")};b.update(construct=know["construct"],stimulus=m["identity"],response_modality="NONE",purpose="INTERNAL_RESEARCH",prior_exact_eligible=False)
        valid("media",m);valid("task_binding",b)
        new.append({"asset_id":k,"authored_task":{"ref":target["source_ref"],"origin":"PROJECT_AUTHORED_DEMONSTRATION_CANDIDATE","knowledge_id":j["knowledge_id"],"knowledge_sha256":j["knowledge_record_sha256"],"assessment":"NONE","qualification":"NONE"},"media":m,"binding":b,"admission_receipt":None,"scope_decision":"HOLD_SPECIALIZED_PHONETIC_SUITABILITY","original_generation_rights":"HOLD_PENDING_REVIEW"})
    assert sum(x["admission_receipt"] is not None for x in disposition)==3
    return {"schema":"learn-kg-v016-mm03-g05-delta-1","policy":policy,"original_count":19,"new_count":5,"total_count":24,"internal_research_transport_admitted":3,"hold":21,"formal_teaching_or_learner_admitted":0,"existing_dispositions":disposition,"new_demo_candidates":new,"new_generation_attempts":6,"new_superseded_attempts":1,"learner_effect":"NOT_TESTED"}
if __name__=="__main__":
    out=build();put(HERE/"g05-resource-delta.json",out);print("G05_DELTA",out["total_count"],out["internal_research_transport_admitted"],out["hold"])
