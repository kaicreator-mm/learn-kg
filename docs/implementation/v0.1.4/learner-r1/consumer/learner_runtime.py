"""Actual read-only evidence adapter and deterministic bounded projection."""
from __future__ import annotations
import collections,copy,hashlib,pathlib,sys,zipfile
from jsonschema.exceptions import ValidationError
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1"
sys.path.insert(0,str(ROOT/"validation"))
import learner_contract as c
sys.path.insert(0,str(PRIOR/"consumer"))
import curriculum_runtime as rt

PAYLOAD_MANIFEST="428cfdc34dcf8e6d338ba2f48a62f047481dca39a56d91ea1cf1c97a7dd030e5"
ARCHIVE="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
DESIGN="49e6c1102630606252b08c8ae93345e01ae5f0c7"
DESIGN_PATH="docs/implementation/v0.1.4/learner-r1/architecture-l2.md"
INPUTS={"architecture":"architecture-l2.md","authoring":"content/authoring.json","intake-restore":"intake/restore-receipt.json","intake-selected-evidence":"intake/selected-evidence.json","policy":"common/policy.json"}
BAD=(ValueError,TypeError,KeyError,ValidationError,RecursionError,IndexError)
def require(condition,reason):
    if not condition:raise ValueError(reason)
def read(p):return c.strict_json(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p,h):
    b=p.read_bytes();require(sha(b)==h,"source byte pin mismatch");return b
def counts():return dict.fromkeys(c.OUT,0)

