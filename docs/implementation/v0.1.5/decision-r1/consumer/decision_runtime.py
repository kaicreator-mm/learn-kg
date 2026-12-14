"""Read-only, source-bound adaptive decision consumer. No oracle, scoring copy or scheduling."""
import collections, copy, pathlib, sys
from jsonschema import ValidationError
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.4/learner-r1"
sys.path.insert(0,str(ROOT/"validation"))
import decision_contract as dc
sys.path.insert(0,str(PRIOR/"consumer"))
import learner_runtime as lr
c=dc.lc
BAD=(ValueError,TypeError,KeyError,ValidationError,RecursionError,IndexError)
CONTENT_SHA="4cadaae839f7ca762000ca19e66ae443c36b8c8885dd4ca587f0041358b71dea"
PURPOSE_ORDER=dc.POLICY["purpose_order"]
TOPIC={"DIAGNOSTIC":"GOAL_CHOICE","CORRECTION":"CORRECTION_FEEDBACK","FADING_CHECK":"SCAFFOLD_FADING","PRACTICE":"PRACTICE_PROGRESSION","TRANSFER":"TRANSFER","REVIEW":"SPACED_REVIEW","STOP_SESSION":"MOTIVATION_HELP_EXIT"}
REASON={"DIAGNOSTIC":"COLD_START","CORRECTION":"KNOWN_WRONG","FADING_CHECK":"FADE","PRACTICE":"PRACTICE","TRANSFER":"TRANSFER","REVIEW":"REVIEW","STOP_SESSION":"STOP_SESSION"}
def read(p):return c.strict_json(p.read_bytes())
def require(ok,msg):
 if not ok:raise ValueError(msg)
