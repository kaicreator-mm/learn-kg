"""Strict version-local curriculum contract; no scoring or mutation of predecessor."""
import hashlib
import json
from pathlib import Path
from collections import Counter
from jsonschema import Draft202012Validator

PACKAGE="curriculum"
VERSION="0.1.3-curriculum-r1"
SCHEMA="learn-kg-curriculum-1"
KEYS=("package_id","version","kind","owner","stable_id")
ROLES=("SUPPORT","INDEPENDENT","TRANSFER")
OUTCOMES=("CORRECT","INCORRECT","PARTIAL","UNKNOWN")
SUPPORT=("ASSISTED","INDEPENDENT","UNKNOWN")
BASE="09a425973996d3a42a4e63f45177b533b5d602c2"
def enum(*x): return {"enum":list(x)}
def array(x,minimum=1): return {"type":"array","items":x,"minItems":minimum,"uniqueItems":True}
def obj(p,optional=()):
    return {"type":"object","properties":p,"required":[k for k in p if k not in optional],"additionalProperties":False}
S={"type":"string","minLength":1}
ID={"type":"string","pattern":"^[A-Za-z0-9_.-]+$"}
HEX={"type":"string","pattern":"^[0-9a-f]{64}$"}
SHA={"type":"string","pattern":"^[0-9a-f]{40}$"}
REF=obj({k:ID for k in KEYS})
SOURCE=obj({"commit":SHA,"path":S,"sha256":HEX,"locator":S,"expected_id":S,"origin":enum("SOURCE","RESEARCH","DESIGN")})
FAMILY=obj({"family_id":ID,"goal_ref":REF,"rubric_ref":REF,"tasks":array(REF,3)})
SLOT=obj({"slot_id":ID,"accepted":array(S),"known_wrong":array(S,0)})
RULE=obj({"task_ref":REF,"role":enum(*ROLES),"slots":array(SLOT),"partial_allowed":{"type":"boolean"}})
COMMON={"schema_version":enum(SCHEMA),"package_id":enum(PACKAGE),"version":enum(VERSION),"owner":ID,"stable_id":ID,"status":enum("CANDIDATE","HOLD"),"qualification":enum("NONE","SCOPED_RESEARCH_CANDIDATE"),"rights":enum("HOLD"),"layer":enum("GENERAL_PEDAGOGY","LANGUAGE_PEDAGOGY","HSK_PEDAGOGY","SUBJECT_REF"),"provenance":array(SOURCE),"limitations":array(S)}
LEVEL={"type":"integer","minimum":1,"maximum":6}
def record(kind,fields): return obj(dict(COMMON,kind=enum(kind),**fields))
def schema():
    return {"$schema":"https://json-schema.org/draft/2020-12/schema","oneOf":[
      record("Unit",{"level":LEVEL,"goal_refs":array(REF),"teaching_case_refs":array(REF),"flow_ref":REF,"families":array(FAMILY),"sequence_rationale":S,"alternative_route":S,"conditions":array(S,0),"completion_observation":S}),
      record("Task",{"unit_ref":REF,"family_id":ID,"role":enum(*ROLES),"goal_ref":REF,"rubric_ref":REF,"construct_key":ID,"modality":enum("TEXT","KEYBOARD","ACTUAL_AUDIO_REQUIRED","LIVE_SPEECH_REQUIRED"),"material_status":enum("AVAILABLE","MISSING","UNKNOWN"),"stimulus":S,"prompt":S,"response_slots":array(ID),"support_allowed":{"type":"boolean"},"conditions":array(S,0)}),
      record("Rubric",{"unit_ref":REF,"family_id":ID,"construct_key":ID,"goal_ref":REF,"construct_definition":S,"normalization":enum("EXACT","TRIM"),"rules":array(RULE,3),"unknown_policy":enum("UNKNOWN_HOLD"),"limitations_extra":S}),
      record("Flow",{"steps":array(enum("INTRODUCE","MODEL","SUPPORT","FADE","INDEPENDENT","OBSERVE","TRANSFER"),7),"entry":S,"stop":S,"alternative":S,"observation_boundary":S})]}
MANIFEST=obj({"schema_version":enum(SCHEMA),"package_id":enum(PACKAGE),"version":enum(VERSION),"predecessor":enum(BASE),"input_pins":array(obj({"id":S,"sha256":HEX})),"files":array(obj({"path":S,"sha256":HEX,"count":{"type":"integer","minimum":1}})),"record_count":{"type":"integer","minimum":1},"rights":enum("HOLD")})
def strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    def constant(x): raise ValueError("nonfinite JSON")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
def key(r): return tuple(r[k] for k in KEYS)
def own(r): return {k:r[k] for k in KEYS}
def digest(raw): return hashlib.sha256(raw).hexdigest()
def inside(root,name):
    root=Path(root).resolve()
    p=Path(name)
    if p.is_absolute() or ".." in p.parts: raise ValueError("unsafe path")
    f=(root/p).resolve(strict=True)
    if not f.is_relative_to(root) or not f.is_file(): raise ValueError("outside package")
    return f
