"""Focused MM01 builder fixtures; not independent reference or actual learner/media."""
import copy,hashlib,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"common"))
import rubric
from modality_contract import gate,strict_json,valid,digest,presentation_fields
H="a"*64
G={"package_id":"chinese","version":"0.1.1-hsk-integrated-r5-batch032-candidate","owner":"H04","kind":"SourceMembership","stable_id":"H04.B13.MEMBERSHIP.TASK.L1.01"}
T={"source_ref":{"package_id":"teaching","version":"0.1.2-teaching-r1","owner":"TK04","kind":"ApplicationCase","stable_id":"TK.TK04.L1.listening.P"}}
RAW=b"MM01 synthetic transport fixture, not audio"
ID={"asset_id":"fixture:independent","sha256":hashlib.sha256(RAW).hexdigest()}
def fixture(construct="LISTENING",role="INDEPENDENT",response="TEXT",modality="AUDIO",operation="OBSERVE",target=None,prior=False):
    target=copy.deepcopy(target or T)
    q=dict(request_id="request-1",subject_id="synthetic-subject",session_id="fixture-session",target=target,goal=G,construct=construct,purpose="INTERNAL_RESEARCH",operation=operation,role=role,stimulus=ID if modality else None,response_modality=response,at_ms=10)
    b={k:q[k] for k in ("target","goal","construct","purpose","role","stimulus","response_modality")};b["prior_exact_eligible"]=prior
    m=None;a=None
    if modality:
        m=dict(identity=ID,target=target,goal=G,role=role,origin="ENGINEERING_FIXTURE",modality=modality,locator="fixture:local",pcm={"sample_rate":24000,"channels":1,"sample_bits":16,"frames":1} if modality=="AUDIO" else None,source_script_sha256=None,generation_result_sha256=None,content_evidence_sha256=H,observed_transcript_sha256=None,voice=[],provider="fixture",surface="fixture",model="UNKNOWN",provenance_sha256=H,availability="AVAILABLE",technical="PASS",content="PASS_SCOPED",phonetics="PASS_SCOPED" if modality=="AUDIO" else "NOT_APPLICABLE",rights="PASS_SCOPED",admission="ADMITTED_SCOPED")
        a={k:m[k] for k in ("identity","target","goal","role","provenance_sha256","content_evidence_sha256")};a.update(media_sha256=digest(m),purpose=q["purpose"],rights_evidence_sha256=H,decision="ADMITTED_SCOPED")
    payload={"text":"fixture response"}
    if response=="STROKE_TRACE":payload={"points":[{"x":0,"y":0,"t_ms":1,"stroke":0},{"x":1,"y":2,"t_ms":2,"stroke":0},{"x":2,"y":2,"t_ms":3,"stroke":1}]}
    if response in ("IMAGE","SPEECH_RECORDING"):payload={"media_sha256":H,"consent":False}
    o={k:q[k] for k in ("request_id","subject_id","session_id","target","goal","stimulus")};o.update(observation_id="obs-1",modality=response,origin="ENGINEERING_FIXTURE",at_ms=11,assistance="NONE",response_evidence_sha256=payload.get("media_sha256",digest(payload)),payload=payload)
    e=[dict(event_id="event-1",subject_id=q["subject_id"],session_id=q["session_id"],stimulus=ID,target=target,at_ms=8,role=role,kind="PRESENTED")] if modality else []
    return copy.deepcopy(q),copy.deepcopy(b),dict(media=copy.deepcopy(m),admission=copy.deepcopy(a),raw=RAW if modality else None,events=copy.deepcopy(e),observation=copy.deepcopy(o) if operation=="OBSERVE" else None)
def refresh(m,a):
    a["media_sha256"]=digest(m)
