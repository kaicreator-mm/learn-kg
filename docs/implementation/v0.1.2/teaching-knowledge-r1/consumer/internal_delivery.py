#!/usr/bin/env python3
"""R2 internal program-consumption gate. Synthetic design execution is not actual speech."""
import argparse,hashlib,importlib.util,json,pathlib
from runtime import Consumer,sha
from qualified_coverage import qualified,prepare
P=pathlib.Path
SCOPE="c8ab2a989c2ff44c5e47c7294bc872fd07243f8c"
ACTIVATION="#130/7670277241"
REVIEW="#130/7670143706"
G2="f16fc98718e60b3160b14c1bf42545ecde2a44a9"
SOURCE_SHA="94bde01dea3f72d8f4c0e7851b6eb6beb66cfdadb13214f23cb5bc21f6ee0ba2"
RECEIPT_SHA="63212e2a13b3bfe67eae9e914ebe9ba352325a3dc5fa0017ae45ee7b825d5f48"
SCRIPT_BLOB="40160b063b3bf2621bd7a7d772341d74aa705d3d"
AMENDMENT_BLOB="a81daf143bb0832f6d9bd8f949900295b498311b"
HISTORICAL_SHA="b970844ac2a31eefa6ee7bf9af104bccd479f352daf19463c20a1407ad2b7b4a"
CELLS={"L1:speaking":("speaking",1,"speaking","TK04.L1.speaking.DESIGN"),"L3:communicative_task":("communicative_task",3,"communication","TK04.L3.communicative_task.DESIGN")}
def check_blob(raw,expected):
 if hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()!=expected:raise ValueError("accepted scope blob mismatch")
def require(ok,msg):
 if not ok:raise ValueError(msg)