class LearnerEvidenceConsumer:
    def __init__(self,archive,aux_root,package_root=ROOT,manifest=None,history_root=None):
        self.archive=P(archive);self.aux=P(aux_root);self.root=P(package_root)
        self.history=P(history_root) if history_root is not None else None
        self.manifest=copy.deepcopy(manifest);self._prior=None;self._contract=None;self._policy=None
        self.closed_receipt=None
    def __enter__(self):
        if self._prior is not None:raise ValueError("already open")
        try:return self.open()
        except BaseException:
            self.close();raise
    def open(self):
        require(self._prior is None,"already open")
        self.closed_receipt=None
        require(self.history is not None,"exact historical root required")
        # Runtime uses the accepted source/content manifest, not a caller-selected variant.
        accepted=c.strict_json(pinned(self.root/"content/validation-manifest.json",PAYLOAD_MANIFEST))
        require(self.manifest is None or c.eq(self.manifest,accepted),"manifest differs from accepted payload")
        expected=accepted["input_pins"]
        require(set(expected)==set(INPUTS),"unexpected source pins")
        for k,f in INPUTS.items():pinned(self.root/f,expected[k])
        self._policy=c.validate_policy(read(self.root/"common/policy.json"))
        pinned(self.archive,ARCHIVE)
        release=c.strict_json(pinned(PRIOR/"release/candidate-manifest-r2.json",c.BASE_MANIFEST))
        require(len(release["package_files_sha256"])==49 and len(release["prior_auxiliary_files"])==10,"prior denominator")
        for f,h in release["package_files_sha256"].items():rt.checked(PRIOR,f,h)
        for a in release["prior_auxiliary_files"]:rt.checked(self.aux/a["commit"],a["path"],a["sha256"])
        self._prior=rt.CurriculumConsumer(self.archive,self.aux,manifest=read(PRIOR/"manifest.json"))
        try:
            self._prior.__enter__()
            old=self._prior._old
            require(len(old.rows)==476 and len(old.connections)==19 and len(self._prior._contract.records)==35,"prior record denominator")
            require(old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()==(53808,),"canonical count")
            provenance=self._sources()
            self._contract=c.load_package(self.root,accepted,expected,self._external,provenance)
            require(len(self._contract.records)==85 and len(self._contract.patterns)==4,"accepted content denominator")
            self._tasks={}
            for tk,bref in self._contract.task_bindings.items():
                b=self._contract.local(bref,"ConstructBinding");ref=dict(zip(c.REF_FIELDS,tk));t=self._prior._task(ref)
                entry=next(e for e in b["tasks"] if c.eq(e["task_ref"],ref))
                require(c.digest(t)==entry["task_sha256"] and c.digest(t["stimulus"])==entry["stimulus_sha256"],"actual task digest")
                self._tasks[tk]=(t,b,entry["stimulus_sha256"])
            return self
        except BaseException:
            self.close();raise
    def _external(self,ref):
        if ref["package_id"]=="curriculum":return self._prior._contract.local(ref,ref["kind"])
        old=self._prior._old
        if ref["package_id"]=="teaching":return old.sidecar.local(ref,ref["kind"])
        got=old.canonical_record(ref)["record"]
        return dict(got,**ref) if got is not None else None
    def _sources(self):
        # Re-resolve the accepted LM00 source ledger rather than trust claim-shaped values.
        selected=read(self.root/"intake/selected-evidence.json");known=set();cache={}
        def historical(loc):
            k=(loc["commit"],loc["path"],loc["sha256"])
            if k not in cache:cache[k]=c.checked(self.history/loc["commit"],loc["path"],loc["sha256"]).read_bytes().splitlines()
            line=loc["line"];require(1<=line<=len(cache[k]),"historical line")
            x=rt.c.strict_json(cache[k][line-1])
            require(all(x[f]==loc["ref"][f] for f in ("kind","owner","stable_id")) and sha(rt.canonical(x))==loc["record_sha256"],"historical identity")
            return x
        for a in selected["historical_anchors"]:
            l=a["locator"];x=historical(l)
            require(x["status"]==a["status"] and x["negative_boundary"]==a["boundary"],"historical boundary")
            for d in a["direct_dependencies"]:
                require(historical(d["locator"])["status"]==d["status"],"historical dependency")
                for loc in d["source_links"]:historical(loc)
            for pr in a["authoring_provenance"]:
                b=c.checked(self.history/l["commit"],pr["path"],pr["sha256"]).read_bytes()
                require(sha(rt.canonical(rt.pointer(rt.c.strict_json(b),pr["json_pointer"])))==pr["selected_value_sha256"],"historical pointer")
            known.add(c.digest(dict(origin="HISTORICAL_GIT",commit=l["commit"],path=l["path"],sha256=l["sha256"],locator="line:"+str(l["line"]),expected_id=l["ref"]["stable_id"])))
        old=self._prior._old
        with zipfile.ZipFile(self.archive) as z:
            for a in selected["archive_policy_anchors"]:
                raw=z.read(a["member"]);require(sha(raw)==a["member_sha256"],"archive member")
                v=rt.pointer(rt.c.strict_json(raw),a["json_pointer"])
                require(v["id"]==a["id"] and v["boundary"]==a["boundary"],"archive policy identity")
                for q in a["source_claims"]:
                    x=old.canonical_record(q["ref"])["record"]
                    require(x is not None and x["stable_id"]==q["ref"]["stable_id"] and sha(rt.canonical(x))==q["record_sha256"] and x["status"]==q["status"],"archive canonical claim")
                    for pr in q["provenance"]:
                        b=z.read(pr["member"]);require(sha(b)==pr["member_sha256"] and sha(rt.canonical(rt.pointer(rt.c.strict_json(b),pr["json_pointer"])))==pr["value_sha256"],"archive claim pointer")
                    for loc in q["locators"]:
                        rr=old.canonical_record(loc["locator_ref"])["record"];sr=old.canonical_record(loc["source_ref"])["record"]
                        require(rr is not None and sr is not None and sha(rt.canonical(rr))==loc["locator_sha256"] and sha(rt.canonical(sr))==loc["source_record_sha256"] and c.eq(rr["source_ref"],loc["source_ref"]),"archive locator")
                known.add(c.digest(dict(origin="ARCHIVE",archive_sha256=ARCHIVE,member=a["member"],member_sha256=a["member_sha256"],json_pointer=a["json_pointer"],expected_id=a["id"])))
        require(len(known)==11,"selected source denominator")
        scope=read(PRIOR/"scope/coverage-scope.json")
        def verify(v):
            if v["origin"] in ("HISTORICAL_GIT","ARCHIVE"):return c.digest(v) in known
            if v["origin"]=="DESIGN":
                if v["commit"]==DESIGN:
                    return v["path"]==DESIGN_PATH and v["sha256"]==c.sha(self.root/"architecture-l2.md") and v["expected_id"]==v["locator"] and "## "+v["locator"] in (self.root/"architecture-l2.md").read_text()
                if v["commit"]==rt.SCOPE_COMMIT and v["path"]=="docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json" and v["sha256"]==rt.PINS["scope"]:
                    q=rt.pointer(scope,v["locator"]);return q["id"]==v["expected_id"] and q["selected"] is True
                return False
            if v["origin"]=="PREDECESSOR":
                q=self._external(v["ref"]);return v["commit"]==c.BASE and q is not None and c.eq(c.own(q),v["ref"]) and c.digest(q)==v["record_sha256"]
            return False
        return verify
    def _require(self):
        if self._contract is None:raise ValueError("consumer not open")
        return self._contract
    def binding(self,ref):
        return self._require().local(ref,"ConstructBinding")
    def _observe(self,e,t):
        request=e["request"];ob=self._prior.evaluate(request)
        # A known, schema-valid request must produce a full typed prior observation.
        rt.c.validate_observation(ob)
        expected=dict(task_ref=c.own(t),rubric_ref=t["rubric_ref"],role=t["role"],response_sha256=c.digest(request["response"]),support_state=request["support_state"],source_refs=t["provenance"],learner_effect="NOT_TESTED")
        require(all(c.eq(ob[k],v) for k,v in expected.items()),"actual observation identity differs")
        explanation=self._prior.explain(request,ob)
        projected={k:v for k,v in ob.items() if k!="evaluation_state"};projected["status"]=ob["evaluation_state"]
        require(c.eq(explanation,projected),"actual prior explanation differs")
        return ob
    def project(self,events,query):
        con=self._require()
        try:
            c.validate_query(query,self._policy);b=self.binding(query["binding_ref"])
            partition=c.partition_events(events,query["as_of"])
        except BAD:return c.refusal("invalid query or event batch")
        subject=query["subject_id"];asof=query["as_of"]
        if subject in partition["conflicts"]:return c.refusal("conflicting event identity")
        trace=[];attempts={};unbound=0;selected_ids=set()
        for availability in ("accepted","unavailable"):
            for e in partition[availability]:
                if e["subject_id"]!=subject:continue
                actual=self._tasks.get(c.key(e["task_ref"]))
                if actual is None:
                    unbound+=1;continue
                t,eb,stim=actual
                if not c.eq(c.own(eb),c.own(b)):continue
                selected_ids.add(e["event_id"])
                attempt=e["kind"]=="ATTEMPT";ob=None
                if availability=="unavailable":
                    state="NOT_AVAILABLE_AS_OF";reason="event not available as of query"
                elif not attempt:
                    state="EXPOSURE";reason="declared possible encounter"
                else:
                    ob=self._observe(e,t);state=ob["evaluation_state"];reason=ob["reason"];attempts[e["event_id"]]=(e,t)
                trace.append(dict(event_id=e["event_id"],event_sha256=c.digest(e),occurred_at=e["occurred_at"],available_at=e["available_at"],declared_task_ref=e["task_ref"],kind=e["kind"],status=state,reason=reason,stimulus_sha256=stim,request_sha256=c.digest(e["request"]) if attempt else None,observation_sha256=c.digest(ob) if ob is not None else None,observation=ob,declared_prior_exposure=e["prior_exposure"] if attempt else None,novelty="NOT_APPLICABLE"))
        trace.sort(key=lambda t:(t["occurred_at"],t["event_id"]))
        encounters=collections.defaultdict(list)
        for t in trace:
            if t["status"]!="NOT_AVAILABLE_AS_OF":encounters[t["stimulus_sha256"]].append(t)
        for group in encounters.values():
            bytime=collections.Counter(t["occurred_at"] for t in group);first=min(bytime)
            for t in group:
                if t["kind"]!="ATTEMPT":continue
                declared=t["declared_prior_exposure"]
                t["novelty"]="PREVIOUS_OR_REPEATED" if declared=="EXPOSED" or t["occurred_at"]>first else "NOVEL_DECLARED" if declared=="NONE_REPORTED" and bytime[first]==1 else "UNKNOWN"
        last_exposure=max((t["occurred_at"] for g in encounters.values() for t in g),default=None)
        stat=collections.Counter(t["status"] for t in trace);content=collections.Counter()
        independent=counts();transfer=counts();transfer_novel=counts();stimuli={k:set() for k in c.OUT};novel=set();times=collections.defaultdict(list)
        hypotheses=[];wrong=False;credit=0
        for t in trace:
            if t["status"]!="EVALUATED":continue
            ob=t["observation"];out=ob["response_outcome"];support=ob["support_state"];role=ob["role"]
            content[(support,role,out)]+=1
            if support=="INDEPENDENT" and role!="SUPPORT":
                independent[out]+=1;credit+=int(ob["independent_credit"]);stimuli[out].add(t["stimulus_sha256"]);times[t["occurred_at"]].append(t)
                is_novel=t["novelty"]=="NOVEL_DECLARED"
                if out=="CORRECT" and is_novel:novel.add(t["stimulus_sha256"])
                if role=="TRANSFER":
                    transfer[out]+=1
                    if is_novel:transfer_novel[out]+=1
            if out in ("INCORRECT","PARTIAL"):
                wrong=True;e,task=attempts[t["event_id"]];r=self._external(task["rubric_ref"])
                norm=lambda v:rt.c.norm(v,r["normalization"])
                for slot in ob["slots"]:
                    if slot["outcome"]!="INCORRECT":continue
                    k=(c.key(ob["task_ref"]),c.key(ob["rubric_ref"]),role,slot["slot_id"],norm(e["request"]["response"][slot["slot_id"]]))
                    href=con.patterns.get(k)
                    if href is None:continue
                    h=con.local(href,"ErrorHypothesis")
                    require(c.eq(h["binding_ref"],c.own(b)),"hypothesis binding drift")
                    hypotheses.append(dict(event_id=t["event_id"],hypothesis_ref=href,task_ref=ob["task_ref"],rubric_ref=ob["rubric_ref"],slot_id=slot["slot_id"],known_wrong=h["known_wrong"],causal_status="UNKNOWN",alternative_ids=[a["candidate_id"] for a in h["alternatives"]]))
        n=sum(independent.values());ts=sorted(times);delayed=[]
        for earlier,later in zip(ts,ts[1:]):
            if later-earlier<self._policy["delay_seconds"]:continue
            for t in sorted(times[later],key=lambda x:x["event_id"]):
                delayed.append(dict(earlier_event_ids=sorted(x["event_id"] for x in times[earlier]),later_event_id=t["event_id"],elapsed_seconds=later-earlier,outcome=t["observation"]["response_outcome"]))
        last=ts[-1] if ts else None;age=None if last is None else asof-last
        klass="NO_DETERMINATE_CONTENT" if not content else "NONINDEPENDENT_ONLY" if not n else "INDEPENDENT_SINGLE" if n==1 else "INDEPENDENT_MULTIPLE"
        consistency="NO_INDEPENDENT" if not n else "ALL_CORRECT" if independent["CORRECT"]==n else "ALL_INCORRECT" if independent["INCORRECT"]==n else "MIXED_OR_PARTIAL"
        multi="LIMITED_CONSISTENT_MULTI_STIMULUS" if len(novel)>=self._policy["minimum_novel_correct_stimuli"] and not independent["INCORRECT"] and not independent["PARTIAL"] else "NOT_ESTABLISHED"
        audit=dict(duplicate=sum(d["count"] for d in partition["duplicate_events"] if d["subject_id"]==subject and d["event_id"] in selected_ids),invalid=partition["invalid"].get(subject,0)+unbound,unattributed_invalid=partition["unattributed_invalid"],hold=stat["HOLD"],reject=stat["REJECT_INVALID_INPUT"],exposure=stat["EXPOSURE"],unavailable=stat["NOT_AVAILABLE_AS_OF"])
        result=dict(status="PROJECTED",query=copy.deepcopy(query),policy_sha256=c.digest(self._policy),predecessor_sha=c.BASE,predecessor_manifest_sha256=c.BASE_MANIFEST,binding_sha256=c.digest(b),trace=trace,audit=audit,
          content_counts=[dict(support_state=k[0],role=k[1],outcome=k[2],count=v) for k,v in sorted(content.items())],
          independent_counts=independent,independent_credit=credit,evidence_class=klass,consistency=consistency,multi_stimulus=multi,independent_stimuli={k:sorted(v) for k,v in stimuli.items()},novel_correct_stimuli=sorted(novel),transfer_counts=transfer,transfer_novel_counts=transfer_novel,
          last_independent_at=last,age_seconds=age,freshness="UNKNOWN" if age is None else "WITHIN_WINDOW" if age<=self._policy["freshness_seconds"] else "OUTSIDE_WINDOW",last_exposure_at=last_exposure,exposure_age_seconds=None if last_exposure is None else asof-last_exposure,delayed_status="OBSERVED" if delayed else "NOT_OBSERVED",delayed=delayed,error_status="CANDIDATES_PRESENT" if hypotheses else "UNKNOWN_NO_BOUND_HYPOTHESIS" if wrong else "NO_KNOWN_WRONG_OBSERVATION",hypotheses=hypotheses,
          measurement=dict(modality=b["modality"],goal_ref=b["goal_ref"],construct_key=b["construct_key"],observed_independent_correct=independent["CORRECT"],observed_independent_determinate=n,comparability="NOT_ESTABLISHED",unmeasured={k:"UNKNOWN_NOT_OBSERVED" for k in ("listening","speaking","handwriting","open_writing")}),rights="HOLD",learner_effect="NOT_TESTED",official="NONE")
        return c.validate_snapshot(result,self._policy)
    def explain(self,snapshot,events,query):
        self._require()
        try:c.validate_snapshot(snapshot,self._policy);supplied=c.canonical(snapshot)
        except BAD:return c.refusal("invalid snapshot")
        actual=self.project(events,query)
        if c.canonical(actual)!=supplied:return c.refusal("snapshot differs from exact projection")
        return copy.deepcopy(actual)
    def close(self):
        prior=self._prior;self._contract=None;self._prior=None;self._policy=None;self._tasks={}
        if prior is not None:
            prior.close();self.closed_receipt=prior.closed_receipt
    def __exit__(self,*args):self.close()
