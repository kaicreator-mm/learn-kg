import unittest,copy,pathlib,json,hashlib
import decision_contract as d
lc=d.lc
def read(p):return lc.strict_json(p.read_bytes())
P=d.PRIOR
bindings=[lc.strict_json(l) for l in (P/"content/bindings.jsonl").read_bytes().splitlines()]
b=bindings[0];t=b["tasks"][0]["task_ref"];t2=b["tasks"][1]["task_ref"];stim=b["tasks"][0]["stimulus_sha256"]
policy=read(P/"common/policy.json")
def ctx(**x):
 return dict(intent="CONTINUE",goal_state="CONFIRMED",goal_ref=b["goal_ref"],priority="AUTO",audience="ADULT",goal_mode="RECOGNIZE",remaining_seconds=60,support_permission="ALLOW",motivation_preference="NONE",task_resources=[dict(task_ref=t,availability="AVAILABLE",modality="TEXT",estimated_seconds=30),dict(task_ref=t2,availability="AVAILABLE",modality="TEXT",estimated_seconds=20)],**{})|x
def trace(i,kind,time,status,ob=None,ref=t,st=stim):
 return dict(event_id=i,kind=kind,occurred_at=time,status=status,declared_task_ref=ref,stimulus_sha256=st,observation=ob)
def dec(**x):
 return dict(status="STOP",reason_code="EXPLICIT_STOP",query_sha256=None,context_sha256=None,events_sha256=None,disclosures_sha256=None,predecessor_sha=d.BASE,predecessor_manifest_sha256=d.BASE_MANIFEST,policy_sha256=None,binding_sha256=None,snapshot_sha256=None,topic_refs=[],rule_refs=[],evidence=[],state_summary=None,options=[],rejected_alternatives=[],feedback=[],motivation="NONE",no_action=True,expected_observation=False,learner_effect="NOT_TESTED",rights="HOLD",official="NONE",comparability="NOT_ESTABLISHED")|x
