import copy,json,unittest
from pathlib import Path
from jsonschema.exceptions import ValidationError
import curriculum_contract as c
from test_curriculum_contract import fixture
class TestObservation(unittest.TestCase):
    def setUp(self):
        rows,_=fixture()
        self.task=rows[2]
        self.r=dict(task_ref=c.own(self.task),rubric_ref=self.task["rubric_ref"],role="INDEPENDENT",response_sha256="a"*64,response_outcome="CORRECT",support_state="INDEPENDENT",evaluation_state="EVALUATED",independent_credit=True,slots=[dict(slot_id="x",outcome="CORRECT",reason="fixture")],reason="fixture",source_refs=self.task["provenance"],learner_effect="NOT_TESTED")
    def test_valid(self): self.assertEqual(c.validate_observation(self.r),self.r)
    def test_assisted(self):
        self.r["support_state"]="ASSISTED"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["independent_credit"]=False
        self.assertEqual(c.validate_observation(self.r),self.r)
    def test_unknown_support(self):
        self.r["support_state"]="UNKNOWN"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
    def test_hold_no_credit(self):
        self.r.update(evaluation_state="HOLD",independent_credit=False)
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["response_outcome"]="UNKNOWN"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["slots"][0]["outcome"]="UNKNOWN"
        c.validate_observation(self.r)
        self.r["slots"]=[]
        c.validate_observation(self.r)
    def test_empty_evaluated_rejected(self):
        self.r["slots"]=[]
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["independent_credit"]=False
        with self.assertRaises(ValueError): c.validate_observation(self.r)
    def test_credit_contradiction_rejected(self):
        self.r["slots"][0]["outcome"]="INCORRECT"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["independent_credit"]=False
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["response_outcome"]="INCORRECT"
        c.validate_observation(self.r)
    def test_mixed_slots(self):
        self.r["slots"].append(dict(slot_id="y",outcome="INCORRECT",reason="fixture"))
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r.update(response_outcome="PARTIAL",independent_credit=False)
        c.validate_observation(self.r)
        self.r["response_outcome"]="INCORRECT"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
    def test_unknown_not_evaluated(self):
        self.r.update(response_outcome="UNKNOWN",independent_credit=False)
        self.r["slots"][0]["outcome"]="UNKNOWN"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
        self.r["evaluation_state"]="HOLD"
        c.validate_observation(self.r)
    def test_support_role(self):
        self.r["role"]="SUPPORT"
        with self.assertRaises(ValueError): c.validate_observation(self.r)
    def test_request(self):
        req=dict(task_ref=c.own(self.task),response={"x":"answer"},support_state="UNKNOWN",context={})
        c.validate_response(req)
        req["score"]=100
        with self.assertRaises(ValidationError): c.validate_response(req)
    def test_schemas(self):
        root=Path(__file__).resolve().parents[1]
        for name,s in [("curriculum-response.schema.json",c.RESPONSE),("curriculum-observation.schema.json",c.OBSERVATION)]:
            self.assertEqual(json.loads((root/"contract"/name).read_text()),s)
            c.Draft202012Validator.check_schema(s)