def result(f):return gate(f[0],f[1],**f[2])
class ContractTests(unittest.TestCase):
    def test_01_strict_json(self):
        for raw in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e999}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):strict_json(raw)
    def test_02_listening_fixture_no_credit(self):
        z=result(fixture());self.assertEqual(z["status"],"OBSERVATION_SCOPED");self.assertEqual(z["independence"],"UNKNOWN");self.assertFalse(z["independent_credit"]);self.assertEqual(z["prior_route"],"HOLD")
    def test_03_presentation_redacted(self):
        q,b,k=fixture(operation="PRESENT")
        g,p=presentation_fields(q,b,**k);self.assertEqual(g["status"],"PRESENTABLE");self.assertEqual(set(p),{"request_id","target","construct","role","stimulus"});self.assertNotIn("payload",p)
    def test_04_wrong_hash(self):
        f=fixture();f[2]["raw"]=b"drift";self.assertEqual(result(f)["status"],"REJECTED")
    def test_05_missing_bytes(self):
        f=fixture();f[2]["raw"]=None;self.assertEqual(result(f)["reason"],"MEDIA_UNAVAILABLE")
    def test_06_held_media(self):
        f=fixture();f[2]["media"]["rights"]="HOLD";self.assertEqual(result(f)["reason"],"MEDIA_RIGHTS_OR_ADMISSION_HOLD")
    def test_07_content_candidate_not_admitted(self):
        f=fixture();f[2]["media"]["content"]="PASS_CANDIDATE";self.assertEqual(result(f)["reason"],"MEDIA_SUITABILITY_HOLD")
    def test_08_missing_receipt(self):
        f=fixture();f[2]["admission"]=None;self.assertEqual(result(f)["reason"],"ADMISSION_RECEIPT_MISSING")
    def test_09_receipt_scope_drift(self):
        f=fixture();f[2]["admission"]["purpose"]="INTERNAL_TEACHING";self.assertEqual(result(f)["status"],"REJECTED")
    def test_10_role_drift(self):
        f=fixture();f[2]["media"]["role"]="SUPPORT";self.assertEqual(result(f)["status"],"REJECTED")
    def test_11_task_drift(self):
        f=fixture();f[0]["target"]["source_ref"]["stable_id"]="other";self.assertEqual(result(f)["status"],"REJECTED")
    def test_12_union_rejects_both(self):
        f=fixture();f[0]["target"]["sidecar"]={"commit":"a"*40,"path":"x","sha256":H,"row_id":"r"};self.assertEqual(result(f)["status"],"REJECTED")
    def test_13_sidecar_not_task(self):
        t={"sidecar":{"commit":"a"*40,"path":"coverage.json","sha256":H,"row_id":"L1:GRAMMAR"}}
        f=fixture(target=t);self.assertEqual(result(f)["status"],"REJECTED")
        g=fixture("GRAMMAR_SUPPORT","SUPPORT_ONLY","NONE","AUDIO","PRESENT",t);self.assertEqual(result(g)["status"],"PRESENTABLE")
    def test_14_path_traversal(self):
        t={"sidecar":{"commit":"a"*40,"path":"../secret","sha256":H,"row_id":"r"}}
        self.assertEqual(result(fixture("GRAMMAR_SUPPORT","SUPPORT_ONLY","NONE","AUDIO","PRESENT",t))["status"],"REJECTED")
    def test_15_exposure_missing(self):
        f=fixture();f[2]["events"]=None;self.assertEqual(result(f)["reason"],"EXPOSURE_UNKNOWN")
        f[2]["events"]=[];self.assertEqual(result(f)["reason"],"ACTUAL_PRESENTATION_REQUIRED")
    def test_16_duplicate_event(self):
        f=fixture();f[2]["events"]*=2;self.assertEqual(result(f)["status"],"REJECTED")
    def test_17_answer_leak_and_prior_same_bytes(self):
        f=fixture();e=copy.deepcopy(f[2]["events"][0]);e.update(event_id="leak",kind="TRANSCRIPT_REVEALED",role="SUPPORT",stimulus={"asset_id":"alias","sha256":ID["sha256"]});f[2]["events"].append(e);self.assertEqual(result(f)["independence"],"SUPPORTED")
    def test_18_other_support_does_not_taint_distinct_audio(self):
        f=fixture();e=copy.deepcopy(f[2]["events"][0]);e.update(event_id="support",role="SUPPORT",stimulus={"asset_id":"different","sha256":"b"*64});f[2]["events"].append(e);self.assertEqual(result(f)["independence"],"UNKNOWN")
    def test_19_repeat_presentation(self):
        f=fixture();e=copy.deepcopy(f[2]["events"][0]);e["event_id"]="repeat";f[2]["events"].append(e);self.assertEqual(result(f)["independence"],"SUPPORTED")
    def test_20_future_event(self):
        f=fixture();f[2]["events"][0]["at_ms"]=12;self.assertEqual(result(f)["status"],"REJECTED")
    def test_21_wrong_observation_identity(self):
        f=fixture();f[2]["observation"]["subject_id"]="different";self.assertEqual(result(f)["status"],"REJECTED")
    def test_22_response_hash_drift(self):
        f=fixture();f[2]["observation"]["payload"]["text"]="changed";self.assertEqual(result(f)["status"],"REJECTED")
    def test_23_unknown_response(self):
        f=fixture();f[2]["observation"]["payload"]=None;self.assertEqual(result(f)["outcome"],"UNKNOWN")
    def test_24_synthetic_tts_response(self):
        f=fixture();f[2]["observation"]["origin"]="AI_SYNTHETIC_ORIGINAL";self.assertEqual(result(f)["reason"],"PROXY_OR_SYNTHETIC_RESPONSE")
    def test_25_asr_not_speech(self):
        f=fixture("SPEAKING",response="ASR");self.assertEqual(result(f)["status"],"REJECTED")
    def test_26_real_speech_unqualified(self):
        f=fixture("SPEAKING",response="SPEECH_RECORDING");f[2]["observation"]["origin"]="LEARNER_RECORDING";f[2]["observation"]["payload"]["consent"]=True;self.assertEqual(result(f)["reason"],"SCORER_NOT_QUALIFIED")
    def test_27_demo_no_assessment(self):
        f=fixture("SPEAKING","DEMONSTRATION_ONLY","NONE",operation="PRESENT");self.assertEqual(result(f)["status"],"PRESENTABLE")
        f=fixture("SPEAKING","DEMONSTRATION_ONLY","NONE");self.assertEqual(result(f)["reason"],"NO_ASSESSMENT_ROLE")
    def test_28_reading_keyboard_prior(self):
        for construct,response in [("READING","TEXT"),("CONTROLLED_WRITING","KEYBOARD")]:
            f=fixture(construct,response=response,modality=None,prior=True)
            self.assertEqual(result(f)["prior_route"],"HOLD")
            f[2]["observation"]["origin"]="LEARNER_RESPONSE";self.assertEqual(result(f)["prior_route"],"EXACT_PRIOR_CANDIDATE")
            self.assertFalse(result(f)["independent_credit"])
    def test_29_readaloud_not_comprehension(self):
        self.assertEqual(result(fixture("READING",response="SPEECH_RECORDING",modality=None))["status"],"REJECTED")
    def test_30_open_writing_hold(self):
        self.assertEqual(result(fixture("OPEN_WRITING",response="KEYBOARD",modality=None))["reason"],"SCORER_NOT_QUALIFIED")
    def test_31_image_not_stroke(self):
        self.assertEqual(result(fixture("STROKE_ORDER",response="IMAGE",modality="IMAGE"))["status"],"REJECTED")
        self.assertEqual(result(fixture("CHARACTER_FORM",response="IMAGE",modality="IMAGE"))["reason"],"IMAGE_ASSESSMENT_UNQUALIFIED")
    def test_32_trace_fixture(self):
        f=fixture("STROKE_ORDER",response="STROKE_TRACE",modality="STROKE_TRACE");self.assertEqual(result(f)["status"],"OBSERVATION_SCOPED");self.assertFalse(result(f)["independent_credit"])
        f[2]["observation"]["origin"]="LEARNER_RESPONSE";self.assertEqual(result(f)["reason"],"REAL_HANDWRITING_UNQUALIFIED")
    def test_33_trace_invalid_order(self):
        f=fixture("STROKE_ORDER",response="STROKE_TRACE",modality="STROKE_TRACE");o=f[2]["observation"];o["payload"]["points"][1]["t_ms"]=0;o["response_evidence_sha256"]=digest(o["payload"]);self.assertEqual(result(f)["status"],"REJECTED")
    def test_34_nonfinite_trace(self):
        f=fixture("STROKE_ORDER",response="STROKE_TRACE",modality="STROKE_TRACE");f[2]["observation"]["payload"]["points"][0]["x"]=float("inf");self.assertEqual(result(f)["status"],"REJECTED")
    def test_35_stop_and_extra_key(self):
        f=fixture();f[0]["operation"]="STOP";self.assertEqual(result(f)["status"],"STOP")
        f[0]["untrusted_admit"]=True;self.assertEqual(result(f)["status"],"REJECTED")
    def test_36_phonetic_contrast(self):
        f=fixture("PHONETIC_CONTRAST");self.assertEqual(result(f)["status"],"OBSERVATION_SCOPED")
        f=fixture("PRONUNCIATION",response="SPEECH_RECORDING");self.assertEqual(result(f)["reason"],"SCORER_NOT_QUALIFIED")
    def test_37_fixture_research_only(self):
        f=fixture();f[0]["purpose"]=f[1]["purpose"]="INTERNAL_TEACHING";self.assertEqual(result(f)["reason"],"FIXTURE_RESEARCH_ONLY")
    def test_38_actual_19_holds_no_upgrade(self):
        rows=json.loads((ROOT/"intake/restore-disposition.json").read_text())["media_dispositions"];self.assertEqual(len(rows),19)
        for row in rows:
            f=fixture();q,b,k=f;q["stimulus"]=b["stimulus"]=k["media"]["identity"]={"asset_id":row["asset_id"],"sha256":row["sha256"]}
            q["role"]=b["role"]=k["media"]["role"]=row["role"]
            k["media"]["rights"]="HOLD";k["media"]["admission"]="HOLD";k["raw"]=None
            self.assertNotIn(result(f)["status"],("PRESENTABLE","OBSERVATION_SCOPED"))
    def test_39_missing_binding(self):
        q,b,k=fixture();self.assertEqual(gate(q,None,**k)["reason"],"TASK_BINDING_UNAVAILABLE")
    def test_40_unsupported_origin_and_unknown_ledger(self):
        f=fixture("READING",modality=None);f[2]["observation"]["origin"]="LEARNER_RESPONSE";f[2]["events"]=None;self.assertEqual(result(f)["independence"],"UNKNOWN")
