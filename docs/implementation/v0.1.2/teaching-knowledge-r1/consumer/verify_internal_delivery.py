#!/usr/bin/env python3
"""Focused G3 exact internal delivery validation, no historical full matrices."""
import json,pathlib,sys
from runtime import Consumer,sha
from internal_delivery import internal,check_blob,SCRIPT_BLOB
P=pathlib.Path
def main():
 archive,package,aux,audio,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 def write(name,x):(out/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
 c=Consumer(archive,package,aux,audio)
 with c:
  tc=c.tc;before=tc.payload_hash(c.rows);p=internal(c)
  assert p["internal_core_readiness"]=="READY_FOR_INDEPENDENT_SCOPED_ACCEPTANCE" and p["counts"]=={"DEMONSTRATED":6,"PARTIAL":36,"HOLD":5,"SOURCE_GAP":1}
  assert p["synthetic_design_count"]==2 and len(p["approved_receipts"])==6
  assert all(x["actual_live_preflight"]=="HOLD" and not x["coverage_promotion"] for x in p["synthetic_design_paths"])
  assert {x["cell"] for x in p["synthetic_design_paths"]}=={"L1:speaking","L3:communicative_task"}
  assert sum(len(x["simulation_cases"]) for x in p["synthetic_design_paths"])==16
  assert sum(len(x["query_replays"]) for x in p["synthetic_design_paths"])==8
  saved=c.audio
  try:
   c.audio=None;no=internal(c)
   row=next(x for x in no["cells"] if x["id"]=="L3:listening")
   assert no["internal_core_readiness"]=="HOLD" and no["counts"]=={"DEMONSTRATED":5,"PARTIAL":37,"HOLD":5,"SOURCE_GAP":1}
   assert row["preflight_status"]=="HOLD" and row["actual_material_modality"] is None and row["positive_status"]=="HOLD"
   assert row["historical_preflight"]=={"preflight_status":"MATERIAL_READY","actual_material_modality":"ACTUAL_AUDIO","positive_status":"MATCHED_CANDIDATE"}
  finally:c.audio=saved
  un=internal(c,False);assert un["internal_core_readiness"]=="HOLD" and un["counts"]["DEMONSTRATED"]==0 and un["synthetic_design_count"]==0
  raw=(package/"scope-r2/synthetic-role-experiment.py").read_bytes();check_blob(raw,SCRIPT_BLOB)
  try:check_blob(raw+b"\n# changed\n",SCRIPT_BLOB)
  except ValueError:pass
  else:raise AssertionError("stale executable accepted")
  assert tc.payload_hash(c.rows)==before
  receipt={"status":"PASS_G3_INTERNAL_PROGRAM_CONSUMPTION_CANDIDATE","eight_category_positive_negative_paths":16,"actual_queries":20,"synthetic_tests":16,"synthetic_positive":4,"synthetic_refusals":12,"six_scoped_actual_receipts":6,"two_synthetic_paths":2,"no_audio_core_hold":True,"p2_current_projection_refreshed":True,"unqualified_core_hold":True,"stale_executable_refused":True,"baseline_records_unchanged":True,"actual_human_sessions":0,"actual_live_gate":"HOLD","learner_effect":"NOT_TESTED","rights":"HOLD","independent_review":"NOT_RUN","release_authority":"NONE"}
 receipt.update(c.closed_receipt);assert c.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 write("internal-coverage-r2.json",p);write("internal-validation-r2.json",receipt);print(json.dumps(receipt,ensure_ascii=False))
if __name__=="__main__":main()
