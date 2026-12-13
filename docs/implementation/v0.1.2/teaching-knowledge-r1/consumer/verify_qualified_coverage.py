#!/usr/bin/env python3
"""Focused actual replay; no historical full matrix."""
import copy,json,pathlib,sys
from runtime import Consumer
from qualified_coverage import qualified,APPROVED,COMMIT,PATH,SHA,REVIEW
P=pathlib.Path
def main():
 archive,package,aux,audio,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 def write(name,v):(out/name).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
 c=Consumer(archive,package,aux,audio)
 with c:
  tc=c.tc;before=tc.payload_hash(c.rows);sc,p=qualified(c)
  assert p["counts"]=={"PARTIAL":36,"HOLD":5,"SOURCE_GAP":1,"DEMONSTRATED":6}
  assert len(p["approved_receipts"])==6 and not p["unavailable_approved_receipts"]
  assert {r["stable_id"] for r in sc.records.values() if r["kind"]=="CoverRow" and r["coverage_status"]=="DEMONSTRATED"}==set(APPROVED.values())
  assert all(r["status"]=="PARTIAL" for r in p["general_rows"])
  assert all(r["release_authority"]=="NONE" for r in sc.records.values() if r["kind"]=="CoverRow")
  try:tc.Sidecar(list(sc.records.values()),c.registry,sc.aux,c.old_inventory)
  except ValueError as e:assert "not independently verified" in str(e)
  else:raise AssertionError("unapproved receipt accepted")
  _,unqualified=qualified(c,False);assert unqualified["counts"]=={"PARTIAL":42,"HOLD":5,"SOURCE_GAP":1,"DEMONSTRATED":0}
  saved=c.audio
  try:
   c.audio=None;_,missing=qualified(c)
   assert missing["counts"]=={"PARTIAL":37,"HOLD":5,"SOURCE_GAP":1,"DEMONSTRATED":5}
   assert missing["unavailable_approved_receipts"]==[{"id":APPROVED[11],"reason":"verified actual audio unavailable"}]
  finally:c.audio=saved
  bad=copy.deepcopy(list(sc.records.values()))
  row=next(r for r in bad if r["stable_id"]==APPROVED[0]);row["consumer_receipt"]["sha256"]="0"*64
  try:tc.Sidecar(bad,c.registry,sc.aux,c.old_inventory,verified_coverage_receipts=[(COMMIT,PATH,SHA,f"/witnesses/{i}") for i in APPROVED])
  except ValueError:pass
  else:raise AssertionError("changed witness accepted")
  baseline=tc.strict_json((package/"coverage/consumer-validation.json").read_bytes())
  for category in ("speaking","communicative_task"):
   r=baseline["representatives"][category];v=c.execution_preflight(r["goal"],category,r["level"],r["context"])
   assert v["status"]=="HOLD" and v["actual_modality"] is None
  assert tc.payload_hash(c.rows)==before
  assert p["core_gate"]=="HOLD_LIVE_SPEECH_AND_COMMUNICATION_OBSERVATION_AND_INDEPENDENT_WITNESS"
  receipt={"status":"PASS_SIX_INDEPENDENT_RECEIPT_OVERLAY_CORE_HOLD","approved_review":REVIEW,"approved_subject":COMMIT,"approved_witness_sha256":SHA,"positive_negative_replays":12,"qualified_cells":6,"unqualified_overlay_cells":0,"without_audio_cells":5,"no_allowlist_refused":True,"mutated_receipt_refused":True,"live_preflight_hold":2,"baseline_records_unchanged":True,"core_gate":p["core_gate"],"learner_effect":"NOT_TESTED","rights":"HOLD"}
 receipt.update(c.closed_receipt)
 assert c.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 write("qualified-coverage-six.json",p);write("qualified-coverage-validation.json",receipt);print(json.dumps(receipt,ensure_ascii=False))
if __name__=="__main__":main()
