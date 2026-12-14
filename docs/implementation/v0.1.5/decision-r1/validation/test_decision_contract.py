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
  o=dict(action_kind="TASK",purpose="PRACTICE",task_ref=t2,role="INDEPENDENT",modality="TEXT",recipe_ref=ref,stimulus_sha256=h,task_seconds=20,feedback_seconds=0,total_seconds=20,expected_observation="INDEPENDENT",novelty="UNKNOWN")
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
if __name__=="__main__":unittest.main(verbosity=2)