class Tests(unittest.TestCase):
 def test_static(self):
  rows=[lc.strict_json(l) for l in (d.ROOT/"common/rules.jsonl").read_bytes().splitlines()]
  self.assertEqual(len(rows),25)
  for r in rows:d.validate_record(r)
  self.assertEqual(len({lc.key(lc.own(r)) for r in rows}),25)
  rules=[r for r in rows if r["kind"]=="StrategyRule"];self.assertEqual(len(rules),8)
  for r in rules:self.assertEqual({e["view"] for e in rows if e["kind"]=="DecisionExample" and e["topic"]==r["topic"]},{"POSITIVE","NEGATIVE"})
  self.assertEqual([r for r in rows if r["kind"]=="Policy"],[d.POLICY])
 def test_context(self):
  x=ctx();d.validate_context(x);y=copy.deepcopy(x);y["task_resources"].reverse()
  self.assertEqual(lc.digest(d.canonical_context(x)),lc.digest(d.canonical_context(y)))
  for y in (ctx(remaining_seconds=True),ctx(remaining_seconds=-1),ctx(remaining_seconds=1.0),ctx(task_resources=x["task_resources"]+[x["task_resources"][0]]),ctx(fake_state=4),ctx(task_resources=[dict(x["task_resources"][0],estimated_seconds=0)])):
   with self.assertRaises(Exception):d.validate_context(y)
 def test_stop(self):
  self.assertEqual(d.early_status(ctx(intent="STOP",remaining_seconds=None,goal_state="CONFLICT")),("STOP","EXPLICIT_STOP"))
  self.assertEqual(d.early_status(ctx(intent="HELP",remaining_seconds=0)),("STOP","ZERO_BUDGET"))
  self.assertEqual(d.early_status(ctx(intent="HELP")),("HELP","HELP_REQUESTED"))
  self.assertEqual(d.early_status(ctx(remaining_seconds=None)),("CLARIFY","UNKNOWN_BUDGET"))
  self.assertEqual(d.early_status(ctx(goal_state="UNKNOWN",goal_ref=None)),("CLARIFY","GOAL_UNCONFIRMED"))
  self.assertIsNone(d.early_status(ctx(support_permission="UNKNOWN",motivation_preference="UNKNOWN")))
  with self.assertRaises(Exception):d.early_status(ctx(intent="STOP",remaining_seconds=True))
 def test_latest(self):
  a=[trace("wrong","ATTEMPT",1,"EVALUATED"),trace("z","ATTEMPT",2,"HOLD"),trace("a","ATTEMPT",2,"EVALUATED"),trace("future","ATTEMPT",3,"NOT_AVAILABLE_AS_OF"),trace("expose","EXPOSURE",5,"EXPOSURE")]
  self.assertEqual([x["event_id"] for x in d.latest_attempts(a)],["a","z"])
  self.assertEqual(d.latest_attempts(a[3:]),[])
 def test_cost(self):
  self.assertEqual(d.aggregate(30,30,60),60);self.assertIsNone(d.aggregate(31,30,60))
  for args in [(True,0,60),(1,2,60),(d.MAX,30,d.MAX),(-1,0,60)]:
   with self.assertRaises(ValueError):d.aggregate(*args)
 def test_disclosure(self):
  e=trace("ex","EXPOSURE",5,"EXPOSURE")
  a=trace("a","ATTEMPT",5,"EVALUATED",dict(support_state="INDEPENDENT"))
  f=trace("future","EXPOSURE",1,"NOT_AVAILABLE_AS_OF",ref=t2,st="1"*64)
  rows=[a,e,f,trace("assisted","ATTEMPT",7,"EVALUATED",dict(support_state="ASSISTED")),trace("different","ATTEMPT",7,"EVALUATED",dict(support_state="INDEPENDENT"),t2,"1"*64),trace("early","ATTEMPT",4,"EVALUATED",dict(support_state="INDEPENDENT"))]
  ann=[dict(event_id="ex",task_ref=t),dict(event_id="future",task_ref=t2)]
  self.assertEqual(d.disclosure_state(ann,rows),dict(disclosed_stimuli=[stim],conflict_events=["a"]))
  for v in (ann+[ann[0]],[dict(event_id="ex",task_ref=t2)],[dict(event_id="a",task_ref=t)]):
   with self.assertRaises(Exception):d.disclosure_state(v,rows)
 def test_events(self):
  q=dict(subject_id="SYNTHETIC.A",binding_ref=lc.own(b),as_of=2,policy_ref=policy["policy_ref"])
  e=dict(event_id="E",subject_id=q["subject_id"],kind="EXPOSURE",occurred_at=1,available_at=1,task_ref=t)
  f=dict(e,occurred_at=9,available_at=9)
  self.assertEqual(d.event_digest([e,f]),d.event_digest([f,e]))
  self.assertNotEqual(d.event_digest([e]),d.event_digest([e,e]))
  x=d.envelope(q,[e,f],ctx(),[],policy);self.assertIn(q["subject_id"],x["conflicts"])
 def test_no_action(self):
  d.validate_decision(dec())
  for x in (dec(no_action=False),dec(motivation="ENCOURAGEMENT"),dec(reason_code="FAKE"),dec(predecessor_sha="fake"),dec(expected_observation=True)):
   with self.assertRaises(Exception):d.validate_decision(x)
 def test_options(self):
  h="1"*64
  ref=dict(package_id="decision-knowledge",version="0.1.5-decision-r1",owner="DP02",kind="ActionRecipe",stable_id="DP.RECIPE.TEST")
  o=dict(action_kind="TASK",purpose="PRACTICE",task_ref=t2,role="INDEPENDENT",modality="TEXT",recipe_ref=ref,stimulus_sha256=h,task_seconds=20,feedback_seconds=0,total_seconds=20,support_intent="UNAIDED",expected_observation="INDEPENDENT",novelty="UNKNOWN")
  x=dec(status="SUGGESTED",reason_code="PRACTICE",query_sha256=h,context_sha256=h,events_sha256=h,disclosures_sha256=h,policy_sha256=h,binding_sha256=h,snapshot_sha256=h,state_summary=dict(evidence_class="INDEPENDENT_SINGLE",consistency="ALL_CORRECT",freshness="WITHIN_WINDOW",multi_stimulus="NOT_ESTABLISHED"),options=[o],no_action=False,expected_observation=True)
  d.validate_decision(x,ctx())
  for v in (dict(x,options=[dict(o,total_seconds=21)]),dict(x,options=[dict(o,role="SUPPORT")]),dict(x,snapshot_sha256=None),dict(x,options=[o,o])):
   with self.assertRaises(Exception):d.validate_decision(v,ctx())
  with self.assertRaises(Exception):d.validate_decision(x,ctx(remaining_seconds=19))
 def test_manifest(self):
  f=d.ROOT/"common/rules.jsonl";pins={"design":"1"*64}
  m=dict(schema_version="learn-kg-decision-manifest-1",package_id="decision-knowledge",version="0.1.5-decision-r1",predecessor=dict(commit=d.BASE,tree="b1043efeb03c25a552c0bc5c85573d17a49fce5b",manifest_sha256=d.BASE_MANIFEST),input_pins=pins,files=[dict(path="common/rules.jsonl",sha256=lc.sha(f),count=25)],record_count=25,rights="HOLD")
  def verified(p):
   return p["origin"]=="DESIGN" and p["sha256"]==lc.sha(d.ROOT/"architecture-l2.md") and p["locator"] in (d.ROOT/"architecture-l2.md").read_text()
  self.assertEqual(len(d.load_package(d.ROOT,m,pins,lambda r:None,verified,False)),25)
  for v in (dict(m,record_count=24),dict(m,input_pins={}),dict(m,files=[dict(m["files"][0],sha256="0"*64)])):
   with self.assertRaises(Exception):d.load_package(d.ROOT,v,pins,lambda r:None,verified,False)
  with self.assertRaises(ValueError):d.load_package(d.ROOT,m,pins,lambda r:None,lambda x:False,False)
