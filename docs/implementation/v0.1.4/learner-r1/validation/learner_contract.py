"""LM01 structural and semantic contract; no evaluation or state reducer."""
from __future__ import annotations
import collections,copy,hashlib,json,pathlib,re
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCHEMA="learn-kg-learner-evidence-1";PACKAGE="learner-evidence";VERSION="0.1.4-learner-r1"
BASE="75eb10e5508b3a55aef6128209a905770c21b409";TREE="0936295776495973921bc48e009979ace7d5e5b3"
BASE_MANIFEST="60ed6329c9eb03571764cbfe219882d3e8e52f1c4ab0a46c1f97366743c56cf8"
REF_FIELDS=("package_id","version","kind","owner","stable_id")
ROLE=("SUPPORT","INDEPENDENT","TRANSFER");OUT=("CORRECT","INCORRECT","PARTIAL")
SUBJECT=re.compile(r"SYNTHETIC[.][A-Za-z0-9_-]+\Z");ID=re.compile(r"[A-Za-z0-9_.-]+\Z")
MAX_TIME=9007199254740991
def fail(message):raise ValueError(message)
def _pairs(items):
    o={}
    for k,v in items:
        if k in o:fail("duplicate JSON key")
        o[k]=v
    return o
def strict_json(raw):
    if isinstance(raw,bytes):raw=raw.decode("utf-8",errors="strict")
    o=json.loads(raw,object_pairs_hook=_pairs,parse_constant=lambda _:fail("nonfinite JSON"))
    canonical(o);return o
def _json_types(x):
    if x is None or type(x) in (str,bool,int):return
    if type(x) is list:
        for y in x:_json_types(y)
        return
    if type(x) is dict:
        for k,v in x.items():
            if type(k) is not str:fail("JSON object keys must be strings")
            _json_types(v)
        return
    # Bounded wire contracts never require floats, tuples or coercion.
    fail("noncanonical JSON type")
def canonical(x):
    _json_types(x)
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def key(ref):
    if type(ref) is not dict or set(ref)!=set(REF_FIELDS) or any(type(ref[k]) is not str or not ID.fullmatch(ref[k]) for k in REF_FIELDS):fail("invalid exact reference")
    return tuple(ref[k] for k in REF_FIELDS)
def own(r):return {k:r[k] for k in REF_FIELDS}
def eq(a,b):return canonical(a)==canonical(b)
def unique(xs,what):
    if len(set(xs))!=len(xs):fail("duplicate "+what)
def checked(root,path,expected):
    root=pathlib.Path(root).resolve()
    if type(path) is not str or not path or pathlib.PurePosixPath(path).is_absolute() or any(x in ("",".","..") for x in path.split("/")) or "\\" in path:fail("invalid path")
    p=(root/path).resolve()
    if not p.is_relative_to(root) or not p.is_file() or sha(p)!=expected:fail("missing or mismatched pin: "+path)
    return p
VALIDATORS={name:Draft202012Validator(strict_json((ROOT/"contract"/("learner-"+name+".schema.json")).read_bytes())) for name in ("record","manifest","policy","event","query","snapshot")}
def _validate(name,x):
    canonical(x);VALIDATORS[name].validate(x);return x
def validate_record(r):
    _validate("record",r);key(own(r))
    if r["kind"]=="EvidenceRule":
        if set(map(key,r["positive_refs"]))&set(map(key,r["negative_refs"])):fail("same positive and negative example")
    if r["kind"]=="ErrorHypothesis":
        unique([a["candidate_id"] for a in r["alternatives"]],"hypothesis candidate")
    return r
def validate_policy(p):
    _validate("policy",p)
    if key(p["policy_ref"])!=(PACKAGE,VERSION,"EvidenceRule","LM01","LM.RULE.TIME"):fail("wrong policy reference")
    return p
def validate_query(q,policy):
    _validate("query",q);validate_policy(policy)
    if not SUBJECT.fullmatch(q["subject_id"]):fail("invalid query subject")
    if key(q["binding_ref"])[:3]!=(PACKAGE,VERSION,"ConstructBinding") or not eq(q["policy_ref"],policy["policy_ref"]):fail("wrong query binding or policy")
    return q
def validate_event(e):
    _validate("event",e)
    if not SUBJECT.fullmatch(e["subject_id"]) or not ID.fullmatch(e["event_id"]):fail("invalid event identity")
    key(e["task_ref"])
    if e["available_at"]<e["occurred_at"]:fail("availability precedes occurrence")
    if e["kind"]=="ATTEMPT" and not eq(e["task_ref"],e["request"]["task_ref"]):fail("request and envelope task differ")
    return e
