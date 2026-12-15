"""Exact independent disposition, not a replacement reference."""
import hashlib
import pathlib
import json
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 b=p.read_bytes()
 return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
PIN="fbe62fa0558757107a8c6704d6bf67e2e6f11e3dac87200c108b2ffb2e5c45b0"
def load(c,path=None,root=ROOT):
 p=path or root/"release/disposition.json"
 need(sha(p)==PIN,"disposition identity")
 o=c.strict_json(p.read_bytes())
 need(o["authority"]=="#195/7731196225" and len(o["dispositions"])==1,"authority/scope")
 need(sha(root/"reference/seal.json")==o["seal_sha256"],"seal identity")
 for n,k in (("joint-comparison-r1.json","original_report_sha256"),("joint-comparison-r1.negative.json","original_negative_sha256")):
  need(sha(root/"release/history/r1"/n)==o[k],"original evidence identity")
 for n,h in o["source_blobs"].items():need(blob(root/n)==h,"frozen source "+n)
 return o
def bind(c,o,s):
 a=o["dispositions"][0]
 need(s["step_id"]==a["step_id"] and s["input_sha256"]==a["input_sha256"] and c.digest({k:s[k] for k in ("events","query","context","disclosures")})==a["input_sha256"] and c.digest(s["expected"])==a["expected_sha256"] and s["expected"]["feedback"]=="NONE","step/input/expected identity")
 return a
def conditional(c,d,exact,ctx):
 if d["no_action"] is not True or d["expected_observation"] is not False:return False
 if d["status"]=="CLARIFY":return d["options"]==[] and d["feedback"]==[]
 if d["status"]!="CHOICE_REQUIRED":return False
 opts=d["options"]
 if len(opts)!=2 or {o["purpose"] for o in opts}!={"CORRECTION","PRACTICE"}:return False
 if not all(o["action_kind"]=="TASK" and type(o["total_seconds"]) is int and o["total_seconds"]==o["task_seconds"]+o["feedback_seconds"] and o["total_seconds"]<=ctx["remaining_seconds"] and o["feedback_seconds"]==(30 if o["purpose"]=="CORRECTION" else 0) for o in opts):return False
 return bool(exact) and sorted(map(c.canonical,exact))==sorted(map(c.canonical,d["feedback"]))
