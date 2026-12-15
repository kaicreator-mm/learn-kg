"""Actual source joins and bounded scoring/transport tests. No learner effects."""
import argparse,copy,hashlib,json,pathlib,sys,unittest,zipfile
from build_resources import build,read,HERE,ROOT,verify_original
from modality_contract import gate,valid,digest,presentation_fields
from rubric import score
M,T=build()
ASSETS={x["media"]["identity"]["asset_id"]:x for x in M["assets"]}
TASKS={x["asset_id"]:x for x in T["tasks"]}
C=read(ROOT/"tasks/character-resource-candidates.json")
QA=read(ROOT/"tasks/original-listening-qa.json")
def request(b,op="PRESENT"):
    q={k:v for k,v in b.items() if k!="prior_exact_eligible"}
    q.update(request_id="mm03-engineering-request",subject_id="fixture-only",session_id="fixture-only",operation=op,at_ms=10)
    return q
class Checks(unittest.TestCase):
    def test_01_exact_rebuild(self):
        self.assertEqual(M,read(HERE/"audio-candidates.json"));self.assertEqual(T,read(ROOT/"tasks/audio-task-candidates.json"))
    def test_02_original19_and_no_audio_admission(self):
        self.assertEqual(len(ASSETS),19);self.assertEqual(len(TASKS),19)
        for k,r in ASSETS.items():
            m=r["media"];b=TASKS[k]["binding"]
            valid("media",m);valid("task_binding",b)
            self.assertEqual(m["admission"],"HOLD");self.assertEqual(m["rights"],"HOLD");self.assertIsNone(r["admission_receipt"])
            self.assertEqual(gate(request(b),b,media=m)["status"],"HOLD")
    def test_03_pair_and_role_boundary(self):
        self.assertEqual(len(M["listening_pairs"]),5)
        for pair in M["listening_pairs"]:
            a,b=(ASSETS[pair[x]["asset_id"]]["media"] for x in ("support","independent"))
            self.assertEqual(a["target"],b["target"]);self.assertNotEqual(a["identity"]["sha256"],b["identity"]["sha256"])
        for t in T["tasks"][10:]:
            self.assertEqual(t["binding"]["response_modality"],"NONE");self.assertEqual(t["assessment"],"NONE");self.assertIsNone(t["restricted_qa"])
    def eval(self,k,answer):
        t=TASKS[k];o=t["overlay"];self.assertEqual(o["asset_sha256"],ASSETS[k]["media"]["identity"]["sha256"]);self.assertEqual(o["original_qa_sha256"],digest(QA[k]))
        return score(QA[k],o["original_qa_sha256"],o["asked_rules"],answer)
    def test_04_name_0001(self):
        for a in ("lín ān","lin2 an1","lin an"):self.assertEqual(self.eval("LKGA-0001",{"姓名":a,"身份":"学生"})["outcome"],"CORRECT")
        self.assertEqual(self.eval("LKGA-0001",{"姓名":"林安","身份":"学生"})["outcome"],"UNKNOWN")
        self.assertEqual(self.eval("LKGA-0001",{"姓名":"lin3 an1","身份":"学生"})["outcome"],"INCORRECT")
        self.assertEqual(self.eval("LKGA-0001",{"姓名":"lin an","身份":"老师"})["outcome"],"INCORRECT")
    def test_05_name_0002(self):
        for a in ("zhào níng","zhao4 ning2","zhao ning"):self.assertEqual(self.eval("LKGA-0002",{"姓名":a,"职业":"老师"})["outcome"],"CORRECT")
        self.assertEqual(self.eval("LKGA-0002",{"姓名":"赵宁","职业":"老师"})["outcome"],"UNKNOWN")
        self.assertEqual(self.eval("LKGA-0002",{"姓名":"zhao ning"})["outcome"],"UNKNOWN")
        self.assertEqual(self.eval("LKGA-0002",{"姓名":"zhao3 ning2","职业":"老师"})["outcome"],"INCORRECT")
    def test_06_unasked_0009(self):
        self.assertEqual(TASKS["LKGA-0009"]["overlay"]["excluded_unasked_slots"],["结果"])
        base={"材料":["联系人信息","申请表"],"后续":"审核"}
        for extra in ({},{"结果":"已获准"},{"结果":"未确定"}):
            self.assertEqual(self.eval("LKGA-0009",{**base,**extra})["outcome"],"CORRECT")
        self.assertEqual(self.eval("LKGA-0009",{"材料":["申请表"],"后续":"审核"})["outcome"],"INCORRECT")
    def test_07_source_drift(self):
        t=TASKS["LKGA-0001"]["overlay"]
        with self.assertRaises(ValueError):score({"question":"changed","expected_answer":QA["LKGA-0001"]["expected_answer"]},t["original_qa_sha256"],t["asked_rules"],{})
    def test_08_trace_actual_bytes_and_gate(self):
        f=C["trace_fixture"];m,a,b=(f[k] for k in ("media","admission","binding"))
        raw=(HERE/"synthetic-trace.json").read_bytes()
        q=request(b);r,fields=presentation_fields(q,b,media=m,admission=a,raw=raw,events=[])
        self.assertEqual(r["status"],"PRESENTABLE");self.assertNotIn("payload",fields)
        q=request(b,"OBSERVE");payload=json.loads(raw)
        o={k:q[k] for k in ("request_id","subject_id","session_id","target","goal","stimulus")}
        o.update(observation_id="mm03-fixture",modality="STROKE_TRACE",origin="ENGINEERING_FIXTURE",at_ms=11,assistance="SUPPORT",response_evidence_sha256=digest(payload),payload=payload)
        events=[dict(event_id="fixture-transport",subject_id=q["subject_id"],session_id=q["session_id"],stimulus=m["identity"],target=q["target"],at_ms=8,role="SUPPORT",kind="PRESENTED")]
        r=gate(q,b,media=m,admission=a,raw=raw,events=events,observation=o)
        self.assertEqual(r["status"],"OBSERVATION_SCOPED");self.assertFalse(r["independent_credit"]);self.assertEqual(r["prior_route"],"HOLD")
        self.assertEqual(gate(q,b,media=m,admission=a,raw=b"wrong",events=events,observation=o)["status"],"REJECTED")
        o["origin"]="LEARNER_RESPONSE"
        self.assertEqual(gate(q,b,media=m,admission=a,raw=raw,events=events,observation=o)["reason"],"REAL_HANDWRITING_UNQUALIFIED")
    def test_09_static_and_fixture_scope(self):
        self.assertEqual(C["normative_stroke_order"],"HOLD");self.assertEqual(C["real_handwriting"],"HOLD")
        self.assertTrue(all(x["media"]=="HOLD_NO_ADMITTED_IMAGE" for x in C["static_glyph_sources"]))
        f=C["trace_fixture"];m,a,b=(copy.deepcopy(f[k]) for k in ("media","admission","binding"));b["purpose"]="INTERNAL_TEACHING";q=request(b)
        self.assertEqual(gate(q,b,media=m,admission=a,raw=(HERE/"synthetic-trace.json").read_bytes())["reason"],"FIXTURE_RESEARCH_ONLY")
    def test_10_canonical_goal_and_task_joins(self):
        # Exact archive source restored by MM00, not prior experiment replay.
        z=pathlib.Path(ARGS.archive)
        self.assertEqual(hashlib.sha256(z.read_bytes()).hexdigest(),"2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d")
        with zipfile.ZipFile(z) as a:
            h={x["stable_id"]:x for x in map(json.loads,a.read("canonical/knowledge/v0.1.1/chinese-integrated-r5-batch032-candidate/H04.jsonl").splitlines())}
        p=ROOT.parents[1]/"v0.1.2/teaching-knowledge-r1/content/skills/skills-records.jsonl"
        skills={x["stable_id"]:x for x in map(json.loads,p.read_text(encoding="utf-8").splitlines())}
        coverage=ROOT.parents[1]/"v0.1.3/curriculum-r1/scope/coverage-scope.json"
        self.assertEqual(hashlib.sha256(coverage.read_bytes()).hexdigest(),"d37d962d7cc7cb468a381a426f85561af967037448d8c11ae0605eff50c75e68")
        for t in T["tasks"]:
            b=t["binding"];g=b["goal"];self.assertEqual(h[g["stable_id"]]["kind"],g["kind"])
            if "source_ref" in b["target"]:
                target=b["target"]["source_ref"];r=skills[target["stable_id"]]
                self.assertEqual({k:r[k] for k in target},target);self.assertEqual(r["goal_refs"],[g])
            else:
                s=b["target"]["sidecar"];self.assertTrue(any(x.get("id")==s["row_id"] for x in json.loads(coverage.read_text())["rows"]))
                self.assertEqual(b["construct"],"GRAMMAR_SUPPORT")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--archive",required=True);a.add_argument("--original-root",type=pathlib.Path);ARGS=a.parse_args()
    if ARGS.original_root:print("ACTUAL_ORIGINALS_PASS",verify_original(ARGS.original_root))
    unittest.main(argv=[sys.argv[0]],verbosity=2)
