"""DP01 pure wire and shared semantic primitives. No new evaluator/reference."""
import pathlib,sys,collections
from jsonschema import Draft202012Validator
ROOT=pathlib.Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.4/learner-r1"
sys.path.insert(0,str(PRIOR/"validation"))
import learner_contract as lc
MAX=lc.MAX_TIME
BASE="9eaf38ae7d330526a689a8077a7f274e775d4cc5"
BASE_MANIFEST="3a31f31378ae5406a978131e0d9b19da74831e22ead902ee50ea373ddd6478e3"
POLICY=lc.strict_json((ROOT/"common/policy.json").read_bytes())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def check(name,x):
 lc.canonical(x)
 schema=lc.strict_json((ROOT/"contract"/f"decision-{name}.schema.json").read_bytes())
 Draft202012Validator(schema).validate(x)
 return x
def validate_context(x):
 check("context",x);keys=[lc.key(r["task_ref"]) for r in x["task_resources"]]
 need(len(set(keys))==len(keys),"duplicate resource identity")
 return x
def canonical_context(x):
 validate_context(x)
 return {**x,"task_resources":sorted(x["task_resources"],key=lambda r:lc.key(r["task_ref"]))}
def event_digest(events):
 need(type(events) is list,"event list");return lc.digest(sorted(events,key=lc.canonical))
def validate_disclosures(x):
 check("disclosure",x);need(len({d["event_id"] for d in x})==len(x),"duplicate disclosure event");return x
def disclosure_digest(x):
 validate_disclosures(x);return lc.digest(sorted(x,key=lambda d:d["event_id"]))
def latest_attempts(trace):
 rows=[t for t in trace if t["kind"]=="ATTEMPT" and t["status"]!="NOT_AVAILABLE_AS_OF"]
 if not rows:return []
 latest=max(t["occurred_at"] for t in rows)
 return sorted([t for t in rows if t["occurred_at"]==latest],key=lambda t:t["event_id"])
def envelope(query,events,context,disclosures,prior_policy):
 lc.validate_query(query,prior_policy);validate_context(context);validate_disclosures(disclosures)
 return lc.partition_events(events,query["as_of"])
def early_status(context):
 validate_context(context)
 if context["intent"]=="STOP" or context["remaining_seconds"]==0:return ("STOP","EXPLICIT_STOP" if context["intent"]=="STOP" else "ZERO_BUDGET")
 if context["intent"]=="HELP":return ("HELP","HELP_REQUESTED")
 if context["remaining_seconds"] is None:return ("CLARIFY","UNKNOWN_BUDGET")
 if context["goal_state"]!="CONFIRMED" or context["goal_ref"] is None:return ("CLARIFY","GOAL_UNCONFIRMED")
 if context["priority"]=="UNKNOWN":return ("CLARIFY","PRIORITY_UNKNOWN")
 if context["audience"]!="ADULT" or context["goal_mode"] is None:return ("CLARIFY","CONTEXT_UNRESOLVED")
 return None
def aggregate(task_seconds,feedback_seconds,remaining):
 need(all(type(v) is int and 0<=v<=MAX for v in (task_seconds,feedback_seconds,remaining)),"invalid cost")
 need(feedback_seconds in (0,30),"invalid feedback cost")
 total=task_seconds+feedback_seconds
 need(total<=MAX,"cost overflow")
 return total if total<=remaining else None
def disclosure_state(disclosures,trace):
 """Caller supplies actual selected binding trace. Available exposure only; no mutation."""
 validate_disclosures(disclosures)
 by={t["event_id"]:t for t in trace}
 need(len(by)==len(trace),"duplicate trace")
 exposed={}
 for d in disclosures:
  t=by.get(d["event_id"])
  need(t is not None and t["kind"]=="EXPOSURE" and lc.eq(t["declared_task_ref"],d["task_ref"]),"disclosure identity mismatch")
  if t["status"]=="NOT_AVAILABLE_AS_OF":continue
  need(t["status"]=="EXPOSURE","invalid exposure")
  k=t["stimulus_sha256"];exposed[k]=min(exposed.get(k,t["occurred_at"]),t["occurred_at"])
 conflicts=[]
 for t in trace:
  if t["kind"]!="ATTEMPT" or t["status"]=="NOT_AVAILABLE_AS_OF":continue
  ob=t.get("observation");k=t["stimulus_sha256"]
  if ob is not None and ob["support_state"]=="INDEPENDENT" and k in exposed and exposed[k]<=t["occurred_at"]:conflicts.append(t["event_id"])
 return dict(disclosed_stimuli=sorted(exposed),conflict_events=sorted(conflicts))
