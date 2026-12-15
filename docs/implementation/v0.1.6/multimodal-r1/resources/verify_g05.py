"""Verify MM03 incremental disposition; actual playback belongs to MM04."""
import argparse,copy,hashlib,json,pathlib,sys,unittest,wave
from g05_admission import build,read,HERE,ROOT,digest,OFFERED,valid
from modality_contract import gate
R=read(HERE/"g05-return-projection.json")
D=build()
def request(b):
    q={k:v for k,v in b.items() if k!="prior_exact_eligible"}
    q.update(request_id="g05-check",subject_id="engineering-only",session_id="engineering-only",operation="PRESENT",at_ms=10)
    return q
class Checks(unittest.TestCase):
    def test_01_exact_delta(self):
        self.assertEqual(D,read(HERE/"g05-resource-delta.json"));self.assertEqual(D["total_count"],24);self.assertEqual(D["hold"],21)
    def test_02_preserve_original19(self):
        old=read(HERE/"audio-candidates.json")["assets"]
        for a,b in zip(old,D["existing_dispositions"]):
            self.assertEqual(a["media"]["identity"],b["media"]["identity"])
            for k in ("target","goal","role","origin","locator","pcm","source_script_sha256","generation_result_sha256"):self.assertEqual(a["media"][k],b["media"][k])
            self.assertEqual(b["original_admission"],"HOLD");self.assertEqual(b["original_report_rights"],"HOLD_PENDING_REVIEW")
    def test_03_minimal_scope_receipts(self):
        eligible={x["asset_id"]:x for x in D["existing_dispositions"] if x["admission_receipt"] is not None}
        self.assertEqual(set(eligible),OFFERED);self.assertEqual({x["media"]["role"] for x in eligible.values()},{"SUPPORT","INDEPENDENT","DEMONSTRATION_ONLY"})
        for k,x in eligible.items():
            m,a,b=(x[y] for y in ("media","admission_receipt","binding"));valid("media",m);valid("admission",a);valid("task_binding",b)
            self.assertEqual(a["media_sha256"],digest(m));self.assertEqual(a["purpose"],"INTERNAL_RESEARCH")
            self.assertEqual(a["rights_evidence_sha256"],digest({"policy":D["policy"],"asset_id":k,"source":x["source_row_sha256"],"provenance":x["source_provenance_sha256"],"role":m["role"]}))
            self.assertEqual(gate(request(b),b,media=m,admission=a)["status"],"HOLD")
        a,b=(eligible[k] for k in ("LKGA-0001","LKGA-0002"))
        self.assertEqual(a["binding"]["target"],b["binding"]["target"]);self.assertNotEqual(a["media"]["identity"]["sha256"],b["media"]["identity"]["sha256"])
        self.assertEqual(eligible["LKGA-0011"]["binding"]["response_modality"],"NONE")
    def test_04_remaining_hold(self):
        for x in D["existing_dispositions"]+D["new_demo_candidates"]:
            if x["asset_id"] not in OFFERED:
                self.assertIsNone(x["admission_receipt"]);self.assertEqual(x["media"]["admission"],"HOLD")
    def test_05_five_authored_demo_bindings(self):
        self.assertEqual(len(D["new_demo_candidates"]),5)
        for x in D["new_demo_candidates"]:
            valid("media",x["media"]);valid("task_binding",x["binding"])
            self.assertEqual(x["binding"]["target"]["source_ref"],x["authored_task"]["ref"])
            self.assertEqual(x["binding"]["response_modality"],"NONE");self.assertEqual(x["binding"]["role"],"DEMONSTRATION_ONLY")
            self.assertEqual(x["authored_task"]["assessment"],"NONE")
        self.assertEqual(D["formal_teaching_or_learner_admitted"],0)
    def test_06_reported_failures_and_scope(self):
        self.assertEqual(D["new_generation_attempts"],6);self.assertEqual(D["new_superseded_attempts"],1)
        self.assertEqual(R["reported_failed_attempt"]["clipped_samples"],2);self.assertEqual(R["controller_actual_checks"]["independent_acoustic_listening"],"NOT_RUN")
        self.assertIn("MODEL_TRAINING_OR_DEVELOPMENT",D["policy"]["excluded"]);self.assertEqual(D["learner_effect"],"NOT_TESTED")
def actual_bytes(root):
    """Optional full actual selected-byte gate replay; no actual learner or audio playback."""
    for x in D["existing_dispositions"]+D["new_demo_candidates"]:
        if x["asset_id"] not in OFFERED and x not in D["new_demo_candidates"]:continue
        m=x["media"];b=x["binding"];a=x["admission_receipt"];f=root/(x["asset_id"]+".wav");raw=f.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==m["identity"]["sha256"]
        with wave.open(str(f),"rb") as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,24000,m["pcm"]["frames"])
            assert len(w.readframes(w.getnframes()))==m["pcm"]["frames"]*2
        r=gate(request(b),b,media=m,admission=a,raw=raw)
        assert r["status"]==("PRESENTABLE" if a else "HOLD")
        if a:
            changed=copy.deepcopy(b);changed["purpose"]="INTERNAL_TEACHING"
            assert gate(request(changed),changed,media=m,admission=a,raw=raw)["status"]=="REJECTED"
    print("G05_ACTUAL_SELECTED_BYTE_GATE_PASS")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--original-root",type=pathlib.Path);args=a.parse_args()
    if args.original_root:actual_bytes(args.original_root)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
