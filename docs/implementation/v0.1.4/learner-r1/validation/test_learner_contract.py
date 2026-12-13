"""Structural contract tests using actual frozen record bytes, not a learner evaluator."""
import copy,json,pathlib,tempfile,unittest
import learner_contract as c
from jsonschema.exceptions import ValidationError
P=c.ROOT;PRIOR=P.parents[1]/"v0.1.3/curriculum-r1"
BAD=(ValueError,ValidationError,TypeError,KeyError)
def read(p):return c.strict_json(p.read_bytes())
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def ref(kind,id,owner="LM02"):return dict(package_id=c.PACKAGE,version=c.VERSION,kind=kind,owner=owner,stable_id=id)
def common():return rows(P/"common/rules.jsonl")+rows(P/"common/examples.jsonl")
POLICY=read(P/"common/policy.json")
class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.external={}
        for p in ("units","rubrics","tasks"):
            for r in rows(PRIOR/("content/"+p+".jsonl")):cls.external[c.key(c.own(r))]=r
        cls.bindings=[]
        for fid,s in sorted(c.selected_scope().items()):
            ts=[t for t in cls.external.values() if t["kind"]=="Task" and t["family_id"]==fid]
            t=ts[0];r=cls.external[c.key(t["rubric_ref"])]
            # Goal identity fixture is not evidence of actual canonical resolution.
            cls.external[c.key(t["goal_ref"])]=t["goal_ref"]
            cls.bindings.append(dict(ref("ConstructBinding","LM.BIND."+fid),schema_version=c.SCHEMA,status="CANDIDATE",qualification="NONE",rights="HOLD",provenance=common()[0]["provenance"],limitations=["Structural test only"],unit_ref=t["unit_ref"],family_id=fid,construct_key=t["construct_key"],goal_ref=t["goal_ref"],rubric_ref=t["rubric_ref"],rubric_sha256=c.digest(r),scope_id=s["id"],modality=t["modality"],tasks=[dict(task_ref=c.own(q),role=q["role"],task_sha256=c.digest(q),stimulus_sha256=c.digest(q["stimulus"])) for q in ts]))
        cls.b=cls.bindings[0];cls.t=cls.external[c.key(next(t["task_ref"] for t in cls.b["tasks"] if t["role"]=="INDEPENDENT"))]
    def contract(self,rr,full=True):return c.Contract(rr,lambda r:self.external.get(c.key(r)),lambda p:p["origin"]=="DESIGN" and p["commit"]=="49e6c1102630606252b08c8ae93345e01ae5f0c7" and p["path"]=="docs/implementation/v0.1.4/learner-r1/architecture-l2.md" and p["sha256"]==c.sha(P/"architecture-l2.md") and p["expected_id"]==p["locator"] and ("## "+p["locator"]) in (P/"architecture-l2.md").read_text(),full)
    def query(self,asof=0):return dict(subject_id="SYNTHETIC.A",binding_ref=c.own(self.b),as_of=asof,policy_ref=POLICY["policy_ref"])
    def event(self,id="E1",time=1,available=None,subject="SYNTHETIC.A"):
        t=c.own(self.t)
        return dict(event_id=id,subject_id=subject,kind="ATTEMPT",occurred_at=time,available_at=time if available is None else available,task_ref=t,request=dict(task_ref=t,response={},support_state="UNKNOWN",context={}),prior_exposure="UNKNOWN")
    def cold(self):
        return dict(status="PROJECTED",query=self.query(),policy_sha256=c.digest(POLICY),predecessor_sha=c.BASE,predecessor_manifest_sha256=c.BASE_MANIFEST,binding_sha256=c.digest(self.b),trace=[],audit=dict(duplicate=0,invalid=0,unattributed_invalid=0,hold=0,reject=0,exposure=0,unavailable=0),content_counts=[],independent_counts=dict.fromkeys(c.OUT,0),independent_credit=0,evidence_class="NO_DETERMINATE_CONTENT",consistency="NO_INDEPENDENT",multi_stimulus="NOT_ESTABLISHED",independent_stimuli={k:[] for k in c.OUT},novel_correct_stimuli=[],transfer_counts=dict.fromkeys(c.OUT,0),transfer_novel_counts=dict.fromkeys(c.OUT,0),last_independent_at=None,age_seconds=None,freshness="UNKNOWN",last_exposure_at=None,exposure_age_seconds=None,delayed_status="NOT_OBSERVED",delayed=[],error_status="NO_KNOWN_WRONG_OBSERVATION",hypotheses=[],measurement=dict(modality=self.b["modality"],goal_ref=self.b["goal_ref"],construct_key=self.b["construct_key"],observed_independent_correct=0,observed_independent_determinate=0,comparability="NOT_ESTABLISHED",unmeasured={k:"UNKNOWN_NOT_OBSERVED" for k in ("listening","speaking","handwriting","open_writing")}),rights="HOLD",learner_effect="NOT_TESTED",official="NONE")
    def test_common_rules(self):
        x=self.contract(common(),False);self.assertEqual(len(x.records),24)
        self.assertEqual({r["capability"] for r in common() if r["kind"]=="EvidenceRule"},{"M1","M2","M3","M4","M5"})
        self.assertEqual(c.validate_policy(POLICY),POLICY)
    def test_full_frozen_bindings(self):
        x=self.contract(common()+self.bindings);self.assertEqual((len(x.bindings),len(x.task_bindings)),(7,21))
        for field,value in [("scope_id","wrong"),("construct_key","wrong"),("rubric_sha256","0"*64),("modality","AUDIO")]:
            rr=copy.deepcopy(self.bindings);rr[0][field]=value
            with self.assertRaises(BAD):self.contract(common()+rr)
        rr=copy.deepcopy(self.bindings);rr[0]["tasks"][0]["stimulus_sha256"]="0"*64
        with self.assertRaises(BAD):self.contract(common()+rr)
        with self.assertRaises(BAD):self.contract(common()+self.bindings[:-1])
    def test_ref_provenance_and_rule_view(self):
        rr=common();rr[0]["positive_refs"]=[rr[0]["negative_refs"][0]]
        with self.assertRaises(BAD):self.contract(rr,False)
        rr=common();rr[0]["provenance"][0]["sha256"]="0"*64
        with self.assertRaises(BAD):self.contract(rr,False)
        rr=common();rr[0]["positive_refs"][0]["version"]="other"
        with self.assertRaises(BAD):self.contract(rr,False)
    def test_hypothesis_exact_pattern(self):
        b=self.b;t=self.t;r=self.external[c.key(t["rubric_ref"])]
        slot=next(q for q in r["rules"] if q["role"]==t["role"])["slots"][0]
        wrong=slot["known_wrong"][0]
        base=dict(schema_version=c.SCHEMA,status="CANDIDATE",qualification="NONE",rights="HOLD",provenance=common()[0]["provenance"],limitations=["test only"])
        ex=[]
        for v in ("POSITIVE","NEGATIVE"):
            ex.append(dict(base,**ref("Example","LM.TEST."+v),view=v,scenario="fixture",expected_property="bounded",rule_refs=[c.own(common()[0])],binding_ref=c.own(b),actual_status="NOT_RUN",learner_effect="NOT_TESTED"))
        h=dict(base,**ref("ErrorHypothesis","LM.TEST.H"),binding_ref=c.own(b),task_ref=c.own(t),rubric_ref=c.own(r),role=t["role"],slot_id=slot["slot_id"],known_wrong=wrong,observation="fixture",alternatives=[dict(candidate_id=k,description="fixture",support_conditions=["test"],disconfirm_conditions=["test"]) for k in ("A","B")],causal_status="UNKNOWN",example_refs=[c.own(v) for v in ex])
        self.contract(common()+self.bindings+ex+[h])
        for field,value in [("role","SUPPORT"),("known_wrong",slot["accepted"][0]),("slot_id","other"),("causal_status","CONFIRMED")]:
            bad=dict(h,**{field:value})
            with self.assertRaises(BAD):self.contract(common()+self.bindings+ex+[bad])
    def test_strict_json(self):
        for raw in [b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":1.0}',b'{"a":"\\ud800"}',b'\xff']:
            with self.assertRaises(BAD):c.strict_json(raw)
        for x in [{1:"x"},float("inf"),(1,2)]:
            with self.assertRaises(BAD):c.canonical(x)
        self.assertFalse(c.eq(True,1))
    def test_event_query_types(self):
        e=self.event();self.assertEqual(c.validate_event(e),e)
        for v in [True,1.0,-1,c.MAX_TIME+1]:
            with self.assertRaises(BAD):c.validate_event(dict(e,occurred_at=v))
        with self.assertRaises(BAD):c.validate_event(dict(e,available_at=0))
        with self.assertRaises(BAD):c.validate_event(dict(e,subject_id="real-user"))
        with self.assertRaises(BAD):c.validate_event(dict(e,event_id="E1\n"))
        with self.assertRaises(BAD):c.validate_event(dict(e,observation={}))
        x=copy.deepcopy(e);x["request"]["task_ref"]=dict(x["request"]["task_ref"],owner="wrong")
        with self.assertRaises(BAD):c.validate_event(x)
        self.assertEqual(c.validate_query(self.query(),POLICY),self.query())
        with self.assertRaises(BAD):c.validate_query(self.query(True),POLICY)
        with self.assertRaises(BAD):c.validate_query(dict(self.query(),policy_ref=c.own(common()[0])),POLICY)
    def test_duplicate_future_conflict_isolation(self):
        a=self.event();b=self.event("E2",2,100);d=self.event(subject="SYNTHETIC.B")
        s=c.partition_events([b,a,copy.deepcopy(a),d],10)
        self.assertEqual([e["subject_id"] for e in s["accepted"]],["SYNTHETIC.A","SYNTHETIC.B"])
        self.assertEqual(len(s["unavailable"]),1);self.assertEqual(s["duplicates"],{"SYNTHETIC.A":1})
        self.assertEqual(s,c.partition_events([d,a,a,b],10))
        f=dict(a,available_at=100);s=c.partition_events([a,f,d],10)
        self.assertEqual(s["conflicts"],["SYNTHETIC.A"]);self.assertEqual(s["accepted"],[d]);self.assertFalse(s["unavailable"])
        s=c.partition_events([a,dict(a,available_at=True),d],10)
        self.assertEqual(s["conflicts"],["SYNTHETIC.A"]);self.assertEqual(s["accepted"],[d])
    def test_invalid_and_tied_order(self):
        a=self.event("Z");b=self.event("A")
        s=c.partition_events([a,b,{},dict(self.event("BAD"),available_at=False)],1)
        self.assertEqual([x["event_id"] for x in s["accepted"]],["A","Z"])
        self.assertEqual(s["invalid"],{"SYNTHETIC.A":1});self.assertEqual(s["unattributed_invalid"],1)
    def test_cold_snapshot_and_refusal(self):
        s=self.cold();self.assertEqual(c.validate_snapshot(s,POLICY),s)
        self.assertEqual(c.validate_snapshot(c.refusal("conflict"),POLICY)["status"],"REJECTED")
        for field,v in [("independent_credit",True),("freshness","WITHIN_WINDOW"),("mastery",1),("last_independent_at",0)]:
            bad=dict(s,**{field:v})
            with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
        bad=copy.deepcopy(s);bad["content_counts"]=[dict(support_state="UNKNOWN",role="INDEPENDENT",outcome="CORRECT",count=1)];bad["evidence_class"]="NONINDEPENDENT_ONLY"
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
    def fixture_trace(self,event_id,time,role="INDEPENDENT",support="INDEPENDENT",outcome="CORRECT",novelty="NOVEL_DECLARED"):
        # Synthetic structural observation, not a real evaluator output.
        task=self.external[c.key(next(x["task_ref"] for x in self.b["tasks"] if x["role"]==role))]
        e=self.event(event_id,time);e["task_ref"]=c.own(task);e["request"]["task_ref"]=c.own(task)
        e["request"]["support_state"]=support;e["prior_exposure"]="NONE_REPORTED"
        slots=[dict(slot_id=k,outcome=outcome,reason="structural fixture") for k in task["response_slots"]]
        ob=dict(task_ref=c.own(task),rubric_ref=task["rubric_ref"],role=role,response_sha256=c.digest({}),response_outcome=outcome,support_state=support,evaluation_state="EVALUATED",independent_credit=(role!="SUPPORT" and support=="INDEPENDENT" and outcome=="CORRECT"),slots=slots,reason="fixture only",source_refs=task["provenance"],learner_effect="NOT_TESTED")
        return dict(event_id=event_id,event_sha256=c.digest(e),occurred_at=time,available_at=time,declared_task_ref=c.own(task),kind="ATTEMPT",status="EVALUATED",reason="fixture only",stimulus_sha256=c.digest(task["stimulus"]),request_sha256=c.digest(e["request"]),observation_sha256=c.digest(ob),observation=ob,declared_prior_exposure="NONE_REPORTED",novelty=novelty)
    def test_unknown_support_snapshot(self):
        s=self.cold();s["query"]=self.query(1)
        s["trace"]=[self.fixture_trace("E1",1,support="UNKNOWN")]
        s["content_counts"]=[dict(support_state="UNKNOWN",role="INDEPENDENT",outcome="CORRECT",count=1)]
        s["evidence_class"]="NONINDEPENDENT_ONLY";s["last_exposure_at"]=1;s["exposure_age_seconds"]=0
        c.validate_snapshot(s,POLICY)
        bad=copy.deepcopy(s);bad["trace"][0]["observation"]["independent_credit"]=True;bad["trace"][0]["observation_sha256"]=c.digest(bad["trace"][0]["observation"])
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
        bad=copy.deepcopy(s);bad["trace"][0]["available_at"]=2
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
    def test_delay_ties_and_distinct_stimuli(self):
        s=self.cold();s["query"]=self.query(86401)
        a=self.fixture_trace("A",1,novelty="UNKNOWN");b=self.fixture_trace("B",1,novelty="UNKNOWN");d=self.fixture_trace("D",86401,role="TRANSFER")
        s["trace"]=[a,b,d];s["content_counts"]=[dict(support_state="INDEPENDENT",role="INDEPENDENT",outcome="CORRECT",count=2),dict(support_state="INDEPENDENT",role="TRANSFER",outcome="CORRECT",count=1)]
        s["independent_counts"]["CORRECT"]=3;s["independent_credit"]=3;s["evidence_class"]="INDEPENDENT_MULTIPLE";s["consistency"]="ALL_CORRECT"
        s["independent_stimuli"]["CORRECT"]=sorted({a["stimulus_sha256"],d["stimulus_sha256"]});s["novel_correct_stimuli"]=[d["stimulus_sha256"]]
        s["transfer_counts"]["CORRECT"]=1;s["transfer_novel_counts"]["CORRECT"]=1;s["last_independent_at"]=86401;s["age_seconds"]=0;s["freshness"]="WITHIN_WINDOW"
        s["last_exposure_at"]=86401;s["exposure_age_seconds"]=0;s["delayed_status"]="OBSERVED";s["delayed"]=[dict(earlier_event_ids=["A","B"],later_event_id="D",elapsed_seconds=86400,outcome="CORRECT")]
        s["measurement"]["observed_independent_correct"]=3;s["measurement"]["observed_independent_determinate"]=3
        c.validate_snapshot(s,POLICY)
        bad=copy.deepcopy(s);bad["delayed"][0]["earlier_event_ids"]=["B"]
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
        bad=copy.deepcopy(s);bad["multi_stimulus"]="LIMITED_CONSISTENT_MULTI_STIMULUS"
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
        bad=copy.deepcopy(s);bad["novel_correct_stimuli"]=s["independent_stimuli"]["CORRECT"];bad["multi_stimulus"]="LIMITED_CONSISTENT_MULTI_STIMULUS"
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
    def known_refusal_trace(self,status="HOLD",event_id="H",time=1):
        t=self.fixture_trace(event_id,time)
        ob=t["observation"];ob.update(evaluation_state=status,response_outcome="UNKNOWN",independent_credit=False,slots=[],reason="known task refusal fixture")
        t.update(status=status,observation_sha256=c.digest(ob),reason="known task refusal fixture")
        return t
    def exposure_snapshot(self,first_status="HOLD"):
        s=self.cold();s["query"]=self.query(3)
        h=self.known_refusal_trace(first_status)
        a=self.fixture_trace("I",2,novelty="PREVIOUS_OR_REPEATED")
        b=self.fixture_trace("T",3,role="TRANSFER")
        s["trace"]=[h,a,b];s["audit"]["hold" if first_status=="HOLD" else "reject"]=1
        s["content_counts"]=[dict(support_state="INDEPENDENT",role="INDEPENDENT",outcome="CORRECT",count=1),dict(support_state="INDEPENDENT",role="TRANSFER",outcome="CORRECT",count=1)]
        s["independent_counts"]["CORRECT"]=2;s["independent_credit"]=2
        s["evidence_class"]="INDEPENDENT_MULTIPLE";s["consistency"]="ALL_CORRECT"
        s["independent_stimuli"]["CORRECT"]=sorted({a["stimulus_sha256"],b["stimulus_sha256"]})
        s["novel_correct_stimuli"]=[b["stimulus_sha256"]]
        s["transfer_counts"]["CORRECT"]=1;s["transfer_novel_counts"]["CORRECT"]=1
        s["last_independent_at"]=3;s["age_seconds"]=0;s["freshness"]="WITHIN_WINDOW"
        s["last_exposure_at"]=3;s["exposure_age_seconds"]=0
        s["measurement"]["observed_independent_correct"]=2;s["measurement"]["observed_independent_determinate"]=2
        return s
    def test_known_typed_refusal_retains_exposure(self):
        for state in ("HOLD","REJECT_INVALID_INPUT"):
            with self.subTest(state=state):
                s=self.exposure_snapshot(state);c.validate_snapshot(s,POLICY)
                bad=copy.deepcopy(s);bad["trace"][0]["stimulus_sha256"]=None;bad["trace"][0]["novelty"]="NOT_APPLICABLE"
                bad["trace"][1]["novelty"]="NOVEL_DECLARED";bad["novel_correct_stimuli"]=bad["independent_stimuli"]["CORRECT"];bad["multi_stimulus"]="LIMITED_CONSISTENT_MULTI_STIMULUS"
                with self.assertRaisesRegex(ValueError,"known-task observation missing stimulus identity"):c.validate_snapshot(bad,POLICY)
                bad=copy.deepcopy(s);bad["trace"][0]["novelty"]="NOT_APPLICABLE"
                with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
                bad=copy.deepcopy(s);bad["trace"][1]["novelty"]="NOVEL_DECLARED"
                bad["novel_correct_stimuli"]=bad["independent_stimuli"]["CORRECT"];bad["multi_stimulus"]="LIMITED_CONSISTENT_MULTI_STIMULUS"
                with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
    def test_unresolved_and_unavailable_refusal_controls(self):
        s=self.cold();s["query"]=self.query(1)
        t=self.known_refusal_trace("REJECT_INVALID_INPUT")
        ob=dict(evaluation_state="REJECT_INVALID_INPUT",response_outcome="UNKNOWN",independent_credit=False,reason="unresolved task",learner_effect="NOT_TESTED")
        t.update(observation=ob,observation_sha256=c.digest(ob),stimulus_sha256=None,novelty="NOT_APPLICABLE")
        s["trace"]=[t];s["audit"]["reject"]=1;c.validate_snapshot(s,POLICY)
        bad=copy.deepcopy(s);bad["trace"][0]["stimulus_sha256"]="a"*64;bad["trace"][0]["novelty"]="NOVEL_DECLARED";bad["last_exposure_at"]=1;bad["exposure_age_seconds"]=0
        with self.assertRaisesRegex(ValueError,"unresolved refusal cannot claim stimulus identity"):c.validate_snapshot(bad,POLICY)
        u=self.fixture_trace("U",2);u.update(status="NOT_AVAILABLE_AS_OF",observation=None,observation_sha256=None,novelty="NOT_APPLICABLE")
        s["trace"].append(u);s["audit"]["unavailable"]=1;c.validate_snapshot(s,POLICY)
        bad=copy.deepcopy(s);bad["trace"][1]["novelty"]="NOVEL_DECLARED"
        with self.assertRaises(BAD):c.validate_snapshot(bad,POLICY)
    def test_manifest_and_pin_path(self):
        rr=common();files=[]
        for p in (P/"common").glob("*.jsonl"):files.append(dict(path=str(p.relative_to(P)),sha256=c.sha(p),count=len(rows(p))))
        pins={"policy":c.sha(P/"common/policy.json")}
        manifest=dict(schema_version=c.SCHEMA,package_id=c.PACKAGE,version=c.VERSION,predecessor=dict(commit=c.BASE,tree=c.TREE,manifest_sha256=c.BASE_MANIFEST),input_pins=pins,files=files,record_count=len(rr),rights="HOLD")
        x=c.load_package(P,manifest,pins,lambda _:None,lambda _:True,False)
        self.assertEqual(len(x.records),24)
        for k,v in [("record_count",True),("input_pins",{"policy":"0"*64})]:
            with self.assertRaises(BAD):c.load_package(P,dict(manifest,**{k:v}),pins,lambda _:None,lambda _:True,False)
        for path in ("../common/policy.json","/etc/passwd","common//policy.json"):
            with self.assertRaises(BAD):c.checked(P,path,"0"*64)
if __name__=="__main__":unittest.main()
