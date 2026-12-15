"""Focused predicate tests; actual comparison independently derives the exact hint."""
import copy,pathlib,tempfile
import compare_joint as j
import disposition as d
c=j.c
root=j.ROOT
o=d.load(c)
s=next(s for s in j.read(root/"reference/steps.json") if s["step_id"]=="TIE01.S1")
d.bind(c,o,s)
a=j.read(root/"release/history/r1/joint-comparison-r1.negative.json")[0]["actual"]
exact=copy.deepcopy(a["feedback"]);ctx=s["context"]
assert d.conditional(c,a,exact,ctx)
count=1
for name,mutate in [
 ("missing_feedback",lambda x:x.update(feedback=[])),
 ("wrong_event",lambda x:x["feedback"][0].update(event_id="FORGED")),
 ("wrong_slot",lambda x:x["feedback"][0].update(slot_id="FORGED")),
 ("answer_leak",lambda x:x["feedback"][0].update(process_hint="ANSWER")),
 ("extra_feedback",lambda x:x["feedback"].append(copy.deepcopy(x["feedback"][0]))),
 ("wrong_cost",lambda x:next(v for v in x["options"] if v["purpose"]=="CORRECTION").update(feedback_seconds=0)),
 ("premature_action",lambda x:x.update(no_action=False)),
 ("premature_observation",lambda x:x.update(expected_observation=True)),
 ("missing_conflict",lambda x:x.update(options=x["options"][:1])),
 ("forged_choice",lambda x:x["options"][0].update(purpose="PRACTICE")),
]:
 z=copy.deepcopy(a);mutate(z);assert not d.conditional(c,z,exact,ctx),name
 count+=1
z=copy.deepcopy(a);z.update(status="CLARIFY",options=[],feedback=[]);assert d.conditional(c,z,exact,ctx);count+=1
z["feedback"]=exact;assert not d.conditional(c,z,exact,ctx);count+=1
for k in ("step_id","input_sha256","expected"):
 z=copy.deepcopy(s)
 if k=="expected":z[k]["feedback"]="ACTUAL_WRONG_SLOTS"
 else:z[k]="FORGED"
 try:d.bind(c,o,z)
 except ValueError:count+=1
 else:raise AssertionError(k)
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t)/"overlay.json"
 for k in ("seal_sha256","authority","dispositions"):
  z=copy.deepcopy(o);z[k]="FORGED";j.write(p,z)
  try:d.load(c,p)
  except ValueError:count+=1
  else:raise AssertionError(k)
print("FOCUSED_DISPOSITION_CHECKS",count,"PASS")
