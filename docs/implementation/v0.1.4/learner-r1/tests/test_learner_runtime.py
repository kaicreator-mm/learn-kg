"""Developer regression using actual frozen evaluation, no independent oracle."""
import argparse,copy,hashlib,json,pathlib,sqlite3,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"consumer"))
import learner_runtime as rt
c=rt.c
ARGS=None
class ActualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x=rt.LearnerEvidenceConsumer(ARGS.archive,ARGS.aux,history_root=ARGS.history).__enter__()
        cls.handles=list(cls.x._prior._old.connections)
        assert len(cls.handles)==19
        cls.snapshots={}
        cls.bindings={k[1]:cls.x.binding(v) for k,v in cls.x._contract.bindings.items()}
        cls.form="CT.FAM.L1.FORM";cls.grammar="CT.FAM.L1.GRAMMAR"
    @classmethod
    def tearDownClass(cls):
        cls.x.close()
        assert cls.x.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
        for handle in cls.handles:
            try:handle.execute("select 1")
            except sqlite3.ProgrammingError:pass
            else:raise AssertionError("actual connection not closed")
        print("ACTUAL_CLOSE",cls.x.closed_receipt,"saved handles",len(cls.handles))
    def q(self,f=None,asof=0,subject="SYNTHETIC.A"):
        return dict(subject_id=subject,binding_ref=c.own(self.bindings[f or self.form]),as_of=asof,policy_ref=self.x._policy["policy_ref"])
    def event(self,f=None,role="INDEPENDENT",out="CORRECT",id="E",time=1,available=None,support=None,exposure="NONE_REPORTED",subject="SYNTHETIC.A"):
        f=f or self.form;b=self.bindings[f];taskref=next(v["task_ref"] for v in b["tasks"] if v["role"]==role)
        t=self.x._prior._task(taskref);rub=self.x._external(t["rubric_ref"])
        rr=next(q for q in rub["rules"] if c.eq(q["task_ref"],taskref) and q["role"]==role)
        if out=="PARTIAL":assert rr["partial_allowed"] and len(rr["slots"])>1
        values={s["slot_id"]:(s["known_wrong"][0] if out=="INCORRECT" or out=="PARTIAL" and i==0 else s["accepted"][0]) for i,s in enumerate(rr["slots"])}
        if out=="UNKNOWN":values[rr["slots"][0]["slot_id"]]="UNRECOGNIZED_VALUE"
        ctx=dict(audience="ADULT",goal_mode=self.x._prior._selected[f]["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
        req=dict(task_ref=copy.deepcopy(taskref),response=values,support_state=support or ("ASSISTED" if role=="SUPPORT" else "INDEPENDENT"),context=ctx)
        return dict(event_id=id,subject_id=subject,kind="ATTEMPT",occurred_at=time,available_at=time if available is None else available,task_ref=copy.deepcopy(taskref),request=req,prior_exposure=exposure)
    def project(self,events,f=None,asof=999999,subject="SYNTHETIC.A"):
        return self.x.project(events,self.q(f,asof,subject))
    def test_cold_query_and_identity(self):
        s=self.project([],asof=0);self.assertEqual(s["evidence_class"],"NO_DETERMINATE_CONTENT")
        self.assertIsNone(s["last_independent_at"]);self.assertEqual(s["freshness"],"UNKNOWN");self.assertEqual(s["measurement"]["observed_independent_determinate"],0)
        self.assertTrue(all(v=="UNKNOWN_NOT_OBSERVED" for v in s["measurement"]["unmeasured"].values()))
        q=self.q();q["binding_ref"]["owner"]="wrong";self.assertEqual(self.x.project([],q)["status"],"REJECTED")
        self.assertEqual(self.x.project([],self.q(asof=True))["status"],"REJECTED")
    def test_all_families_and_roles(self):
        for f in sorted(self.bindings):
            with self.subTest(family=f):
                ev=[self.event(f,role=r,id=r,time=i) for i,r in enumerate(c.ROLE,1)]
                s=self.project(ev,f,3)
                self.assertEqual(len(s["trace"]),3);self.assertEqual([t["observation"]["response_outcome"] for t in s["trace"]],["CORRECT"]*3)
                self.assertEqual(s["independent_credit"],2);self.assertEqual(s["independent_counts"]["CORRECT"],2)
                self.assertEqual(s["multi_stimulus"],"LIMITED_CONSISTENT_MULTI_STIMULUS");self.assertEqual(s["transfer_counts"]["CORRECT"],1)
                self.assertEqual(s["trace"][0]["observation"]["support_state"],"ASSISTED")
                self.assertEqual(s["measurement"]["modality"],self.bindings[f]["modality"])
                self.snapshots["roles:"+f]=c.digest(s)
    def test_support_unknown_and_missing(self):
        e=self.event(id="U",support="UNKNOWN");a=self.event(role="SUPPORT",id="A",time=2);h=self.event(role="SUPPORT",id="H",time=3,support="INDEPENDENT")
        missing=self.event(id="M",time=4);missing["request"]["response"]={}
        s=self.project([e,a,h,missing],asof=4)
        self.assertEqual(s["evidence_class"],"NONINDEPENDENT_ONLY");self.assertEqual(s["independent_credit"],0);self.assertEqual(s["audit"]["hold"],2)
        self.assertEqual(s["trace"][0]["observation"]["response_outcome"],"CORRECT")
        self.assertEqual(s["trace"][2]["observation"]["response_outcome"],"UNKNOWN")
        self.assertTrue(all(t["stimulus_sha256"] for t in s["trace"]))
    def test_wrong_partial_and_pattern(self):
        for f in sorted(self.bindings):
            with self.subTest(family=f):
                ev=[self.event(f,out="INCORRECT",id="I",time=1)]
                if f!=self.form:ev.append(self.event(f,out="PARTIAL",id="P",time=2))
                s=self.project(ev,f,3)
                self.assertEqual(s["independent_counts"]["INCORRECT"],1)
                self.assertEqual(s["independent_counts"]["PARTIAL"],int(f!=self.form))
                self.assertEqual(s["independent_credit"],0);self.assertEqual(s["multi_stimulus"],"NOT_ESTABLISHED")
        h=self.event(self.form,out="INCORRECT");h["request"]["response"]["position"]="2"
        s=self.project([h],self.form,1)
        self.assertEqual(s["error_status"],"CANDIDATES_PRESENT");self.assertEqual(s["hypotheses"][0]["causal_status"],"UNKNOWN")
        self.assertEqual(len(s["hypotheses"][0]["alternative_ids"]),2)
        u=self.event(out="UNKNOWN");s=self.project([u],asof=1)
        self.assertEqual(s["error_status"],"NO_KNOWN_WRONG_OBSERVATION");self.assertEqual(s["audit"]["hold"],1)
    def test_four_core_trajectories(self):
        hypotheses=[r for r in self.x._contract.records.values() if r["kind"]=="ErrorHypothesis"]
        self.assertEqual(len(hypotheses),4)
        for h in sorted(hypotheses,key=lambda r:r["stable_id"]):
            b=self.x.binding(h["binding_ref"]);f=b["family_id"]
            with self.subTest(family=f):
                first=self.event(f,id="FIRST",time=1)
                first["request"]["response"][h["slot_id"]]=h["known_wrong"]
                support=self.event(f,role="SUPPORT",id="SUPPORT",time=2)
                unknown=self.event(f,id="UNKNOWN",time=3,support="UNKNOWN")
                repeat=self.event(f,id="REPEAT",time=4)
                target_out="CORRECT" if f==self.form else "PARTIAL"
                transfer=self.event(f,role="TRANSFER",out=target_out,id="TRANSFER",time=86404)
                ev=[first,support,unknown,repeat,transfer]
                s=self.project(ev,f,86404)
                self.assertEqual(s["hypotheses"][0]["hypothesis_ref"],c.own(h))
                self.assertEqual(s["hypotheses"][0]["causal_status"],"UNKNOWN")
                self.assertEqual(len(s["hypotheses"][0]["alternative_ids"]),2)
                self.assertEqual(s["trace"][3]["novelty"],"PREVIOUS_OR_REPEATED")
                self.assertEqual(s["trace"][4]["novelty"],"NOVEL_DECLARED")
                self.assertEqual(s["transfer_counts"][target_out],1)
                self.assertEqual(s["delayed"],[dict(earlier_event_ids=["REPEAT"],later_event_id="TRANSFER",elapsed_seconds=86400,outcome=target_out)])
                self.assertEqual(s["consistency"],"MIXED_OR_PARTIAL")
                self.assertEqual(s["multi_stimulus"],"NOT_ESTABLISHED")
                self.assertEqual(sum(s["independent_counts"].values()),3)
                self.assertEqual(s["measurement"]["observed_independent_determinate"],3)
                self.snapshots["core:"+f]=c.digest(s)
    def test_known_refusal_exposure_and_repeat(self):
        h=self.event(id="H",time=1);h["request"]["context"]["material_available"]=False
        i=self.event(id="I",time=2);t=self.event(role="TRANSFER",id="T",time=3)
        s=self.project([h,i,t],asof=3)
        self.assertEqual(s["trace"][0]["status"],"HOLD");self.assertEqual(s["trace"][1]["novelty"],"PREVIOUS_OR_REPEATED");self.assertEqual(s["multi_stimulus"],"NOT_ESTABLISHED")
        self.assertEqual(s["independent_counts"]["CORRECT"],2)
        h["request"]["context"]["material_available"]="true"
        s=self.project([h,i,t],asof=3);self.assertEqual(s["trace"][0]["status"],"REJECT_INVALID_INPUT");self.assertEqual(s["trace"][1]["novelty"],"PREVIOUS_OR_REPEATED")
    def test_duplicates_future_conflict_and_isolation(self):
        a=self.event(id="A");f=copy.deepcopy(a);f["available_at"]=100
        other=self.event(subject="SYNTHETIC.B",id="A")
        self.assertEqual(self.project([a,f,other],asof=1)["status"],"REJECTED")
        self.assertEqual(self.project([a,f,other],asof=1,subject="SYNTHETIC.B")["independent_credit"],1)
        different=self.event(self.grammar,id="G")
        s=self.project([a,copy.deepcopy(a),different,other],asof=1)
        self.assertEqual(s["audit"]["duplicate"],1);self.assertEqual(s["independent_credit"],1);self.assertEqual(len(s["trace"]),1)
        self.assertEqual(c.canonical(s),c.canonical(self.project([other,different,a,a],asof=1)))
    def test_asof_ties_and_exposure(self):
        a=self.event(id="A",time=1,available=100);b=self.event(id="B",time=2);t=self.event(role="TRANSFER",id="T",time=2)
        early=self.project([a,b,t],asof=2);self.assertEqual(early["audit"]["unavailable"],1);self.assertIsNone(early["trace"][0]["observation"])
        self.assertEqual(early["trace"][1]["novelty"],"NOVEL_DECLARED")
        late=self.project([a,b,t],asof=100);self.assertEqual(late["trace"][1]["novelty"],"PREVIOUS_OR_REPEATED")
        z=self.event(id="Z",time=2);s=self.project([b,z,t],asof=2)
        self.assertEqual([q["novelty"] for q in s["trace"] if q["declared_task_ref"]==b["task_ref"]],["UNKNOWN","UNKNOWN"])
        x=dict(event_id="X",subject_id="SYNTHETIC.A",kind="EXPOSURE",occurred_at=0,available_at=0,task_ref=b["task_ref"])
        s=self.project([x,b],asof=2);self.assertEqual(s["audit"]["exposure"],1);self.assertEqual(s["trace"][1]["novelty"],"PREVIOUS_OR_REPEATED")
    def test_delay_and_freshness(self):
        a=self.event(id="A",time=1);b=self.event(id="B",time=1);t=self.event(role="TRANSFER",out="INCORRECT",id="T",time=86401)
        s=self.project([a,b,t],asof=86401+604800)
        self.assertEqual(s["freshness"],"WITHIN_WINDOW");self.assertEqual(s["delayed"],[dict(earlier_event_ids=["A","B"],later_event_id="T",elapsed_seconds=86400,outcome="INCORRECT")])
        self.assertEqual(s["transfer_counts"]["INCORRECT"],1);self.assertEqual(s["consistency"],"MIXED_OR_PARTIAL")
        late=self.project([a,b,t],asof=86401+604801)
        self.assertEqual(late["freshness"],"OUTSIDE_WINDOW");self.assertEqual(late["independent_counts"],s["independent_counts"])
        single=self.project([a],asof=999999);self.assertEqual(single["delayed_status"],"NOT_OBSERVED");self.assertEqual(single["freshness"],"OUTSIDE_WINDOW")
    def test_invalid_event_and_tampered_explain(self):
        e=self.event();bad=copy.deepcopy(e);bad["event_id"]="BAD";bad["available_at"]=False
        unknown=copy.deepcopy(e);unknown["event_id"]="UNKNOWN";unknown["task_ref"]["stable_id"]="NOT.A.TASK";unknown["request"]["task_ref"]=copy.deepcopy(unknown["task_ref"])
        q=self.q(asof=1);ev=[e,bad,unknown,{}];s=self.x.project(ev,q)
        self.assertEqual(s["audit"]["invalid"],2);self.assertEqual(s["audit"]["unattributed_invalid"],1);self.assertEqual(s["independent_credit"],1)
        self.assertEqual(c.canonical(self.x.explain(s,ev,q)),c.canonical(s))
        tamper=copy.deepcopy(s);tamper["binding_sha256"]="0"*64
        self.assertEqual(self.x.explain(tamper,ev,q)["status"],"REJECTED")
        tamper=copy.deepcopy(s);tamper["independent_credit"]=True
        self.assertEqual(self.x.explain(tamper,ev,q)["status"],"REJECTED")
        tamper=copy.deepcopy(s);tamper["trace"][0]["request_sha256"]="0"*64
        self.assertEqual(self.x.explain(tamper,ev,q)["status"],"REJECTED")
    def test_manifest_pin_before_restore(self):
        m=rt.read(ROOT/"content/validation-manifest.json");m["record_count"]=84
        with self.assertRaises(ValueError):
            with rt.LearnerEvidenceConsumer(ARGS.archive,ARGS.aux,manifest=m,history_root=ARGS.history):pass

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("archive","aux","history"):p.add_argument(k,type=pathlib.Path)
    p.add_argument("--report",type=pathlib.Path)
    ARGS=p.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ActualTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    print("LM04_ACTUAL_TEST_GROUPS",result.testsRun,"failures",len(result.failures),"errors",len(result.errors))
    if result.wasSuccessful() and ARGS.report:
        report=dict(profile="ACTUAL_DEVELOPER_REGRESSION_NOT_INDEPENDENT_ORACLE",test_groups=result.testsRun,failures=0,errors=0,records=85,families=7,tasks=21,core_trajectories=4,snapshot_digests=ActualTests.snapshots,close=ActualTests.x.closed_receipt,actual_learner="NOT_TESTED",rights="HOLD",official="NONE")
        assert len(report["snapshot_digests"])==11
        ARGS.report.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    sys.exit(0 if result.wasSuccessful() else 1)