def recipe_fixture():
 # Exact predecessor task identity; synthetic DP02-shaped recipe for contract checks only.
 task=next(lc.strict_json(l) for l in (P.parents[1]/"v0.1.3/curriculum-r1/content/tasks.jsonl").read_bytes().splitlines() if lc.eq(lc.own(lc.strict_json(l)),t2))
 scope=next(r for r in read(P.parents[1]/"v0.1.3/curriculum-r1/scope/coverage-scope.json")["rows"] if r["selected"] and r["family_id"]==b["family_id"])
 rule=next(lc.strict_json(l) for l in (d.ROOT/"common/rules.jsonl").read_bytes().splitlines())
 return dict(schema_version="learn-kg-decision-1",package_id="decision-knowledge",version="0.1.5-decision-r1",stable_id="DP.RECIPE.FIXTURE",owner="DP02",status="CANDIDATE",rights="HOLD",qualification="DESIGN_ONLY",provenance=rule["provenance"],limitations=["Synthetic developer fixture, no new actual observation."],kind="ActionRecipe",topic="CORRECTION_FEEDBACK",family_id=b["family_id"],goal_ref=b["goal_ref"],binding_ref=lc.own(b),method_ref=scope["method_ref"],case_ref=scope["case_ref"],task_ref=t2,task_sha256=lc.digest(task),stimulus_sha256=lc.digest(task["stimulus"]),role=task["role"],modality=task["modality"],conditions=["Test only"],action_kind="TASK",feedback_template="Recheck the requested criterion.",allowed_observations=["INDEPENDENT","ASSISTED"],feedback_only={"cost_seconds":30,"expected_observation":"NO_OBSERVATION"},non_disclosure_guard=True)
def proposed(o,**changes):
 h="1"*64
 return dec(status="SUGGESTED",reason_code="KNOWN_WRONG",query_sha256=h,context_sha256=h,events_sha256=h,disclosures_sha256=h,policy_sha256=h,binding_sha256=h,snapshot_sha256=h,state_summary=dict(evidence_class="INDEPENDENT_SINGLE",consistency="ALL_INCORRECT",freshness="WITHIN_WINDOW",multi_stimulus="NOT_ESTABLISHED"),options=[o],feedback=[dict(target_ref=b["goal_ref"],event_id="E",slot_id="SLOT",outcome="INCORRECT",process_hint="Recheck the requested criterion.",causal_status="UNKNOWN",alternative_ids=[])],no_action=False,expected_observation=o["expected_observation"]!="NO_OBSERVATION")|changes
def task_option(r,**kw):
 return dict(action_kind="TASK",purpose="CORRECTION",task_ref=r["task_ref"],role=r["role"],modality=r["modality"],recipe_ref=lc.own(r),stimulus_sha256=r["stimulus_sha256"],task_seconds=20,feedback_seconds=30,total_seconds=50,support_intent="ASSISTED",expected_observation="ASSISTED",novelty="REPEATED")|kw