def partition_events(events,as_of):
    """Prevalidate identity collisions over whole input, then partition visible events.
    No task lookup/evaluation. Malformed rows carry no trusted observation.
    """
    if type(events) is not list or type(as_of) is not int or not 0<=as_of<=MAX_TIME:fail("invalid batch/time")
    groups=collections.defaultdict(list);invalid=collections.Counter()
    for e in events:
        subject=e.get("subject_id") if type(e) is dict else None
        event_id=e.get("event_id") if type(e) is dict else None
        if type(subject) is not str or not SUBJECT.fullmatch(subject) or type(event_id) is not str or not ID.fullmatch(event_id):
            # Not attributable to an exact synthetic subject/event.
            invalid["UNATTRIBUTED"]+=1;continue
        try:b=canonical(e)
        except (ValueError,TypeError,RecursionError):b=None
        groups[(subject,event_id)].append((e,b))
    conflicts=set()
    for (subject,event_id),items in groups.items():
        if len(items)>1 and (any(b is None for _,b in items) or len({b for _,b in items})>1):conflicts.add(subject)
    accepted=[];unavailable=[];duplicates=collections.Counter();duplicate_events=[]
    for (subject,event_id),items in sorted(groups.items()):
        if subject in conflicts:continue
        e,b=items[0]
        try:validate_event(e)
        except (ValueError,TypeError,RecursionError,ValidationError):
            # Preserve stable category, not arbitrary caller-controlled errors.
            invalid[subject]+=1;continue
        if len(items)>1:
            duplicates[subject]+=len(items)-1
            duplicate_events.append(dict(subject_id=subject,event_id=event_id,count=len(items)-1))
        (accepted if e["occurred_at"]<=as_of and e["available_at"]<=as_of else unavailable).append(copy.deepcopy(e))
    order=lambda e:(e["subject_id"],e["occurred_at"],e["event_id"])
    return dict(accepted=sorted(accepted,key=order),unavailable=sorted(unavailable,key=order),conflicts=sorted(conflicts),invalid={k:v for k,v in sorted(invalid.items()) if k!="UNATTRIBUTED"},unattributed_invalid=invalid["UNATTRIBUTED"],duplicates=dict(duplicates),duplicate_events=duplicate_events)
SCOPE=ROOT.parents[1]/"v0.1.3/curriculum-r1/scope/coverage-scope.json"
SCOPE_SHA="d37d962d7cc7cb468a381a426f85561af967037448d8c11ae0605eff50c75e68"
def selected_scope():
    if sha(SCOPE)!=SCOPE_SHA:fail("frozen scope pin mismatch")
    rows=strict_json(SCOPE.read_bytes())["rows"]
    return {r["family_id"]:r for r in rows if r["selected"]}
