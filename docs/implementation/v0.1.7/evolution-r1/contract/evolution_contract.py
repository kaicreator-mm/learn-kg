"""EV01 bounded, immutable evolution contract. No I/O or adoption authority."""
import copy
import hashlib
import json
import math
import re

SCOPE = "INTERNAL_RESEARCH_ENGINEERING_ONLY"
CLASSES = {"ENGINEERING_OBSERVED", "SYNTHETIC_LEARNER", "SOURCE_ASSERTION", "SECONDARY_REPORT", "REAL_LEARNER"}
OUTCOMES = {"PASS", "FAIL", "INTERRUPTED", "UNKNOWN", "OBSERVED"}
ROLES = {"SUPPORT", "INDEPENDENT"}
INVARIANTS = ("ORIGINAL_KNOWLEDGE_UNCHANGED", "MEDIA_ADMISSION_UNCHANGED",
              "NO_LEARNER_CREDIT", "NO_PUBLIC_PRODUCTION", "NO_SCORE_CHANGE")
class ContractError(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise ContractError(message)

def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "unexpected or missing fields")

def text(v):
    require(type(v) is str and bool(v.strip()) and v == v.strip(), "invalid text")
    return v

def hexid(v, n=64):
    require(type(v) is str and re.fullmatch(r"[0-9a-f]{%d}" % n, v) is not None, "invalid digest")
    return v

def unique_pairs(pairs):
    obj = {}
    for k,v in pairs:
        require(k not in obj, "duplicate JSON key")
        obj[k] = v
    return obj

def strict_json(raw):
    def invalid(_):
        raise ContractError("non-finite JSON")
    try:
        def finite_float(value):
            result = float(value)
            require(math.isfinite(result), "non-finite JSON")
            return result
        return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=invalid, parse_float=finite_float)
    except (ValueError, UnicodeError, TypeError) as exc:
        raise ContractError(str(exc)) from exc

def canonical(obj):
    try:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ContractError(str(exc)) from exc

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def typed_ref(v):
    fields(v, "package_id version owner kind stable_id")
    for value in v.values():
        text(value)
    return v

def source(v):
    require(type(v) is dict, "source must be object")
    if v.get("kind") == "GIT":
        fields(v, "kind repository commit path blob")
        text(v["repository"]); hexid(v["commit"],40); hexid(v["blob"],40)
        path=text(v["path"])
        require(not path.startswith("/") and all(x not in ("", ".", "..") for x in path.split("/")) and "\\" not in path, "unsafe source path")
    elif v.get("kind") == "ISSUE_COMMENT":
        fields(v, "kind repository issue comment")
        text(v["repository"])
        for k in ("issue","comment"):
            require(type(v[k]) is int and v[k] > 0, "invalid source locator")
    else:
        raise ContractError("unsupported source kind")
    return v

def event_identity(src, source_event):
    return "EVT-" + digest({"source":source(src), "source_event":text(source_event)})

def validate_event(v):
    fields(v,"event_id source source_event evidence_sha256 evidence_class raw_status observed_fact expected outcome cause scope learner_effect")
    source(v["source"]); text(v["source_event"])
    require(v["event_id"] == event_identity(v["source"],v["source_event"]), "event identity mismatch")
    hexid(v["evidence_sha256"])
    require(type(v["evidence_class"]) is str and type(v["raw_status"]) is str and v["evidence_class"] in CLASSES and v["raw_status"] in {"AVAILABLE","NOT_FOUND","NOT_CHECKED","NOT_APPLICABLE"}, "evidence status")
    for k in ("observed_fact","expected","cause"): text(v[k])
    require(type(v["outcome"]) is str and v["outcome"] in OUTCOMES and v["scope"] == SCOPE and v["learner_effect"] == "NOT_TESTED", "scope/outcome")
    if v["raw_status"] in {"NOT_FOUND","NOT_CHECKED"}:
        require(v["outcome"] == "UNKNOWN", "unavailable raw cannot prove outcome")
    if v["evidence_class"] in {"SECONDARY_REPORT","SOURCE_ASSERTION","REAL_LEARNER"}:
        require(v["outcome"] in {"UNKNOWN","OBSERVED"}, "unsupported outcome claim")
    if v["evidence_class"] == "REAL_LEARNER":
        require(v["outcome"] == "UNKNOWN", "real learner outside scope")
    return copy.deepcopy(v)