def norm(value,policy):
    return value.strip() if policy=="TRIM" else value
class Contract:
    """external(ref) -> exact record or None; provenance(source) -> verified bool.
    Both callbacks required; caller must bind them to actual predecessor/auxiliary bytes.
    """
    def __init__(self,records,external,provenance):
        self.records={}
        self.external=external
        self.provenance=provenance
        validator=Draft202012Validator(schema())
        for r in records:
            validator.validate(r)
            k=key(r)
            if k in self.records: raise ValueError("duplicate record identity")
            if r["status"]=="HOLD" and r["qualification"]!="NONE": raise ValueError("HOLD qualification")
            if not all(provenance(s) is True for s in r["provenance"]): raise ValueError("unverified provenance")
            self.records[k]=r
        for r in records:
            if r["kind"]=="Flow": self.check_flow(r)
            if r["kind"]=="Unit": self.check_unit(r)
        for r in records:
            if r["kind"] in ("Task","Rubric"):
                u=self.local(r["unit_ref"],"Unit")
                fs=[f for f in u["families"] if f["family_id"]==r["family_id"]]
                if len(fs)!=1: raise ValueError("unknown family")
                f=fs[0]
                if r["owner"]!=u["owner"] or r["goal_ref"]!=f["goal_ref"]: raise ValueError("family ownership/goal")
                if r["kind"]=="Task" and own(r) not in f["tasks"]: raise ValueError("orphan task")
                if r["kind"]=="Rubric" and own(r)!=f["rubric_ref"]: raise ValueError("orphan rubric")
        families=[(r["owner"],f["family_id"]) for r in records if r["kind"]=="Unit" for f in r["families"]]
        constructs=[(r["owner"],r["construct_key"]) for r in records if r["kind"]=="Rubric"]
        if len(set(families))!=len(families): raise ValueError("duplicate family namespace")
        if len(set(constructs))!=len(constructs): raise ValueError("duplicate construct namespace")
    def local(self,ref,kind):
        Draft202012Validator(REF).validate(ref)
        r=self.records.get(key(ref))
        if r is None or r["kind"]!=kind: raise ValueError("invalid local "+kind+" identity")
        return r
    def prior(self,ref,kinds):
        Draft202012Validator(REF).validate(ref)
        if ref["package_id"]==PACKAGE or ref["kind"] not in kinds: raise ValueError("wrong prior kind")
        r=self.external(ref)
        if not isinstance(r,dict) or any(r.get(k)!=ref[k] for k in KEYS): raise ValueError("unresolved exact prior ref")
        return r
    @staticmethod
    def eligible(r): return r.get("status")=="CANDIDATE" and r.get("qualification")=="SCOPED_RESEARCH_CANDIDATE"
    def check_flow(self,r):
        if r["steps"]!=["INTRODUCE","MODEL","SUPPORT","FADE","INDEPENDENT","OBSERVE","TRANSFER"]: raise ValueError("flow order")
    def check_unit(self,u):
        flow=self.local(u["flow_ref"],"Flow")
        goals=[self.prior(g,("Goal","Competency","Sense","HanCharacter","Construction","SourceMembership","LearningObject")) for g in u["goal_refs"]]
        cases=[self.prior(c,("ApplicationCase",)) for c in u["teaching_case_refs"]]
        if self.eligible(u) and (not self.eligible(flow) or any(g.get("status")!="CANDIDATE" for g in goals) or any(not self.eligible(c) or c.get("material_availability")!="AVAILABLE" for c in cases)): raise ValueError("ineligible dependency")
        for f in u["families"]:
            if f["goal_ref"] not in u["goal_refs"]: raise ValueError("family goal not in unit")
            if not any(f["goal_ref"] in c.get("goal_refs",[]) for c in cases): raise ValueError("family lacks bound teaching case")
            rubric=self.local(f["rubric_ref"],"Rubric")
            ts=[self.local(t,"Task") for t in f["tasks"]]
            if len(ts)!=3 or Counter(t["role"] for t in ts)!=Counter(ROLES): raise ValueError("family roles")
            if len({t["stimulus"] for t in ts})!=3: raise ValueError("reused stimulus")
            for r in [rubric,*ts]:
                if r["unit_ref"]!=own(u) or r["family_id"]!=f["family_id"] or r["owner"]!=u["owner"] or r["goal_ref"]!=f["goal_ref"]: raise ValueError("family binding")
            if self.eligible(u) and (not self.eligible(rubric) or any(not self.eligible(t) or t["material_status"]!="AVAILABLE" for t in ts)): raise ValueError("ineligible task/rubric")
            rules=rubric["rules"]
            if len(rules)!=3 or {key(r["task_ref"]) for r in rules}!={key(own(t)) for t in ts}: raise ValueError("rule coverage")
            for t in ts:
                if t["rubric_ref"]!=own(rubric) or t["construct_key"]!=rubric["construct_key"]: raise ValueError("task rubric mismatch")
                if t["support_allowed"]!=(t["role"]=="SUPPORT"): raise ValueError("support role mismatch")
                r=next(r for r in rules if r["task_ref"]==own(t))
                if r["role"]!=t["role"]: raise ValueError("rule role mismatch")
                if len(r["slots"])!=len(t["response_slots"]) or {s["slot_id"] for s in r["slots"]}!=set(t["response_slots"]): raise ValueError("response slot coverage")
                if r["partial_allowed"] and len(r["slots"])<2: raise ValueError("partial requires multiple slots")
                for s in r["slots"]:
                    a=[norm(v,rubric["normalization"]) for v in s["accepted"]]
                    b=[norm(v,rubric["normalization"]) for v in s["known_wrong"]]
                    if "" in a+b or len(set(a+b))!=len(a+b): raise ValueError("overlapping or empty normalized answers")
            # Different roles require distinguishable complete accepted-answer
            # vectors. Compare normalized value sets, not author-selected slot IDs.
            # Shared tokens in otherwise distinct vectors are permitted.
            vectors=[tuple(sorted(tuple(sorted(norm(v,rubric["normalization"]) for v in slot["accepted"]))
                                  for slot in rule["slots"])) for rule in rules]
            if len(set(vectors))!=len(vectors): raise ValueError("cross-role complete answer vector reuse")
    def rule_for(self,task_ref,rubric_ref,role):
        t=self.local(task_ref,"Task"); r=self.local(rubric_ref,"Rubric")
        if t["rubric_ref"]!=rubric_ref or t["role"]!=role: raise ValueError("cross-task/role rubric request")
        matches=[x for x in r["rules"] if x["task_ref"]==task_ref and x["role"]==role]
        if len(matches)!=1: raise ValueError("missing exact rule")
        return matches[0]

