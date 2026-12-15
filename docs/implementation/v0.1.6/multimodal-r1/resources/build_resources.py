"""Build bounded MM03 resource candidates. No external fetch or admission inference."""
import argparse,csv,hashlib,json,pathlib,sys,wave
P=pathlib.Path
HERE=P(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"validation"))
sys.path.insert(0,str(ROOT/"common"))
from modality_contract import valid
from rubric import digest
PINS={"generation_jobs.jsonl":"e0c0fb4ecfc0619c1fcb31739d3043ee463f0661171163eaf00b1b4e2b5bec81","results_all.jsonl":"a1c3c58ac09e3a54ca92dbd0749da2b70985bd1793933393acaea2e27debd8c2","audio_content_review_r1.jsonl":"8238b55cb3efee6cb8ea38020e6cf79840f87669bd7e648ab394967d9974bd91"}
INDEX_SHA="5b8873dd62dc59b5f594cd53d5ff15a964718af405c56f21b7cead813888fa4f"
QA_SHA="3b2f22c292c7429e3e8dd7c52e5ddff9050704aac715194a095550c73deb49ef"
VERSION="0.1.1-hsk-integrated-r5-batch032-candidate"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def put(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def rows(p):return list(csv.DictReader(p.open(encoding="utf-8"),delimiter="\t"))
def ref(package,version,owner,kind,id):return dict(package_id=package,version=version,owner=owner,kind=kind,stable_id=id)
def source_data():
    index=rows(HERE/"source-audio-index.tsv"); assert sha((HERE/"source-audio-index.tsv").read_bytes())==INDEX_SHA
    qa=read(ROOT/"tasks/original-listening-qa.json");assert digest(qa)==QA_SHA
    intake=rows(ROOT/"audio-intake.tsv");old=read(ROOT/"intake/restore-disposition.json")["media_dispositions"]
    assert len(index)==len(intake)==len(old)==19 and len(qa)==10
    assert [x["asset_id"] for x in index]==[x["asset_id"] for x in intake]==[x["asset_id"] for x in old]
    return index,qa,intake,old
def verify_original(source):
    """Optional full byte replay, using authorized local source directory only."""
    import io
    index,qa,intake,old=source_data()
    docs={}
    for f,h in PINS.items():
        raw=(source/f).read_bytes();assert sha(raw)==h,f
        docs[f]={x["job_id"]:x for x in map(json.loads,raw.splitlines())};assert len(docs[f])==19
    jobs,results,reviews=(docs[f] for f in PINS)
    for x,y in zip(index,intake):
        k=x["asset_id"];j,r,v=jobs[k],results[k],reviews[k]
        assert all(j[a]==r[a] for a in j if a!="status")
        assert r["sha256"]==v["sha256"]==y["sha256"]
        assert j["role"]==y["role"] and j["goal_ref"]["stable_id"]==y["goal_id"]
        assert (j.get("consumer_ref") or j.get("consumer_locator"))["stable_id" if "consumer_ref" in j else "id"]==y["consumer_id"]
        assert digest(j["script"])==x["script_sha256"] and digest(r)==x["result_record_sha256"] and digest(v["transcript_observed"])==x["observed_transcript_sha256"]
        assert ",".join(r["voice_ids"])==x["voice"] and v["content_recommendation"]==x["content_report"]
        if k in qa:assert qa[k]=={a:j[a] for a in ("question","expected_answer")}
        else:assert j["question"] is None and j["expected_answer"] is None
        raw=(source/r["actual_filename"]).read_bytes();assert sha(raw)==y["sha256"] and len(raw)==int(y["bytes"])
        with wave.open(io.BytesIO(raw)) as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,24000,int(x["frames"]))
            assert len(w.readframes(w.getnframes()))==int(x["frames"])*2
    return 19
