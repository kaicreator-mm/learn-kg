#!/usr/bin/env python3
"""Six exact independent approvals; no authority for live observation."""
import argparse,copy,collections,json,pathlib,subprocess,hashlib
from runtime import Consumer,materialize_git_aux,sha
P=pathlib.Path
COMMIT="b86551b819ed9439c9a81090f526e1c54dcd9059"
PATH="docs/implementation/v0.1.2/teaching-knowledge-r1/coverage/witness-candidates.json"
SHA="5ea3172ec98dabf219d6e312bda0a798a6341dc45754d13bd1e8402472de95e7"
REVIEW="https://github.com/kaicreator-mm/learn-kg/issues/143#issuecomment-7669427159"
APPROVED={0:"TK.TK03.L1.characters.C",1:"TK.TK03.L1.grammar.C",2:"TK.TK04.L1.reading.C",3:"TK.TK03.L1.vocabulary.C",8:"TK.TK04.L2.writing.C",11:"TK.TK04.L3.listening.C"}
def prepare(package,checkout,output):
 materialize_git_aux(package,checkout,output)
 b=subprocess.check_output(["git","-C",str(checkout),"show",COMMIT+":"+PATH])
 if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("approved witness file hash")
 p=P(output)/COMMIT/PATH;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def qualified(c,enable=True):
 tc=c.tc;rows=copy.deepcopy(c.rows);roots=dict(c.aux.roots);allow=[];receipts=[];unavailable=[]
 if enable:
  root=c.aux_root/COMMIT
  if sha(tc.inside(root,PATH))!=SHA or sha(tc.inside(c.package,"coverage/witness-candidates.json"))!=SHA:raise ValueError("approved receipt bytes mismatch")
  roots[COMMIT]=root;aux=tc.Aux(roots);byid={r["stable_id"]:r for r in rows}
  for i,rid in APPROVED.items():
   ref={"commit":COMMIT,"path":PATH,"sha256":SHA,"json_pointer":f"/witnesses/{i}","expected_id":"TK06.WITNESS."+rid}
   w=aux.get(ref);row=byid[rid]
   if w["coverage_id"]!=rid or w["payload_sha256"]!=c.sidecar.coverage_payload_sha256(row):raise ValueError("stale approved content")
   if row["coverage_status"]!="PARTIAL" or row["consumer_receipt"] is not None:raise ValueError("unexpected baseline row state")
   if row["category"]=="listening" and (c.audio is None or w.get("media_sha256")!=tc.payload_hash(c.audio)):
    unavailable.append({"id":rid,"reason":"verified actual audio unavailable"});continue
   pre=c.execution_preflight(w["goal_ref"],w["category"],w["level"],w["positive_context"])
   if pre["status"]!="MATERIAL_READY" or pre["actual_modality"]!=w["actual_modality"]:raise ValueError("approved material path not ready")
   a=c.teaching(w["goal_ref"],w["category"],w["level"],w["positive_context"]);b=c.teaching(w["goal_ref"],w["category"],w["level"],w["negative_context"])
   if tc.payload_hash(a)!=w["positive_result_sha256"] or tc.payload_hash(b)!=w["negative_result_sha256"]:raise ValueError("approved replay mismatch")
   row.update(coverage_status="DEMONSTRATED",consumer_receipt=ref,independent_semantic_judgment="SCOPED_ACCEPTED")
   allow.append((COMMIT,PATH,SHA,ref["json_pointer"]))
   receipts.append({"coverage_id":rid,"receipt":ref,"review":REVIEW,"actual_modality":w["actual_modality"],"payload_sha256":w["payload_sha256"],"positive_result_sha256":w["positive_result_sha256"],"negative_result_sha256":w["negative_result_sha256"],"scope":"MATERIAL_READY_AND_ACTUAL_PROGRAM_CONSUMPTION_NOT_LEARNER_EXECUTION"})
 else:aux=tc.Aux(roots)
 sc=tc.Sidecar(rows,c.registry,aux,c.old_inventory,verified_coverage_receipts=allow)
 baseline=tc.strict_json((c.package/"coverage/coverage-projection.json").read_bytes())
 byid={r["stable_id"]:r for r in rows if r["kind"]=="CoverRow"}
 for cell in baseline["cells"]:
  r=byid[cell["coverage_ref"]["stable_id"]]
  cell.update(coverage_status=r["coverage_status"],independent_semantic_judgment=r["independent_semantic_judgment"],consumer_receipt=r["consumer_receipt"])
  if r["coverage_status"]=="DEMONSTRATED":cell["qualification_scope"]="MATERIAL_READY_AND_ACTUAL_PROGRAM_CONSUMPTION_NOT_LEARNER_EXECUTION"
  # P2-01: keep prior successful run distinct from current material readiness.
  if cell["id"]=="L3:listening" and c.audio is None:
   cell["historical_preflight"]={k:cell[k] for k in ("preflight_status","actual_material_modality","positive_status")}
   context={"audience":"ADULT","goal_mode":"UNDERSTAND","material":"ACTUAL_AUDIO","support_allowed":False}
   pre=c.execution_preflight(cell["goal_ref"],"listening",3,context)
   if pre["status"]!="HOLD" or pre["actual_modality"] is not None or pre["query"]["status"]!="HOLD":raise ValueError("absent audio not refused")
   cell.update(preflight_status=pre["status"],actual_material_modality=pre["actual_modality"],positive_status=pre["query"]["status"],execution_boundary="CURRENT_ACTUAL_AUDIO_UNAVAILABLE",current_material_reason=pre["query"]["reason"])

 counts=collections.Counter(r["coverage_status"] for r in byid.values())
 if len(byid)!=48 or len(baseline["general_rows"])!=8:raise ValueError("coverage denominator")
 baseline.update(status="SCOPED_INDEPENDENT_SUBSET_CORE_HOLD",counts={k:counts[k] for k in ("PARTIAL","HOLD","SOURCE_GAP","DEMONSTRATED")},approved_receipts=receipts,unavailable_approved_receipts=unavailable,core_gate="HOLD_LIVE_SPEECH_AND_COMMUNICATION_OBSERVATION_AND_INDEPENDENT_WITNESS",release_authority="NONE",rights="HOLD",learner_effect="NOT_TESTED")
 return sc,baseline
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--package",type=P,default=P(__file__).resolve().parents[1]);sub=p.add_subparsers(dest="command",required=True)
 a=sub.add_parser("prepare-aux");a.add_argument("--checkout",required=True);a.add_argument("--output",required=True)
 a=sub.add_parser("coverage");a.add_argument("--archive",required=True);a.add_argument("--aux-root",required=True);a.add_argument("--audio");a.add_argument("--unqualified",action="store_true")
 a=p.parse_args()
 if a.command=="prepare-aux":prepare(a.package,a.checkout,a.output);return
 with Consumer(a.archive,a.package,a.aux_root,a.audio) as c:_,result=qualified(c,not a.unqualified)
 print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=="__main__":main()