class FocusedG2(unittest.TestCase):
 def test_assisted_non_support_role(self):
  r=recipe_fixture();self.assertNotEqual(r["role"],"SUPPORT");d.validate_record(r)
  o=task_option(r);res=lambda ref:r if lc.eq(ref,lc.own(r)) else None
  d.validate_decision(proposed(o),ctx(),res)
  for permission in ("DENY","UNKNOWN"):
   with self.assertRaises(ValueError):d.validate_decision(proposed(o),ctx(support_permission=permission),res)
  with self.assertRaises(ValueError):d.validate_decision(proposed(o),None,res)
  for bad in (dict(o,expected_observation="INDEPENDENT"),dict(o,support_intent="UNAIDED"),dict(o,novelty="NOVEL_CANDIDATE"),dict(o,purpose="FADING_CHECK",feedback_seconds=0,total_seconds=20)):
   with self.assertRaises(ValueError):d.validate_decision(proposed(bad),ctx(),res)
  with self.assertRaises(ValueError):d.validate_decision(proposed(o),ctx(),lambda ref:dict(r,allowed_observations=["INDEPENDENT"]))
  unaided=dict(o,support_intent="UNAIDED",expected_observation="INDEPENDENT",novelty="REPEATED")
  d.validate_decision(proposed(unaided),ctx(support_permission="DENY"),res)
  with self.assertRaises(ValueError):d.validate_record(dict(r,role="SUPPORT"))
  d.validate_record(dict(r,role="SUPPORT",allowed_observations=["ASSISTED"]))
 def test_early_context_output(self):
  r=recipe_fixture();o=task_option(r);x=proposed(o);res=lambda ref:r
  for c in (ctx(intent="STOP"),ctx(intent="HELP"),ctx(remaining_seconds=0),ctx(remaining_seconds=None),ctx(goal_state="CONFLICT"),ctx(priority="UNKNOWN"),ctx(goal_mode=None)):
   with self.assertRaises(ValueError):d.validate_decision(x,c,res)
   status,reason=d.early_status(c);d.validate_decision(dec(status=status,reason_code=reason),c)
  d.validate_decision(dec(status="STOP",reason_code="EXPLICIT_STOP"),ctx(intent="STOP",goal_state="CONFLICT",remaining_seconds=None))
  with self.assertRaises(Exception):d.validate_decision(dec(),ctx(intent="STOP",remaining_seconds=True))
  with self.assertRaises(ValueError):d.validate_decision(dec(),ctx())
  other=dict(o,support_intent="UNAIDED",expected_observation="INDEPENDENT")
  choice=proposed(o,status="CHOICE_REQUIRED",reason_code="CHOICE",options=[o,other],no_action=True,expected_observation=False)
  d.validate_decision(choice,ctx(),res)
 def test_stop_session_no_feedback(self):
  r=recipe_fixture();o=task_option(r,action_kind="STOP_SESSION",purpose="STOP_SESSION",task_ref=None,role=None,modality=None,recipe_ref=None,stimulus_sha256=None,task_seconds=0,feedback_seconds=0,total_seconds=0,support_intent="NOT_APPLICABLE",expected_observation="NO_OBSERVATION",novelty="NOT_APPLICABLE")
  x=proposed(o,reason_code="STOP_SESSION",no_action=True,feedback=[])
  d.validate_decision(x,ctx())
  for bad in (dict(x,motivation="ENCOURAGEMENT"),dict(x,feedback=proposed(o)["feedback"]),dict(x,options=[dict(o,recipe_ref=lc.own(r))])):
   with self.assertRaises(ValueError):d.validate_decision(bad,ctx())
 def test_feedback_only_recipe(self):
  r=recipe_fixture();o=task_option(r,action_kind="FEEDBACK_ONLY",task_ref=None,role=None,modality=None,stimulus_sha256=None,task_seconds=0,feedback_seconds=30,total_seconds=30,support_intent="NOT_APPLICABLE",expected_observation="NO_OBSERVATION",novelty="NOT_APPLICABLE")
  x=proposed(o);res=lambda ref:r if lc.eq(ref,lc.own(r)) else None
  d.validate_decision(x,ctx(remaining_seconds=30),res)
  with self.assertRaises(ValueError):d.validate_decision(x,ctx(remaining_seconds=29),res)
  for bad in (dict(o,recipe_ref=None),dict(o,recipe_ref=dict(lc.own(r),kind="StrategyRule")),dict(o,recipe_ref=dict(lc.own(r),stable_id="OTHER")),dict(o,feedback_seconds=0,total_seconds=0)):
   with self.assertRaises(ValueError):d.validate_decision(proposed(bad),ctx(),res)
  for bad_res in (None,lambda ref:None,lambda ref:dict(r,feedback_only=None),lambda ref:dict(r,provenance=[])):
   with self.assertRaises(Exception):d.validate_decision(x,ctx(),bad_res)
  with self.assertRaises(ValueError):d.validate_decision(x,ctx(goal_ref=dict(b["goal_ref"],stable_id="OTHER")),res)
if __name__=="__main__":unittest.main(verbosity=2)
