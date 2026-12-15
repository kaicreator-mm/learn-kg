"""Deterministic wire schema; no changes to prior package schemas."""
import json
from pathlib import Path
def obj(props, required=None):
    return {"type":"object","properties":props,"required":list(props) if required is None else required,"additionalProperties":False}
def en(*v):return {"enum":list(v)}
def ref(n):return {"$ref":"#/$defs/"+n}
S={"type":"string","minLength":1,"maxLength":512}
H={"type":"string","pattern":"^[0-9a-f]{64}$"}
C={"type":"string","pattern":"^[0-9a-f]{40}$"}
I={"type":"integer","minimum":0}
B={"type":"boolean"}
def arr(x,n=128):return {"type":"array","items":x,"maxItems":n}
def nullable(x):return {"anyOf":[x,{"type":"null"}]}
D={}
D["source_ref"]=obj({k:S for k in ("package_id","version","owner","kind","stable_id")})
D["sidecar"]=obj({"commit":C,"path":S,"sha256":H,"row_id":S})
D["target"]={"oneOf":[obj({"source_ref":ref("source_ref")}),obj({"sidecar":ref("sidecar")})]}
D["construct"]=en("PHONETIC_CONTRAST","PRONUNCIATION","LISTENING","SPEAKING","CHARACTER_FORM","STROKE_ORDER","READING","CONTROLLED_WRITING","OPEN_WRITING","GRAMMAR_SUPPORT")
D["role"]=en("SUPPORT","INDEPENDENT","DEMONSTRATION_ONLY","SUPPORT_ONLY")
D["origin"]=en("AI_SYNTHETIC_ORIGINAL","TEXTBOOK_ORIGINAL","LICENSED_REFERENCE","ENGINEERING_FIXTURE","LEARNER_RECORDING","LEARNER_RESPONSE","PROJECT_ORIGINAL","PROXY")
D["purpose"]=en("INTERNAL_RESEARCH","INTERNAL_TEACHING")
D["modality"]=en("AUDIO","TEXT","KEYBOARD","IMAGE","STROKE_TRACE","SPEECH_RECORDING","TRANSCRIPT","ASR","NONE")
D["identity"]=obj({"asset_id":S,"sha256":H})
D["pcm"]=obj({"sample_rate":{"type":"integer","minimum":1},"channels":{"type":"integer","minimum":1},"sample_bits":{"type":"integer","minimum":1},"frames":I})
D["media"]=obj({"identity":ref("identity"),"target":ref("target"),"goal":ref("source_ref"),"role":ref("role"),"origin":ref("origin"),"modality":en("AUDIO","IMAGE","STROKE_TRACE","TEXT"),"locator":S,"pcm":nullable(ref("pcm")),"source_script_sha256":nullable(H),"generation_result_sha256":nullable(H),"content_evidence_sha256":nullable(H),"observed_transcript_sha256":nullable(H),"voice":arr(S,8),"provider":S,"surface":S,"model":S,"provenance_sha256":nullable(H),"availability":en("AVAILABLE","MISSING","UNKNOWN"),"technical":en("PASS","HOLD","UNKNOWN"),"content":en("PASS_SCOPED","PASS_CANDIDATE","HOLD","UNKNOWN"),"phonetics":en("PASS_SCOPED","NOT_APPLICABLE","HOLD","UNKNOWN"),"rights":en("PASS_SCOPED","HOLD","UNKNOWN"),"admission":en("ADMITTED_SCOPED","HOLD")})
D["admission"]=obj({"media_sha256":H,"identity":ref("identity"),"target":ref("target"),"goal":ref("source_ref"),"role":ref("role"),"purpose":ref("purpose"),"provenance_sha256":H,"rights_evidence_sha256":H,"content_evidence_sha256":H,"decision":en("ADMITTED_SCOPED")})
D["request"]=obj({"request_id":S,"subject_id":S,"session_id":S,"target":ref("target"),"goal":ref("source_ref"),"construct":ref("construct"),"purpose":ref("purpose"),"operation":en("PRESENT","OBSERVE","STOP"),"role":ref("role"),"stimulus":nullable(ref("identity")),"response_modality":ref("modality"),"at_ms":I})
D["exposure"]=obj({"event_id":S,"subject_id":S,"session_id":S,"stimulus":ref("identity"),"target":ref("target"),"at_ms":I,"role":ref("role"),"kind":en("PRESENTED","ANSWER_REVEALED","ASSISTED","TRANSCRIPT_REVEALED")})
D["point"]=obj({"x":{"type":"number"},"y":{"type":"number"},"t_ms":I,"stroke":I})
D["observation"]=obj({"observation_id":S,"request_id":S,"subject_id":S,"session_id":S,"target":ref("target"),"goal":ref("source_ref"),"stimulus":nullable(ref("identity")),"modality":ref("modality"),"origin":ref("origin"),"at_ms":I,"assistance":en("NONE","SUPPORT","UNKNOWN"),"response_evidence_sha256":nullable(H),"payload":{"oneOf":[{"type":"null"},obj({"text":S}),obj({"slots":{"type":"object","maxProperties":32,"additionalProperties":{"anyOf":[S,arr(S,32)]}}}),obj({"points":arr(ref("point"),4096)}),obj({"media_sha256":H,"consent":B})]}})
D["task_binding"]=obj({"target":ref("target"),"goal":ref("source_ref"),"construct":ref("construct"),"stimulus":nullable(ref("identity")),"role":ref("role"),"response_modality":ref("modality"),"purpose":ref("purpose"),"prior_exact_eligible":B})
D["result"]=obj({"status":en("PRESENTABLE","OBSERVATION_SCOPED","HOLD","REJECTED","STOP"),"reason":S,"outcome":en("UNKNOWN","NOT_EVALUATED"),"independent_credit":{"const":False},"independence":en("UNEXPOSED_CANDIDATE","SUPPORTED","UNKNOWN","NOT_APPLICABLE"),"prior_route":en("EXACT_PRIOR_CANDIDATE","HOLD"),"no_action":{"const":True},"learner_effect":{"const":"NOT_TESTED"}})
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:learn-kg:v016:mm01:wire:1","$defs":D}
if __name__=="__main__":
    Path(__file__).with_name("wire.schema.json").write_text(json.dumps(schema,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