def validate_record(r):
 check("record",r);need(r["provenance"] and r["limitations"],"source/limit required")
 if r["kind"]=="ActionRecipe":
  need(r["owner"]=="DP02" and r["task_ref"]["kind"]=="Task" and r["binding_ref"]["kind"]=="ConstructBinding","recipe identity")
  allowed=r["allowed_observations"]
  need(allowed and len(set(allowed))==len(allowed),"observation alternatives")
  need(allowed==["ASSISTED"] if r["role"]=="SUPPORT" else "INDEPENDENT" in allowed,"role support alternatives")
 return r
def validate_decision(d,context=None,recipe_resolver=None):
 check("decision",d);need(d["predecessor_sha"]==BASE and d["predecessor_manifest_sha256"]==BASE_MANIFEST,"prior pin")
 need(d["reason_code"] in POLICY["reason_codes"],"reason code")
 st=d["status"];options=d["options"]
 if context is not None:
  validate_context(context)
  early=early_status(context)
  if early is not None and st!="REJECTED":
   need((st,d["reason_code"])==early,"early context/result mismatch")
  elif early is None:
   need(st not in ("STOP","HELP") or d["reason_code"] not in ("EXPLICIT_STOP","ZERO_BUDGET","HELP_REQUESTED"),"unsupported early status")
 need(d["no_action"] is (st!="SUGGESTED" or (len(options)==1 and options[0]["action_kind"]=="STOP_SESSION")),"no-action boundary")
 need(d["expected_observation"] is (st=="SUGGESTED" and any(o["expected_observation"]!="NO_OBSERVATION" for o in options)),"observation boundary")
 if st=="SUGGESTED":need(len(options)==1,"single suggestion")
 elif st=="CHOICE_REQUIRED":need(len(options)>=2,"multiple choices")
 else:need(not options and not d["feedback"] and d["motivation"]=="NONE","non-action has no task or feedback")
 if any(o["action_kind"]=="STOP_SESSION" for o in options) and st=="SUGGESTED":
  need(not d["feedback"] and d["motivation"]=="NONE","stop-session no feedback/motivation")
 if options:
  need(all(d[k] is not None for k in ("query_sha256","context_sha256","events_sha256","disclosures_sha256","policy_sha256","binding_sha256","snapshot_sha256","state_summary")),"untrusted suggestion")
 seen=set()
 for o in options:
  k=lc.canonical(o);need(k not in seen,"duplicate option");seen.add(k)
  cost=aggregate(o["task_seconds"],o["feedback_seconds"],context["remaining_seconds"] if context else MAX)
  need(cost is not None and cost==o["total_seconds"],"invalid total")
  if o["action_kind"]=="TASK":
   need(all(o[k] is not None for k in ("task_ref","recipe_ref","role","modality","stimulus_sha256")) and o["task_seconds"]>0,"task option missing identity")
   need(o["support_intent"] in ("UNAIDED","ASSISTED"),"task support intent")
   assisted=o["support_intent"]=="ASSISTED"
   need(o["expected_observation"]==("ASSISTED" if assisted else "INDEPENDENT"),"support observation mismatch")
   need(o["role"]!="SUPPORT" or assisted,"support role requires assistance")
   if assisted:
    need(o["novelty"]!="NOVEL_CANDIDATE","assisted is not novel independent evidence")
    need(context is not None and context["support_permission"]=="ALLOW","support forbidden")
    need(o["purpose"] in ("CORRECTION","PRACTICE","REVIEW"),"assisted cannot be an independent probe")
   need(o["recipe_ref"]["kind"]=="ActionRecipe" and o["recipe_ref"]["package_id"]=="decision-knowledge" and o["recipe_ref"]["version"]=="0.1.5-decision-r1" and o["recipe_ref"]["owner"]=="DP02","recipe type")
   if recipe_resolver is not None:
    r=recipe_resolver(o["recipe_ref"]);need(r is not None,"recipe unresolved");validate_record(r)
    need(lc.eq(lc.own(r),o["recipe_ref"]) and all(lc.eq(r[k],o[k]) for k in ("task_ref","role","modality","stimulus_sha256")) and o["expected_observation"] in r["allowed_observations"],"task recipe mismatch")
  else:need(all(o[k] is None for k in ("task_ref","role","modality","stimulus_sha256")) and o["task_seconds"]==0 and o["expected_observation"]=="NO_OBSERVATION" and o["support_intent"]=="NOT_APPLICABLE" and o["novelty"]=="NOT_APPLICABLE","non-task cannot observe")
  if o["action_kind"]=="STOP_SESSION":need(o["purpose"]=="STOP_SESSION" and o["total_seconds"]==0 and o["recipe_ref"] is None,"stop-session cost")
  if o["action_kind"]=="FEEDBACK_ONLY":
   need(o["purpose"]=="CORRECTION" and o["recipe_ref"] is not None and recipe_resolver is not None,"feedback-only explicit recipe")
   ref=o["recipe_ref"];need(ref["kind"]=="ActionRecipe" and ref["package_id"]=="decision-knowledge" and ref["version"]=="0.1.5-decision-r1" and ref["owner"]=="DP02","feedback recipe type")
   r=recipe_resolver(ref);need(r is not None,"feedback recipe unresolved");validate_record(r)
   need(lc.eq(lc.own(r),ref) and r["feedback_only"]=={"cost_seconds":30,"expected_observation":"NO_OBSERVATION"},"feedback-only recipe authority")
   need(all(lc.eq(f["target_ref"],r["goal_ref"]) for f in d["feedback"]),"feedback goal mismatch")
   if context is not None:need(lc.eq(r["goal_ref"],context["goal_ref"]),"feedback context goal")
  if o["purpose"]=="CORRECTION":need(o["feedback_seconds"]==30 and d["feedback"],"correction cost/feedback")
  else:need(o["feedback_seconds"]==0,"unrelated feedback cost")
 return d