class RubricTests(unittest.TestCase):
    # Source-derived original question/expected_answer pinned to actual original source,
    # only DEV examples here; MM03 owns actual resource-specific overlay.
    A={"question":"这个人叫什么？是什么身份？","expected_answer":{"姓名":"林安","身份":"学生"}}
    B={"question":"这个人叫什么？做什么工作？","expected_answer":{"姓名":"赵宁","职业":"老师"}}
    C={"question":"受理需要什么？受理后还有什么步骤？","expected_answer":{"材料":["申请表","联系人信息"],"后续":"审核","结果":"未确定"}}
    hashes=["7acbffcd402ffeca32eab65303c7dd0586f02603e1ed000efdd3080f153c8aeb","ab1a16666d9c7e421ac6e20239bbe4b58be233b58bb5290ddcc603fadaa18e0f","36f7b7be30305f1210df8344c0678e4cb10cd5c98bbee777dc21fd5e3119028f"]
    def test_41_original_hashes(self):
        self.assertEqual([rubric.digest(x) for x in (self.A,self.B,self.C)],self.hashes)
    def test_42_pinyin_name_and_role(self):
        for original,h,name,syllables,role,answer in [(self.A,self.hashes[0],"lin2 an1",["lín","ān"],"身份","学生"),(self.B,self.hashes[1],"zhào níng",["zhào","níng"],"职业","老师")]:
            rules={"姓名":{"kind":"PINYIN","syllables":syllables},role:{"kind":"EXACT"}}
            for v in (name," ".join(x[0] for x in map(rubric.syllable,syllables))):
                self.assertEqual(rubric.score(original,h,rules,{"姓名":v,role:answer})["outcome"],"CORRECT")
            self.assertEqual(rubric.score(original,h,rules,{"姓名":"wrong name",role:answer})["outcome"],"INCORRECT")
            self.assertEqual(rubric.score(original,h,rules,{"姓名":original["expected_answer"]["姓名"],role:answer})["outcome"],"UNKNOWN")
            self.assertEqual(rubric.score(original,h,rules,{"姓名":name,role:"wrong"})["outcome"],"INCORRECT")
            self.assertEqual(rubric.score(original,h,rules,{"姓名":name})["outcome"],"UNKNOWN")
    def test_43_explicit_wrong_tone(self):
        self.assertFalse(rubric.pinyin_matches("lin3 an1",["lín","ān"]))
        self.assertTrue(rubric.pinyin_matches("LÍN ĀN",["lín","ān"]))
    def test_44_unasked_result_never_scored(self):
        rules={"材料":{"kind":"UNORDERED"},"后续":{"kind":"EXACT"}}
        for extra in ({},{"结果":"未确定"},{"结果":"已通过"}):
            z=rubric.score(self.C,self.hashes[2],rules,{"材料":["联系人信息","申请表"],"后续":"审核",**extra})
            self.assertEqual(z,{"outcome":"CORRECT","slots":{"材料":"CORRECT","后续":"CORRECT"}})
        self.assertEqual(rubric.score(self.C,self.hashes[2],rules,{"材料":["申请表"],"后续":"审核"})["outcome"],"INCORRECT")
        self.assertEqual(rubric.score(self.C,self.hashes[2],rules,{"材料":["申请表","联系人信息"]})["outcome"],"UNKNOWN")
    def test_45_source_drift(self):
        with self.assertRaises(ValueError):rubric.score(self.A,"f"*64,{"姓名":{"kind":"EXACT"}},{"姓名":"林安"})
    def test_46_invalid_answer_format_unknown(self):
        self.assertEqual(rubric.score(self.A,self.hashes[0],{"姓名":{"kind":"PINYIN","syllables":["lín","ān"]}},{"姓名":42})["outcome"],"UNKNOWN")
        self.assertEqual(rubric.score(self.C,self.hashes[2],{"材料":{"kind":"UNORDERED"}},{"材料":"申请表"})["outcome"],"UNKNOWN")
