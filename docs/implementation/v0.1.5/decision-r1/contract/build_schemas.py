"""Build deterministic DP01 wire schemas; no runtime dependency."""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
MAX=9007199254740991
def obj(**fields):return dict(type="object",properties=fields,required=list(fields),additionalProperties=False)
def arr(x):return dict(type="array",items=x)
def enum(*v):return {"enum":list(v)}
def nullable(x):return {"anyOf":[x,{"type":"null"}]}
def integer(minimum=0):return dict(type="integer",minimum=minimum,maximum=MAX)
S=dict(type="string",minLength=1)
ID=dict(type="string",pattern="^[A-Za-z0-9_.-]+$")
H=dict(type="string",pattern="^[a-f0-9]{64}$")
REF=obj(**{k:ID for k in ("package_id","version","kind","owner","stable_id")})
STATUS=enum("SUGGESTED","CHOICE_REQUIRED","CLARIFY","STOP","HELP","HOLD","REJECTED")
PURPOSE=enum("DIAGNOSTIC","CORRECTION","FADING_CHECK","PRACTICE","TRANSFER","REVIEW","STOP_SESSION")
TOPIC=enum("GOAL_CHOICE","PRACTICE_PROGRESSION","SPACED_REVIEW","CORRECTION_FEEDBACK","SCAFFOLD_FADING","TRANSFER","MOTIVATION_HELP_EXIT","RESOURCE_CONFLICT_FALLBACK")
ROLE=enum("SUPPORT","INDEPENDENT","TRANSFER")
MOD=enum("TEXT","KEYBOARD")
SUP=enum("ALLOW","DENY","UNKNOWN")
RESOURCE=obj(task_ref=REF,availability=enum("AVAILABLE","UNAVAILABLE","UNKNOWN"),modality=nullable(MOD),estimated_seconds=nullable(integer(1)))
CONTEXT=obj(intent=enum("CONTINUE","STOP","HELP"),goal_state=enum("CONFIRMED","UNKNOWN","CONFLICT"),goal_ref=nullable(REF),priority=enum("AUTO","PRACTICE","CORRECTION","REVIEW","TRANSFER","UNKNOWN"),audience=S,goal_mode=nullable(S),remaining_seconds=nullable(integer()),support_permission=SUP,motivation_preference=enum("NONE","ENCOURAGEMENT","SMALL_STEP","UNKNOWN"),task_resources=arr(RESOURCE))
DISCLOSURE=arr(obj(event_id=ID,task_ref=REF))
SOURCE={"oneOf":[obj(origin={"const":"DESIGN"},commit=S,path=S,sha256=H,locator=S,expected_id=S),obj(origin={"const":"PREDECESSOR"},commit=S,ref=REF,record_sha256=H),obj(origin={"const":"HISTORICAL"},commit=S,path=S,file_sha256=H,line=integer(1),stable_id=ID,record_sha256=H,status=S,disposition=enum("ADAPT_BOUNDED","HOLD","DEFER"))]}
BASE=dict(schema_version={"const":"learn-kg-decision-1"},package_id={"const":"decision-knowledge"},version={"const":"0.1.5-decision-r1"},stable_id=ID,owner=enum("DP01","DP02"),status={"const":"CANDIDATE"},rights={"const":"HOLD"},qualification={"const":"DESIGN_ONLY"},provenance=arr(SOURCE),limitations=arr(S))
def rec(kind,**x):return obj(**BASE,kind={"const":kind},**x)
RECORD={"oneOf":[rec("StrategyRule",topic=TOPIC,condition=S,purpose=PURPOSE,precedence=integer(),action_kinds=arr(enum("TASK","FEEDBACK_ONLY","STOP_SESSION")),reason_code=ID,negative_boundary=S),rec("PreferenceRule",topic=TOPIC,condition=S,statement=S,negative_boundary=S),rec("ActionRecipe",topic=TOPIC,family_id=ID,goal_ref=REF,binding_ref=REF,method_ref=REF,case_ref=REF,task_ref=REF,task_sha256=H,stimulus_sha256=H,role=ROLE,modality=MOD,conditions=arr(S),action_kind={"const":"TASK"},feedback_template=S,allowed_observations=arr(enum("ASSISTED","INDEPENDENT")),feedback_only=nullable(obj(cost_seconds={"const":30},expected_observation={"const":"NO_OBSERVATION"})),non_disclosure_guard={"const":True}),rec("DecisionExample",topic=TOPIC,rule_refs=arr(REF),recipe_refs=arr(REF),view=enum("POSITIVE","NEGATIVE"),scenario=S,expected_property=S,actual_status={"const":"NOT_RUN"}),rec("Policy",topic=TOPIC,reason_codes=arr(ID),purpose_order=arr(PURPOSE),feedback_seconds={"const":30},decision_rules=arr(REF),negative_boundary=S)]}
MANIFEST=obj(schema_version={"const":"learn-kg-decision-manifest-1"},package_id={"const":"decision-knowledge"},version={"const":"0.1.5-decision-r1"},predecessor=obj(commit=S,tree=S,manifest_sha256=H),input_pins=dict(type="object",additionalProperties=H),files=arr(obj(path=S,sha256=H,count=integer())),record_count=integer(),rights={"const":"HOLD"})
OPTION=obj(action_kind=enum("TASK","FEEDBACK_ONLY","STOP_SESSION"),purpose=PURPOSE,task_ref=nullable(REF),role=nullable(ROLE),modality=nullable(MOD),recipe_ref=nullable(REF),stimulus_sha256=nullable(H),task_seconds=integer(),feedback_seconds=enum(0,30),total_seconds=integer(),support_intent=enum("UNAIDED","ASSISTED","NOT_APPLICABLE"),expected_observation=enum("ASSISTED","INDEPENDENT","NO_OBSERVATION"),novelty=enum("NOVEL_CANDIDATE","REPEATED","UNKNOWN","NOT_APPLICABLE"))
FEEDBACK=obj(target_ref=REF,event_id=ID,slot_id=ID,outcome={"const":"INCORRECT"},process_hint=S,causal_status={"const":"UNKNOWN"},alternative_ids=arr(ID))
EVIDENCE=obj(event_id=ID,event_sha256=H,observation_sha256=nullable(H))
DECISION=obj(status=STATUS,reason_code=ID,query_sha256=nullable(H),context_sha256=nullable(H),events_sha256=nullable(H),disclosures_sha256=nullable(H),predecessor_sha=S,predecessor_manifest_sha256=H,policy_sha256=nullable(H),binding_sha256=nullable(H),snapshot_sha256=nullable(H),topic_refs=arr(REF),rule_refs=arr(REF),evidence=arr(EVIDENCE),state_summary=nullable(obj(evidence_class=enum("NO_DETERMINATE_CONTENT","NONINDEPENDENT_ONLY","INDEPENDENT_SINGLE","INDEPENDENT_MULTIPLE"),consistency=enum("NO_INDEPENDENT","ALL_CORRECT","ALL_INCORRECT","MIXED_OR_PARTIAL"),freshness=enum("UNKNOWN","WITHIN_WINDOW","OUTSIDE_WINDOW"),multi_stimulus=enum("NOT_ESTABLISHED","LIMITED_CONSISTENT_MULTI_STIMULUS"))),options=arr(OPTION),rejected_alternatives=arr(obj(task_ref=REF,reason_code=ID)),feedback=arr(FEEDBACK),motivation=enum("NONE","ENCOURAGEMENT","SMALL_STEP"),no_action=dict(type="boolean"),expected_observation=dict(type="boolean"),learner_effect={"const":"NOT_TESTED"},rights={"const":"HOLD"},official={"const":"NONE"},comparability={"const":"NOT_ESTABLISHED"})
def build():
 for n,x in (("context",CONTEXT),("disclosure",DISCLOSURE),("record",RECORD),("manifest",MANIFEST),("decision",DECISION)):
  (ROOT/f"decision-{n}.schema.json").write_text(json.dumps({"$schema":"https://json-schema.org/draft/2020-12/schema",**x},ensure_ascii=False,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":build()