def event_index(events):
    require(type(events) is list, "event collection")
    result={}
    for raw in events:
        row=validate_event(raw)
        key=row["event_id"]
        if key in result:
            require(digest(result[key]) == digest(row), "conflicting event identity")
            continue
        result[key]=row
    return result

def append_event(events, event):
    """Pure idempotent append; reject conflicting duplicates, including pre-existing ones."""
    require(type(events) is list, "event collection")
    return list(event_index([*events,event]).values())

def validate_experience(v, events):
    fields(v,"experience_id event_ids lesson action applicability limitation status")
    for k in ("experience_id","lesson","action","applicability","limitation"): text(v[k])
    require(type(v["status"]) is str and v["status"] in {"CANDIDATE","OBSERVED_REUSE","HOLD"}, "experience status")
    require(type(v["event_ids"]) is list and len(v["event_ids"])>0 and all(type(x) is str for x in v["event_ids"]) and len(set(v["event_ids"]))==len(v["event_ids"]), "event references")
    known=set(event_index(events))
    require(set(v["event_ids"])<=known,"unresolved experience evidence")
    return copy.deepcopy(v)

def capability(v):
    fields(v,"scope construct goal case roles learner_effect independent_credit")
    require(v["scope"]==SCOPE and v["construct"]=="LISTENING", "unsupported capability")
    require(v["learner_effect"]=="NOT_TESTED" and v["independent_credit"] is False, "learner promotion")
    typed_ref(v["goal"]);typed_ref(v["case"])
    require(type(v["roles"]) is dict and set(v["roles"])==ROLES, "role set")
    assets=[]
    for role,row in v["roles"].items():
        fields(row,"asset_id sha256 role receipt_sha256")
        text(row["asset_id"]);hexid(row["sha256"]);hexid(row["receipt_sha256"])
        require(row["role"]==role, "role mismatch")
        assets.append((row["asset_id"],row["sha256"]))
    require(assets[0][0]!=assets[1][0] and assets[0][1]!=assets[1][1],"distinct assets required")
    return v

def validate_proposal(v, *, parent, old_record, events):
    """Validate semantic envelope only. EV03 resolves real asset receipts and impact."""
    fields(v,"proposal_id operation parent record_id old_record_sha256 old_availability effective_capability evidence_event_ids expected_effect invariants migration rollback scope")
    text(v["proposal_id"]);hexid(parent,40)
    require(v["parent"]==parent, "parent drift")
    require(type(old_record) is dict and old_record.get("id")==v["record_id"],"record identity")
    require(v["old_record_sha256"]==digest(old_record) and v["old_availability"]==old_record.get("availability"),"old value drift")
    require(v["operation"]=="ADD_EFFECTIVE_CAPABILITY" and v["scope"]==SCOPE,"unsupported operation/scope")
    require(old_record.get("construct")=="LISTENING" and old_record.get("availability")=="HOLD_AUDIO","unsupported old record")
    require(old_record.get("qualification")=="DESIGN_ONLY" and old_record.get("learner_effect")=="NOT_TESTED","old qualification mismatch")
    cap=capability(v["effective_capability"])
    require(cap["goal"]==old_record.get("goal") and cap["case"]==old_record.get("positive_case_ref"),"goal/case mismatch")
    ids=v["evidence_event_ids"]
    require(type(ids) is list and len(ids)>0 and all(type(x) is str for x in ids) and len(set(ids))==len(ids),"evidence event references")
    known=event_index(events)
    require(set(ids)<=set(known),"unresolved proposal evidence")
    require(any(known[i]["evidence_class"]=="ENGINEERING_OBSERVED" and known[i]["raw_status"]=="AVAILABLE" and known[i]["outcome"]=="PASS" for i in ids),"actual observed success required")
    require(type(v["invariants"]) is list and tuple(v["invariants"])==INVARIANTS,"invariants")
    require(v["migration"]=="ADD_OVERLAY_ONLY" and v["rollback"]=="RESOLVE_EXACT_PARENT","migration/rollback")
    text(v["expected_effect"])
    return copy.deepcopy(v)
