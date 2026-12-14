"""Actual predecessor-driven developer probes. No DP03 data or oracle."""
import argparse, copy, json, pathlib, sqlite3, sys
P=pathlib.Path;ROOT=P(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"consumer"))
import decision_runtime as dr
c=dr.c
def run(a):
 rt=dr.DecisionConsumer(a.archive,a.aux,a.history);results=[];loops=[];seen_outcomes=set()
 with rt as x:
  handles=list(x._prior._prior._old.connections)
  def family(f):
   b=next(x._prior.binding(v) for v in x._prior._contract.bindings.values() if x._prior.binding(v)["family_id"]==f)
   q=dict(subject_id="SYNTHETIC.DP04",binding_ref=c.own(b),as_of=100,policy_ref=x._prior._policy["policy_ref"])
   t={e["role"]:e["task_ref"] for e in b["tasks"]}
   ctx=dict(intent="CONTINUE",goal_state="CONFIRMED",goal_ref=b["goal_ref"],priority="AUTO",audience="ADULT",goal_mode=x._prior._prior._selected[f]["conditions"][0]["value"],remaining_seconds=120,support_permission="ALLOW",motivation_preference="NONE",task_resources=[dict(task_ref=e["task_ref"],availability="AVAILABLE",modality=b["modality"],estimated_seconds=20) for e in b["tasks"]])
   return b,q,ctx,t
  def event(t,q,ctx,i,time,mode,support=None,available=None):
   task=x._prior._tasks[c.key(t)][0];rub=x._prior._external(task["rubric_ref"])
   rule=next(r for r in rub["rules"] if c.eq(r["task_ref"],t))
   response={s["slot_id"]:s["accepted"][0] for s in rule["slots"]}
   if mode=="INCORRECT":response={s["slot_id"]:s["known_wrong"][0] for s in rule["slots"]}
   if mode=="PARTIAL":
    assert len(rule["slots"])>1 and rule["partial_allowed"];s=rule["slots"][0];response[s["slot_id"]]=s["known_wrong"][0]
   if mode=="HOLD":response={}
   return dict(event_id=i,subject_id=q["subject_id"],occurred_at=time,available_at=time if available is None else available,task_ref=t,kind="ATTEMPT",prior_exposure="NONE_REPORTED",request=dict(task_ref=t,response=response,support_state=support or ("ASSISTED" if task["role"]=="SUPPORT" else "INDEPENDENT"),context=dict(audience="ADULT",goal_mode=ctx["goal_mode"],material=task["modality"],material_available=True,support_allowed=task["support_allowed"])))
  def exposure(t,q,i,time,available=None):return dict(event_id=i,subject_id=q["subject_id"],occurred_at=time,available_at=time if available is None else available,task_ref=t,kind="EXPOSURE")
  def check(name,es,q,ctx,expect=None,reason=None,disc=None):
   inputs=copy.deepcopy([es,q,ctx,disc]);d=x.decide(es,q,ctx,[] if disc is None else disc)
   assert c.eq(inputs,[es,q,ctx,disc]),name+" input mutation"
   if expect is not None:assert d["status"]==expect,(name,d["status"],d["reason_code"])
   if reason is not None:assert d["reason_code"]==reason,(name,d["reason_code"])
   assert c.eq(x.explain(d,es,q,ctx,[] if disc is None else disc),d),name+" explain"
   assert "observation" not in d and "stimulus" not in d and all("accepted" not in o and "prompt" not in o for o in d["options"])
   results.append(dict(name=name,status=d["status"],reason=d["reason_code"],purposes=[o["purpose"] for o in d["options"]],digest=c.digest(d)))
   return d
  for f in sorted(x._prior._prior._selected):
   b,q,ctx,t=family(f)
   d=check(f+".cold",[],q,ctx,"SUGGESTED","COLD_START")
   assert d["options"][0]["role"]=="INDEPENDENT" and d["state_summary"]["evidence_class"]=="NO_DETERMINATE_CONTENT"
   no=dict(ctx,task_resources=[dict(r,availability="UNAVAILABLE") for r in ctx["task_resources"]])
   check(f+".unavailable",[],q,no,"CLARIFY","NO_FEASIBLE_ACTION")
  # Four core loops: actual new submissions only. No suggestion creates an event.
  for f,initial,mode,priority in [("CT.FAM.L1.FORM","INCORRECT","CORRECT","CORRECTION"),("CT.FAM.L1.GRAMMAR","PARTIAL","PARTIAL","CORRECTION"),("CT.FAM.L2.WRITE","ASSISTED","INCORRECT","AUTO"),("CT.FAM.L3.READ","CORRECT","HOLD","PRACTICE")]:
   b,q,ctx,t=family(f)
   e=event(t["SUPPORT"] if initial=="ASSISTED" else t["INDEPENDENT"],q,ctx,"FIRST",1,"CORRECT" if initial=="ASSISTED" else initial)
   pc=dict(ctx,priority=priority)
   d=check(f+".before",[e],q,pc,"SUGGESTED")
   o=d["options"][0];assert o["action_kind"]=="TASK"
   if initial in ("INCORRECT","PARTIAL"):assert d["feedback"] and all(z["event_id"]=="FIRST" for z in d["feedback"])
   if initial=="ASSISTED":assert o["purpose"]=="FADING_CHECK" and o["expected_observation"]=="INDEPENDENT"
   follow=event(o["task_ref"],q,ctx,"FOLLOW",2,mode,o["expected_observation"])
   actual=x._prior.project([e,follow],q);row=next(r for r in actual["trace"] if r["event_id"]=="FOLLOW")
   outcome=row["observation"]["response_outcome"] if row["status"]=="EVALUATED" else row["status"]
   assert outcome==mode,(f,mode,outcome)
   seen_outcomes.add(outcome)
   nextd=check(f+".after",[e,follow],q,ctx)
   assert nextd["snapshot_sha256"]!=d["snapshot_sha256"] and nextd["evidence"][-1]["event_id"]=="FOLLOW"
   if mode=="HOLD":assert nextd["status"]=="CLARIFY" and not nextd["feedback"]
   loops.append(dict(family=f,initial=initial,selected_role=o["role"],followup=outcome,after_status=nextd["status"],after_reason=nextd["reason_code"]))
  assert seen_outcomes=={"CORRECT","INCORRECT","PARTIAL","HOLD"}
  b,q,ctx,t=family("CT.FAM.L1.GRAMMAR")
  wrong=event(t["INDEPENDENT"],q,ctx,"WRONG",1,"INCORRECT")
  correct=event(t["INDEPENDENT"],q,ctx,"OK",2,"CORRECT")
  unknown=event(t["INDEPENDENT"],q,ctx,"HOLD",3,"HOLD")
  for name,changes,status,reason in [
   ("stop",dict(intent="STOP",goal_state="CONFLICT",goal_ref=None,remaining_seconds=None),"STOP","EXPLICIT_STOP"),
   ("zero",dict(intent="HELP",remaining_seconds=0),"STOP","ZERO_BUDGET"),
   ("help",dict(intent="HELP"),"HELP","HELP_REQUESTED"),
   ("unknown_budget",dict(remaining_seconds=None),"CLARIFY","UNKNOWN_BUDGET"),
   ("goal_unknown",dict(goal_state="UNKNOWN",goal_ref=None),"CLARIFY","GOAL_UNCONFIRMED"),
   ("priority_unknown",dict(priority="UNKNOWN"),"CLARIFY","PRIORITY_UNKNOWN"),
   ("unsupported_priority",dict(priority="TRANSFER"),"CLARIFY","PRIORITY_NOT_APPLICABLE")]:
   z=check(name,[wrong],q,dict(ctx,**changes),status,reason);assert not z["options"] and not z["feedback"]
  check("latest_hold",[wrong,unknown],q,ctx,"CLARIFY","LATEST_UNKNOWN")
  check("future_hold",[wrong,dict(unknown,available_at=101)],q,dict(ctx,priority="CORRECTION"),"SUGGESTED","KNOWN_WRONG")
  tied=[wrong,dict(correct,occurred_at=1,available_at=1)]
  z=check("tied_feasible_choice",tied,q,ctx,"CHOICE_REQUIRED","CHOICE")
  assert z["no_action"] and len({o["purpose"] for o in z["options"]})>1
  check("tied_single_intent",tied,q,dict(ctx,priority="CORRECTION"),"CLARIFY","TIED_ATTEMPTS")
  check("whole_batch_conflict",[wrong,dict(wrong,available_at=101)],q,ctx,"HOLD","STATE_REJECTED")
  z=check("equal_duplicate",[wrong,copy.deepcopy(wrong)],q,dict(ctx,priority="CORRECTION"),"SUGGESTED")
  assert len(z["evidence"])==1
  check("bool_budget",[],q,dict(ctx,remaining_seconds=True),"REJECTED","INVALID_INPUT")
  check("duplicate_resource",[],q,dict(ctx,task_resources=ctx["task_resources"]+[ctx["task_resources"][0]]),"REJECTED","INVALID_INPUT")
  badref=dict(t["INDEPENDENT"],stable_id="UNKNOWN.TASK")
  check("unknown_resource",[],q,dict(ctx,task_resources=[dict(ctx["task_resources"][0],task_ref=badref)]),"REJECTED","INVALID_INPUT")
  foreign=family("CT.FAM.L2.WRITE")[2]["task_resources"][0]
  z=check("outside_family_resource",[],q,dict(ctx,task_resources=ctx["task_resources"]+[foreign]),"SUGGESTED","COLD_START")
  assert dict(task_ref=foreign["task_ref"],reason_code="OUT_OF_SCOPE") in z["rejected_alternatives"]
  check("other_subject",[dict(wrong,subject_id="SYNTHETIC.OTHER")],q,ctx,"SUGGESTED","COLD_START")
  ex=exposure(t["INDEPENDENT"],q,"DISC",1)
  ann=[dict(event_id="DISC",task_ref=t["INDEPENDENT"])]
  check("disclosed_independent",[ex,correct],q,ctx,"HOLD","DISCLOSURE_SUPPORT_CONFLICT",ann)
  check("disclosed_tie",[ex,dict(correct,occurred_at=1,available_at=1)],q,ctx,"HOLD","DISCLOSURE_SUPPORT_CONFLICT",ann)
  check("future_disclosure",[dict(ex,available_at=101),correct],q,dict(ctx,priority="PRACTICE"),"SUGGESTED",None,ann)
  check("missing_disclosure",[correct],q,ctx,"REJECTED","INVALID_INPUT",ann)
  check("foreign_disclosure",[dict(ex,subject_id="SYNTHETIC.OTHER"),correct],q,ctx,"REJECTED","INVALID_INPUT",ann)
  assisted=event(t["INDEPENDENT"],q,ctx,"ASSISTED",2,"CORRECT","ASSISTED")
  z=check("disclosed_assisted",[ex,assisted],q,ctx,"SUGGESTED","FADE",ann);assert z["options"][0]["role"]=="TRANSFER"
  z=check("support_denied",[wrong],q,dict(ctx,support_permission="DENY",priority="CORRECTION"),"SUGGESTED","KNOWN_WRONG");assert z["options"][0]["role"]=="TRANSFER" and z["options"][0]["support_intent"]=="UNAIDED"
  z=check("feedback_only",[wrong],q,dict(ctx,remaining_seconds=30,priority="CORRECTION"),"SUGGESTED","KNOWN_WRONG");assert z["options"][0]["action_kind"]=="FEEDBACK_ONLY" and z["options"][0]["recipe_ref"]==c.own(x._recipes[c.key(t["INDEPENDENT"])]) and not z["expected_observation"]
  check("budget_29",[wrong],q,dict(ctx,remaining_seconds=29,priority="CORRECTION"),"CLARIFY","NO_FEASIBLE_ACTION")
  z=check("overflow",[wrong],q,dict(ctx,remaining_seconds=30,task_resources=[dict(r,estimated_seconds=dcmax) for r,dcmax in zip(ctx["task_resources"],[c.MAX_TIME]*3)],priority="CORRECTION"),"SUGGESTED","KNOWN_WRONG");assert z["options"][0]["action_kind"]=="FEEDBACK_ONLY"
  z=check("choice",[correct],q,ctx,"CHOICE_REQUIRED","CHOICE");assert z["no_action"] and not z["expected_observation"] and {o["purpose"] for o in z["options"]}=={"PRACTICE","TRANSFER"}
  distinct=event(t["TRANSFER"],q,ctx,"DISTINCT",4,"CORRECT")
  z=check("multi_stimulus_stop",[correct,distinct],q,ctx,"SUGGESTED","STOP_SESSION")
  assert z["no_action"] and not z["expected_observation"] and z["state_summary"]["multi_stimulus"]=="LIMITED_CONSISTENT_MULTI_STIMULUS" and not z["feedback"]
  z=check("review",[correct],dict(q,as_of=604803),dict(ctx,priority="REVIEW"),"SUGGESTED","REVIEW");assert z["state_summary"]["freshness"]=="OUTSIDE_WINDOW"
  z=check("motivation",[],q,dict(ctx,motivation_preference="SMALL_STEP"),"SUGGESTED","COLD_START");assert z["motivation"]=="SMALL_STEP"
  tamper=copy.deepcopy(z);tamper["options"][0]["total_seconds"]+=1
  assert x.explain(tamper,[],q,dict(ctx,motivation_preference="SMALL_STEP"))["status"]=="REJECTED"
  results.append(dict(name="explain_tamper",status="REJECTED"))
  # No state persisted by any suggestion; input order is canonical.
  d1=x.decide([wrong,correct],q,ctx);d2=x.decide([correct,wrong],q,dict(ctx,task_resources=list(reversed(ctx["task_resources"]))));assert c.eq(d1,d2)
  results.append(dict(name="canonical_order",status="PASS",digest=c.digest(d1)))
 assert rt.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 for h in handles:
  try:h.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("open handle")
 # Missing historical root and caller-mutated manifest must not silently open.
 for name,instance in [("source_missing",dr.DecisionConsumer(a.archive,a.aux,a.history/"nonexistent")),("manifest_tamper",dr.DecisionConsumer(a.archive,a.aux,a.history,manifest={"record_count":88}))]:
  try:
   with instance:raise AssertionError("tampered source opened")
  except (ValueError,FileNotFoundError):pass
  else:raise AssertionError("tampered source accepted")
  results.append(dict(name=name,status="REJECTED"))
 report=dict(checks=len(results),families=7,core_loops=loops,observed_followup_outcomes=sorted(seen_outcomes),results=results,closure=rt.closed_receipt,independent_reference="NOT_ACCESSED",learner_effect="NOT_TESTED")
 a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
 print("DP04_DEVELOPER_PASS",len(results),len(loops),sorted(seen_outcomes),rt.closed_receipt)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","output"):p.add_argument(k,type=P)
 run(p.parse_args())
