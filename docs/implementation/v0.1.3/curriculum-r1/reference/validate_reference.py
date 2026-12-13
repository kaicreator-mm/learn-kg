"""Static author-side integrity/contract check, not independent semantic acceptance.
No evaluator import or execution; no derived expected answers."""
import pathlib,json,hashlib,collections,tempfile
from jsonschema import Draft202012Validator
from author import main,canonical,sha,read,ROOT
def validate(p):
 s=json.loads((p/"seal.json").read_bytes())
 for f,h in s["pins"].items():assert sha((ROOT/f).read_bytes())==h,f
 for f,h in s["reference_sha256"].items():assert sha((p/f).read_bytes())==h,f
 a=read(p/"inputs.jsonl");b=read(p/"expected.jsonl");n=read(p/"applicability.jsonl");boundary=read(p/"boundary.jsonl")
 assert len(a)==len(b)==s["cases"] and len(n)==s["not_applicable"] and len(boundary)==s["boundary_cases"]
 assert len({x["case_id"] for x in a})==len(a)
 assert len({sha(canonical(x["request"])) for x in a})==len(a)
 assert [x["case_id"] for x in a]==[x["case_id"] for x in b]
 tasks={x["stable_id"]:x for x in read(ROOT/"content/tasks.jsonl")}
 rubrics={x["stable_id"]:x for x in read(ROOT/"content/rubrics.jsonl")}
 schema=Draft202012Validator(json.loads((ROOT/"contract/curriculum-response.schema.json").read_bytes()))
 obs_schema=Draft202012Validator(json.loads((ROOT/"contract/curriculum-observation.schema.json").read_bytes()))
 groups=collections.defaultdict(set)
 ref=lambda t:{k:t[k] for k in ("package_id","version","kind","owner","stable_id")}
 for i,e in zip(a,b):
  req=i["request"];schema.validate(req);t=tasks[e["task_ref"]["stable_id"]];r=rubrics[e["rubric_ref"]["stable_id"]]
  assert ref(t)==e["task_ref"]==i["material_provenance"]["task_ref"]
  assert ref(r)==e["rubric_ref"]==t["rubric_ref"]
  assert sha(canonical(t))==i["material_provenance"]["task_record_sha256"] and sha(canonical(r))==e["rubric_record_sha256"]
  assert sha(canonical(req))==e["request_sha256"]
  assert i["role"]==e["role"]==t["role"] and req["support_state"]==e["support_state"]
  rule=next(x for x in r["rules"] if x["task_ref"]==ref(t) and x["role"]==t["role"])
  groups[i["family_id"]].add(i["category"])
  if e["evaluation_state"]=="EVALUATED":
   assert req["task_ref"]==ref(t) and set(e["slot_outcomes"])==set(req["response"])==set(t["response_slots"])
   for slot in rule["slots"]:
    k=slot["slot_id"];v=req["response"][k].strip()
    assert v in slot["accepted" if e["slot_outcomes"][k]=="CORRECT" else "known_wrong"],(i["case_id"],k,v)
   outcomes=list(e["slot_outcomes"].values())
   assert e["response_outcome"]==("CORRECT" if all(x=="CORRECT" for x in outcomes) else "INCORRECT" if all(x=="INCORRECT" for x in outcomes) else "PARTIAL")
   if e["response_outcome"]=="PARTIAL":assert rule["partial_allowed"]
   assert e["independent_credit"]==(e["response_outcome"]=="CORRECT" and t["role"]!="SUPPORT" and req["support_state"]=="INDEPENDENT")
  else:
   assert e["response_outcome"]=="UNKNOWN" and not e["independent_credit"] and not e["slot_outcomes"]
  if "identity_policy" not in e:
   obs={k:e[k] for k in ["task_ref","rubric_ref","role","response_outcome","support_state","evaluation_state","independent_credit","reason","learner_effect"]}
   # Schema-only illustrative response hash; not asserting implementation serialization.
   obs.update(response_sha256=sha(canonical(req["response"])),slots=[{"slot_id":k,"outcome":v,"reason":"reference"} for k,v in e["slot_outcomes"].items()],source_refs=t["provenance"])
   obs_schema.validate(obs)
 required={"ASSISTED_CORRECT","CORRECT","KNOWN_WRONG","UNKNOWN","TRANSFER_POSITIVE","TRANSFER_NEGATIVE","TRIM_VARIANT"}
 assert len(groups)==7 and all(required<=v for v in groups.values())
 assert sum("PARTIAL" in v for v in groups.values())==6 and sum("ALTERNATIVE" in v for v in groups.values())==1
 assert len(n)==7 and all(x["disposition"]=="NOT_APPLICABLE" and x["reason"] for x in n)
 assert len(boundary)==2 and all(x["reason"] for x in boundary)
 with tempfile.TemporaryDirectory() as d:
  q=pathlib.Path(d);main(q)
  for f in ["inputs.jsonl","expected.jsonl","applicability.jsonl","boundary.jsonl","seal.json"]:assert (q/f).read_bytes()==(p/f).read_bytes(),f
 print("AUTHOR_STATIC_INTEGRITY_PASS",len(a),"families",len(groups),"not_applicable",len(n),"boundary",len(boundary),"byte_identical_rebuild")
if __name__=="__main__":validate(ROOT/"reference")