class FocusedBoundaryTests(unittest.TestCase):
    def test_47_synthetic_provenance_hold(self):
        f=fixture();m=f[2]["media"];a=f[2]["admission"];m["origin"]="AI_SYNTHETIC_ORIGINAL";refresh(m,a)
        self.assertEqual(result(f)["reason"],"MEDIA_PROVENANCE_HOLD")
    def test_48_admission_digest_drift(self):
        f=fixture();f[2]["media"]["locator"]="fixture:changed";self.assertEqual(result(f)["status"],"REJECTED")
    def test_49_explicit_support_and_new_asset(self):
        # Synthetic engineering test with no real learner or actual audio; use
        # role/exposure controls only to exercise non-credit contract statuses.
        f=fixture();f[2]["observation"]["assistance"]="SUPPORT"
        self.assertEqual(result(f)["independence"],"SUPPORTED")
        self.assertFalse(result(f)["independent_credit"])
    def test_50_untrusted_request_rights(self):
        f=fixture();f[0]["rights"]="PASS_SCOPED";self.assertEqual(result(f)["status"],"REJECTED")
    def test_51_observation_origin_recording_mismatch(self):
        f=fixture("READING",modality=None);f[2]["observation"]["origin"]="LEARNER_RECORDING";self.assertEqual(result(f)["status"],"REJECTED")
    def test_52_wrong_admission_binding(self):
        f=fixture();f[2]["admission"]["target"]["source_ref"]["stable_id"]="elsewhere";self.assertEqual(result(f)["status"],"REJECTED")
    def test_53_same_asset_conflicting_hash(self):
        f=fixture();e=copy.deepcopy(f[2]["events"][0]);e["event_id"]="changed";e["stimulus"]["sha256"]="b"*64;f[2]["events"].append(e);self.assertEqual(result(f)["status"],"REJECTED")
    def test_54_speech_consent(self):
        f=fixture("SPEAKING",response="SPEECH_RECORDING");f[2]["observation"]["origin"]="LEARNER_RECORDING"
        self.assertEqual(result(f)["reason"],"CONSENT_UNAVAILABLE")
    def test_55_invalid_present_ledger(self):
        f=fixture(operation="PRESENT");f[2]["events"]*=2;self.assertEqual(result(f)["status"],"REJECTED")
