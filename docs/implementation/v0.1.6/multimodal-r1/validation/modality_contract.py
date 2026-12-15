"""MM01 pure contract gate, not trusted resolver, decoder, scorer or consumer."""
import hashlib,json,math,pathlib,sys
from jsonschema import Draft202012Validator
ROOT=pathlib.Path(__file__).resolve().parents[1]
SCHEMA=json.loads((ROOT/"contract/wire.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(SCHEMA)
def strict_json(raw):
    def pairs(p):
        d={}
        for k,v in p:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(_):raise ValueError("non-finite")
    x=json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
    finite(x)
    return x
def finite(x):
    if isinstance(x,float) and not math.isfinite(x):raise ValueError("non-finite")
    if isinstance(x,dict):
        if any(not isinstance(k,str) for k in x):raise ValueError("non-string key")
        for v in x.values():finite(v)
    elif isinstance(x,list):
        for v in x:finite(v)
    elif x is not None and type(x) not in (str,int,float,bool):raise ValueError("not JSON")
def valid(kind,x):
    finite(x)
    Draft202012Validator({"$schema":SCHEMA["$schema"],"$defs":SCHEMA["$defs"],"$ref":"#/$defs/"+kind}).validate(x)
    return x
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def safe_target(t):
    if "sidecar" in t:
        s=t["sidecar"]["path"]
        if s.startswith("/") or "\\" in s or ":" in s or any(x in ("",".","..") for x in s.split("/")):raise ValueError("sidecar path")
def result(status,reason,independence="NOT_APPLICABLE",prior="HOLD"):
    return valid("result",dict(status=status,reason=reason,outcome="UNKNOWN" if status in ("HOLD","REJECTED","STOP") else "NOT_EVALUATED",independent_credit=False,independence=independence,prior_route=prior,no_action=True,learner_effect="NOT_TESTED"))
# construct -> (required stimulus modality, offered response modalities, downstream prior may be considered)
MATRIX={
"PHONETIC_CONTRAST":("AUDIO",{"TEXT","KEYBOARD"},False),
"PRONUNCIATION":("AUDIO",{"SPEECH_RECORDING"},False),
"LISTENING":("AUDIO",{"TEXT","KEYBOARD"},False),
"SPEAKING":("AUDIO",{"SPEECH_RECORDING"},False),
"CHARACTER_FORM":("IMAGE",{"TEXT","KEYBOARD","IMAGE"},False),
"STROKE_ORDER":("STROKE_TRACE",{"STROKE_TRACE"},False),
"READING":(None,{"TEXT","KEYBOARD"},True),
"CONTROLLED_WRITING":(None,{"KEYBOARD"},True),
"OPEN_WRITING":(None,{"KEYBOARD"},False),
"GRAMMAR_SUPPORT":("AUDIO",{"NONE"},False)}
def media_gate(req,m,admission,raw):
    if m is None:return "MEDIA_UNAVAILABLE"
    valid("media",m);safe_target(m["target"])
    if m["identity"]!=req["stimulus"] or any(m[k]!=req[k] for k in ("target","goal","role")):raise ValueError("media identity/binding")
    expected=MATRIX[req["construct"]][0]
    if m["modality"]!=expected:raise ValueError("stimulus modality")
    if m["origin"] in ("LEARNER_RECORDING","LEARNER_RESPONSE","PROXY"):raise ValueError("stimulus origin")
    if m["origin"]=="ENGINEERING_FIXTURE" and req["purpose"]!="INTERNAL_RESEARCH":return "FIXTURE_RESEARCH_ONLY"
    if m["modality"]=="AUDIO" and m["pcm"] is None:raise ValueError("pcm required")
    if m["modality"]!="AUDIO" and m["pcm"] is not None:raise ValueError("unexpected pcm")
    if m["availability"]!="AVAILABLE" or raw is None:return "MEDIA_UNAVAILABLE"
    if not isinstance(raw,bytes) or hashlib.sha256(raw).hexdigest()!=m["identity"]["sha256"]:raise ValueError("media byte drift")
    if m["rights"]!="PASS_SCOPED" or m["admission"]!="ADMITTED_SCOPED":return "MEDIA_RIGHTS_OR_ADMISSION_HOLD"
    if m["technical"]!="PASS" or m["content"]!="PASS_SCOPED" or m["phonetics"] not in (("PASS_SCOPED",) if m["modality"]=="AUDIO" else ("PASS_SCOPED","NOT_APPLICABLE")):return "MEDIA_SUITABILITY_HOLD"
    if admission is None:return "ADMISSION_RECEIPT_MISSING"
    valid("admission",admission)
    if admission["media_sha256"]!=digest(m) or any(admission[k]!=m[k] for k in ("identity","target","goal","role","provenance_sha256","content_evidence_sha256")) or admission["purpose"]!=req["purpose"]:raise ValueError("admission receipt drift")
    if m["origin"]=="AI_SYNTHETIC_ORIGINAL" and (not m["source_script_sha256"] or not m["generation_result_sha256"] or not m["observed_transcript_sha256"] or m["surface"]=="UNKNOWN" or m["provider"]=="UNKNOWN" or not m["voice"]):return "MEDIA_PROVENANCE_HOLD"
    return None
def exposure(req,events):
    if not isinstance(events,list):raise ValueError("exposure ledger")
    seen=set();identities={};presentations=0;assisted=False;relationship_unknown=False
    if req["stimulus"] is not None:identities[req["stimulus"]["asset_id"]]=req["stimulus"]["sha256"]
    for e in events:
        valid("exposure",e);safe_target(e["target"])
        if e["event_id"] in seen:raise ValueError("duplicate event")
        seen.add(e["event_id"])
        i=e["stimulus"]
        if identities.setdefault(i["asset_id"],i["sha256"])!=i["sha256"]:raise ValueError("conflicting exposure identity")
        if e["subject_id"]!=req["subject_id"] or e["at_ms"]>req["at_ms"]:raise ValueError("exposure scope/time")
        # Task-level disclosure is not restricted to the current stimulus bytes.
        # Different-target explicit disclosure needs a trusted relationship
        # resolution; until the resolver can establish it, never infer novelty.
        disclosed=e["kind"] in ("ANSWER_REVEALED","ASSISTED","TRANSCRIPT_REVEALED")
        if disclosed:
            if e["target"]==req["target"]:assisted=True
            else:relationship_unknown=True
        # Same bytes (even under another ID) cannot be a novel stimulus.
        if req["stimulus"] is not None and e["stimulus"]["sha256"]==req["stimulus"]["sha256"]:
            if e["kind"] in ("ANSWER_REVEALED","ASSISTED","TRANSCRIPT_REVEALED") or e["role"]!="INDEPENDENT":assisted=True
            if e["kind"]=="PRESENTED":
                if e["session_id"]==req["session_id"] and e["target"]==req["target"] and e["stimulus"]==req["stimulus"] and e["role"]==req["role"]:presentations+=1
                else:assisted=True
    return presentations>0,assisted or presentations>1,relationship_unknown
def gate(request,binding,*,media=None,admission=None,raw=None,events=None,observation=None):
    """All binding/media/admission/events come from trusted MM04 resolver, not request.
    No I/O, path resolution, presentation bytes decoding, persistence, scoring or prior
    invocation. A PASS means a scoped contract candidate only. Fail closed on missing
    resolver data; no independent credit issued. No user-supplied eligibility override.
    """
    try:
        q=valid("request",request);safe_target(q["target"])
        if q["operation"]=="STOP":return result("STOP","USER_STOP")
        if binding is None:return result("HOLD","TASK_BINDING_UNAVAILABLE")
        b=valid("task_binding",binding);safe_target(b["target"])
        if any(q[k]!=b[k] for k in ("target","goal","construct","stimulus","role","response_modality","purpose")):raise ValueError("task binding mismatch")
        if "sidecar" in q["target"] and not (q["construct"]=="GRAMMAR_SUPPORT" and q["role"]=="SUPPORT_ONLY"):raise ValueError("sidecar not task")
        stim,resp,prior=MATRIX[q["construct"]]
        if q["response_modality"] not in resp and not (q["response_modality"]=="NONE" and q["role"] in ("DEMONSTRATION_ONLY","SUPPORT_ONLY")):raise ValueError("response modality")
        if q["role"] in ("DEMONSTRATION_ONLY","SUPPORT_ONLY") and q["response_modality"]!="NONE":raise ValueError("demo/support only assessment")
        if stim is not None:
            if q["stimulus"] is None:return result("HOLD","STIMULUS_UNAVAILABLE")
            reason=media_gate(q,media,admission,raw)
            if reason:return result("HOLD",reason)
        elif q["stimulus"] is not None or any(x is not None for x in (media,admission,raw)):raise ValueError("unexpected stimulus")
        if q["operation"]=="PRESENT":
            if observation is not None:raise ValueError("unexpected observation")
            if events is not None:exposure(q,events)
            return result("PRESENTABLE","CONTRACT_ONLY_NOT_ACTUAL_PRESENTATION")
        if q["role"] in ("DEMONSTRATION_ONLY","SUPPORT_ONLY"):return result("HOLD","NO_ASSESSMENT_ROLE")
        if observation is None:return result("HOLD","OBSERVATION_UNAVAILABLE")
        o=valid("observation",observation);safe_target(o["target"])
        if any(q[k]!=o[k] for k in ("request_id","subject_id","session_id","target","goal","stimulus")) or o["at_ms"]<q["at_ms"] or o["modality"]!=q["response_modality"]:raise ValueError("observation identity/time/modality")
        if o["payload"] is None or o["response_evidence_sha256"] is None:return result("HOLD","RESPONSE_UNAVAILABLE")
        if o["origin"] not in ("LEARNER_RESPONSE","LEARNER_RECORDING","ENGINEERING_FIXTURE"):return result("HOLD","PROXY_OR_SYNTHETIC_RESPONSE")
        if o["origin"]=="ENGINEERING_FIXTURE" and q["purpose"]!="INTERNAL_RESEARCH":return result("HOLD","FIXTURE_RESEARCH_ONLY")
        if "media_sha256" in o["payload"]:
            if o["response_evidence_sha256"]!=o["payload"]["media_sha256"]:raise ValueError("response media evidence drift")
        elif o["response_evidence_sha256"]!=digest(o["payload"]):raise ValueError("response evidence drift")
        if o["origin"]=="LEARNER_RECORDING" and o["modality"]!="SPEECH_RECORDING":raise ValueError("recording origin mismatch")
        if o["modality"]=="SPEECH_RECORDING" and set(o["payload"])!={"media_sha256","consent"}:raise ValueError("speech evidence")
        if o["modality"]=="SPEECH_RECORDING" and o["origin"]=="LEARNER_RECORDING" and not o["payload"]["consent"]:return result("HOLD","CONSENT_UNAVAILABLE")
        if q["construct"] in ("PRONUNCIATION","SPEAKING","OPEN_WRITING"):return result("HOLD","SCORER_NOT_QUALIFIED")
        if q["response_modality"]=="STROKE_TRACE":
            points=o["payload"].get("points")
            if not points or points[0]["stroke"]!=0:raise ValueError("trace")
            for a,bp in zip(points,points[1:]):
                if bp["t_ms"]<=a["t_ms"] or bp["stroke"] not in (a["stroke"],a["stroke"]+1):raise ValueError("trace order")
            if o["origin"]!="ENGINEERING_FIXTURE":return result("HOLD","REAL_HANDWRITING_UNQUALIFIED")
        elif q["response_modality"] in ("TEXT","KEYBOARD"):
            if set(o["payload"]) not in ({"text"},{"slots"}):raise ValueError("text response")
            if "slots" in o["payload"] and not o["payload"]["slots"]:return result("HOLD","RESPONSE_UNAVAILABLE")
        elif q["response_modality"]=="IMAGE":
            if set(o["payload"])!={"media_sha256","consent"}:raise ValueError("image evidence")
            return result("HOLD","IMAGE_ASSESSMENT_UNQUALIFIED")
        if stim is not None:
            if events is None:return result("HOLD","EXPOSURE_UNKNOWN")
            presented,assisted,relationship_unknown=exposure(q,events)
            if not presented:return result("HOLD","ACTUAL_PRESENTATION_REQUIRED")
        else:
            _,assisted,relationship_unknown=exposure(q,events) if events is not None else (False,False,True)
        independence="SUPPORTED" if assisted or q["role"]=="SUPPORT" or o["assistance"]=="SUPPORT" else "UNKNOWN" if events is None or relationship_unknown or o["assistance"]=="UNKNOWN" or o["origin"]=="ENGINEERING_FIXTURE" or media is not None and media["origin"]=="ENGINEERING_FIXTURE" else "UNEXPOSED_CANDIDATE"
        route="EXACT_PRIOR_CANDIDATE" if prior and binding["prior_exact_eligible"] and o["origin"]=="LEARNER_RESPONSE" and independence=="UNEXPOSED_CANDIDATE" else "HOLD"
        return result("OBSERVATION_SCOPED","TYPED_EVIDENCE_ONLY",independence,route)
    except (ValueError,TypeError,KeyError,RecursionError,AttributeError) as e:
        return result("REJECTED","INVALID_CONTRACT")
    except Exception as e:
        from jsonschema import ValidationError
        if isinstance(e,ValidationError):return result("REJECTED","INVALID_SCHEMA")
        raise
def presentation_fields(request,binding,**kwargs):
    """Redacted pointer only; MM04 must actually decode/present and record exposure."""
    g=gate(request,binding,**kwargs)
    if g["status"]!="PRESENTABLE":return g,None
    return g,{k:request[k] for k in ("request_id","target","construct","role","stimulus")}
