"""Deterministically generate strict bounded learner evidence wire schemas."""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1/contract"
S={"type":"string","minLength":1}
ID={"type":"string","pattern":"^[A-Za-z0-9_.-]+$"}
HEX={"type":"string","pattern":"^[0-9a-f]{64}$"}
SHA={"type":"string","pattern":"^[0-9a-f]{40}$"}
N={"type":"integer","minimum":0,"maximum":9007199254740991}
def const(x):return {"const":x}
def enum(*x):return {"enum":list(x)}
def obj(p,required=None):return {"type":"object","properties":p,"required":list(p) if required is None else required,"additionalProperties":False}
def arr(x,n=0,maxn=None,unique=True):
 d={"type":"array","items":x,"minItems":n,"uniqueItems":unique}
 if maxn is not None:d["maxItems"]=maxn
 return d
def nullable(x):return {"oneOf":[x,{"type":"null"}]}
def write(name,x):
 (ROOT/"contract"/(name+".schema.json")).write_text(json.dumps({"$schema":"https://json-schema.org/draft/2020-12/schema",**x},ensure_ascii=False,sort_keys=True,indent=2)+"\n")
REF=obj({k:ID for k in ("package_id","version","kind","owner","stable_id")})
ROLE=enum("SUPPORT","INDEPENDENT","TRANSFER")
SUPPORT=enum("ASSISTED","INDEPENDENT","UNKNOWN")
OUT=enum("CORRECT","INCORRECT","PARTIAL")
PSTATE=enum("EVALUATED","HOLD","REJECT_INVALID_INPUT")
Q={"rights":const("HOLD"),"learner_effect":const("NOT_TESTED"),"official":const("NONE")}
PROV={"oneOf":[
 obj(dict(origin=enum("HISTORICAL_GIT","DESIGN"),commit=SHA,path=S,sha256=HEX,locator=S,expected_id=S)),
 obj(dict(origin=const("ARCHIVE"),archive_sha256=HEX,member=S,member_sha256=HEX,json_pointer=S,expected_id=S)),
 obj(dict(origin=const("PREDECESSOR"),commit=SHA,ref=REF,record_sha256=HEX))
]}
KIND_OWNER={"EvidenceRule":("LM01","LM02"),"ConstructBinding":("LM02",),"CognitionMeasurement":("LM02",),"ErrorHypothesis":("LM02",),"Example":("LM01","LM02")}
BASE=dict(schema_version=const("learn-kg-learner-evidence-1"),package_id=const("learner-evidence"),version=const("0.1.4-learner-r1"),stable_id=ID,status=const("CANDIDATE"),qualification=enum("SCOPED_RESEARCH_CANDIDATE","NONE"),rights=const("HOLD"),provenance=arr(PROV,1),limitations=arr(S,1))
KINDS={
 "EvidenceRule":dict(capability=enum("M1","M2","M3","M4","M5"),rule_key=ID,evidence_kind=enum("PROJECT_RULE","BOUNDED_REPORTED_EVIDENCE"),statement=S,conditions=arr(S,1),exclusions=arr(S,1),positive_refs=arr(REF,1),negative_refs=arr(REF,1)),
 "ConstructBinding":dict(unit_ref=REF,family_id=ID,construct_key=ID,goal_ref=REF,rubric_ref=REF,rubric_sha256=HEX,scope_id=S,modality=enum("TEXT","KEYBOARD"),tasks=arr(obj(dict(task_ref=REF,role=ROLE,task_sha256=HEX,stimulus_sha256=HEX)),3,3)),
 "CognitionMeasurement":dict(capability=enum("M1","M2","M3","M4","M5"),topic=ID,statement=S,evidence_kind=enum("PROJECT_RULE","BOUNDED_REPORTED_EVIDENCE"),applicability=arr(S,1),exclusions=arr(S,1),model_status=enum("DESIGN_ONLY","BOUNDED_REPORTED","HOLD","NOT_APPLICABLE"),rule_refs=arr(REF,1),example_refs=arr(REF,1)),
 "ErrorHypothesis":dict(binding_ref=REF,task_ref=REF,rubric_ref=REF,role=ROLE,slot_id=ID,known_wrong=S,observation=S,alternatives=arr(obj(dict(candidate_id=ID,description=S,support_conditions=arr(S,1),disconfirm_conditions=arr(S,1))),2),causal_status=const("UNKNOWN"),example_refs=arr(REF,1)),
 "Example":dict(view=enum("POSITIVE","NEGATIVE"),scenario=S,expected_property=S,rule_refs=arr(REF,1),binding_ref=nullable(REF),actual_status=const("NOT_RUN"),learner_effect=const("NOT_TESTED"))
}
write("learner-record",{"oneOf":[obj(dict(BASE,kind=const(k),owner=enum(*KIND_OWNER[k]),**v)) for k,v in KINDS.items()]})
write("learner-manifest",obj(dict(schema_version=BASE["schema_version"],package_id=BASE["package_id"],version=BASE["version"],predecessor=obj(dict(commit=const("75eb10e5508b3a55aef6128209a905770c21b409"),tree=const("0936295776495973921bc48e009979ace7d5e5b3"),manifest_sha256=const("60ed6329c9eb03571764cbfe219882d3e8e52f1c4ab0a46c1f97366743c56cf8"))),input_pins={"type":"object","minProperties":1,"propertyNames":{"pattern":"^[A-Za-z0-9_.-]+$"},"additionalProperties":HEX},files=arr(obj(dict(path=S,sha256=HEX,count=N)),1),record_count=N,rights=const("HOLD"))))
write("learner-policy",obj(dict(schema_version=const("learn-kg-learner-evidence-policy-1"),policy_ref=REF,delay_seconds=const(86400),freshness_seconds=const(604800),minimum_novel_correct_stimuli=const(2),qualification=const("DESIGN_ONLY"),learner_effect=const("NOT_TESTED"))))
request=json.loads((PRIOR/"curriculum-response.schema.json").read_bytes())
obs=json.loads((PRIOR/"curriculum-observation.schema.json").read_bytes())
subject={"type":"string","pattern":"^SYNTHETIC[.][A-Za-z0-9_-]+$"}
eventbase=dict(event_id=ID,subject_id=subject,occurred_at=N,available_at=N,task_ref=REF)
write("learner-event",{"oneOf":[obj(dict(eventbase,kind=const("ATTEMPT"),request=request,prior_exposure=enum("NONE_REPORTED","EXPOSED","UNKNOWN"))),obj(dict(eventbase,kind=const("EXPOSURE")))]})
QUERY=obj(dict(subject_id=subject,binding_ref=REF,as_of=N,policy_ref=REF))
write("learner-query",QUERY)
refusal=obj(dict(evaluation_state=enum("HOLD","REJECT_INVALID_INPUT"),response_outcome=const("UNKNOWN"),independent_credit=const(False),reason=S,learner_effect=const("NOT_TESTED")))
# Every trace entry describes a syntactically valid event. Malformed events are counted separately.
TRACE=obj(dict(event_id=ID,event_sha256=HEX,occurred_at=N,available_at=N,declared_task_ref=REF,kind=enum("ATTEMPT","EXPOSURE"),status=enum("EVALUATED","HOLD","REJECT_INVALID_INPUT","EXPOSURE","NOT_AVAILABLE_AS_OF"),reason=S,stimulus_sha256=nullable(HEX),request_sha256=nullable(HEX),observation_sha256=nullable(HEX),observation=nullable({"oneOf":[obs,refusal]}),declared_prior_exposure=nullable(enum("NONE_REPORTED","EXPOSED","UNKNOWN")),novelty=enum("NOVEL_DECLARED","PREVIOUS_OR_REPEATED","UNKNOWN","NOT_APPLICABLE")),None)
COUNTS=obj(dict(CORRECT=N,INCORRECT=N,PARTIAL=N))
DELAY=obj(dict(earlier_event_ids=arr(ID,1),later_event_id=ID,elapsed_seconds=N,outcome=OUT))
PATTERN=obj(dict(event_id=ID,hypothesis_ref=REF,task_ref=REF,rubric_ref=REF,slot_id=ID,known_wrong=S,causal_status=const("UNKNOWN"),alternative_ids=arr(ID,2)))
PROJECTION=obj(dict(status=const("PROJECTED"),query=QUERY,policy_sha256=HEX,predecessor_sha=const("75eb10e5508b3a55aef6128209a905770c21b409"),predecessor_manifest_sha256=const("60ed6329c9eb03571764cbfe219882d3e8e52f1c4ab0a46c1f97366743c56cf8"),binding_sha256=HEX,trace=arr(TRACE),audit=obj(dict(duplicate=N,invalid=N,unattributed_invalid=N,hold=N,reject=N,exposure=N,unavailable=N)),content_counts=arr(obj(dict(support_state=SUPPORT,role=ROLE,outcome=OUT,count=N))),independent_counts=COUNTS,independent_credit=N,evidence_class=enum("NO_DETERMINATE_CONTENT","NONINDEPENDENT_ONLY","INDEPENDENT_SINGLE","INDEPENDENT_MULTIPLE"),consistency=enum("NO_INDEPENDENT","ALL_CORRECT","ALL_INCORRECT","MIXED_OR_PARTIAL"),multi_stimulus=enum("LIMITED_CONSISTENT_MULTI_STIMULUS","NOT_ESTABLISHED"),independent_stimuli=obj(dict(CORRECT=arr(HEX),INCORRECT=arr(HEX),PARTIAL=arr(HEX))),novel_correct_stimuli=arr(HEX),transfer_counts=COUNTS,transfer_novel_counts=COUNTS,last_independent_at=nullable(N),age_seconds=nullable(N),freshness=enum("UNKNOWN","WITHIN_WINDOW","OUTSIDE_WINDOW"),last_exposure_at=nullable(N),exposure_age_seconds=nullable(N),delayed_status=enum("OBSERVED","NOT_OBSERVED"),delayed=arr(DELAY),error_status=enum("CANDIDATES_PRESENT","UNKNOWN_NO_BOUND_HYPOTHESIS","NO_KNOWN_WRONG_OBSERVATION"),hypotheses=arr(PATTERN),measurement=obj(dict(modality=enum("TEXT","KEYBOARD"),goal_ref=REF,construct_key=ID,observed_independent_correct=N,observed_independent_determinate=N,comparability=const("NOT_ESTABLISHED"),unmeasured=obj({k:const("UNKNOWN_NOT_OBSERVED") for k in ("listening","speaking","handwriting","open_writing")}))),**Q))
write("learner-snapshot",{"oneOf":[PROJECTION,obj(dict(status=const("REJECTED"),reason=S,**Q))]})