class ReviewDeltaTests(unittest.TestCase):
    # Synthetic wire fixtures only. Learner-labelled inputs here do not claim
    # real learner responses; nonfixture-labelled media bytes are not decoded audio.
    def candidate(self,construct="LISTENING",response="TEXT",modality="AUDIO",prior=False):
        f=fixture(construct,response=response,modality=modality,prior=prior)
        f[2]["observation"]["origin"]="LEARNER_RESPONSE"
        if f[2]["media"]:
            f[2]["media"]["origin"]="PROJECT_ORIGINAL"
            refresh(f[2]["media"],f[2]["admission"])
        return f
    def event(self,f,kind,target_same=True):
        q,b,k=f;t=copy.deepcopy(q["target"])
        if not target_same:t["source_ref"]["stable_id"]="unrelated-case"
        return dict(event_id="additional",subject_id=q["subject_id"],session_id=q["session_id"],stimulus={"asset_id":"support-other","sha256":"b"*64},target=t,at_ms=8,role="SUPPORT",kind=kind)
    def test_56_same_target_disclosure_distinct_audio(self):
        for kind in ("ANSWER_REVEALED","TRANSCRIPT_REVEALED","ASSISTED"):
            with self.subTest(kind=kind):
                f=self.candidate();f[2]["events"].append(self.event(f,kind))
                z=result(f);self.assertEqual(z["status"],"OBSERVATION_SCOPED");self.assertEqual(z["independence"],"SUPPORTED");self.assertEqual(z["prior_route"],"HOLD");self.assertFalse(z["independent_credit"])
    def test_57_unrelated_support_presentation_remains_candidate(self):
        for same in (True,False):
            f=self.candidate();f[2]["events"].append(self.event(f,"PRESENTED",same))
            z=result(f);self.assertEqual(z["independence"],"UNEXPOSED_CANDIDATE");self.assertFalse(z["independent_credit"])
    def test_58_nonmedia_disclosure_and_unresolved_relationship(self):
        for construct,response in (("READING","TEXT"),("CONTROLLED_WRITING","KEYBOARD")):
            for kind in ("ANSWER_REVEALED","TRANSCRIPT_REVEALED","ASSISTED"):
                for same in (True,False):
                    with self.subTest(construct=construct,kind=kind,same=same):
                        f=self.candidate(construct,response,None,True);f[2]["events"].append(self.event(f,kind,same))
                        z=result(f);self.assertEqual(z["status"],"OBSERVATION_SCOPED");self.assertEqual(z["independence"],"SUPPORTED" if same else "UNKNOWN");self.assertEqual(z["prior_route"],"HOLD");self.assertFalse(z["independent_credit"])
    def test_59_unknown_audio_relationship_not_novel(self):
        f=self.candidate();f[2]["events"].append(self.event(f,"ANSWER_REVEALED",False))
        self.assertEqual(result(f)["independence"],"UNKNOWN")
    def test_60_fixture_response_purpose_symmetric(self):
        for construct,modality in (("READING",None),("LISTENING","AUDIO")):
            f=self.candidate(construct,modality=modality)
            f[2]["observation"]["origin"]="ENGINEERING_FIXTURE"
            self.assertEqual(result(f)["status"],"OBSERVATION_SCOPED")
            f[0]["purpose"]=f[1]["purpose"]="INTERNAL_TEACHING"
            if f[2]["admission"]:f[2]["admission"]["purpose"]="INTERNAL_TEACHING"
            z=result(f);self.assertEqual(z["status"],"HOLD");self.assertEqual(z["reason"],"FIXTURE_RESEARCH_ONLY")
if __name__=="__main__":unittest.main(verbosity=2)