class DecisionConsumer:
 def __init__(self,archive,aux_root,history_root,package_root=ROOT,manifest=None):
  self.archive=P(archive);self.aux=P(aux_root);self.history=P(history_root);self.root=P(package_root)
  self.manifest=copy.deepcopy(manifest);self._prior=None;self._records=None;self.closed_receipt=None
 def __enter__(self):
  try:return self.open()
  except BaseException:self.close();raise
 def __exit__(self,*args):self.close()
 def open(self):
  require(self._prior is None,"already open")
  self.closed_receipt=None
  m=read(c.checked(self.root,"content/validation-manifest.json",CONTENT_SHA))
  require(self.manifest is None or c.eq(self.manifest,m),"manifest differs from accepted content")
  for path,h in m["input_pins"].items():
   c.checked(self.root,path,h);c.checked(ROOT,path,h)
  prior_manifest=read(c.checked(PRIOR,"release/candidate-manifest.json",dc.BASE_MANIFEST))
  require(len(prior_manifest["package_files_sha256"])==61 and len(prior_manifest["external_inputs"])==24,"prior denominator")
  for path,h in prior_manifest["package_files_sha256"].items():c.checked(PRIOR,path,h)
  for item in prior_manifest["external_inputs"]:
   c.checked((self.aux if item["root"]=="aux" else self.history)/item["commit"],item["path"],item["sha256"])
  # Resolve selected historical identity and supporting records against pinned bytes.
  evidence=read(self.root/"intake/selected-evidence.json");cache={};sources=[]
  def historical(l):
   k=(l["commit"],l["path"])
   if k not in cache:cache[k]=c.checked(self.history/l["commit"],l["path"],l["file_sha256"]).read_bytes().splitlines()
   require(1<=l["line"]<=len(cache[k]),"history line")
   raw=cache[k][l["line"]-1];r=c.strict_json(raw)
   require(lr.sha(raw)==l["record_sha256"] and c.digest(r)==l["canonical_record_sha256"] and all(r[k]==l["ref"][k] for k in ("kind","owner","stable_id")) and r["status"]==l["source_status"],"history identity")
   return r
  for a in evidence["anchors"]:
   l=a["locator"];r=historical(l)
   require(r["statement"]==a["statement"] and r["negative_boundary"]==a["negative_boundary"] and c.eq(r["conditions"],a["conditions"]),"history boundary")
   for d in a["direct_dependencies"]:historical(d["locator"])
   for q in a["authoring_provenance"]:
    b=c.checked(self.history/q["commit"],q["path"],q["sha256"]).read_bytes()
    require(c.digest(lr.rt.pointer(c.strict_json(b),q["json_pointer"]))==q["selected_value_sha256"],"authoring pointer")
   sources.append(dict(origin="HISTORICAL",commit=l["commit"],path=l["path"],file_sha256=l["file_sha256"],line=l["line"],stable_id=l["ref"]["stable_id"],record_sha256=l["record_sha256"],status=l["source_status"],disposition="ADAPT_BOUNDED"))
  require(len(sources)==18,"historical source denominator")
  self._prior=lr.LearnerEvidenceConsumer(self.archive,self.aux,manifest=read(PRIOR/"manifest.json"),history_root=self.history)
  try:
   self._prior.__enter__()
   def resolve(q):return self._prior.binding(q) if q["kind"]=="ConstructBinding" else self._prior._external(q)
   def provenance(q):
    if q["origin"]=="HISTORICAL":return q in sources
    if q["origin"]=="PREDECESSOR":
     r=resolve(q["ref"]);return q["commit"]==dc.BASE and r is not None and c.eq(c.own(r),q["ref"]) and c.digest(r)==q["record_sha256"]
    return q["origin"]=="DESIGN" and q["commit"]=="28d71e0f09357e73957c324abcb77ea478eb8a5b" and q["path"]=="docs/implementation/v0.1.5/decision-r1/architecture-l2.md" and q["sha256"]==m["input_pins"]["architecture-l2.md"] and q["locator"]==q["expected_id"] and q["locator"] in (self.root/"architecture-l2.md").read_text()
   self._records=dc.load_package(self.root,m,m["input_pins"],resolve,provenance)
   require(len(self._records)==87,"record denominator")
   self._recipes={c.key(r["task_ref"]):r for r in self._records.values() if r["kind"]=="ActionRecipe"}
   self._rules={r["topic"]:c.own(r) for r in self._records.values() if r["kind"]=="StrategyRule" and r["owner"]=="DP02"}
   require(len(self._recipes)==21 and len(self._rules)==8,"recipe or rule denominator")
   return self
  except BaseException:self.close();raise
 def close(self):
  p=self._prior;self._prior=None;self._records=None;self._recipes={};self._rules={}
  if p is not None:p.close();self.closed_receipt=p.closed_receipt
 def _resolve_recipe(self,r):return self._records.get(c.key(r))
 def _base(self):
  return dict(status="REJECTED",reason_code="INVALID_INPUT",query_sha256=None,context_sha256=None,events_sha256=None,disclosures_sha256=None,predecessor_sha=dc.BASE,predecessor_manifest_sha256=dc.BASE_MANIFEST,policy_sha256=None,binding_sha256=None,snapshot_sha256=None,topic_refs=[],rule_refs=[],evidence=[],state_summary=None,options=[],rejected_alternatives=[],feedback=[],motivation="NONE",no_action=True,expected_observation=False,learner_effect="NOT_TESTED",rights="HOLD",official="NONE",comparability="NOT_ESTABLISHED")
 def _finish(self,d,st,reason,ctx=None,options=(),feedback=(),topics=()):
  d.update(status=st,reason_code=reason,options=list(options),feedback=list(feedback))
  # The same applied rule identity is the topic's concrete source-bound record.
  d["topic_refs"]=[self._rules[t] for t in sorted(set(topics))]
  d["rule_refs"]=copy.deepcopy(d["topic_refs"])
  d["no_action"]=st!="SUGGESTED" or d["options"][0]["action_kind"]=="STOP_SESSION"
  d["expected_observation"]=st=="SUGGESTED" and d["options"][0]["expected_observation"]!="NO_OBSERVATION"
  if st=="SUGGESTED" and not d["no_action"] and ctx is not None and ctx["motivation_preference"] in ("ENCOURAGEMENT","SMALL_STEP"):d["motivation"]=ctx["motivation_preference"]
  return copy.deepcopy(dc.validate_decision(d,ctx,self._resolve_recipe))
 def decide(self,events,query,context,disclosures=()):
  if self._records is None:raise ValueError("consumer not open")
  d=self._base()
  # None is not a valid annotation list; omitted annotations are empty.
  if disclosures==():disclosures=[]
  try:
   partition=dc.envelope(query,events,context,disclosures,self._prior._policy)
   b=self._prior.binding(query["binding_ref"]);ctx=dc.canonical_context(context)
   if ctx["goal_ref"] is not None:
    require(self._prior._external(ctx["goal_ref"]) is not None,"unknown goal")
   resources={c.key(r["task_ref"]):r for r in ctx["task_resources"]}
   require(all(k in self._recipes for k in resources),"unknown resource task")
   visible={e["event_id"]:e for e in partition["accepted"]+partition["unavailable"] if e["subject_id"]==query["subject_id"]}
   for ann in disclosures:
    e=visible.get(ann["event_id"]);require(e is not None and e["kind"]=="EXPOSURE" and c.eq(e["task_ref"],ann["task_ref"]),"invalid disclosure")
    require(any(c.eq(t["task_ref"],e["task_ref"]) for t in b["tasks"]),"disclosure outside binding")
   d.update(query_sha256=c.digest(query),context_sha256=c.digest(ctx),events_sha256=dc.event_digest(events),disclosures_sha256=dc.disclosure_digest(disclosures))
  except BAD:return self._finish(self._base(),"REJECTED","INVALID_INPUT")
  early=dc.early_status(ctx)
  if early:return self._finish(d,*early,ctx,topics=["MOTIVATION_HELP_EXIT" if early[0] in ("STOP","HELP") else "GOAL_CHOICE"])
  if not c.eq(b["goal_ref"],ctx["goal_ref"]):return self._finish(d,"HOLD","GOAL_MISMATCH",ctx,topics=["GOAL_CHOICE"])
  scope=self._prior._prior._selected[b["family_id"]]
  if ctx["goal_mode"]!=scope["conditions"][0]["value"]:return self._finish(d,"CLARIFY","CONTEXT_UNRESOLVED",ctx,topics=["GOAL_CHOICE"])
  if query["subject_id"] in partition["conflicts"] or partition["invalid"].get(query["subject_id"],0):return self._finish(d,"HOLD","STATE_REJECTED",ctx)
  try:
   s=self._prior.project(events,query)
   require(s["status"]=="PROJECTED" and c.eq(self._prior.explain(s,events,query),s),"prior projection")
   require(not s["audit"]["reject"] and not s["audit"]["invalid"],"invalid selected event")
   disc=dc.disclosure_state(disclosures,s["trace"])
  except BAD:return self._finish(d,"HOLD","STATE_REJECTED",ctx)
  d.update(policy_sha256=s["policy_sha256"],binding_sha256=s["binding_sha256"],snapshot_sha256=c.digest(s),state_summary={k:s[k] for k in ("evidence_class","consistency","freshness","multi_stimulus")},evidence=[{k:t[k] for k in ("event_id","event_sha256","observation_sha256")} for t in s["trace"] if t["status"]!="NOT_AVAILABLE_AS_OF"])
  if disc["conflict_events"]:return self._finish(d,"HOLD","DISCLOSURE_SUPPORT_CONFLICT",ctx,topics=["SCAFFOLD_FADING"])
  latest=dc.latest_attempts(s["trace"])
  if latest and any(t["status"]!="EVALUATED" for t in latest):return self._finish(d,"CLARIFY","LATEST_UNKNOWN",ctx,topics=["CORRECTION_FEEDBACK"])
  signatures={(t["observation"]["response_outcome"],t["observation"]["support_state"]) for t in latest}
  tied=len(signatures)>1
  observed={t["stimulus_sha256"] for t in s["trace"] if t["status"]!="NOT_AVAILABLE_AS_OF"}
  disclosed=set(disc["disclosed_stimuli"]);purposes=[];feedback=[]
  if not latest:purposes=["DIAGNOSTIC"]
  else:
   if any(outcome in ("INCORRECT","PARTIAL") for outcome,support in signatures):
    purposes.append("CORRECTION")
    for t in latest:
     if t["observation"]["response_outcome"] not in ("INCORRECT","PARTIAL"):continue
     r=self._recipes[c.key(t["declared_task_ref"])]
     for slot in t["observation"]["slots"]:
      if slot["outcome"]=="INCORRECT":
       ids=sorted({a for h in s["hypotheses"] if h["event_id"]==t["event_id"] and h["slot_id"]==slot["slot_id"] for a in h["alternative_ids"]})
       feedback.append(dict(target_ref=r["goal_ref"],event_id=t["event_id"],slot_id=slot["slot_id"],outcome="INCORRECT",process_hint=r["feedback_template"],causal_status="UNKNOWN",alternative_ids=ids))
    if not feedback:return self._finish(d,"CLARIFY","LATEST_UNKNOWN",ctx,topics=["CORRECTION_FEEDBACK"])
   if any(outcome=="CORRECT" and support!="INDEPENDENT" for outcome,support in signatures):
    purposes.append("FADING_CHECK")
   if any(outcome=="CORRECT" and support=="INDEPENDENT" for outcome,support in signatures):
    if s["multi_stimulus"]=="LIMITED_CONSISTENT_MULTI_STIMULUS":purposes.extend(["TRANSFER","STOP_SESSION"])
    else:purposes.extend(["PRACTICE","TRANSFER"])
  if s["freshness"]=="OUTSIDE_WINDOW" or ctx["priority"]=="REVIEW":purposes.append("REVIEW")
  requested=ctx["priority"]
  if requested!="AUTO":
   if requested not in purposes:return self._finish(d,"CLARIFY","PRIORITY_NOT_APPLICABLE",ctx,topics=["RESOURCE_CONFLICT_FALLBACK"])
   purposes=[requested]
  # Known resources outside the selected family are never eligible.
  familykeys={c.key(t["task_ref"]) for t in b["tasks"]}
  rejected={(k,"OUT_OF_SCOPE") for k in resources if k not in familykeys}
  def deny(k,reason):rejected.add((k,reason));return None
  def option(k,purpose):
   r=self._recipes[k];t=self._prior._tasks[k][0];resource=resources.get(k)
   if resource is None or resource["availability"]=="UNKNOWN" or resource["estimated_seconds"] is None or resource["modality"] is None:return deny(k,"RESOURCE_UNKNOWN")
   if resource["availability"]!="AVAILABLE":return deny(k,"RESOURCE_UNAVAILABLE")
   if resource["modality"]!=r["modality"]:return deny(k,"MODALITY_MISMATCH")
   role=r["role"];stim=r["stimulus_sha256"]
   assisted=role=="SUPPORT"
   if role!="SUPPORT" and purpose=="CORRECTION" and stim in {t["stimulus_sha256"] for t in latest}:assisted=True
   if stim in disclosed:
    if purpose in ("PRACTICE","REVIEW","CORRECTION"):assisted=True
    else:return deny(k,"DISCLOSED_STIMULUS")
   if assisted and (ctx["support_permission"]!="ALLOW" or purpose not in ("CORRECTION","PRACTICE","REVIEW")):return deny(k,"SUPPORT_DENIED")
   if purpose in ("FADING_CHECK","TRANSFER") and stim in observed:return deny(k,"REPEATED_STIMULUS")
   if ("ASSISTED" if assisted else "INDEPENDENT") not in r["allowed_observations"]:return deny(k,"SUPPORT_DENIED")
   presented=self._prior._prior.present(r["task_ref"],dict(audience=ctx["audience"],goal_mode=ctx["goal_mode"],material=resource["modality"],material_available=True,support_allowed=t["support_allowed"]))
   if presented.get("status")!="READY":return deny(k,"PRESENT_HOLD")
   fb=30 if purpose=="CORRECTION" else 0
   try:total=dc.aggregate(resource["estimated_seconds"],fb,ctx["remaining_seconds"])
   except ValueError:return deny(k,"COST_EXCEEDS_BUDGET")
   if total is None:return deny(k,"COST_EXCEEDS_BUDGET")
   return dict(action_kind="TASK",purpose=purpose,task_ref=r["task_ref"],role=role,modality=r["modality"],recipe_ref=c.own(r),stimulus_sha256=stim,task_seconds=resource["estimated_seconds"],feedback_seconds=fb,total_seconds=total,support_intent="ASSISTED" if assisted else "UNAIDED",expected_observation="ASSISTED" if assisted else "INDEPENDENT",novelty="REPEATED" if stim in observed else "UNKNOWN" if assisted else "NOVEL_CANDIDATE")
  opts=[]
  for purpose in PURPOSE_ORDER:
   if purpose not in purposes:continue
   if purpose=="STOP_SESSION":
    opts.append(dict(action_kind="STOP_SESSION",purpose=purpose,task_ref=None,role=None,modality=None,recipe_ref=None,stimulus_sha256=None,task_seconds=0,feedback_seconds=0,total_seconds=0,support_intent="NOT_APPLICABLE",expected_observation="NO_OBSERVATION",novelty="NOT_APPLICABLE"));continue
   # Stable one candidate per purpose; do not rank by estimated efficacy.
   order=("SUPPORT","INDEPENDENT","TRANSFER") if purpose=="CORRECTION" else ("TRANSFER",) if purpose=="TRANSFER" else ("INDEPENDENT","TRANSFER")
   found=None
   for role in order:
    for k in sorted(familykeys):
     if self._recipes[k]["role"]==role:
      found=option(k,purpose)
      if found:break
    if found:break
   if found:opts.append(found)
   elif purpose=="CORRECTION" and ctx["remaining_seconds"]>=30 and len({c.key(t["declared_task_ref"]) for t in latest})==1:
    r=self._recipes[c.key(latest[0]["declared_task_ref"])]
    if r["feedback_only"]=={"cost_seconds":30,"expected_observation":"NO_OBSERVATION"}:
     opts.append(dict(action_kind="FEEDBACK_ONLY",purpose=purpose,task_ref=None,role=None,modality=None,recipe_ref=c.own(r),stimulus_sha256=None,task_seconds=0,feedback_seconds=30,total_seconds=30,support_intent="NOT_APPLICABLE",expected_observation="NO_OBSERVATION",novelty="NOT_APPLICABLE"))
  d["rejected_alternatives"]=[dict(task_ref=self._recipes[k]["task_ref"],reason_code=reason) for k,reason in sorted(rejected)]
  if tied and len({o["purpose"] for o in opts})<2:
   return self._finish(d,"CLARIFY","TIED_ATTEMPTS",ctx,topics=["RESOURCE_CONFLICT_FALLBACK"])
  if not opts:
   clarify=any(reason in ("RESOURCE_UNKNOWN","RESOURCE_UNAVAILABLE","MODALITY_MISMATCH","COST_EXCEEDS_BUDGET") for k,reason in rejected)
   return self._finish(d,"CLARIFY" if clarify else "HOLD","NO_FEASIBLE_ACTION",ctx,topics=["RESOURCE_CONFLICT_FALLBACK"])
  topics=[TOPIC[o["purpose"]] for o in opts]
  if len(opts)>1:topics.append("RESOURCE_CONFLICT_FALLBACK")
  fb=feedback if any(o["purpose"]=="CORRECTION" for o in opts) else []
  return self._finish(d,"CHOICE_REQUIRED" if len(opts)>1 else "SUGGESTED","CHOICE" if len(opts)>1 else REASON[opts[0]["purpose"]],ctx,opts,fb,topics)
 def explain(self,decision,events,query,context,disclosures=()):
  if self._records is None:raise ValueError("consumer not open")
  try:
   dc.validate_decision(decision,context,self._resolve_recipe)
   actual=self.decide(events,query,context,disclosures)
   if c.eq(actual,decision):return copy.deepcopy(actual)
  except BAD:pass
  return self._finish(self._base(),"REJECTED","INVALID_INPUT")