class Contract:
    """Static package validation; external is an exact typed predecessor resolver.
    provenance verifies actual pinned source locator, not just hash shape.
    """
    def __init__(self,records,external,provenance,require_full=True):
        self.records={};self.external=external;self.provenance=provenance
        for r in records:
            validate_record(r);k=key(own(r))
            if k in self.records:fail("duplicate record identity")
            if not all(provenance(p) is True for p in r["provenance"]):fail("unverified provenance")
            self.records[k]=copy.deepcopy(r)
        self.bindings={};self.task_bindings={};self.patterns={}
        for r in self.records.values():
            k=r["kind"]
            if k=="EvidenceRule":
                for view,refs in (("POSITIVE",r["positive_refs"]),("NEGATIVE",r["negative_refs"])):
                    for ref in refs:
                        e=self.local(ref,"Example")
                        if e["view"]!=view or key(own(r)) not in map(key,e["rule_refs"]):fail("rule/example mismatch")
            elif k=="Example":
                for ref in r["rule_refs"]:self.local(ref,"EvidenceRule")
                if r["binding_ref"] is not None:self.local(r["binding_ref"],"ConstructBinding")
            elif k=="CognitionMeasurement":
                for ref in r["rule_refs"]:self.local(ref,"EvidenceRule")
                for ref in r["example_refs"]:self.local(ref,"Example")
            elif k=="ConstructBinding":self._binding(r)
        for r in self.records.values():
            if r["kind"]=="ErrorHypothesis":self._hypothesis(r)
        rules=[r for r in self.records.values() if r["kind"]=="EvidenceRule"]
        unique([(r["owner"],r["rule_key"]) for r in rules],"rule key")
        if require_full:
            if len(self.bindings)!=7 or len(self.task_bindings)!=21 or {k[1] for k in self.bindings}!=set(selected_scope()):fail("frozen family/task denominator")
            if set(r["capability"] for r in rules)!={"M1","M2","M3","M4","M5"}:fail("missing capability rule")
    def local(self,ref,kind):
        k=key(ref)
        if k[2]!=kind or k not in self.records:fail("unresolved local "+kind)
        return copy.deepcopy(self.records[k])
    def ext(self,ref,kind=None):
        k=key(ref)
        if kind and k[2]!=kind:fail("wrong external kind")
        if k[0]==PACKAGE:fail("local reference supplied to external resolver")
        got=self.external(ref)
        if type(got) is not dict or not eq(own(got),ref):fail("unresolved exact external reference")
        return got
    def _binding(self,b):
        scope=selected_scope().get(b["family_id"])
        if scope is None or scope["id"]!=b["scope_id"] or not eq(scope["goal_refs"],[b["goal_ref"]]) or scope["unit_id"]!=b["unit_ref"]["stable_id"]:fail("wrong frozen scope binding")
        u=self.ext(b["unit_ref"],"Unit");r=self.ext(b["rubric_ref"],"Rubric")
        self.ext(b["goal_ref"])
        if key(b["unit_ref"])[:2]!=("curriculum","0.1.3-curriculum-r1") or key(b["rubric_ref"])[:2]!=("curriculum","0.1.3-curriculum-r1"):fail("wrong curriculum version")
        family=[f for f in u["families"] if f["family_id"]==b["family_id"]]
        if len(family)!=1:fail("unit does not own family")
        f=family[0]
        if not eq(f["goal_ref"],b["goal_ref"]) or not eq(f["rubric_ref"],b["rubric_ref"]) or r["family_id"]!=b["family_id"] or r["construct_key"]!=b["construct_key"] or not eq(r["goal_ref"],b["goal_ref"]) or not eq(r["unit_ref"],b["unit_ref"]) or digest(r)!=b["rubric_sha256"]:fail("family/construct/rubric mismatch")
        family_key=(key(b["unit_ref"])[:2],b["family_id"])
        if family_key in self.bindings:fail("duplicate family binding")
        if set(map(key,f["tasks"]))!={key(t["task_ref"]) for t in b["tasks"]} or {t["role"] for t in b["tasks"]}!=set(ROLE):fail("incomplete role set")
        unique([t["stimulus_sha256"] for t in b["tasks"]],"family stimulus")
        for entry in b["tasks"]:
            t=self.ext(entry["task_ref"],"Task");tk=key(entry["task_ref"])
            if tk in self.task_bindings or tk[:2]!=("curriculum","0.1.3-curriculum-r1"):fail("task binding duplicated or wrong version")
            if t["family_id"]!=b["family_id"] or t["construct_key"]!=b["construct_key"] or not eq(t["goal_ref"],b["goal_ref"]) or not eq(t["unit_ref"],b["unit_ref"]) or not eq(t["rubric_ref"],b["rubric_ref"]) or t["modality"]!=b["modality"] or t["role"]!=entry["role"] or digest(t)!=entry["task_sha256"] or digest(t["stimulus"])!=entry["stimulus_sha256"]:fail("task identity or hash mismatch")
            rr=[q for q in r["rules"] if eq(q["task_ref"],entry["task_ref"]) and q["role"]==entry["role"]]
            if len(rr)!=1 or {s["slot_id"] for s in rr[0]["slots"]}!=set(t["response_slots"]):fail("role-specific rubric mismatch")
            self.task_bindings[tk]=own(b)
        self.bindings[family_key]=own(b)
    def _hypothesis(self,h):
        b=self.local(h["binding_ref"],"ConstructBinding");t=self.ext(h["task_ref"],"Task");r=self.ext(h["rubric_ref"],"Rubric")
        if not eq(self.task_bindings.get(key(h["task_ref"])),own(b)) or not eq(h["rubric_ref"],b["rubric_ref"]) or h["role"]!=t["role"]:fail("hypothesis role/binding mismatch")
        rr=[q for q in r["rules"] if eq(q["task_ref"],h["task_ref"]) and q["role"]==h["role"]]
        ss=[s for q in rr for s in q["slots"] if s["slot_id"]==h["slot_id"]]
        norm=lambda v:v.strip() if r["normalization"]=="TRIM" else v
        if len(ss)!=1 or norm(h["known_wrong"])!=h["known_wrong"] or h["known_wrong"] not in {norm(v) for v in ss[0]["known_wrong"]} or h["known_wrong"] in {norm(v) for v in ss[0]["accepted"]}:fail("hypothesis pattern not exact known wrong")
        pk=(key(h["task_ref"]),key(h["rubric_ref"]),h["role"],h["slot_id"],h["known_wrong"])
        if pk in self.patterns:fail("duplicate exact hypothesis pattern")
        self.patterns[pk]=own(h)
        examples=[self.local(ref,"Example") for ref in h["example_refs"]]
        if {e["view"] for e in examples}!={"POSITIVE","NEGATIVE"} or any(not eq(e["binding_ref"],h["binding_ref"]) for e in examples):fail("hypothesis needs bound positive and negative examples")
