"""Bounded read-only curriculum consumer. No independent oracle, network or learner state."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,pathlib,sys
from jsonschema.exceptions import ValidationError

P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
REPO=ROOT.parents[3]
PRIOR=ROOT.parents[1]/"v0.1.2/teaching-knowledge-r1"
sys.path.insert(0,str(ROOT/"validation"))
import curriculum_contract as c

# Accepted CT01/CT03 exact bytes; CT06 owns final release manifest.
FILES={
 "common/flows.jsonl":("9961766ddebd2fdf3906c5672073f4fed24d3843100f64371ce8bd9a3f1425ed",1),
 "content/units.jsonl":("4b919b41e7fdf80ee7dd9147faed23f03ddc806d4f3e3d71a5694bcc4adc160d",6),
 "content/tasks.jsonl":("2e6bb9a89781a6a7c1c6e0a890166721478b797ca707a40294c6fbb697ee8f88",21),
 "content/rubrics.jsonl":("5b13a5d6be3fcdd1878fbcc921310106fe613a3586963f99d63d3f3388d17339",7),
}
PINS={"scope":"d37d962d7cc7cb468a381a426f85561af967037448d8c11ae0605eff50c75e68",
      "predecessor_release":"57bc364d7801b1f781c0683678673ef954c0559f332c12235afdd3587c75a90b"}
FLOW_COMMIT="ee67b3639cd9a26c28cfeaa6e650aafd54369e1d"
SCOPE_COMMIT="e2763d702cc71c3e6d93331d2744122ba3afef0d"
FLOW_SHA="18c22dcab361da518246ec158e14239024ebddc6a9fd41a29d38f524b16e87a5"
CATS={"FORM":"characters","GRAMMAR":"grammar","READING":"reading","CONTROLLED_TEXT_PRODUCTION":"writing"}
CONTEXT_KEYS={"audience","goal_mode","material","material_available","support_allowed"}
def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(p):return c.digest(P(p).read_bytes())
def pointer(obj,path):
    for k in path.split("/")[1:]:
        k=k.replace("~1","/").replace("~0","~")
        obj=obj[int(k)] if isinstance(obj,list) else obj[k]
    return obj
def checked(root,name,expected):
    p=c.inside(root,name)
    if sha(p)!=expected:raise ValueError("pinned bytes differ: "+name)
    return p
def refusal(reason,state="REJECT_INVALID_INPUT"):
    # No invented task/rubric identity for malformed or unresolved requests.
    return {"evaluation_state":state,"response_outcome":"UNKNOWN","independent_credit":False,"reason":reason,"learner_effect":"NOT_TESTED"}
def predecessor_class(root):
    spec=importlib.util.spec_from_file_location("learnkg_frozen_teaching_runtime",root/"consumer/runtime.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m.Consumer
class CurriculumConsumer:
    def __init__(self,archive,aux_root,root=ROOT,predecessor=PRIOR,manifest=None):
        self.root=P(root);self.prior=P(predecessor);self.archive=P(archive);self.aux=P(aux_root)
        self.manifest=copy.deepcopy(manifest);self._old=None;self._contract=None;self.closed_receipt=None
    def __enter__(self):
        if self._old is not None:raise ValueError("already open")
        try:return self.open()
        except BaseException:
            self.close();raise
    def open(self):
        if self._old is not None:raise ValueError("already open")
        release=c.strict_json(checked(self.prior,"release/candidate-manifest-r2.json",PINS["predecessor_release"]).read_bytes())
        for f,h in release["package_files_sha256"].items():checked(self.prior,f,h)
        for a in release["auxiliary_files"]:checked(self.aux/a["commit"],a["path"],a["sha256"])
        self._scope=c.strict_json(checked(self.root,"scope/coverage-scope.json",PINS["scope"]).read_bytes())
        if len(self._scope["rows"])!=24 or len({r["id"] for r in self._scope["rows"]})!=24:raise ValueError("scope denominator")
        self._selected={r["family_id"]:r for r in self._scope["rows"] if r["selected"]}
        if len(self._selected)!=7:raise ValueError("selected denominator")
        self._old=predecessor_class(self.prior)(self.archive,self.prior,self.aux)
        try:
            self._old.__enter__()
            # Actual pinned predecessor, no exported index substitute.
            def external(ref):
                if ref["package_id"]=="teaching":
                    try:return self._old.sidecar.local(ref,ref["kind"])
                    except (ValueError,KeyError,ValidationError):return None
                got=self._old.canonical_record(ref)
                if got["record"] is None:return None
                return dict(got["record"],**ref)
            def provenance(s):
                if s["commit"]==FLOW_COMMIT:
                    return (s["expected_id"]=="L1_TEACHING_TASK_FLOW" and s["path"]=="docs/implementation/v0.1.3/curriculum-r1/product-design.md" and s["sha256"]==FLOW_SHA and s["locator"] in checked(self.root,"product-design.md",FLOW_SHA).read_text())
                if s["commit"]!=SCOPE_COMMIT or s["path"]!="docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json" or s["sha256"]!=PINS["scope"]:return False
                try:r=pointer(self._scope,s["locator"])
                except (ValueError,IndexError,KeyError,TypeError):return False
                return r["id"]==s["expected_id"] and r["selected"]
            pins=dict(PINS)
            pins.update({"canonical_archive":self._old.pins["canonical_archive"]})
            expected=dict(schema_version=c.SCHEMA,package_id=c.PACKAGE,version=c.VERSION,predecessor=c.BASE,
                input_pins=[dict(id=k,sha256=v) for k,v in sorted(pins.items())],
                files=[dict(path=k,sha256=v[0],count=v[1]) for k,v in FILES.items()],record_count=35,rights="HOLD")
            manifest=expected if self.manifest is None else self.manifest
            if manifest!=expected:raise ValueError("content manifest does not equal accepted input set")
            self._contract=c.load_package(self.root,manifest,pins,external,provenance)
            for t in self._contract.records.values():
                if t["kind"]!="Task":continue
                row=self._selected[t["family_id"]]
                if t["goal_ref"]!=row["goal_refs"][0] or t["unit_ref"]["stable_id"]!=row["unit_id"]:raise ValueError("scope task binding")
                case=external(row["case_ref"]);method=external(row["method_ref"])
                if not case or not method or case["method_ref"]!=row["method_ref"] or case["goal_refs"]!=row["goal_refs"] or method["goal_refs"]!=row["goal_refs"]:raise ValueError("scope method/case binding")
                if case["modality"]!=t["modality"] or method["conditions"]!=row["conditions"] or method["contraindications"]!=row["contraindications"]:raise ValueError("scope conditions drift")
                for p in row["source_refs"]+[e["source_ref"] for e in row["research"]]:
                    obj=c.strict_json(checked(self.aux/p["commit"],p["path"],p["sha256"]).read_bytes())
                    v=pointer(obj,p["json_pointer"])
                    if p["expected_id"] not in [v.get(k) for k in ("id","fixture_id","stable_id","source_id")] and p["json_pointer"].split("/")[-1]!=p["expected_id"]:raise ValueError("source locator identity")
            return self
        except BaseException:
            self.close();raise
    def _require(self):
        if self._contract is None:raise ValueError("consumer not open")
        return self._contract
    def _task(self,ref):
        return self._require().local(ref,"Task")
    def _gate(self,t,context):
        row=self._selected[t["family_id"]]
        if not isinstance(context,dict) or set(context)-CONTEXT_KEYS:return "REJECT_INVALID_INPUT","invalid context fields"
        if any(k not in context or context[k] is None for k in CONTEXT_KEYS):return "HOLD","missing context"
        if type(context["material_available"]) is not bool or type(context["support_allowed"]) is not bool or any(type(context[k]) is not str for k in ("audience","goal_mode","material")):return "REJECT_INVALID_INPUT","invalid context values"
        if not context["material_available"] or t["material_status"]!="AVAILABLE":return "HOLD","material missing or held"
        if not c.Contract.eligible(t) or t["modality"] not in ("TEXT","KEYBOARD"):return "HOLD","unsupported material or task"
        if context["audience"]!="ADULT" or context["goal_mode"]!=row["conditions"][0]["value"] or context["material"]!=t["modality"]:return "HOLD","context not applicable"
        if context["support_allowed"]!=t["support_allowed"]:return "HOLD","support permission conflicts with task role"
        # Frozen method preflight is explicitly the independent target-eligibility
        # query (support_allowed=False). SUPPORT is a distinct authored practice
        # task; it never receives an inherited independent recommendation/credit.
        prior_ctx={k:context[k] for k in ("audience","goal_mode","material")}
        prior_ctx["support_allowed"]=False
        pre=self._old.execution_preflight(t["goal_ref"],CATS[row["category"]],row["level"],prior_ctx)
        if pre["status"]!="MATERIAL_READY" or pre["actual_modality"]!=t["modality"]:return "HOLD","prior target preflight "+pre["status"]
        if not any(self._old.tc.own(m["method"])==row["method_ref"] and any(self._old.tc.own(x)==row["case_ref"] for x in m["cases"]) for m in pre["query"]["matches"]):return "HOLD","exact prior method/case not ready"
        return "READY","source-bound bounded task"
    def unit(self,ref,context=None):
        try:u=self._require().local(ref,"Unit")
        except (ValueError,KeyError,TypeError,ValidationError):return refusal("invalid unit identity")
        if not c.Contract.eligible(u):return refusal("unit held","HOLD")
        flow=self._require().local(u["flow_ref"],"Flow")
        # Unit catalog is descriptive, not a readiness or scoring claim.
        return copy.deepcopy({"status":"CANDIDATE","unit_ref":c.own(u),"level":u["level"],"goal_refs":u["goal_refs"],"families":[{"family_id":f["family_id"],"tasks":f["tasks"]} for f in u["families"]],"sequence":u["sequence_rationale"],"alternative":u["alternative_route"],"steps":flow["steps"],"limitations":u["limitations"],"learner_effect":"NOT_TESTED"})
    def present(self,ref,context):
        try:t=self._task(ref)
        except (ValueError,KeyError,TypeError,ValidationError):return refusal("invalid task identity")
        st,reason=self._gate(t,context)
        if st!="READY":return refusal(reason,st)
        # Deliberate allowlist: do not return rubric, old teaching case, accepted
        # values, independent fixtures, or any scoring rule.
        return copy.deepcopy({"status":"READY","task_ref":c.own(t),"role":t["role"],"stimulus":t["stimulus"],"prompt":t["prompt"],"response_slots":t["response_slots"],"support_allowed":t["support_allowed"],"modality":t["modality"],"learner_effect":"NOT_TESTED"})
    def evaluate(self,request):
        try:
            c.validate_response(request)
            # Strict UTF-8 serialization before producing a hash or observation.
            canonical(request)
            response_hash=c.digest(canonical(request["response"]))
            t=self._task(request["task_ref"])
        except (ValueError,KeyError,TypeError,ValidationError,RecursionError):return refusal("invalid response or task identity")
        r=self._require().local(t["rubric_ref"],"Rubric")
        rule=self._require().rule_for(c.own(t),c.own(r),t["role"])
        support=request["support_state"]
        def result(state,reason,outcome="UNKNOWN",slots=None):
            ob=dict(task_ref=c.own(t),rubric_ref=c.own(r),role=t["role"],
                response_sha256=response_hash,
                response_outcome=outcome,support_state=support,evaluation_state=state,
                independent_credit=state=="EVALUATED" and outcome=="CORRECT" and support=="INDEPENDENT" and t["role"]!="SUPPORT",
                slots=slots or [],reason=reason,source_refs=copy.deepcopy(t["provenance"]),learner_effect="NOT_TESTED")
            return c.validate_observation(ob)
        st,reason=self._gate(t,request["context"])
        if st!="READY":return result(st,reason)
        # Unknown support provenance is orthogonal to determinate content.
        # SUPPORT practice still requires the declared assistance observation.
        # The result credit gate already requires INDEPENDENT support.
        if t["role"]=="SUPPORT" and support!="ASSISTED":return result("HOLD","support role requires assisted observation")
        response=request["response"];keys=set(response);expected=set(t["response_slots"])
        if keys-expected:return result("REJECT_INVALID_INPUT","unexpected response slots")
        if keys!=expected:return result("HOLD","missing response slots")
        outcomes=[]
        for s in rule["slots"]:
            v=c.norm(response[s["slot_id"]],r["normalization"])
            if v in [c.norm(x,r["normalization"]) for x in s["accepted"]]:o="CORRECT"
            elif v in [c.norm(x,r["normalization"]) for x in s["known_wrong"]]:o="INCORRECT"
            else:return result("HOLD","unrecognized or open response")
            outcomes.append(dict(slot_id=s["slot_id"],outcome=o,reason="bounded slot match" if o=="CORRECT" else "explicit known wrong"))
        kinds={s["outcome"] for s in outcomes}
        outcome=next(iter(kinds)) if len(kinds)==1 else "PARTIAL"
        if outcome=="PARTIAL" and not rule["partial_allowed"]:return result("HOLD","partial not permitted by task rubric")
        return result("EVALUATED","bounded task and role observation",outcome,outcomes)
    def explain(self,request,observation):
        # Validate before exact typed comparison: Python bool == int is not
        # JSON identity. A refusal has no fabricated task or hash.
        try:
            if not isinstance(observation,dict):raise ValueError("observation object required")
            if "task_ref" in observation:
                c.validate_observation(observation)
            else:
                if set(observation)!={"evaluation_state","response_outcome","independent_credit","reason","learner_effect"}:raise ValueError("invalid refusal shape")
                if observation["evaluation_state"] not in ("HOLD","REJECT_INVALID_INPUT") or observation["response_outcome"]!="UNKNOWN" or observation["independent_credit"] is not False or type(observation["reason"]) is not str or not observation["reason"] or observation["learner_effect"]!="NOT_TESTED":raise ValueError("invalid refusal fields")
            supplied=canonical(observation)
        except (ValueError,KeyError,TypeError,ValidationError,RecursionError):
            return refusal("invalid observation shape or encoding")
        actual=self.evaluate(request)
        if canonical(actual)!=supplied:return refusal("observation differs from exact request")
        if "task_ref" not in actual:return copy.deepcopy(actual)
        return copy.deepcopy({"status":actual["evaluation_state"],"task_ref":actual["task_ref"],"rubric_ref":actual["rubric_ref"],"role":actual["role"],"response_sha256":actual["response_sha256"],"response_outcome":actual["response_outcome"],"support_state":actual["support_state"],"independent_credit":actual["independent_credit"],"slots":actual["slots"],"reason":actual["reason"],"source_refs":actual["source_refs"],"learner_effect":"NOT_TESTED"})
    def coverage(self):
        self._require()
        return {"fixed_denominator":24,"rows":[{"id":r["id"],"status":"PARTIAL" if r["selected"] else "SOURCE_GAP" if r["status"]=="SOURCE_GAP" else "NOT_STARTED","family_id":r["family_id"],"reason":"authored; independent joint evidence pending CT06" if r["selected"] else r["reason"]} for r in self._scope["rows"]],"learner_effect":"NOT_TESTED","rights":"HOLD"}
    def close(self):
        old=self._old
        self._contract=None;self._old=None
        if old is not None:
            old.close();self.closed_receipt=old.closed_receipt
    def __exit__(self,*args):self.close()