def synthetic(c):
 tc=c.tc
 p=c.package
 scope=tc.inside(p,"scope-r2/scope-amendment.md");check_blob(scope.read_bytes(),AMENDMENT_BLOB)
 script=tc.inside(p,"scope-r2/synthetic-role-experiment.py");check_blob(script.read_bytes(),SCRIPT_BLOB)
 prior=tc.inside(p,"scope-r2/synthetic-role-receipt.json")
 require(sha(prior)==RECEIPT_SHA,"stale experiment receipt")
 history=tc.inside(p,"coverage/consumer-validation.json");require(sha(history)==HISTORICAL_SHA,"historical query binding")
 source=tc.inside(p,"content/skills/design-input.json");require(sha(source)==SOURCE_SHA,"stale design source")
 require(any(path.endswith("/content/skills/design-input.json") and digest==SOURCE_SHA for commit,path,digest in __import__("runtime").collect_aux(c.rows)),"unbound design source")
 old=tc.strict_json(prior.read_bytes());design=tc.strict_json(source.read_bytes());history=tc.strict_json(history.read_bytes())
 require(old["candidate_head"]==G2 and old["source_design_sha256"]==SOURCE_SHA and old["actual_human_sessions"]==0,"prior scope")
 spec=importlib.util.spec_from_file_location("approved_synthetic_role_workflow",script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 outcomes=module.test()
 require(outcomes==old["simulation_cases"] and len(outcomes)==16,"executed workflows drift")
 result=[]
 for cell,(category,level,kind,design_id) in CELLS.items():
  source_row=next(d for d in design["cases"] if d["id"]==design_id)
  require(source_row["modality"]=="LIVE_SPEECH_REQUIRED" and source_row["availability"]=="AVAILABLE","missing design material")
  row=next(r for r in c.rows if r["kind"]=="CoverRow" and r["category"]==category and r["level"]==level)
  require(row["coverage_status"]=="PARTIAL" and row["consumer_receipt"] is None,"live coverage promotion")
  selected=[x for x in history["teaching_checks"] if x["cell"]==cell]
  require({x["journey"] for x in selected}=={"positive","negative","missing_context","wrong_modality"} and len(selected)==4,"query denominator")
  qs=[];binding=None
  for x in selected:
   r=c.teaching(x["goal"],category,level,x["context"])
   require(r["status"]==x["status"] and tc.payload_hash(r)==x["result_sha256"],"live design query mismatch")
   if x["journey"]=="positive":
    require(len(r["matches"])==1 and len(r["matches"][0]["cases"])==1,"live design positive")
    m=r["matches"][0]["method"];case=r["matches"][0]["cases"][0];pre=c.execution_preflight(x["goal"],category,level,x["context"])
    require(pre["status"]=="HOLD" and pre["actual_modality"] is None and case["modality"]=="LIVE_SPEECH_REQUIRED","actual live preflight must HOLD")
    binding={"cell":cell,"goal_ref":x["goal"],"method_ref":tc.own(m),"positive_case_ref":tc.own(case),"negative_case_refs":m["negative_case_refs"],"actual_live_preflight":"HOLD","synthetic_workflow_scope":"DESIGN_ONLY"}
   qs.append({"journey":x["journey"],"goal":x["goal"],"context":x["context"],"status":r["status"],"result_sha256":tc.payload_hash(r)})
  require(binding==next(b for b in old["bindings"] if b["cell"]==cell),"source binding drift")
  require(binding["goal_ref"] in row["goal_refs"] and binding["positive_case_ref"] in row["case_refs"] and all(x in row["case_refs"] for x in binding["negative_case_refs"]),"coverage binding drift")
  cases=[o for o in outcomes if o["kind"]==kind];pos=[o for o in cases if o["status"]=="PASS_SYNTHETIC_WORKFLOW"]
  require(len(cases)==(6 if kind=="speaking" else 10) and {x["stage"] for x in pos}=={"support","independent"} and len(pos)==2,"workflow denominator")
  result.append({"cell":cell,"status":"SYNTHETIC_DESIGN_EXECUTED","coverage_ref":tc.own(row),"payload_sha256":c.sidecar.coverage_payload_sha256(row),"binding":binding,"design_ref":{"id":design_id,"source_sha256":SOURCE_SHA,"design_payload_sha256":tc.payload_hash(source_row)},"query_replays":qs,"simulation_cases":cases,"workflow_result_sha256":tc.payload_hash(cases),"actual_live_preflight":"HOLD","actual_human_observation":"NOT_RUN","actual_spoken_skill":"NOT_TESTED","learner_effect":"NOT_TESTED","coverage_promotion":False})
 return result
def internal(c,enable=True):
 tc=c.tc;before=tc.payload_hash(c.rows);sc,projection=qualified(c,enable)
 synthetic_paths=synthetic(c) if enable else []
 six=projection["counts"]["DEMONSTRATED"]==6 and len(projection["approved_receipts"])==6
 require(len(projection["cells"])==48 and len(projection["general_rows"])==8,"coverage denominator")
 require(all(x["coverage_status"]=="PARTIAL" and x["preflight_status"]=="HOLD" for x in projection["cells"] if x["id"] in CELLS),"actual live coverage changed")
 require(tc.payload_hash(c.rows)==before,"canonical sidecar changed")
 # Technical readiness only; no independent successor qualification or release authority.
 ready=six and len(synthetic_paths)==2 and enable
 projection.update(status="R2_INTERNAL_PROGRAM_CANDIDATE",internal_core_readiness="READY_FOR_INDEPENDENT_SCOPED_ACCEPTANCE" if ready else "HOLD",core_gate="HOLD_PENDING_EXACT_INDEPENDENT_ACCEPTANCE" if ready else "HOLD_MISSING_INTERNAL_REQUIRED_PATH",real_live_gate="HOLD_LIVE_OBSERVATION_NOT_RUN",synthetic_design_paths=synthetic_paths,synthetic_design_count=len(synthetic_paths),actual_human_sessions=0,actual_spoken_skill="NOT_TESTED",scope={"accepted_design_commit":SCOPE,"review":REVIEW,"activation":ACTIVATION,"approved_workflow_git_blob":SCRIPT_BLOB,"prior_experiment_sha256":RECEIPT_SHA},release_authority="NONE",learner_effect="NOT_TESTED",rights="HOLD")
 for x in projection["cells"]:
  if x["id"] in CELLS:x["synthetic_design_status"]="SYNTHETIC_DESIGN_EXECUTED" if enable else "NOT_RUN"
 return projection
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--package",type=P,default=P(__file__).resolve().parents[1])
 sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("prepare-aux");a.add_argument("--checkout",required=True);a.add_argument("--output",required=True)
 a=sub.add_parser("internal-coverage");a.add_argument("--archive",required=True);a.add_argument("--aux-root",required=True);a.add_argument("--audio");a.add_argument("--unqualified",action="store_true")
 a=p.parse_args()
 if a.command=="prepare-aux":prepare(a.package,a.checkout,a.output);return
 with Consumer(a.archive,a.package,a.aux_root,a.audio) as c:r=internal(c,not a.unqualified)
 print(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=="__main__":main()
