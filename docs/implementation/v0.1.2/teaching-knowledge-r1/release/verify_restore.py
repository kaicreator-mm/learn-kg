#!/usr/bin/env python3
"""TK07 closeout restore: actual scoped current package, not independent review."""
import hashlib,json,pathlib,sys
P=pathlib.Path
BASE="f5b38d6360f2f32378dc279e90e133c95c568562"
COVERAGE="dad4c9de95d6f3abc14b3546b1923aa49820e22ae00c30c8fabbd4c14fa2a6b0"
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,why):
 if not ok:raise ValueError(why)
def main():
 archive,package,aux,audio,out=map(P,sys.argv[1:]);sys.path.insert(0,str(package/"consumer"))
 from runtime import Consumer
 from internal_delivery import internal
 c=Consumer(archive,package,aux,audio)
 with c:
  tc=c.tc;before=tc.payload_hash(c.rows)
  historic=(package/"coverage/internal-coverage-r2.json").read_bytes();check(sha(historic)==COVERAGE,"accepted coverage bytes")
  current=internal(c);raw=(json.dumps(current,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
  check(raw==historic,"current full internal projection differs")
  check(current["internal_core_readiness"]=="READY_FOR_INDEPENDENT_SCOPED_ACCEPTANCE","runtime readiness")
  check(current["counts"]=={"DEMONSTRATED":6,"PARTIAL":36,"HOLD":5,"SOURCE_GAP":1} and current["synthetic_design_count"]==2,"coverage dimensions")
  # One existing representative relation journey (not 51-relation historical matrix).
  old=tc.strict_json((package/"coverage/consumer-validation.json").read_bytes())
  first=old["relation_checks"][0]["relation"]
  e=next(x for x in c.migration["entries"] if x["new_ref"]==first)
  a,b=e["endpoint_refs"];typ=e["details"]["relation_type"]
  ctx={cl["field"]:cl["value"] for q in e["condition_refs"] for cl in c.payloads[tc.key(q)]["clauses"]}
  tests=[]
  for label,x,y,z in (("positive",a,b,ctx),("missing",a,b,{})):
   r=c.relation(typ,x,y,z);expected=next(q for q in old["relation_checks"] if q["relation"]==first and q["journey"]==label)
   check(r["query_status"]==expected["status"] and tc.payload_hash(r)==expected["result_sha256"],"relation restore mismatch")
   tests.append({"journey":label,"relation":first,"status":r["query_status"],"sha256":tc.payload_hash(r)})
  dep=old["actual_dependency_ref"];status=c.canonical_record(dep)["status"];check(status==old["actual_dependency_status"]=="HOLD","dependency qualification drift")
  check(len(c.rows)==476 and len(c.pins)==27 and c.registry.input_pin_sha256=="50716746450e51c84677000f5013b309d1f7d8c284a5203971bb762df93f20e3" and tc.payload_hash(c.rows)==before,"input drift")
  receipt={"status":"PASS_CONTROLLER_RESTORE_CANDIDATE","accepted_integrated_base":BASE,"projection_sha256":sha(raw),"projection_byte_identical":True,"six_actual_material_program_receipts":6,"two_separate_synthetic_design_paths":2,"fixed_hsk_cells":48,"general_rows":8,"counts":current["counts"],"representative_relation_replays":tests,"dependency_status":status,"sidecar_records":476,"manifest_pins":27,"actual_human_sessions":0,"actual_live_gate":"HOLD","learner_effect":"NOT_TESTED","rights":"HOLD","independent_validation":"PENDING","release_authority":"NONE"}
 receipt.update(c.closed_receipt);check(c.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False},"closeout connection")
 out.write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8");print(json.dumps(receipt,ensure_ascii=False))
if __name__=="__main__":main()

