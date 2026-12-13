#!/usr/bin/env python3
"""Actual restored-registry contract validation. No learner or semantic migration claim."""
import copy,hashlib,json,pathlib,sqlite3,sys,tempfile,unittest
from jsonschema import Draft202012Validator
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"validation"))
import teaching_contract as tc
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
def clone(x):return copy.deepcopy(x)
def ref(r):return tc.own(r)
def bootstrap(canonical,artifact_root):
 d=load(canonical/"import-catalog.json");sys.path.insert(0,str(canonical))
 from tools.knowledge_import import importer as imp
 imp.DB01=canonical/d["schema_dir"];imp.IF01=canonical/d["interface"]
 pins={(r["package_id"],r["version"]):imp.ManifestPin(r["path"],r["sha256"]) for r in d["catalog"]}
 im=imp.Importer(canonical,mode="research",catalog=pins);im.run(tuple(d["target"]))
 assert len(im.connections)==19
 root=artifact_root/"docs/implementation/v0.1.2/teaching-knowledge-r1"
 recovery=load(root/"intake/recovery-receipt.json");inventory=load(root/"intake/legacy-migration-inventory.json");evidence=load(root/"research/evidence-intake.json")
 old={tc.key(r["old_ref"]):r["old_record_sha256"] for group in ("relations","claims","condition_specs") for r in inventory[group]}
 assert len(old)==134
 goal=recovery["representative_target_ref"];dep=recovery["representative_dependency_ref"]
 e=next(x for x in evidence["inherited_claim_dispositions"] if x["id"]=="R5.045.VOCAB.01")["ref"]
 a={k:e[k] for k in ("commit","path","sha256","json_pointer","expected_id")}
 aux=tc.Aux({a["commit"]:artifact_root})
 registry=tc.Registry(im.connections,tc.digest((canonical/"import-catalog.json").read_bytes()))
 assert registry.get(goal)=="CANDIDATE" and registry.get(dep) in ("CANDIDATE","HOLD")
 return im,registry,aux,old,goal,dep,a,inventory
def fixture(goal,a,inventory):
 def common(i,k,qual="SCOPED_RESEARCH_CANDIDATE"):
  return dict(stable_id="TK.TEST."+i,kind=k,schema_version=tc.SCHEMA,package_id=tc.PACKAGE,version=tc.VERSION,owner="TEST",status="CANDIDATE",qualification=qual,rights="HOLD",layer="HSK_PEDAGOGY",provenance_refs=[a],limitations=["Representative contract fixture; not professional or learner qualification."])
 e={**common("E","Evidence","NONE"),"source_id":"B045.VOCAB","source_ref":a,"evidence_kind":"STUDY_REPORT","reading_scope":"Historical B045 selected sections","claim_summary":"Bounded vocabulary study; this is an interface fixture.","applicability":"Context comparison candidate only","population":"Historical middle level study participants","method":"Historical selected study report","outcome_limit":"No project effect test","conflicting_evidence_refs":[]}
 m={**common("M","Method"),"category":"vocabulary","goal_refs":[goal],"general_goal_id":"GENERAL:vocabulary","levels":[1],"audience":["ADULT"],"prerequisites":[],"conditions":[{"field":"goal_mode","op":"EQ","value":"UNDERSTAND"}],"contraindications":[{"field":"support_allowed","op":"EQ","value":True}],"steps":[{"action":"Compare meanings","material":"Original exercise"}],"support_steps":[{"action":"Review prior clue","material":"Practice"}],"independent_transfer":"New context without clues","observation_criteria":["Explain the contrast"],"positive_case_refs":[],"negative_case_refs":[],"stop_criteria":["Missing source or mismatch"],"evidence_refs":[ref(e)]}
 p={**common("P","ApplicationCase"),"method_ref":ref(m),"category":"vocabulary","level":1,"goal_refs":[goal],"case_type":"POSITIVE","conditions":[],"material_refs":[a],"material_availability":"AVAILABLE","modality":"TEXT","support_task":"Review clue","independent_task":"Explain new situation","expected_observation":["Explain independently"],"contraindication":"Not for missing source","observation_rubric":["Compare meaning without hint"],"evidence_refs":[ref(e)],"origin":"DESIGN_NOT_EFFECT","learner_effect":"NOT_TESTED"}
 n={**clone(p),"stable_id":"TK.TEST.N","case_type":"NEGATIVE","support_task":"Check cue","independent_task":"Do not use cue to judge transfer","contraindication":"Hint remains visible"}
 m["positive_case_refs"]=[ref(p)];m["negative_case_refs"]=[ref(n)]
 legacy=inventory["relations"][0]
 d={**common("D","RelationDisposition","NONE"),"status":"HOLD","old_ref":legacy["old_ref"],"old_payload_sha256":legacy["old_record_sha256"],"related_old_refs":legacy["claim_refs"]+legacy["condition_refs"],"new_refs":[],"disposition":"HOLD","reason":"TK05 semantic disposition not performed","semantic_diff":"Pending semantic review","evidence_refs":[ref(e)],"reviewer_subject":"NOT_RUN"}
 c={**common("C","CoverRow","NONE"),"category":"vocabulary","level":1,"goal_refs":[goal],"input_status":"SOURCE_IDENTIFIED_LIMITED","required_journeys":["Positive and negative"],"case_refs":[ref(p),ref(n)],"evidence_refs":[ref(e)],"coverage_status":"PARTIAL","reason":"Contract fixture only","consumer_receipt":None,"independent_semantic_judgment":"NOT_RUN","release_authority":"NONE"}
 return [e,m,p,n,d,c]