def load_package(root,manifest,expected_pins,external,provenance,require_full=True):
    _validate("manifest",manifest)
    if not eq(manifest["input_pins"],expected_pins):fail("manifest input pins mismatch")
    files=manifest["files"];unique([f["path"] for f in files],"manifest path");records=[]
    for f in files:
        if not f["path"].startswith(("common/","content/")) or not f["path"].endswith(".jsonl"):fail("not a record payload")
        p=checked(root,f["path"],f["sha256"]);rows=[strict_json(l) for l in p.read_bytes().splitlines()]
        if len(rows)!=f["count"]:fail("manifest file count")
        records.extend(rows)
    if len(records)!=manifest["record_count"]:fail("manifest total count")
    return Contract(records,external,provenance,require_full)
def refusal(reason):
    return dict(status="REJECTED",reason=reason,rights="HOLD",learner_effect="NOT_TESTED",official="NONE")
def validate_snapshot(s,policy):
    """Wire and cross-field checks, not proof of actual projection. LM04 recomputes."""
    _validate("snapshot",s);validate_policy(policy)
    if s["status"]=="REJECTED":return s
    validate_query(s["query"],policy)
    if s["policy_sha256"]!=digest(policy):fail("snapshot policy identity")
    seen=set();counts=dict.fromkeys(OUT,0);total=0
    for r in s["content_counts"]:
        k=(r["support_state"],r["role"],r["outcome"])
        if k in seen or r["count"]<=0:fail("duplicate or empty content count")
        seen.add(k);total+=r["count"]
        if r["role"]=="SUPPORT" and r["support_state"]!="ASSISTED":fail("support role content gate")
        if r["support_state"]=="INDEPENDENT" and r["role"]!="SUPPORT":counts[r["outcome"]]+=r["count"]
    n=sum(counts.values())
    if counts!=s["independent_counts"] or s["independent_credit"]!=counts["CORRECT"]:fail("independent count/credit mismatch")
    klass="NO_DETERMINATE_CONTENT" if total==0 else "NONINDEPENDENT_ONLY" if n==0 else "INDEPENDENT_SINGLE" if n==1 else "INDEPENDENT_MULTIPLE"
    consistent="NO_INDEPENDENT" if n==0 else "ALL_CORRECT" if counts["CORRECT"]==n else "ALL_INCORRECT" if counts["INCORRECT"]==n else "MIXED_OR_PARTIAL"
    if s["evidence_class"]!=klass or s["consistency"]!=consistent:fail("state class inconsistent")
    if any(len(s["independent_stimuli"][k])>counts[k] for k in OUT) or not set(s["novel_correct_stimuli"])<=set(s["independent_stimuli"]["CORRECT"]):fail("invalid stimulus counts")
    multi="LIMITED_CONSISTENT_MULTI_STIMULUS" if len(s["novel_correct_stimuli"])>=policy["minimum_novel_correct_stimuli"] and not counts["INCORRECT"] and not counts["PARTIAL"] else "NOT_ESTABLISHED"
    if s["multi_stimulus"]!=multi:fail("multi-stimulus mismatch")
    if any(not 0<=s["transfer_novel_counts"][k]<=s["transfer_counts"][k]<=counts[k] for k in OUT):fail("transfer count mismatch")
    t=s["last_independent_at"];age=s["age_seconds"];asof=s["query"]["as_of"]
    if n==0:
        if t is not None or age is not None or s["freshness"]!="UNKNOWN":fail("invented independent time")
    elif t is None or age!=asof-t or age<0 or s["freshness"]!=("WITHIN_WINDOW" if age<=policy["freshness_seconds"] else "OUTSIDE_WINDOW"):fail("freshness mismatch")
    et=s["last_exposure_at"];ea=s["exposure_age_seconds"]
    if (et is None and ea is not None) or (et is not None and (ea!=asof-et or ea<0)):fail("exposure age mismatch")
    if (s["delayed_status"]=="OBSERVED")!=bool(s["delayed"]) or any(x["elapsed_seconds"]<policy["delay_seconds"] for x in s["delayed"]):fail("delay mismatch")
    if (s["error_status"]=="CANDIDATES_PRESENT")!=bool(s["hypotheses"]):fail("hypothesis state mismatch")
    if s["measurement"]["observed_independent_correct"]!=counts["CORRECT"] or s["measurement"]["observed_independent_determinate"]!=n:fail("measurement denominator mismatch")
    unique([x["event_id"] for x in s["trace"]],"trace identity")
    if s["trace"]!=sorted(s["trace"],key=lambda x:(x["occurred_at"],x["event_id"])):fail("nondeterministic trace order")
    trace_counts=collections.Counter();trace_independent=[];trace_status=collections.Counter()
    for t in s["trace"]:
        trace_status[t["status"]]+=1
        if t["kind"]=="EXPOSURE" and (t["observation"] is not None or t["request_sha256"] is not None or t["declared_prior_exposure"] is not None or t["novelty"]!="NOT_APPLICABLE"):fail("exposure cannot be observation")
        if t["kind"]=="ATTEMPT" and (t["request_sha256"] is None or t["declared_prior_exposure"] is None):fail("missing attempt identity")
        if t["available_at"]<t["occurred_at"]:fail("trace invalid time")
        if t["status"]=="NOT_AVAILABLE_AS_OF":
            if t["available_at"]<=asof and t["occurred_at"]<=asof:fail("available trace withheld")
            if t["observation"] is not None or t["observation_sha256"] is not None or t["novelty"]!="NOT_APPLICABLE":fail("future observation leaked")
        else:
            if t["available_at"]>asof or t["occurred_at"]>asof:fail("future trace used")
        ob=t["observation"]
        if ob is None:
            if t["observation_sha256"] is not None or t["status"]=="EVALUATED":fail("observation absent")
        else:
            if digest(ob)!=t["observation_sha256"] or ob["evaluation_state"]!=t["status"]:fail("observation hash or state mismatch")
            if "task_ref" in ob:
                if not eq(ob["task_ref"],t["declared_task_ref"]):fail("observation task identity")
                # A full typed known-task refusal still records a possible encounter.
                # Do not drop it from the conservative exposure ledger on HOLD/REJECT.
                if t["kind"]!="ATTEMPT" or t["stimulus_sha256"] is None or t["novelty"]=="NOT_APPLICABLE":fail("known-task observation missing stimulus identity")
            elif t["stimulus_sha256"] is not None or t["novelty"]!="NOT_APPLICABLE":fail("unresolved refusal cannot claim stimulus identity")
            if ob["evaluation_state"]=="EVALUATED":
                if "task_ref" not in ob or ob["response_outcome"] not in OUT:fail("invalid evaluated observation")
                unique([v["slot_id"] for v in ob["slots"]],"observation slot")
                kinds={v["outcome"] for v in ob["slots"]}
                if not kinds or not kinds<={"CORRECT","INCORRECT"} or ob["response_outcome"]!=(next(iter(kinds)) if len(kinds)==1 else "PARTIAL"):fail("invalid evaluated aggregate")
                if t["kind"]!="ATTEMPT" or t["stimulus_sha256"] is None or t["novelty"]=="NOT_APPLICABLE":fail("evaluated trace missing stimulus identity")
                trace_counts[(ob["support_state"],ob["role"],ob["response_outcome"])]+=1
                if ob["support_state"]=="INDEPENDENT" and ob["role"]!="SUPPORT":trace_independent.append(t)
                credit=ob["response_outcome"]=="CORRECT" and ob["support_state"]=="INDEPENDENT" and ob["role"]!="SUPPORT"
                if ob["independent_credit"] is not credit or (ob["role"]=="SUPPORT" and ob["support_state"]!="ASSISTED"):fail("observation credit gate")
            elif ob["response_outcome"]!="UNKNOWN" or ob["independent_credit"] is not False or any(v["outcome"]!="UNKNOWN" for v in ob.get("slots",[])):fail("refusal credit or outcome")
    if dict(trace_counts)!={(r["support_state"],r["role"],r["outcome"]):r["count"] for r in s["content_counts"]}:fail("content count not supported by trace")
    for field,status in (("hold","HOLD"),("reject","REJECT_INVALID_INPUT"),("exposure","EXPOSURE"),("unavailable","NOT_AVAILABLE_AS_OF")):
        if s["audit"][field]!=trace_status[status]:fail("audit count mismatch")
    independent_stimuli={k:set() for k in OUT};novel=set();tc=dict.fromkeys(OUT,0);tn=dict.fromkeys(OUT,0);times=collections.defaultdict(list)
    for t in trace_independent:
        ob=t["observation"];k=ob["response_outcome"];stim=t["stimulus_sha256"]
        independent_stimuli[k].add(stim);times[t["occurred_at"]].append(t)
        if k=="CORRECT" and t["novelty"]=="NOVEL_DECLARED":novel.add(stim)
        if ob["role"]=="TRANSFER":
            tc[k]+=1
            if t["novelty"]=="NOVEL_DECLARED":tn[k]+=1
    if any(set(s["independent_stimuli"][k])!=independent_stimuli[k] for k in OUT) or set(s["novel_correct_stimuli"])!=novel or s["transfer_counts"]!=tc or s["transfer_novel_counts"]!=tn:fail("stimulus/transfer evidence not supported by trace")
    ts=sorted(times);expected_delay=[]
    for earlier,later in zip(ts,ts[1:]):
        if later-earlier>=policy["delay_seconds"]:
            for t in sorted(times[later],key=lambda v:v["event_id"]):
                expected_delay.append(dict(earlier_event_ids=sorted(v["event_id"] for v in times[earlier]),later_event_id=t["event_id"],elapsed_seconds=later-earlier,outcome=t["observation"]["response_outcome"]))
    if s["delayed"]!=expected_delay or s["last_independent_at"]!=(ts[-1] if ts else None):fail("delay/time not supported by trace")
    encounters=collections.defaultdict(list)
    for t in s["trace"]:
        if t["status"]!="NOT_AVAILABLE_AS_OF" and t["stimulus_sha256"] is not None:encounters[t["stimulus_sha256"]].append(t)
    encounter_times=[t["occurred_at"] for group in encounters.values() for t in group]
    if s["last_exposure_at"]!=(max(encounter_times) if encounter_times else None):fail("exposure time not supported by trace")
    for group in encounters.values():
        for t in group:
            if t["kind"]!="ATTEMPT":continue
            prior=any(v["occurred_at"]<t["occurred_at"] for v in group)
            tied=sum(v["occurred_at"]==t["occurred_at"] for v in group)>1
            expected="PREVIOUS_OR_REPEATED" if t["declared_prior_exposure"]=="EXPOSED" or prior else "NOVEL_DECLARED" if t["declared_prior_exposure"]=="NONE_REPORTED" and not tied else "UNKNOWN"
            if t["novelty"]!=expected:fail("novelty not supported by trace")
    for t in s["trace"]:
        if t["stimulus_sha256"] is None and t["novelty"]!="NOT_APPLICABLE":fail("unbound novelty")
        if t["status"]=="EXPOSURE" and (t["kind"]!="EXPOSURE" or t["stimulus_sha256"] is None):fail("invalid exposure trace")
    wrong=any(t["observation"] is not None and t["status"]=="EVALUATED" and t["observation"]["response_outcome"] in ("INCORRECT","PARTIAL") for t in s["trace"])
    if s["error_status"]!=("CANDIDATES_PRESENT" if s["hypotheses"] else "UNKNOWN_NO_BOUND_HYPOTHESIS" if wrong else "NO_KNOWN_WRONG_OBSERVATION"):fail("error observation state mismatch")
    traces={t["event_id"]:t for t in s["trace"]}
    for h in s["hypotheses"]:
        t=traces.get(h["event_id"]);ob=t["observation"] if t else None
        if not ob or ob["evaluation_state"]!="EVALUATED" or not eq(ob["task_ref"],h["task_ref"]) or not eq(ob["rubric_ref"],h["rubric_ref"]) or not any(v["slot_id"]==h["slot_id"] and v["outcome"]=="INCORRECT" for v in ob["slots"]):fail("hypothesis not backed by wrong slot")
    # Exact request pattern, binding and exposure derivation remain LM04 replay obligations.
    return s