def build():
    index,qa,intake,old=source_data()
    out=[];tasks=[]
    for x,y,z in zip(index,intake,old):
        assert all(y[k]==z[k] for k in ("asset_id","sha256","drive_id","role","goal_id","consumer_id"))
        assert x["content_report"]==z["content_report"]
        assert z["admission"]=="HOLD" and z["rights"]=="HOLD_PENDING_REVIEW"
        k=y["asset_id"];n=int(k[-4:]);role=y["role"]
        grammar=role=="SUPPORT_ONLY";demo=role=="DEMONSTRATION_ONLY"
        goal=ref("chinese",VERSION,"H04","Construction" if grammar else "SourceMembership",y["goal_id"])
        target={"sidecar":{"commit":"e2763d702cc71c3e6d93331d2744122ba3afef0d","path":"docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json","sha256":"d37d962d7cc7cb468a381a426f85561af967037448d8c11ae0605eff50c75e68","row_id":y["consumer_id"]}} if grammar else {"source_ref":ref("teaching","0.1.2-teaching-r1","TK04","ApplicationCase",y["consumer_id"])}
        m=dict(identity={"asset_id":k,"sha256":y["sha256"]},target=target,goal=goal,role=role,origin="AI_SYNTHETIC_ORIGINAL",modality="AUDIO",locator="drive:"+y["drive_id"],pcm={"sample_rate":24000,"channels":1,"sample_bits":16,"frames":int(x["frames"])},source_script_sha256=x["script_sha256"],generation_result_sha256=x["result_record_sha256"],content_evidence_sha256=PINS["audio_content_review_r1.jsonl"],observed_transcript_sha256=x["observed_transcript_sha256"],voice=x["voice"].split(","),provider="Google Gemini built-in TTS",surface="UNKNOWN",model="UNKNOWN",provenance_sha256=None,availability="AVAILABLE",technical="PASS",content=x["content_report"],phonetics="HOLD",rights="HOLD",admission="HOLD")
        valid("media",m)
        out.append({"media":m,"source_pins":PINS,"source_report":"GEMINI_REPORTED_DIRECT_AUDIO_NOT_INDEPENDENT_PROFESSIONAL","actual_bytes":int(y["bytes"]),"generation_date":"2026-12-13","purpose":"INTERNAL_RESEARCH","admission_receipt":None,"required":["generation_surface_account_applicable_terms","scoped_content_phonetic_suitability"],"original_disposition":z})
        construct="GRAMMAR_SUPPORT" if grammar else "SPEAKING" if demo else "LISTENING"
        binding=dict(target=target,goal=goal,construct=construct,stimulus=m["identity"],role=role,response_modality="NONE" if grammar or demo else "TEXT",purpose="INTERNAL_RESEARCH",prior_exact_eligible=False)
        valid("task_binding",binding)
        t={"asset_id":k,"binding":binding,"status":"HOLD_MEDIA_ELIGIBILITY","assessment":"NONE" if grammar or demo else "SOURCE_QUESTION_CANDIDATE","original_qa_sha256":digest(qa[k]) if k in qa else None,"restricted_qa":qa.get(k),"overlay":None}
        if n in (1,2,9):
            original=qa[k]
            if n in (1,2):
                field="身份" if n==1 else "职业";syllables=["lín","ān"] if n==1 else ["zhào","níng"]
                rules={"姓名":{"kind":"PINYIN","syllables":syllables},field:{"kind":"EXACT"}}
                question=original["question"]+"（姓名请用拼音分音节填写；声调可标注，不要求唯一汉字。）"
            else:
                rules={"材料":{"kind":"UNORDERED"},"后续":{"kind":"EXACT"}}
                question=original["question"]
            t["overlay"]={"version":"MM03-R1","asset_sha256":m["identity"]["sha256"],"source_manifest_sha256":PINS["generation_jobs.jsonl"],"original_qa_sha256":digest(original),"display_question":question,"asked_rules":rules,"excluded_unasked_slots":sorted(set(original["expected_answer"])-set(rules)),"qualification":"BUILDER_VERIFIED_RUBRIC_ONLY"}
            t["assessment"]="SOURCE_BOUND_SCOPED_RUBRIC"
        tasks.append(t)
    pairs=[]
    for a,b in zip(out[:10:2],out[1:10:2]):
        x,y=a["media"],b["media"];assert x["target"]==y["target"] and x["goal"]==y["goal"] and x["role"]=="SUPPORT" and y["role"]=="INDEPENDENT" and x["identity"]["sha256"]!=y["identity"]["sha256"]
        pairs.append({"support":x["identity"],"independent":y["identity"],"target":x["target"],"eligibility":"HOLD"})
    return {"schema":"learn-kg-v016-mm03-audio-candidates-1","source_pins":PINS,"source_index_sha256":INDEX_SHA,"source_qa_sha256":QA_SHA,"audio_count":19,"audio_admitted":0,"assets":out,"listening_pairs":pairs,"learner_effect":"NOT_TESTED"}, {"schema":"learn-kg-v016-mm03-audio-tasks-1","restricted":"DO_NOT_EXPOSE_ANSWERS_OR_TRANSCRIPTS","tasks":tasks,"audio_admitted":0,"learner_effect":"NOT_TESTED"}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--verify-original-root",type=P);a.add_argument("--output-root",type=P,default=ROOT);o=a.parse_args()
    if o.verify_original_root:print("ACTUAL_ORIGINALS_PASS",verify_original(o.verify_original_root))
    m,t=build();put(o.output_root/"resources/audio-candidates.json",m);put(o.output_root/"tasks/audio-task-candidates.json",t)
    print("MM03_CANDIDATE_BUILD",len(m["assets"]),len(m["listening_pairs"]),sum(x["overlay"] is not None for x in t["tasks"]),m["audio_admitted"])