def load_package(root,manifest,expected_pins,external,provenance):
    Draft202012Validator(MANIFEST).validate(manifest)
    pins=manifest["input_pins"]
    if len({p["id"] for p in pins})!=len(pins) or {p["id"]:p["sha256"] for p in pins}!=expected_pins: raise ValueError("input pins mismatch")
    rows=[]; paths=set()
    for f in manifest["files"]:
        p=inside(root,f["path"])
        if p in paths: raise ValueError("duplicate file")
        paths.add(p)
        raw=p.read_bytes()
        if digest(raw)!=f["sha256"]: raise ValueError("file hash mismatch")
        batch=[strict_json(line) for line in raw.splitlines()]
        if len(batch)!=f["count"]: raise ValueError("file count mismatch")
        rows.extend(batch)
    if len(rows)!=manifest["record_count"]: raise ValueError("record count mismatch")
    return Contract(rows,external,provenance)

# Bounded observable wire; no learner state, official score or numeric mastery.
RESPONSE=obj({"task_ref":REF,"response": {"type":"object","additionalProperties":{"type":"string"}},"support_state":enum(*SUPPORT),"context":{"type":"object"} })
SLOT_OBSERVATION=obj({"slot_id":ID,"outcome":enum(*OUTCOMES),"reason":S})
OBSERVATION=obj({"task_ref":REF,"rubric_ref":REF,"role":enum(*ROLES),"response_sha256":HEX,
                 "response_outcome":enum(*OUTCOMES),"support_state":enum(*SUPPORT),
                 "evaluation_state":enum("EVALUATED","HOLD","REJECT_INVALID_INPUT"),
                 "independent_credit":{"type":"boolean"},"slots":array(SLOT_OBSERVATION,0),
                 "reason":S,"source_refs":array(SOURCE),"learner_effect":enum("NOT_TESTED")})
def validate_response(request):
    Draft202012Validator(RESPONSE).validate(request)
    return request
def validate_observation(result):
    Draft202012Validator(OBSERVATION).validate(result)
    outcomes=[slot["outcome"] for slot in result["slots"]]
    if result["evaluation_state"]!="EVALUATED":
        if result["response_outcome"]!="UNKNOWN" or any(x!="UNKNOWN" for x in outcomes):
            raise ValueError("refusal requires unknown aggregate and empty or unknown-only slots")
    else:
        if not outcomes or any(x not in ("CORRECT","INCORRECT") for x in outcomes):
            raise ValueError("evaluated observation requires nonempty determinate slot evidence")
        expected=("CORRECT" if all(x=="CORRECT" for x in outcomes)
                  else "INCORRECT" if all(x=="INCORRECT" for x in outcomes)
                  else "PARTIAL")
        if result["response_outcome"]!=expected:
            raise ValueError("aggregate contradicts slot evidence")
    if result["independent_credit"] and not (result["evaluation_state"]=="EVALUATED" and result["response_outcome"]=="CORRECT" and result["support_state"]=="INDEPENDENT" and result["role"] in ("INDEPENDENT","TRANSFER")):
        raise ValueError("independent credit violates support/role/evaluation boundary")
    if len({s["slot_id"] for s in result["slots"]})!=len(result["slots"]):
        raise ValueError("duplicate observation slot")
    return result