def load_package(root,manifest,expected_pins,external,provenance,require_full=True):
 """Strict typed static package; external/provenance must verify actual pinned bytes."""
 root=pathlib.Path(root);check("manifest",manifest)
 need(lc.eq(manifest["input_pins"],expected_pins),"manifest input drift")
 need(manifest["predecessor"]["commit"]==BASE and manifest["predecessor"]["manifest_sha256"]==BASE_MANIFEST and manifest["predecessor"]["tree"]=="b1043efeb03c25a552c0bc5c85573d17a49fce5b","predecessor identity")
 paths=set();records={}
 for f in manifest["files"]:
  path=f["path"];need(path not in paths and path.startswith(("common/","content/")) and path.endswith(".jsonl"),"manifest path")
  paths.add(path);raw=lc.checked(root,path,f["sha256"]).read_bytes().splitlines()
  need(len(raw)==f["count"],"file count")
  for line in raw:
   r=validate_record(lc.strict_json(line));k=lc.key(lc.own(r))
   need(k not in records,"duplicate record")
   need((r["owner"]=="DP01")==path.startswith("common/"),"owner path")
   need(all(provenance(x) is True for x in r["provenance"]),"provenance not verified")
   records[k]=r
 need(len(records)==manifest["record_count"],"record count")
 def own(ref,kind):
  got=records.get(lc.key(ref));need(got is not None and got["kind"]==kind,"missing local ref")
  return got
 def ext(ref,kind):
  need(ref["kind"]==kind,"external kind")
  got=external(ref);need(got is not None and lc.eq(lc.own(got),ref),"external ref")
  return got
 pol=[r for r in records.values() if r["kind"]=="Policy"];need(len(pol)==1 and lc.eq(pol[0],POLICY),"policy identity")
 recipes=[]
 for r in records.values():
  if r["kind"]=="Policy":
   for ref in r["decision_rules"]:own(ref,"StrategyRule")
  elif r["kind"]=="DecisionExample":
   need(r["rule_refs"],"example no rule")
   for ref in r["rule_refs"]:own(ref,"StrategyRule")
   for ref in r["recipe_refs"]:own(ref,"ActionRecipe")
  elif r["kind"]=="ActionRecipe":
   b=ext(r["binding_ref"],"ConstructBinding");t=ext(r["task_ref"],"Task")
   ext(r["goal_ref"],r["goal_ref"]["kind"]);m=ext(r["method_ref"],"Method");a=ext(r["case_ref"],"ApplicationCase")
   need(all(lc.eq(r[k],b[k]) for k in ("family_id","goal_ref","modality")),"binding mismatch")
   need(lc.eq(a["method_ref"],r["method_ref"]) and any(lc.eq(q,r["case_ref"]) for q in m["positive_case_refs"]) and any(lc.eq(q,r["goal_ref"]) for q in a["goal_refs"]) and any(lc.eq(q,r["goal_ref"]) for q in m["goal_refs"]) and a["modality"]==r["modality"],"method/case applicability")
   need(all(lc.eq(r[k],t[k]) for k in ("family_id","goal_ref","role","modality")),"task mismatch")
   need(lc.digest(t)==r["task_sha256"] and lc.digest(t["stimulus"])==r["stimulus_sha256"],"task digest")
   need(any(lc.eq(q["task_ref"],r["task_ref"]) and q["task_sha256"]==r["task_sha256"] and q["stimulus_sha256"]==r["stimulus_sha256"] for q in b["tasks"]),"task binding")
   recipes.append(r)
 need(len({lc.key(r["task_ref"]) for r in recipes})==len(recipes),"duplicate task recipe")
 if require_full:
  need(len(recipes)==21 and len({r["family_id"] for r in recipes})==7,"recipe denominator")
 return records
