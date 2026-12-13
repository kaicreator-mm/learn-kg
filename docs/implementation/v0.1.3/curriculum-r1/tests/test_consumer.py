"""Developer contract tests, NOT CT04 independent oracle or evaluation results."""
import copy,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"consumer"))
import curriculum_runtime as rt
import curriculum_contract as c
ARCHIVE=None; AUX=None
class RealConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x=rt.CurriculumConsumer(ARCHIVE,AUX)
        cls.x.__enter__()
        cls.addClassCleanup(cls.x.close)
        cls.tasks=[t for t in cls.x._contract.records.values() if t["kind"]=="Task"]
        cls.units=[t for t in cls.x._contract.records.values() if t["kind"]=="Unit"]
    def task_rule(self,t):
        return self.x._contract.rule_for(c.own(t),t["rubric_ref"],t["role"])
    def ctx(self,t):
        return dict(audience="ADULT",goal_mode=self.x._selected[t["family_id"]]["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
    def req(self,t,values=None,support=None,ctx=None):
        rule=self.task_rule(t)
        if values is None:values={s["slot_id"]:s["accepted"][0] for s in rule["slots"]}
        return dict(task_ref=c.own(t),response=values,support_state=support or ("ASSISTED" if t["role"]=="SUPPORT" else "INDEPENDENT"),context=self.ctx(t) if ctx is None else ctx)
    def check_ob(self,request,state,outcome,credit):
        ob=self.x.evaluate(request)
        self.assertEqual((ob["evaluation_state"],ob["response_outcome"],ob["independent_credit"]),(state,outcome,credit),ob)
        if "task_ref" in ob:
            c.validate_observation(ob)
            self.assertEqual(ob["task_ref"],request["task_ref"])
            self.assertEqual(ob["response_sha256"],c.digest(rt.canonical(request["response"])))
            self.assertEqual(ob["support_state"],request["support_state"])
            t=self.x._task(request["task_ref"])
            self.assertEqual(ob["rubric_ref"],t["rubric_ref"])
            self.assertEqual(ob["role"],t["role"])
            if state=="EVALUATED":self.assertEqual({s["slot_id"] for s in ob["slots"]},set(t["response_slots"]))
            else:self.assertEqual(ob["slots"],[])
        return ob
    def test_all_units_and_presentations(self):
        for u in self.units:
            with self.subTest(unit=u["stable_id"]):
                v=self.x.unit(c.own(u));self.assertEqual(v["status"],"CANDIDATE")
                self.assertEqual(set(v),{"status","unit_ref","level","goal_refs","families","sequence","alternative","steps","limitations","learner_effect"})
        for t in self.tasks:
            with self.subTest(task=t["stable_id"]):
                p=self.x.present(c.own(t),self.ctx(t))
                self.assertEqual(p["status"],"READY",p)
                self.assertEqual(set(p),{"status","task_ref","role","stimulus","prompt","response_slots","support_allowed","modality","learner_effect"})
                self.assertEqual(p["stimulus"],t["stimulus"])
                self.assertEqual(p["prompt"],t["prompt"])
                self.assertEqual(p["task_ref"],c.own(t))
                # No private grading fields are exposed through the public allowlist.
                self.assertNotIn("rubric_ref",p);self.assertNotIn("accepted",p)
    def test_all_correct_assisted_and_independent(self):
        for t in self.tasks:
            with self.subTest(task=t["stable_id"]):
                self.check_ob(self.req(t),"EVALUATED","CORRECT",t["role"]!="SUPPORT")
                self.check_ob(self.req(t,support="ASSISTED"),"EVALUATED","CORRECT",False)
    def test_all_known_wrong_and_partial(self):
        n=0
        for t in self.tasks:
            rule=self.task_rule(t)
            with self.subTest(task=t["stable_id"]):
                self.assertTrue(all(s["known_wrong"] for s in rule["slots"]))
                v={s["slot_id"]:s["known_wrong"][0] for s in rule["slots"]}
                self.check_ob(self.req(t,v),"EVALUATED","INCORRECT",False)
                if rule["partial_allowed"]:
                    v[rule["slots"][0]["slot_id"]]=rule["slots"][0]["accepted"][0]
                    self.check_ob(self.req(t,v),"EVALUATED","PARTIAL",False);n+=1
        self.assertEqual(n,18)
    def test_all_unknown_missing_and_unknown_support(self):
        for t in self.tasks:
            with self.subTest(task=t["stable_id"]):
                req=self.req(t);req["response"][t["response_slots"][0]]="__unlisted_test_value__"
                self.check_ob(req,"HOLD","UNKNOWN",False)
                req=self.req(t);del req["response"][t["response_slots"][0]]
                self.check_ob(req,"HOLD","UNKNOWN",False)
                if t["role"]=="SUPPORT":
                    self.check_ob(self.req(t,support="UNKNOWN"),"HOLD","UNKNOWN",False)
                else:
                    self.check_ob(self.req(t,support="UNKNOWN"),"EVALUATED","CORRECT",False)
    def test_all_accepted_variants_and_trim(self):
        n=0
        for t in self.tasks:
            for s in self.task_rule(t)["slots"]:
                for value in s["accepted"]:
                    req=self.req(t);req["response"][s["slot_id"]]=" "+value+" "
                    self.check_ob(req,"EVALUATED","CORRECT",t["role"]!="SUPPORT");n+=1
        self.assertEqual(n,54)
    def test_wrong_role_only_full_responses(self):
        n=0
        for t in self.tasks:
            for other in self.tasks:
                if other["family_id"]!=t["family_id"] or other["role"]==t["role"]:continue
                with self.subTest(task=t["stable_id"],other=other["stable_id"]):
                    v=self.req(other)["response"]
                    req=self.req(t,v)
                    ob=self.x.evaluate(req)
                    self.assertNotEqual(ob["response_outcome"],"CORRECT")
                    self.assertFalse(ob["independent_credit"]);n+=1
        self.assertEqual(n,42)
    def test_bad_identity_and_wrong_kind(self):
        t=self.tasks[0]
        for field in c.KEYS:
            req=self.req(t);req["task_ref"][field]="wrong"
            self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
            self.assertEqual(self.x.present(req["task_ref"],self.ctx(t))["evaluation_state"],"REJECT_INVALID_INPUT")
        for ref in (t["unit_ref"],t["rubric_ref"],t["goal_ref"]):
            req=self.req(t);req["task_ref"]=ref
            self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
        for field,value in (("rubric_ref",t["rubric_ref"]),("role","TRANSFER")):
            req=self.req(t);req[field]=value
            self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
        req=self.req(t);req["task_ref"]=None
        self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
    def test_context_and_support_gate(self):
        for t in self.tasks:
            req=self.req(t)
            for k,v in (("material_available",False),("material","ACTUAL_AUDIO"),("goal_mode","WRONG"),("audience","CHILD"),("support_allowed",not t["support_allowed"])):
                q=copy.deepcopy(req);q["context"][k]=v
                self.check_ob(q,"HOLD","UNKNOWN",False)
                self.assertEqual(self.x.present(q["task_ref"],q["context"])["evaluation_state"],"HOLD")
            for key in rt.CONTEXT_KEYS:
                q=copy.deepcopy(req);del q["context"][key]
                self.check_ob(q,"HOLD","UNKNOWN",False)
            if t["role"]=="SUPPORT":self.check_ob(self.req(t,support="INDEPENDENT"),"HOLD","UNKNOWN",False)
        req=self.req(self.tasks[0]);req["context"]["material_available"]=1
        self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
        req=self.req(self.tasks[0]);req["context"]["surprise"]=True
        self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
    def test_extra_slot_invalid_and_explain_binding(self):
        t=self.tasks[1];req=self.req(t)
        ob=self.check_ob(req,"EVALUATED","CORRECT",True)
        self.assertEqual(self.x.explain(req,ob)["status"],"EVALUATED")
        self.assertEqual(self.x.explain(req,ob)["response_sha256"],ob["response_sha256"])
        for k,v in (("response_sha256","0"*64),("rubric_ref",t["unit_ref"]),("role","SUPPORT"),("independent_credit",False),("slots",[])):
            tamper=copy.deepcopy(ob);tamper[k]=v
            self.assertEqual(self.x.explain(req,tamper)["evaluation_state"],"REJECT_INVALID_INPUT")
        req["response"]["extra"]="unbound"
        self.check_ob(req,"REJECT_INVALID_INPUT","UNKNOWN",False)
    def test_explain_strict_types_and_refusal(self):
        t=next(t for t in self.tasks if t["role"]=="INDEPENDENT")
        for support,number in (("INDEPENDENT",1),("ASSISTED",0)):
            req=self.req(t,support=support)
            valid=self.x.evaluate(req)
            self.assertEqual(self.x.explain(req,valid)["status"],"EVALUATED")
            forged=copy.deepcopy(valid);forged["independent_credit"]=number
            self.assertEqual(self.x.explain(req,forged)["evaluation_state"],"REJECT_INVALID_INPUT")
            self.assertEqual(self.x.explain(req,forged)["reason"],"invalid observation shape or encoding")
        req=self.req(t);req["task_ref"]["owner"]="wrong"
        refused=self.x.evaluate(req)
        self.assertEqual(self.x.explain(req,refused),refused)
        for k,v in (("independent_credit",0),("reason",None),("learner_effect",False),("response_outcome",1)):
            forged=copy.deepcopy(refused);forged[k]=v
            self.assertEqual(self.x.explain(req,forged)["reason"],"invalid observation shape or encoding")
        self.assertEqual(self.x.explain(req,None)["reason"],"invalid observation shape or encoding")
    def test_unicode_response_refusal(self):
        t=next(t for t in self.tasks if t["role"]=="INDEPENDENT")
        req=self.req(t);slot=t["response_slots"][0]
        for text in (chr(0xd800),chr(0xdfff),"中文"+chr(0xd800)):
            q=copy.deepcopy(req);q["response"][slot]=text
            ob=self.x.evaluate(q)
            self.assertEqual(ob["evaluation_state"],"REJECT_INVALID_INPUT")
            self.assertNotIn("response_sha256",ob)
            self.assertEqual(self.x.explain(q,ob),ob)
        q=copy.deepcopy(req);q["response"][slot]="中文"+chr(0x20000)
        self.check_ob(q,"HOLD","UNKNOWN",False)
        q=copy.deepcopy(req);q["response"][slot]=[1]
        self.check_ob(q,"REJECT_INVALID_INPUT","UNKNOWN",False)
        q=copy.deepcopy(req);q["context"]["audience"]=chr(0xd800)
        self.check_ob(q,"REJECT_INVALID_INPUT","UNKNOWN",False)
        self.check_ob(req,"EVALUATED","CORRECT",True)
    def test_unknown_support_orthogonal_to_content(self):
        # Generic development probes from actual task/rule contracts, not CT04.
        from unittest.mock import patch
        counts={"determinate":0,"partial":0,"support_held":0}
        for t in self.tasks:
            rule=self.task_rule(t)
            with self.subTest(task=t["stable_id"]):
                req=self.req(t,support="UNKNOWN")
                wrong={s["slot_id"]:s["known_wrong"][0] for s in rule["slots"]}
                if t["role"]=="SUPPORT":
                    self.check_ob(req,"HOLD","UNKNOWN",False)
                    self.check_ob(self.req(t,wrong,support="UNKNOWN"),"HOLD","UNKNOWN",False)
                    self.check_ob(self.req(t,support="INDEPENDENT"),"HOLD","UNKNOWN",False)
                    self.check_ob(self.req(t,support="ASSISTED"),"EVALUATED","CORRECT",False)
                    counts["support_held"]+=1
                else:
                    good=self.check_ob(req,"EVALUATED","CORRECT",False)
                    self.assertEqual(self.x.explain(req,good)["support_state"],"UNKNOWN")
                    self.check_ob(self.req(t,wrong,support="UNKNOWN"),"EVALUATED","INCORRECT",False)
                    counts["determinate"]+=2
                    self.check_ob(self.req(t,support="ASSISTED"),"EVALUATED","CORRECT",False)
                    self.check_ob(self.req(t,support="INDEPENDENT"),"EVALUATED","CORRECT",True)
                    if rule["partial_allowed"]:
                        mixed=copy.deepcopy(wrong)
                        mixed[rule["slots"][0]["slot_id"]]=rule["slots"][0]["accepted"][0]
                        q=self.req(t,mixed,support="UNKNOWN")
                        self.check_ob(q,"EVALUATED","PARTIAL",False)
                        # Exercise generic refusal for a rubric that disallows
                        # mixed evidence; no persisted or accepted rule mutation.
                        modified=dict(rule,partial_allowed=False)
                        with patch.object(self.x._contract,"rule_for",return_value=modified):
                            self.check_ob(q,"HOLD","UNKNOWN",False)
                        counts["partial"]+=1
                for value in ("","__unlisted_support_probe__"):
                    q=copy.deepcopy(req);q["response"][t["response_slots"][0]]=value
                    self.check_ob(q,"HOLD","UNKNOWN",False)
                q=copy.deepcopy(req);del q["response"][t["response_slots"][0]]
                self.check_ob(q,"HOLD","UNKNOWN",False)
                q=copy.deepcopy(req);q["response"]["extra"]="unbound"
                # Mandatory SUPPORT role gate may refuse before slot shape.
                self.check_ob(q,"HOLD" if t["role"]=="SUPPORT" else "REJECT_INVALID_INPUT","UNKNOWN",False)
                q=copy.deepcopy(req);q["task_ref"]["owner"]="invalid"
                self.check_ob(q,"REJECT_INVALID_INPUT","UNKNOWN",False)
                for k,v in (("material_available",False),("goal_mode","WRONG"),("audience","CHILD"),("material","ACTUAL_AUDIO"),("support_allowed",not t["support_allowed"])):
                    q=copy.deepcopy(req);q["context"][k]=v
                    self.check_ob(q,"HOLD","UNKNOWN",False)
                q=copy.deepcopy(req);del q["context"]["goal_mode"]
                self.check_ob(q,"HOLD","UNKNOWN",False)
        self.assertEqual(counts,{"determinate":28,"partial":12,"support_held":7})
    def test_coverage_no_unearned_promotion(self):
        got=self.x.coverage()
        self.assertEqual(got["fixed_denominator"],24)
        from collections import Counter
        self.assertEqual(Counter(x["status"] for x in got["rows"]),{"PARTIAL":7,"NOT_STARTED":16,"SOURCE_GAP":1})
        self.assertEqual(got["learner_effect"],"NOT_TESTED")
    def test_registry_readonly_and_denominators(self):
        self.assertEqual(len(self.x._contract.records),35)
        self.assertEqual(len(self.x._old.rows),476)
        self.assertEqual(len(self.x._old.connections),19)
        self.assertEqual(self.x._old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone(),(53808,))
        self.assertTrue(all(db.execute("pragma query_only").fetchone()==(1,) for db in self.x._old.connections))
    @classmethod
    def tearDownClass(cls):
        cls.x.close()
        assert cls.x.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
        assert cls.x._contract is None
        print("ACTUAL_CLOSE_RECEIPT",json.dumps(cls.x.closed_receipt,sort_keys=True))
def main():
    global ARCHIVE,AUX
    ARCHIVE=pathlib.Path(sys.argv[1]);AUX=pathlib.Path(sys.argv[2])
    unittest.main(argv=[sys.argv[0]],verbosity=2)
if __name__=="__main__":main()