def main():
 if len(sys.argv)!=4:raise SystemExit("usage: test_actual_contract.py canonical artifact_root result_dir")
 canonical,artifact_root,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 im,reg,aux,old,g,dep,a,inv=bootstrap(canonical,artifact_root)
 conns=list(im.connections.values());before=[x.total_changes for x in conns];records=fixture(g,a,inv)
 ctx={"goal_mode":"UNDERSTAND","material":"TEXT","support_allowed":False,"audience":"ADULT"}
 def side(rs=None,**kwargs):return tc.Sidecar(clone(records if rs is None else rs),reg,aux,old,**kwargs)
 def lookup(rs=None,goal=g,category="vocabulary",level=1,context=ctx):return side(rs).lookup(goal,category,level,context)
 class Tests(unittest.TestCase):
  def status(self,s,**kw):
   r=lookup(**kw);self.assertEqual(r["status"],s,r);self.assertEqual(bool(r["matches"]),s=="MATCHED_CANDIDATE");self.assertEqual(set(r),{"status","reason","evidence_refs","matches"})
  def reject(self,fn):self.assertRaises((ValueError,KeyError,IndexError,TypeError,tc.Draft202012Validator.schema.__class__ if False else __import__("jsonschema").exceptions.ValidationError),fn)
  def test_positive(self):self.status("MATCHED_CANDIDATE");self.assertEqual(lookup()["matches"][0]["method"]["qualification"],"SCOPED_RESEARCH_CANDIDATE")
  def test_dependency(self):self.assertIn(reg.get(dep),("CANDIDATE","HOLD"));self.assertIsNone(reg.get({**dep,"package_id":g["package_id"],"version":g["version"]}))
  def test_wrong_version(self):self.status("REJECT_INVALID_REF",goal={**g,"version":"bad"})
  def test_wrong_kind(self):self.status("REJECT_INVALID_REF",goal={**g,"kind":"bad"})
  def test_wrong_owner(self):self.status("REJECT_INVALID_REF",goal={**g,"owner":"bad"})
  def test_wrong_package(self):self.status("REJECT_INVALID_REF",goal={**g,"package_id":"bad"})
  def test_extra_ref(self):self.status("REJECT_INVALID_REF",goal={**g,"extra":1})
  def test_no_match(self):self.status("NO_MATCH",level=2)
  def test_condition_mismatch(self):self.status("NOT_APPLICABLE",context={**ctx,"goal_mode":"PRODUCE"})
  def test_missing(self):self.status("HOLD_MISSING_CONTEXT",context={k:v for k,v in ctx.items() if k!="goal_mode"})
  def test_unknown(self):self.status("HOLD_MISSING_CONTEXT",context={**ctx,"goal_mode":None})
  def test_invalid_context(self):self.status("REJECT_INVALID_REF",context={**ctx,"support_allowed":1})
  def test_contraindication(self):self.status("NOT_APPLICABLE",context={**ctx,"support_allowed":True})
  def test_missing_material(self):self.status("HOLD_MISSING_CONTEXT",context={k:v for k,v in ctx.items() if k!="material"})
  def test_wrong_material(self):self.status("NOT_APPLICABLE",context={**ctx,"material":"TEXT_PROXY"})
  def test_method_hold(self):
   r=clone(records);r[1].update(status="HOLD",qualification="NONE");self.status("HOLD",rs=r)
  def test_method_none(self):
   r=clone(records);r[1]["qualification"]="NONE";self.status("HOLD",rs=r)
  def test_case_hold(self):
   r=clone(records);r[2].update(status="HOLD",qualification="NONE");self.status("HOLD",rs=r)
  def test_case_missing_material(self):
   r=clone(records);r[2]["material_availability"]="MISSING";self.status("HOLD",rs=r)
  def test_evidence_hold(self):
   r=clone(records);r[0]["status"]="HOLD";self.status("HOLD",rs=r)
  def test_conflict(self):
   r=clone(records);r[0]["conflicting_evidence_refs"]=[ref(r[0])];self.status("HOLD_CONFLICT",rs=r)
  def test_duplicate_id(self):self.reject(lambda:side(records+[records[0]]))
  def test_duplicate_json_key(self):self.reject(lambda:tc.strict_json('{"x":1,"x":2}'))
  def test_nonfinite(self):self.reject(lambda:tc.strict_json('{"x":NaN}'))
  def test_bad_pointer(self):
   r=clone(records);r[0]["source_ref"]["json_pointer"]="/missing";self.reject(lambda:side(r))
  def test_bad_hash(self):
   r=clone(records);r[0]["source_ref"]["sha256"]="0"*64;self.reject(lambda:side(r))
  def test_bad_source_commit(self):
   r=clone(records);r[0]["source_ref"]["commit"]="0"*40;self.reject(lambda:side(r))
  def test_bad_source_id(self):
   r=clone(records);r[0]["source_ref"]["expected_id"]="not-the-id";self.reject(lambda:side(r))
  def test_cycle(self):
   r=clone(records);r[1]["prerequisites"]=[ref(r[1])];self.reject(lambda:side(r))
  def test_duplicate_conditions(self):
   r=clone(records);r[1]["conditions"].append({"field":"goal_mode","op":"EQ","value":"PRODUCE"});self.reject(lambda:side(r))
  def test_support_not_independent(self):
   r=clone(records);r[2]["independent_task"]=r[2]["support_task"];self.reject(lambda:side(r))
  def test_coverage_not_promotion(self):
   r=clone(records);r[5]["coverage_status"]="DEMONSTRATED";self.reject(lambda:side(r))
  def test_held_coverage_not_promotion(self):
   r=clone(records);r[5].update(status="HOLD",coverage_status="DEMONSTRATED",consumer_receipt=a,independent_semantic_judgment="SCOPED_ACCEPTED");self.reject(lambda:side(r,verified_coverage_receipts=[(a["commit"],a["path"],a["sha256"],a["json_pointer"])]))
  def test_held_method_cannot_promote(self):
   r=clone(records);r[1]["status"]="HOLD";self.reject(lambda:side(r))
  def test_unverified_coverage_receipt(self):
   r=clone(records);r[5].update(coverage_status="DEMONSTRATED",consumer_receipt=a,independent_semantic_judgment="SCOPED_ACCEPTED");self.reject(lambda:side(r))
  def verified_witness(self,root,rs,positive=None,negative=None,goal=g,pc=ctx,nc=None):
   # Test-only, generated from actual deterministic consumer output; not actual teaching qualification.
   if nc is None:nc={**ctx,"support_allowed":True}
   positive=positive or rs[2];negative=negative or rs[3];m=rs[1];row=rs[5]
   sc=side(rs);pr=sc.lookup(goal,row["category"],row["level"],pc);nr=sc.lookup(goal,row["category"],row["level"],nc)
   witness={"id":"TEST.RECEIPT","coverage_id":row["stable_id"],"category":row["category"],"level":row["level"],"binding_version":"TK02-COVERAGE-WITNESS-2","payload_sha256":sc.coverage_payload_sha256(row),"goal_ref":goal,"method_ref":ref(m),"positive_status":pr["status"],"negative_status":nr["status"],"positive_case_ref":ref(positive),"negative_case_ref":ref(negative),"positive_context":pc,"negative_context":nc,"positive_result_sha256":tc.payload_hash(pr),"negative_result_sha256":tc.payload_hash(nr)}
   commit="a"*40;write(root/"witness.json",witness)
   rr={"commit":commit,"path":"witness.json","sha256":tc.digest((root/"witness.json").read_bytes()),"json_pointer":"","expected_id":"TEST.RECEIPT"}
   verified=[(commit,rr["path"],rr["sha256"],"")];ar=tc.Aux({**aux.roots,commit:root})
   r=clone(rs);r[5].update(coverage_status="DEMONSTRATED",consumer_receipt=rr,independent_semantic_judgment="SCOPED_ACCEPTED")
   return r,lambda xs:tc.Sidecar(xs,reg,ar,old,verified_coverage_receipts=verified)
  def test_coverage_witness_and_hold_isolation(self):
   with tempfile.TemporaryDirectory() as td:
    r,run=self.verified_witness(P(td),records)
    self.assertEqual(run(r).records[tc.key(r[5])]["qualification"],"NONE")
    held=clone(r);held[1].update(status="HOLD",qualification="NONE");self.reject(lambda:run(held))
    held=clone(r);held[0]["status"]="HOLD";self.reject(lambda:run(held))
    held=clone(r);held[3].update(status="HOLD",qualification="NONE");self.reject(lambda:run(held))
    wrong=clone(r);wrong[5]["consumer_receipt"]=a;self.reject(lambda:run(wrong))
  def test_p1_stale_witness_same_ids(self):
   with tempfile.TemporaryDirectory() as td:
    r,run=self.verified_witness(P(td),records)
    self.assertEqual(run(r).lookup(g,"vocabulary",1,ctx)["status"],"MATCHED_CANDIDATE")
    changed=clone(r);changed[2]["conditions"]=[{"field":"goal_mode","op":"EQ","value":"PRODUCE"}]
    self.assertEqual(lookup(rs=changed[:5]+[records[5]])["status"],"NOT_APPLICABLE")
    self.assertEqual(changed[5]["consumer_receipt"],r[5]["consumer_receipt"])
    self.assertRaisesRegex(ValueError,"stale coverage witness payload",lambda:run(changed))
    changed=clone(r);changed[0]["claim_summary"]+=" changed evidence";self.assertRaisesRegex(ValueError,"stale coverage witness payload",lambda:run(changed))
  def test_p1_orphan_positive_fresh_witness(self):
   with tempfile.TemporaryDirectory() as td:
    rs=clone(records);orphan={**clone(rs[2]),"stable_id":"TK.TEST.ORPHAN"};rs.append(orphan);rs[5]["case_refs"].append(ref(orphan))
    r,run=self.verified_witness(P(td),rs,positive=orphan)
    self.assertEqual([c["stable_id"] for x in lookup(rs=rs)["matches"] for c in x["cases"]],["TK.TEST.P"])
    self.assertRaisesRegex(ValueError,"witness case not executable",lambda:run(r))
  def test_p1_negative_context_must_refuse(self):
   with tempfile.TemporaryDirectory() as td:
    # Different but still successful context cannot be a negative witness.
    r,run=self.verified_witness(P(td),records,nc={**ctx,"prerequisite_observed":True})
    self.assertRaisesRegex(ValueError,"consumer receipt scope mismatch",lambda:run(r))
  def test_held_negative_cannot_support_match(self):
   r=clone(records);r[3].update(status="HOLD",qualification="NONE");self.status("HOLD",rs=r)
  def test_old_hash(self):
   r=clone(records);r[4]["old_payload_sha256"]="0"*64;self.reject(lambda:side(r))
  def test_old_hold_not_upgrade(self):
   r=clone(records);r[4]["status"]="CANDIDATE";self.reject(lambda:side(r))
  def test_proxy_skill(self):
   r=clone(records)
   for i in (1,2,3,5):r[i]["category"]="listening"
   r[2]["modality"]="TEXT_PROXY";self.status("HOLD",rs=r,category="listening",context={**ctx,"material":"TEXT_PROXY"})
  def test_manifest(self):
   with tempfile.TemporaryDirectory() as td:
    p=P(td);b=("\n".join(json.dumps(x,ensure_ascii=False,sort_keys=True) for x in records)+"\n").encode();(p/"records.jsonl").write_bytes(b)
    pins={"frozen-test":"1"*64};m=dict(schema_version=tc.SCHEMA,package_id=tc.PACKAGE,version=tc.VERSION,rights="HOLD",qualification="RESEARCH_ONLY",input_pins=[{"id":"frozen-test","sha256":"1"*64}],files=[{"path":"records.jsonl","sha256":tc.digest(b),"format":"JSONL","count":len(records)}]);write(p/"manifest.json",m)
    self.assertEqual(tc.load_package(p,reg,aux,pins,old_inventory=old).lookup(g,"vocabulary",1,ctx),lookup())
    self.reject(lambda:tc.load_package(p,reg,aux,{"frozen-test":"2"*64},old_inventory=old))
    (p/"records.jsonl").write_bytes(b+b"\n");self.reject(lambda:tc.load_package(p,reg,aux,pins,old_inventory=old))
  def test_deterministic(self):self.assertEqual(lookup(),lookup(rs=list(reversed(records))))
 try:
  Draft202012Validator.check_schema(tc.schema());Draft202012Validator.check_schema(tc.MANIFEST)
  result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
  assert result.wasSuccessful() and result.testsRun>=40
  assert all(c.execute("pragma query_only").fetchone()==(1,) and c.execute("pragma integrity_check").fetchone()==("ok",) and not c.execute("pragma foreign_key_check").fetchall() for c in conns)
  assert [x.total_changes for x in conns]==before
 finally:im.close()
 for c in conns:
  try:c.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("connection not closed")
 assert not im.connections
 write(out/"teaching-record.schema.json",tc.schema());write(out/"teaching-manifest.schema.json",tc.MANIFEST)
 write(out/"representative-fixture.json",{"status":"CONTRACT_FIXTURE_NOT_LEARNER_OR_COVERAGE","records":records,"context":ctx,"target":g,"dependency":dep})
 write(out/"actual-validation.json",{"status":"PASS_TK02_ACTUAL_REGISTRY_CONTRACT","tests_run":result.testsRun,"failures":0,"errors":0,"connections":len(conns),"connections_closed":len(conns),"real_registry":True,"canonical_mutations":0,"legacy_inventory":len(old),"coverage_demonstrated":0,"rights":"HOLD","learning_effect":"NOT_TESTED","python":sys.version.split()[0],"sqlite":sqlite3.sqlite_version,"p2_connection_close":"saved references before close, each rejected select","limits":["Contract fixture only; no new semantic relation migration, no real learner outcome or teaching coverage.","TK06 owns consumer receipt qualification and full coverage."]})
 print(json.dumps(load(out/"actual-validation.json")))
if __name__=="__main__":main()
