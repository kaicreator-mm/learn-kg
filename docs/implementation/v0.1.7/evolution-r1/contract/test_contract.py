import copy
import json
import unittest
from evolution_contract import *

P="a"*40
REF={"package_id":"fixture","version":"test","owner":"TEST","kind":"Goal","stable_id":"g"}
CASE={**REF,"kind":"ApplicationCase","stable_id":"case"}
OLD={"id":"fixture.knowledge","availability":"HOLD_AUDIO","construct":"LISTENING","qualification":"DESIGN_ONLY","learner_effect":"NOT_TESTED","goal":REF,"positive_case_ref":CASE}
def event():
    src={"kind":"ISSUE_COMMENT","repository":"fixture/test","issue":1,"comment":2}
    return dict(event_id=event_identity(src,"fixture"),source=src,source_event="fixture",evidence_sha256="b"*64,evidence_class="ENGINEERING_OBSERVED",raw_status="AVAILABLE",observed_fact="fixture observation",expected="fixture expectation",outcome="PASS",cause="UNKNOWN",scope=SCOPE,learner_effect="NOT_TESTED")
def proposal():
    e=event()
    cap=dict(scope=SCOPE,construct="LISTENING",goal=REF,case=CASE,roles={r:dict(asset_id="fixture-"+r,sha256=h*64,role=r,receipt_sha256="d"*64) for r,h in [("SUPPORT","1"),("INDEPENDENT","2")]},learner_effect="NOT_TESTED",independent_credit=False)
    return dict(proposal_id="fixture-proposal",operation="ADD_EFFECTIVE_CAPABILITY",parent=P,record_id=OLD["id"],old_record_sha256=digest(OLD),old_availability="HOLD_AUDIO",effective_capability=cap,evidence_event_ids=[e["event_id"]],expected_effect="fixture changed route",invariants=list(INVARIANTS),migration="ADD_OVERLAY_ONLY",rollback="RESOLVE_EXACT_PARENT",scope=SCOPE)

class ContractTests(unittest.TestCase):
    def check_proposal(self,p, parent=P, old=OLD, events=None):
        return validate_proposal(p,parent=parent,old_record=old,events=[event()] if events is None else events)
    def test_valid_event_copy(self):
        e=event(); r=validate_event(e); self.assertEqual(e,r); self.assertIsNot(e,r)
    def test_idempotent(self):
        e=event(); self.assertEqual(append_event([e],e),[e])
    def test_conflict(self):
        e=event(); f={**e,"observed_fact":"different"}
        with self.assertRaises(ContractError): append_event([e],f)
    def test_preexisting_conflict(self):
        e=event()
        with self.assertRaises(ContractError): append_event([e,{**e,"cause":"different"}],e)
    def test_unknown_raw(self):
        e={**event(),"raw_status":"NOT_FOUND","outcome":"UNKNOWN"}
        self.assertEqual(validate_event(e)["outcome"],"UNKNOWN")
    def test_unavailable_not_failure(self):
        with self.assertRaises(ContractError): validate_event({**event(),"raw_status":"NOT_FOUND","outcome":"FAIL"})
    def test_unavailable_not_success(self):
        with self.assertRaises(ContractError): validate_event({**event(),"raw_status":"NOT_CHECKED"})
    def test_secondary_not_pass(self):
        with self.assertRaises(ContractError): validate_event({**event(),"evidence_class":"SECONDARY_REPORT"})
    def test_synthetic_not_real(self):
        self.assertEqual(validate_event({**event(),"evidence_class":"SYNTHETIC_LEARNER"})["learner_effect"],"NOT_TESTED")
        with self.assertRaises(ContractError): validate_event({**event(),"evidence_class":"REAL_LEARNER"})
    def test_no_learner_claim(self):
        with self.assertRaises(ContractError): validate_event({**event(),"learner_effect":"PASS"})
    def test_id_mismatch(self):
        with self.assertRaises(ContractError): validate_event({**event(),"source_event":"different"})
    def test_exact_fields(self):
        with self.assertRaises(ContractError): validate_event({**event(),"extra":True})
    def test_duplicate_json(self):
        with self.assertRaises(ContractError): strict_json('{"x":1,"x":2}')
    def test_nonfinite(self):
        with self.assertRaises(ContractError): strict_json('{"x":NaN}')
        with self.assertRaises(ContractError): canonical(float("inf"))
    def test_canonical(self):
        self.assertEqual(digest({"b":2,"a":1}),digest({"a":1,"b":2}))
    def test_experience(self):
        e=event(); x=dict(experience_id="fixture",event_ids=[e["event_id"]],lesson="test",action="test",applicability="test",limitation="fixture",status="CANDIDATE")
        self.assertEqual(validate_experience(x,[e]),x)
        with self.assertRaises(ContractError): validate_experience(x,[])
    def test_proposal(self):
        p=proposal(); self.assertEqual(self.check_proposal(p),p)
    def test_parent_drift(self):
        with self.assertRaises(ContractError): self.check_proposal(proposal(),parent="c"*40)
    def test_old_drift(self):
        with self.assertRaises(ContractError): self.check_proposal(proposal(),old={**OLD,"availability":"AVAILABLE"})
    def test_wrong_case(self):
        p=proposal(); p["effective_capability"]["case"]={**CASE,"stable_id":"other"}
        with self.assertRaises(ContractError): self.check_proposal(p)
    def test_wrong_role(self):
        p=proposal(); p["effective_capability"]["roles"]["SUPPORT"]["role"]="INDEPENDENT"
        with self.assertRaises(ContractError): self.check_proposal(p)
    def test_reused_audio(self):
        p=proposal(); r=p["effective_capability"]["roles"]; r["INDEPENDENT"]["sha256"]=r["SUPPORT"]["sha256"]
        with self.assertRaises(ContractError): self.check_proposal(p)
    def test_credit(self):
        p=proposal();p["effective_capability"]["independent_credit"]=True
        with self.assertRaises(ContractError): self.check_proposal(p)
    def test_unsupported_operation(self):
        with self.assertRaises(ContractError): self.check_proposal({**proposal(),"operation":"REWRITE_SCORE"})
    def test_missing_evidence(self):
        with self.assertRaises(ContractError): self.check_proposal(proposal(),events=[])
    def test_only_synthetic_evidence(self):
        with self.assertRaises(ContractError): self.check_proposal(proposal(),events=[{**event(),"evidence_class":"SYNTHETIC_LEARNER"}])
    def test_invariants(self):
        with self.assertRaises(ContractError): self.check_proposal({**proposal(),"invariants":[]})
    def test_rollback(self):
        with self.assertRaises(ContractError): self.check_proposal({**proposal(),"rollback":"DELETE_HISTORY"})

    def test_overflow_json(self):
        with self.assertRaises(ContractError): strict_json('{"x":1e999}')
    def test_wrong_type_status(self):
        with self.assertRaises(ContractError): validate_event({**event(),"evidence_class":[]})
    def test_proposal_conflict(self):
        e=event()
        with self.assertRaises(ContractError): self.check_proposal(proposal(),events=[e,{**e,"observed_fact":"conflict"}])
    def test_experience_conflict(self):
        e=event(); x=dict(experience_id="fixture",event_ids=[e["event_id"]],lesson="test",action="test",applicability="test",limitation="fixture",status="CANDIDATE")
        with self.assertRaises(ContractError): validate_experience(x,[e,{**e,"observed_fact":"conflict"}])

if __name__=="__main__":
    unittest.main(verbosity=2)
