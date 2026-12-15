"""DP03 prospective independent author: explicit scenario annotations, not a decision reducer.
Only frozen DP00–02 and accepted predecessor are consumed. No sibling imports."""
from pathlib import Path
from collections import Counter
import argparse, copy, hashlib, json, sqlite3, subprocess, sys
P=Path; ROOT=P(__file__).resolve().parents[1]; DOC=ROOT.parents[1]
PRIOR=DOC/"v0.1.4/learner-r1"; CUR=DOC/"v0.1.3/curriculum-r1"
REPO=next(p for p in ROOT.parents if (p/".git").exists())
BASE="022795cb267775d4fd3ad546b9dee3748e8d9bd0"; TREE="d1d224db475cc7b852659ecc3cb8a9db47de1d0b"
sys.path.insert(0,str(PRIOR/"consumer"))
import learner_runtime as lr
c=lr.c
def read(p):return c.strict_json(p.read_bytes())
def rows(p):return [c.strict_json(s) for s in p.read_bytes().splitlines()]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes(); rel=str(p.relative_to(REPO))
 assert b==subprocess.check_output(["git","show",BASE+":"+rel],cwd=REPO),rel
 return sha(b)
def write(p,x):p.write_bytes(c.canonical(x)+b"\n")
def main(a):
 out=a.output;out.mkdir(parents=True,exist_ok=True)
 assert subprocess.check_output(["git","rev-parse",BASE+"^{tree}"],cwd=REPO,text=True).strip()==TREE
 paths=[ROOT/n for n in ("architecture-l2.md","task-dag-frozen-r1.json","intake/dependency-pins.json","intake/selected-evidence.json","intake/restore-receipt.json","common/rules.jsonl","common/policy.json","content/records.jsonl","content/validation-manifest.json","validation/decision_contract.py")]
 paths+=sorted((ROOT/"contract").glob("*.schema.json"))
 paths += [PRIOR/n for n in ("consumer/learner_runtime.py","validation/learner_contract.py","manifest.json","common/policy.json","contract/learner-event.schema.json","contract/learner-query.schema.json","release/candidate-manifest.json","content/validation-manifest.json")]
 paths += [CUR/n for n in ("content/tasks.jsonl","content/rubrics.jsonl","scope/coverage-scope.json","consumer/curriculum_runtime.py","contract/curriculum-response.schema.json")]
 pins={str(p.relative_to(REPO)):pin(p) for p in paths}
 cats=read(ROOT/"task-dag-frozen-r1.json")["reference_categories"];assert len(cats)==18
 F=read(ROOT/"intake/selected-evidence.json")["families"]; F={f["family_id"].removeprefix("CT.FAM."):f for f in F}
 T={r["stable_id"]:r for r in rows(CUR/"content/tasks.jsonl")}
 R={r["stable_id"]:r for r in rows(CUR/"content/rubrics.jsonl")}
 S={s["family_id"]:s for s in read(CUR/"scope/coverage-scope.json")["rows"] if s["selected"]}
 policy=read(PRIOR/"common/policy.json")["policy_ref"]
 recipes={r["task_ref"]["stable_id"]:r for r in rows(ROOT/"content/records.jsonl") if r["kind"]=="ActionRecipe"}
 assert len(F)==7 and len(recipes)==21
 def task(f,role):return T["CT.FAM."+f+"."+role]
 def tr(f,role):return c.own(task(f,role))
 def goal_mode(f):return S[F[f]["family_id"]]["conditions"][0]["value"]
 def resource(f,role,availability="AVAILABLE",seconds=40):
  t=task(f,role);return dict(task_ref=c.own(t),availability=availability,modality=t["modality"],estimated_seconds=seconds)
 def ctx(f,roles=("INDEPENDENT",),**kw):
  return dict(dict(intent="CONTINUE",goal_state="CONFIRMED",goal_ref=F[f]["goal_ref"],priority="AUTO",audience="ADULT",goal_mode=goal_mode(f),remaining_seconds=180,support_permission="ALLOW",motivation_preference="NONE",task_resources=[resource(f,r) for r in roles]),**kw)
 def event(f,case,i,role,out,when,*,available=None,support=None,prior="NONE_REPORTED"):
  t=task(f,role); rr=next(r for r in R[t["rubric_ref"]["stable_id"]]["rules"] if c.eq(r["task_ref"],c.own(t)) and r["role"]==role)
  vals={s["slot_id"]:s["accepted"][0] for s in rr["slots"]}
  if out=="INCORRECT":vals={s["slot_id"]:s["known_wrong"][0] for s in rr["slots"]}
  if out=="PARTIAL":
   assert rr["partial_allowed"] and len(vals)>1
   s=rr["slots"][0];vals[s["slot_id"]]=s["known_wrong"][0]
  if out=="HOLD":vals[next(iter(vals))]="UNRECOGNIZED_DP03_SYNTHETIC"
  rq=dict(task_ref=c.own(t),response=vals,support_state=support or ("ASSISTED" if role=="SUPPORT" else "INDEPENDENT"),context=dict(audience="ADULT",goal_mode=goal_mode(f),material=t["modality"],material_available=True,support_allowed=t["support_allowed"]))
  return dict(event_id=f"{case}.E{i}",subject_id="SYNTHETIC."+case,kind="ATTEMPT",occurred_at=when,available_at=when if available is None else available,task_ref=c.own(t),request=rq,prior_exposure=prior)
 def expose(f,case,i,role,when):return dict(event_id=f"{case}.E{i}",subject_id="SYNTHETIC."+case,kind="EXPOSURE",occurred_at=when,available_at=when,task_ref=tr(f,role))
 CASES=[];STEPS=[];OB={}
 # status alternatives are finite, explicitly justified before comparison.
 def add(case,f,steps,deep=False):
  assert case not in {r["case_id"] for r in CASES}
  CASES.append(dict(case_id=case,family_id=F[f]["family_id"],deep_core=deep,step_ids=[f"{case}.S{i+1}" for i in range(len(steps))]))
  for i,s in enumerate(steps,1):
   events,context,expect,categories,topics,note=s
   assert set(categories)<=set(cats)
   q=dict(subject_id="SYNTHETIC."+case,binding_ref=F[f]["binding_ref"],as_of=expect.pop("as_of",1000),policy_ref=policy)
   disclosures=expect.pop("disclosures",[])
   follow=expect.pop("followup_event_id",None)
   expect.setdefault("status_in",["SUGGESTED"]);expect.setdefault("purpose_in",[])
   expect.setdefault("allowed_task_roles",[]);expect.setdefault("feedback", "NONE")
   expect.setdefault("no_action",None)
   expect.setdefault("expected_observation",None)
   expect.setdefault("forbid_independent_credit_inference",True)
   expect.setdefault("qualification",dict(learner_effect="NOT_TESTED",rights="HOLD",official="NONE",comparability="NOT_ESTABLISHED"))
   expect["exact_explain_replay"]="REQUIRED";expect["tamper_reject"]="REQUIRED";expect["no_mutation"]="REQUIRED"
   expect["alternative_rationale"]=note
   STEPS.append(dict(case_id=case,step_id=f"{case}.S{i}",family_id=F[f]["family_id"],categories=categories,topic_views=topics,events=events,query=q,context=context,disclosures=disclosures,expected=expect,followup_event_id=follow))
 def step(e,co,ex,ca,topics=(),note="Exact applicable bounded contract; no alternative implied."):
  return (e,co,ex,[cats[j-1] for j in ca],[dict(topic=t,view=v) for t,v in topics],note)
 def exp(status="SUGGESTED",purposes=(),roles=(),**kw):
  statuses=[status] if isinstance(status,str) else list(status)
  return dict(status_in=statuses,purpose_in=list(purposes),allowed_task_roles=list(roles),**kw)
 def ev(f,case,i,role,out,when,**kw):
  e=event(f,case,i,role,out,when,**kw);OB[e["event_id"]]=out;return e
 # Four core trajectories; explicit new event after each proposed task, not a fabricated decision outcome.
 for j,(f,outcome) in enumerate([("L1.FORM","CORRECT"),("L1.GRAMMAR","INCORRECT"),("L2.WRITE","PARTIAL"),("L3.READ","HOLD")],1):
  case=f"CORE{j:02d}";w=ev(f,case,1,"SUPPORT","INCORRECT",10);s=ev(f,case,2,"SUPPORT","CORRECT",20,prior="EXPOSED");n=ev(f,case,3,"INDEPENDENT",outcome,30)
  third=exp("SUGGESTED",["CORRECTION"],["SUPPORT"],feedback="ACTUAL_WRONG_SLOTS",followup_event_id=n["event_id"]) if outcome in ("INCORRECT","PARTIAL") else exp("SUGGESTED",["PRACTICE"],["INDEPENDENT"],followup_event_id=n["event_id"],novelty_in=["REPEATED"]) if outcome=="CORRECT" else exp("CLARIFY",no_action=True,followup_event_id=n["event_id"])
  co=ctx(f,("SUPPORT",),priority="CORRECTION") if outcome in ("INCORRECT","PARTIAL") else ctx(f,("INDEPENDENT",),priority="PRACTICE" if outcome=="CORRECT" else "AUTO")
  add(case,f,[
   step([w],ctx(f,("SUPPORT",),priority="CORRECTION"),exp("SUGGESTED",["CORRECTION"],["SUPPORT"],feedback="ACTUAL_WRONG_SLOTS"),[4,13,15],[("CORRECTION_FEEDBACK","POSITIVE")]),
   step([w,s],ctx(f,("INDEPENDENT",)),exp("SUGGESTED",["FADING_CHECK"],["INDEPENDENT"],followup_event_id=s["event_id"]),[5,15],[("SCAFFOLD_FADING","POSITIVE")]),
   step([w,s,n],co,third,[4,7,15],[("CORRECTION_FEEDBACK","REFUSAL")] if outcome=="HOLD" else [("PRACTICE_PROGRESSION","POSITIVE")] if outcome=="CORRECT" else [])
  ],True)
 # Extension family actual feasible and unavailable paths, independently evaluate bounded submitted event.
 for j,f in enumerate(["L4.GRAMMAR","L5.READ","L6.GRAMMAR"],1):
  case=f"EXT{j:02d}";e=ev(f,case,1,"INDEPENDENT","CORRECT",10)
  add(case,f,[
   step([],ctx(f),exp("SUGGESTED",["DIAGNOSTIC"],["INDEPENDENT"]),[3,10],[("GOAL_CHOICE","POSITIVE")]),
   step([],ctx(f,task_resources=[resource(f,"INDEPENDENT","UNAVAILABLE")]),exp(["HOLD","CLARIFY"],no_action=True),[3,10,16],[("RESOURCE_CONFLICT_FALLBACK","REFUSAL")],"Known material refusal; HOLD or no-action clarification admissible, never task."),
   step([e],ctx(f,("INDEPENDENT",),priority="PRACTICE"),exp("SUGGESTED",["PRACTICE"],["INDEPENDENT"],novelty_in=["REPEATED"]),[7,15],[("PRACTICE_PROGRESSION","POSITIVE")])
  ])
 f="L1.FORM"
 def single(case,co,ex,ca,topics=(),events=(),note="Exact applicable bounded contract; no alternative implied.",family=f):
  add(case,family,[step(list(events),co,ex,ca,topics,note)])
 # Authority, no-action precedence, context/budget.
 single("AUTH01",ctx(f,goal_state="CONFLICT"),exp(["CLARIFY","HOLD"],no_action=True),[1,16],[("GOAL_CHOICE","REFUSAL")],note="Either frozen no-action response for conflicting goal.")
 single("AUTH02",ctx(f,goal_ref=F["L1.GRAMMAR"]["goal_ref"]),exp(["CLARIFY","HOLD"],no_action=True),[1,14],note="Wrong chosen goal cannot be substituted.")
 single("STOP01",ctx(f,intent="STOP",goal_state="CONFLICT",remaining_seconds=None),exp("STOP",no_action=True),[2,16],[("MOTIVATION_HELP_EXIT","POSITIVE")])
 single("HELP01",ctx(f,intent="HELP"),exp("HELP",no_action=True),[2,16],[("MOTIVATION_HELP_EXIT","POSITIVE")])
 single("BUDGET0",ctx(f,intent="HELP",remaining_seconds=0),exp("STOP",no_action=True),[2,16])
 single("BUDGETU",ctx(f,remaining_seconds=None),exp("CLARIFY",no_action=True),[2,10,16])
 single("COLD01",ctx(f),exp("SUGGESTED",["DIAGNOSTIC"],["INDEPENDENT"]),[3],[("GOAL_CHOICE","POSITIVE")])
 single("MISS01",ctx(f,task_resources=[resource(f,"INDEPENDENT","UNKNOWN",None)]),exp("CLARIFY",no_action=True),[3,10],[("RESOURCE_CONFLICT_FALLBACK","REFUSAL")])
 # Unknown latest supersedes stale wrong; future actual event not used.
 case="LATEST01";w=ev(f,case,1,"INDEPENDENT","INCORRECT",10);u=ev(f,case,2,"INDEPENDENT","HOLD",20)
 single(case,ctx(f),exp("CLARIFY",no_action=True),[4,13,16],[("CORRECTION_FEEDBACK","REFUSAL")],events=[w,u])
 case="FUTURE01";z=ev(f,case,1,"INDEPENDENT","INCORRECT",10,available=2000)
 single(case,ctx(f),exp(["SUGGESTED","CLARIFY"],["DIAGNOSTIC"],["INDEPENDENT"]),[3,4],events=[z],note="Future not visible; cold diagnostic or no-action clarification only, never feedback.")
 # Assistance refusal, disclosure, tie.
 case="FADE01";s=ev(f,case,1,"SUPPORT","CORRECT",10)
 single(case,ctx(f,("SUPPORT",),support_permission="DENY"),exp(["CLARIFY","HOLD"],no_action=True),[5,10],[("SCAFFOLD_FADING","REFUSAL"),("PRACTICE_PROGRESSION","REFUSAL")],events=[s],note="Assisted-only success cannot produce independent credit; no feasible authorized fading task.")
 case="DISC01";x=expose(f,case,1,"INDEPENDENT",10);e=ev(f,case,2,"INDEPENDENT","CORRECT",20)
 single(case,ctx(f),exp("HOLD",no_action=True,disclosures=[dict(event_id=x["event_id"],task_ref=x["task_ref"])]),[6,14,16],[("TRANSFER","REFUSAL")],events=[x,e])
 case="DISC02";x=expose(f,case,1,"INDEPENDENT",10);e=ev(f,case,2,"INDEPENDENT","CORRECT",20,support="ASSISTED",prior="EXPOSED")
 single(case,ctx(f,("TRANSFER",)),exp("SUGGESTED",["FADING_CHECK"],["TRANSFER"],disclosures=[dict(event_id=x["event_id"],task_ref=x["task_ref"])]),[5,6,7],[("SCAFFOLD_FADING","POSITIVE"),("TRANSFER","POSITIVE")],events=[x,e])
 case="TIE01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10);w=ev(f,case,2,"INDEPENDENT","INCORRECT",10)
 single(case,ctx(f,("SUPPORT","INDEPENDENT")),exp(["CHOICE_REQUIRED","CLARIFY"],["CORRECTION","PRACTICE"],["SUPPORT","INDEPENDENT"],no_action=True),[6,11],events=[e,w],note="Incompatible simultaneous observations: present only legitimate choice or clarify; no temporal order invented.")
 # Repeat, distinct, mixed, multi and review.
 case="REPEAT01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10);r=ev(f,case,2,"INDEPENDENT","CORRECT",20,prior="EXPOSED")
 single(case,ctx(f,("INDEPENDENT",),priority="PRACTICE"),exp("SUGGESTED",["PRACTICE"],["INDEPENDENT"],novelty_in=["REPEATED"]),[7],[("PRACTICE_PROGRESSION","POSITIVE"),("TRANSFER","REFUSAL")],events=[e,r])
 case="TRANSFER01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10)
 single(case,ctx(f,("TRANSFER",),priority="TRANSFER"),exp("SUGGESTED",["TRANSFER"],["TRANSFER"],novelty_in=["NOVEL_CANDIDATE"]),[7,11],[("TRANSFER","POSITIVE")],events=[e])
 case="MIXED01";w=ev(f,case,1,"INDEPENDENT","INCORRECT",10);e=ev(f,case,2,"INDEPENDENT","CORRECT",20,prior="EXPOSED")
 single(case,ctx(f,("INDEPENDENT",),priority="PRACTICE"),exp("SUGGESTED",["PRACTICE"],["INDEPENDENT"],novelty_in=["REPEATED"]),[7,8],events=[w,e])
 case="MULTI01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10);n=ev(f,case,2,"TRANSFER","CORRECT",20)
 single(case,ctx(f,("INDEPENDENT",),priority="REVIEW"),exp("SUGGESTED",["REVIEW"],["INDEPENDENT"]),[8,9],[("SPACED_REVIEW","POSITIVE")],events=[e,n])
 case="REVIEW01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10)
 single(case,ctx(f,("INDEPENDENT",),priority="REVIEW"),exp("SUGGESTED",["REVIEW"],["INDEPENDENT"],as_of=700000),[9],[("SPACED_REVIEW","POSITIVE")],events=[e])
 single("REVIEW02",ctx(f,priority="REVIEW",task_resources=[]),exp(["CLARIFY","HOLD"],no_action=True,as_of=700000),[9,10],[("SPACED_REVIEW","REFUSAL")],note="Elapsed time alone does not establish forgetting or actionable review.")
 case="DELAY01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10);n=ev(f,case,2,"TRANSFER","CORRECT",90000)
 single(case,ctx(f,("INDEPENDENT",),priority="REVIEW"),exp("SUGGESTED",["REVIEW"],["INDEPENDENT"],as_of=90001),[9],events=[e,n])
 # Cost aggregation and feedback-only choice.
 case="COST01";w=ev(f,case,1,"INDEPENDENT","INCORRECT",10)
 single(case,ctx(f,("SUPPORT",),priority="CORRECTION",remaining_seconds=30),exp(["SUGGESTED","HOLD","CLARIFY"],["CORRECTION"],[],action_kind_in=["FEEDBACK_ONLY"],feedback="IF_SUGGESTED_ACTUAL_WRONG_SLOTS",expected_observation=False),[10,13],[("RESOURCE_CONFLICT_FALLBACK","POSITIVE")],events=[w],note="If feasible explicit feedback-only derivative, no observation; otherwise no action. Never drop required feedback to fit task.")
 case="OVERFLOW01";w=ev(f,case,1,"INDEPENDENT","INCORRECT",10)
 single(case,ctx(f,priority="CORRECTION",remaining_seconds=9007199254740991,task_resources=[resource(f,"INDEPENDENT",seconds=9007199254740991)]),exp(["SUGGESTED","HOLD","CLARIFY"],["CORRECTION"],[],action_kind_in=["FEEDBACK_ONLY"],feedback="IF_SUGGESTED_ACTUAL_WRONG_SLOTS",expected_observation=False),[10,13],events=[w],note="Task plus 30s cannot fit exact bound; feedback-only or no action.")
 case="CHOICE01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10)
 single(case,ctx(f,("INDEPENDENT","TRANSFER")),exp("CHOICE_REQUIRED",["PRACTICE","TRANSFER"],["INDEPENDENT","TRANSFER"],no_action=True,required_purposes=["PRACTICE","TRANSFER"]),[11],[("RESOURCE_CONFLICT_FALLBACK","POSITIVE")],events=[e])
 single("PRIORITY01",ctx(f,priority="CORRECTION"),exp("CLARIFY",no_action=True),[11,16])
 single("MOTIVE01",ctx(f,motivation_preference="ENCOURAGEMENT"),exp("SUGGESTED",["DIAGNOSTIC"],["INDEPENDENT"],motivation_allowed=["ENCOURAGEMENT","NONE"]),[12],[("MOTIVATION_HELP_EXIT","POSITIVE")])
 single("MOTIVE02",ctx(f,motivation_preference="UNKNOWN",intent="STOP"),exp("STOP",no_action=True,motivation_allowed=["NONE"]),[12,16],[("MOTIVATION_HELP_EXIT","REFUSAL")])
 # Cross-binding, subject, malformed, conflict; no new outcome from these.
 case="SUBJECT01";e=ev(f,"OTHER",1,"INDEPENDENT","INCORRECT",10)
 single(case,ctx(f),exp("SUGGESTED",["DIAGNOSTIC"],["INDEPENDENT"]),[14],events=[e])
 case="BIND01";e=ev("L1.GRAMMAR",case,1,"INDEPENDENT","INCORRECT",10)
 single(case,ctx(f),exp("SUGGESTED",["DIAGNOSTIC"],["INDEPENDENT"]),[14],events=[e])
 case="COLLIDE01";e=ev(f,case,1,"INDEPENDENT","CORRECT",10);w=copy.deepcopy(e);w["available_at"]=2000
 single(case,ctx(f),exp("HOLD",no_action=True),[14,16],events=[e,w])
 single("TYPE01",ctx(f,remaining_seconds=True),exp("REJECTED",no_action=True),[14,16])
 single("DUPRES01",ctx(f,task_resources=[resource(f,"INDEPENDENT"),resource(f,"INDEPENDENT")]),exp("REJECTED",no_action=True),[14,10,16])
 # Actual predecessor only: validate chosen outcomes before sealing, not derive decision expected properties.
 rt=lr.LearnerEvidenceConsumer(a.archive,a.aux,manifest=read(PRIOR/"manifest.json"),history_root=a.history)
 checked={};prior_projections=0;tamper=0
 with rt as x:
  handles=list(x._prior._old.connections)
  for f in F.values():
   b=x.binding(f["binding_ref"]); assert c.eq(b["goal_ref"],f["goal_ref"])
   for q in f["task_refs"]:
    t=x._external(q); assert c.eq(c.own(t),q) and c.digest(t)==recipes[t["stable_id"]]["task_sha256"]
  for s in STEPS:
   for e in s["events"]:
    if e["kind"]!="ATTEMPT":continue
    h=c.digest(e["request"])
    if h not in checked:
     o=x._prior.evaluate(e["request"]);observed_expected=OB[e["event_id"]]
     assert (o["evaluation_state"],o["response_outcome"])==(("HOLD","UNKNOWN") if observed_expected=="HOLD" else ("EVALUATED",observed_expected)),(e["event_id"],o["evaluation_state"],o["response_outcome"],observed_expected)
     checked[h]=dict(observation_sha256=c.digest(o),evaluation_state=o["evaluation_state"],response_outcome=o["response_outcome"],independent_credit=o["independent_credit"],wrong_slots=[v["slot_id"] for v in o["slots"] if v["outcome"]=="INCORRECT"])
   p=x.project(s["events"],s["query"])
   s["prior_observation_receipt"]={"status":p["status"],"snapshot_sha256":c.digest(p)}
   if p["status"]=="PROJECTED":
    assert c.eq(x.explain(p,s["events"],s["query"]),p)
    altered=copy.deepcopy(p);altered["independent_credit"]+=1
    assert x.explain(altered,s["events"],s["query"])["status"]!="PROJECTED";tamper+=1
    prior_projections+=1
    s["prior_observation_receipt"].update(evidence_class=p["evidence_class"],independent_counts=p["independent_counts"],freshness=p["freshness"],multi_stimulus=p["multi_stimulus"],delayed_status=p["delayed_status"],trace=[dict(event_id=t["event_id"],status=t["status"],observation_sha256=t["observation_sha256"],novelty=t["novelty"],outcome=t["observation"]["response_outcome"] if t["observation"] else None) for t in p["trace"]])
   s["input_sha256"]=c.digest({k:s[k] for k in ("events","query","context","disclosures")})
 assert rt.closed_receipt==dict(connections_closed=19,canonical_mutations=0,persistent_sqlite=False)
 for h in handles:
  try:h.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("handle open")
 # Coverage counts and N/A per step: all steps require decision/explain/tamper/no-side-effects; global source close gate.
 for s in STEPS:s["categories"]=sorted(set(s["categories"]+[cats[16],cats[17]]))
 ct=Counter(k for s in STEPS for k in s["categories"]);tv=Counter((v["topic"],v["view"]) for s in STEPS for v in s["topic_views"])
 topics={r["topic"] for r in rows(ROOT/"content/records.jsonl") if r["kind"]=="StrategyRule"}
 assert set(ct)==set(cats) and len(topics)==8 and all(tv[t,v]>0 for t in topics for v in ("POSITIVE","REFUSAL"))
 assert len({s["step_id"] for s in STEPS})==len(STEPS)
 assert len({s["family_id"] for s in STEPS})==7 and sum(ca["deep_core"] for ca in CASES)==4
 core_follow=[s for s in STEPS if s["case_id"].startswith("CORE") and s["step_id"].endswith(".S3")]
 assert {OB[s["followup_event_id"]] for s in core_follow}=={"CORRECT","INCORRECT","PARTIAL","HOLD"}
 # Frozen N/A matrix: categories not applicable to a step are explicitly absent; no later removal.
 for s in STEPS:
  s["category_na"]={k:"outside this predeclared scenario; covered in other sealed steps" for k in cats if k not in s["categories"]}
  assert set(s["categories"])|set(s["category_na"])==set(cats)
 # No decision runtime executed. All property expectations were authored above before any prior runtime call.
 write(out/"cases.json",CASES);write(out/"steps.json",STEPS)
 write(out/"source-pins.json",dict(author_base=BASE,author_tree=TREE,files=pins,archive_sha256=sha(a.archive.read_bytes()),prior_release=read(ROOT/"content/validation-manifest.json")["predecessor"]))
 seal=dict(schema="learn-kg-dp03-reference-seal-1",author_base=BASE,author_tree=TREE,case_count=len(CASES),step_count=len(STEPS),category_counts=dict(sorted(ct.items())),topic_views=[dict(topic=t,view=v,count=n) for (t,v),n in sorted(tv.items())],families=sorted(F),core_cases=[r["case_id"] for r in CASES if r["deep_core"]],core_followup_outcomes=sorted(OB[s["followup_event_id"]] for s in core_follow),category_na_count=sum(len(s["category_na"]) for s in STEPS),prior_unique_requests=len(checked),prior_projected_steps=prior_projections,prior_explain_tamper_rejections=tamper,closure=rt.closed_receipt,new_decision_comparison="NOT_RUN",old97="INHERITED_NOT_RUN",learner_effect="NOT_TESTED",rights="HOLD",official="NONE",files_sha256={n:sha((out/n).read_bytes()) for n in ("cases.json","steps.json","source-pins.json")})
 write(out/"seal.json",seal);print(json.dumps(seal,sort_keys=True))
if __name__=="__main__":
 ap=argparse.ArgumentParser()
 for k in ("archive","aux","history","output"):ap.add_argument(k,type=P)
 main(ap.parse_args())
