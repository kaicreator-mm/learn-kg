"""Compare the accepted prospective reference against the actual decision consumer.
No reference or implementation writes; preserve every failed row, never tune expected values.
"""
import argparse, collections, copy, hashlib, json, pathlib, sqlite3, subprocess, sys
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
REF=ROOT/"reference"
sys.path.insert(0,str(ROOT/"consumer"))
import decision_runtime as dr
import disposition as disp
c=dr.c
dc=dr.dc
SEAL_SHA="f1f4b125c9cf7fd73638b9f60268a1550d6782a435224862b6b7ca7649431cb6"
def read(p):return c.strict_json(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def prior_receipt(p):
 r=dict(status=p["status"],snapshot_sha256=c.digest(p))
 if p["status"]=="PROJECTED":
  r.update({k:p[k] for k in ("evidence_class","independent_counts","freshness","multi_stimulus","delayed_status")})
  r["trace"]=[dict(event_id=t["event_id"],status=t["status"],observation_sha256=t["observation_sha256"],novelty=t["novelty"],outcome=t["observation"]["response_outcome"] if t["observation"] else None) for t in p["trace"]]
 return r
def run(args):
 assert sha(REF/"seal.json")==SEAL_SHA
 subprocess.run([sys.executable,str(REF/"verify_support_unknown.py"),str(REF)],check=True)
 seal=read(REF/"seal.json");steps=read(REF/"steps.json");cases=read(REF/"cases.json")
 assert len(steps)==56 and len(cases)==40
 authority=disp.load(c)
 affected=next(s for s in steps if s["step_id"]=="TIE01.S1")
 disp.bind(c,authority,affected)
 rt=dr.DecisionConsumer(args.archive,args.aux,args.history)
 rows=[];negative=[];previous={};loops=[];case_by={a["case_id"]:a for a in cases}
 with rt as x:
  handles=list(x._prior._prior._old.connections)
  for s in steps:
   sid=s["step_id"];exp=s["expected"];inputs={k:copy.deepcopy(s[k]) for k in ("events","query","context","disclosures")}
   events,q,ctx,disc=(inputs[k] for k in ("events","query","context","disclosures"))
   errors=[];checks=[]
   def check(name,ok):
    checks.append(dict(check=name,pass_=bool(ok)))
    if not ok:errors.append(name)
   d=None;prior=None;follow=None
   try:
    check("sealed_input",c.digest(inputs)==s["input_sha256"])
    prior=x._prior.project(events,q)
    receipt=prior_receipt(prior)
    check("actual_prior_receipt",c.eq(receipt,s["prior_observation_receipt"]))
    if prior["status"]=="PROJECTED":
     check("actual_prior_explain",c.eq(x._prior.explain(prior,events,q),prior))
    d=x.decide(events,q,ctx,disc)
    # Malformed context controls require the refusal itself to validate, not the malformed input.
    try:dc.validate_context(ctx);context_valid=True
    except dr.BAD:context_valid=False
    try:dc.validate_decision(d,ctx if context_valid else None,x._resolve_recipe);check("decision_schema_and_semantics",True)
    except dr.BAD:check("decision_schema_and_semantics",False)
    check("status_in",d["status"] in exp["status_in"])
    check("qualifications",all(d[k]==v for k,v in exp["qualification"].items()))
    for k in ("no_action","expected_observation"):
     if exp[k] is not None:check(k,d[k] is exp[k])
    opts=d["options"]
    check("purpose_in",all(o["purpose"] in exp["purpose_in"] for o in opts))
    check("allowed_task_roles",all(o["role"] in exp["allowed_task_roles"] if o["action_kind"]=="TASK" else o["role"] is None for o in opts))
    if "required_purposes" in exp:check("required_purposes",set(exp["required_purposes"])<=set(o["purpose"] for o in opts))
    if "action_kind_in" in exp:check("action_kind_in",all(o["action_kind"] in exp["action_kind_in"] for o in opts))
    if "novelty_in" in exp:check("novelty_in",all(o["novelty"] in exp["novelty_in"] for o in opts))
    if "motivation_allowed" in exp:check("motivation_allowed",d["motivation"] in exp["motivation_allowed"])
    else:check("motivation_context",d["motivation"] in ("NONE",ctx.get("motivation_preference")) and (d["motivation"]=="NONE" or (d["status"]=="SUGGESTED" and not d["no_action"])))
    if d["query_sha256"] is not None:
     check("input_provenance",d["query_sha256"]==c.digest(q) and d["context_sha256"]==c.digest(dc.canonical_context(ctx)) and d["events_sha256"]==dc.event_digest(events) and d["disclosures_sha256"]==dc.disclosure_digest(disc))
    else:check("refusal_provenance",d["status"]=="REJECTED" and all(d[k] is None for k in ("context_sha256","events_sha256","disclosures_sha256")))
    if d["snapshot_sha256"] is not None:
     check("snapshot_provenance",d["snapshot_sha256"]==c.digest(prior) and prior["status"]=="PROJECTED")
     check("state_summary",c.eq(d["state_summary"],{k:prior[k] for k in ("evidence_class","consistency","freshness","multi_stimulus")}))
     check("evidence_trace",c.eq(d["evidence"],[{k:t[k] for k in ("event_id","event_sha256","observation_sha256")} for t in prior["trace"] if t["status"]!="NOT_AVAILABLE_AS_OF"]))
     check("state_pins",d["policy_sha256"]==prior["policy_sha256"] and d["binding_sha256"]==prior["binding_sha256"])
    else:check("no_fabricated_state",d["state_summary"] is None and not d["evidence"] and not opts)
    check("rule_provenance",c.eq(d["topic_refs"],d["rule_refs"]) and all(c.eq(c.own(x._records[c.key(r)]),r) and x._records[c.key(r)]["kind"]=="StrategyRule" for r in d["rule_refs"]))
    resources={c.key(r["task_ref"]):r for r in ctx["task_resources"]} if context_valid else {}
    binding=x._prior.binding(q["binding_ref"])
    familykeys={c.key(t["task_ref"]) for t in binding["tasks"]}
    observed={t["stimulus_sha256"] for t in prior.get("trace",[]) if t["status"]!="NOT_AVAILABLE_AS_OF"}
    for i,o in enumerate(opts):
     name=f"option_{i}_"
     check(name+"cost",o["total_seconds"]==o["task_seconds"]+o["feedback_seconds"] and type(ctx["remaining_seconds"]) is int and o["total_seconds"]<=ctx["remaining_seconds"])
     if o["action_kind"]=="TASK":
      k=c.key(o["task_ref"]);r=x._resolve_recipe(o["recipe_ref"]);res=resources.get(k)
      check(name+"identity_resource",k in familykeys and r is not None and all(c.eq(r[f],o[f]) for f in ("task_ref","role","modality","stimulus_sha256")) and res is not None and res["availability"]=="AVAILABLE" and res["modality"]==o["modality"] and res["estimated_seconds"]==o["task_seconds"])
      check(name+"support_permission",o["support_intent"]!="ASSISTED" or ctx["support_permission"]=="ALLOW")
      check(name+"novelty",o["novelty"]!="NOVEL_CANDIDATE" or (o["support_intent"]=="UNAIDED" and o["stimulus_sha256"] not in observed))
      if res and r:
       task=x._prior._tasks[k][0]
       presented=x._prior._prior.present(r["task_ref"],dict(audience=ctx["audience"],goal_mode=ctx["goal_mode"],material=res["modality"],material_available=True,support_allowed=task["support_allowed"]))
       check(name+"actual_ready",presented.get("status")=="READY")
     elif o["action_kind"]=="FEEDBACK_ONLY":check(name+"feedback_only",o["total_seconds"]==30 and o["expected_observation"]=="NO_OBSERVATION")
    fb=exp["feedback"]
    required=fb=="ACTUAL_WRONG_SLOTS" or (fb=="IF_SUGGESTED_ACTUAL_WRONG_SLOTS" and d["status"]=="SUGGESTED")
    overlay=sid=="TIE01.S1"
    if required or overlay:
     exact=[]
     for t in dc.latest_attempts(prior.get("trace",[])):
      if t["status"]!="EVALUATED" or t["observation"]["response_outcome"] not in ("INCORRECT","PARTIAL"):continue
      recipe=x._recipes[c.key(t["declared_task_ref"])]
      for sl in t["observation"]["slots"]:
       if sl["outcome"]!="INCORRECT":continue
       aids=sorted({a for h in prior["hypotheses"] if h["event_id"]==t["event_id"] and h["slot_id"]==sl["slot_id"] for a in h["alternative_ids"]})
       exact.append(dict(target_ref=recipe["goal_ref"],event_id=t["event_id"],slot_id=sl["slot_id"],outcome="INCORRECT",process_hint=recipe["feedback_template"],causal_status="UNKNOWN",alternative_ids=aids))
     if overlay:
      check("conditional_unselected_correction_feedback",disp.conditional(c,d,exact,ctx))
     else:check("actual_wrong_slots_no_answer",bool(exact) and sorted(map(c.canonical,exact))==sorted(map(c.canonical,d["feedback"])))
    else:check("no_feedback",not d["feedback"])
    check("no_fabricated_observation",not any(k in d for k in ("observation","independent_credit","stimulus")) and all(not any(k in o for k in ("accepted","prompt","observation","independent_credit")) for o in opts))
    check("exact_explain_replay",c.eq(x.explain(d,events,q,ctx,disc),d))
    tamper=copy.deepcopy(d);tamper["reason_code"]="INVALID_INPUT" if d["reason_code"]!="INVALID_INPUT" else "EXPLICIT_STOP"
    td=x.explain(tamper,events,q,ctx,disc)
    check("tamper_reject",td["status"]=="REJECTED" and td["no_action"] and not td["options"] and not c.eq(td,tamper))
    check("no_mutation",c.eq(inputs,{k:s[k] for k in inputs}))
    if s["followup_event_id"]:
     t=next(t for t in prior.get("trace",[]) if t["event_id"]==s["followup_event_id"])
     event=next(e for e in events if e["event_id"]==s["followup_event_id"])
     check("actual_followup",event["kind"]=="ATTEMPT" and t["observation"] is not None and c.digest(t["observation"])==t["observation_sha256"])
     follow=dict(event_id=t["event_id"],status=t["status"],outcome="HOLD" if t["status"]=="HOLD" else t["observation"]["response_outcome"],observation_sha256=t["observation_sha256"])
     if case_by[s["case_id"]]["deep_core"]:
      prev=previous.get(s["case_id"])
      check("actual_core_loop_choice",prev is not None and prev["status"]=="SUGGESTED" and len(prev["options"])==1 and prev["options"][0]["action_kind"]=="TASK" and c.eq(prev["options"][0]["task_ref"],event["task_ref"]) and prev["options"][0]["expected_observation"]==event["request"]["support_state"])
      loops.append(dict(case_id=s["case_id"],step_id=sid,**follow))
    previous[s["case_id"]]=copy.deepcopy(d)
   except Exception as e:
    errors.append("execution:"+type(e).__name__+":"+str(e)[:500])
   row=dict(case_id=s["case_id"],step_id=sid,input_sha256=s["input_sha256"],expected_sha256=c.digest(exp),categories=s["categories"],category_na=s["category_na"],topic_views=s["topic_views"],checks=checks,passed=not errors,errors=errors,actual_sha256=c.digest(d) if d is not None else None,actual_status=d["status"] if d is not None else None,followup=follow)
   if sid=="TIE01.S1":
    row["disposition"]={"authority":authority["authority"],"original_predicate":"no_feedback","original_predicate_pass":not d["feedback"] if d is not None else False,"effective_predicate":"conditional_unselected_correction_feedback","effective_predicate_pass":any(t["check"]=="conditional_unselected_correction_feedback" and t["pass_"] for t in checks)}
   rows.append(row)
   if errors:negative.append(dict(step_id=sid,errors=errors,expected=exp,actual=d,actual_prior=prior_receipt(prior) if prior is not None else None))
 assert rt.closed_receipt==seal["closure"]
 for h in handles:
  try:h.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("saved handle open")
 assert sha(REF/"seal.json")==SEAL_SHA
 assert len(rows)==56 and len({r["step_id"] for r in rows})==56
 assert {v["case_id"] for v in loops}==set(seal["core_cases"]) and {v["outcome"] for v in loops}==set(seal["core_followup_outcomes"])
 passed=sum(r["passed"] for r in rows)
 case_pass=sum(all(r["passed"] for r in rows if r["case_id"]==ca["case_id"]) for ca in cases)
 report=dict(schema="learn-kg-dp05-joint-r2",disposition_sha256=disp.PIN,original_report_sha256=authority["original_report_sha256"],original_negative_sha256=authority["original_negative_sha256"],original_failed_steps=1,original_failed_checks=1,effective_failed_checks=sum(not t["pass_"] for r in rows for t in r["checks"]),seal_sha256=SEAL_SHA,step_count=56,case_count=40,passed_steps=passed,passed_cases=case_pass,category_counts=seal["category_counts"],category_na_count=seal["category_na_count"],topic_views=seal["topic_views"],families=seal["families"],core_loops=loops,closure=rt.closed_receipt,old97="INHERITED_NOT_RUN",learner="NOT_TESTED",rights="HOLD",official="NONE",rows=rows)
 write(args.output,report);write(args.negative,negative)
 print("ACTUAL_DP05_JOINT",passed,"/56",case_pass,"/40","failed",[(z["step_id"],z["errors"]) for z in negative],"closure",rt.closed_receipt,flush=True)
 return 0 if not negative else 2
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","output","negative"):p.add_argument(k,type=P)
 sys.exit(run(p.parse_args()))
