"""Actual source-bound EV03 checks; no actual consumer run."""
import copy, tempfile, unittest
from pathlib import Path
from evolution import *

class ActualEvolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo=Path(git(ROOT,"rev-parse","--show-toplevel").decode().strip())
        cls.ctx=load(cls.repo)
        cls.g=graph(cls.ctx)
        cls.c=candidate(cls.ctx)
        cls.p=cls.ctx["package"]["proposal"]
    def test_actual_inventory(self):
        self.assertEqual((len(self.ctx["knowledge"]),len(self.ctx["tasks"]),len(self.ctx["media"])),(32,19,19))
        self.assertEqual((len(self.g["nodes"]),len(self.g["edges"])),(214,297))
        self.assertEqual(len({x["id"] for x in self.g["nodes"]}),214)
    def test_actual_direct(self):
        nodes={x["id"]:x for x in self.g["nodes"]}
        direct=self.c["impact"]["direct"]
        self.assertEqual({nodes[x]["value"]["asset"]["asset_id"] for x in direct},{"LKGA-0001","LKGA-0002"})
        self.assertTrue(all(nodes[x]["kind"]=="task" for x in direct))
        self.assertTrue(all(self.c["impact"]["paths"][x][0]["relation"]=="exact_goal_case_construct_join" for x in direct))
    def test_actual_transitive(self):
        nodes={x["id"]:x for x in self.g["nodes"]}
        paths=self.c["impact"]["transitive"]
        self.assertEqual(len(paths),6)
        self.assertEqual({nodes[x]["value"]["method"] for x in paths if nodes[x]["kind"]=="consumer"},{"present","observe"})
        self.assertEqual(sum(nodes[x]["kind"]=="consumer" for x in paths),4)
        self.assertTrue(all(len(self.c["impact"]["paths"][x])>1 for x in paths))
    def test_sidecar_separate_and_unknown(self):
        self.assertEqual(sum(n["kind"]=="sidecar_reference" for n in self.g["nodes"]),3)
        self.assertEqual(self.g["coverage"]["sidecar_targets"],"REFERENCE_ONLY")
        self.assertEqual(self.c["impact"]["outside_index"],"UNKNOWN")
        self.assertEqual(self.c["impact"]["coverage"]["new_held_resources"],5)
        self.assertEqual(self.c["impact"]["interpretation"],"POTENTIAL_DEPENDENCY_IMPACT_NOT_RUNTIME_CHANGE")
    def test_no_dangling(self):
        ids={x["id"] for x in self.g["nodes"]}
        self.assertTrue(all(x["dependency"] in ids and x["consumer"] in ids for x in self.g["edges"]))
        g=copy.deepcopy(self.g);g["edges"][0]["consumer"]="missing"
        with self.assertRaises(ContractError): impact(g,"knowledge:MM02.LISTENING.L1")
    def test_full_typed_identity(self):
        a=self.p["effective_capability"]["goal"]
        self.assertNotEqual(refkey(a),refkey({**a,"version":"another"}))
        self.assertNotEqual(refkey(a),refkey({**a,"owner":"another"}))
        self.assertNotEqual(refkey(a),refkey({**a,"kind":"another"}))
    def test_asset_hash_identity(self):
        a=self.p["effective_capability"]["roles"]["SUPPORT"]
        self.assertNotEqual(assetkey({"asset_id":a["asset_id"],"sha256":a["sha256"]}),assetkey({"asset_id":a["asset_id"],"sha256":"f"*64}))
    def test_parent_drift(self):
        with self.assertRaises(ContractError): candidate(self.ctx,parent="a"*40)
    def test_old_record_drift(self):
        p=copy.deepcopy(self.p);p["old_record_sha256"]="f"*64
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_old_availability_drift(self):
        p={**self.p,"old_availability":"AVAILABLE"}
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_wrong_receipt(self):
        p=copy.deepcopy(self.p);p["effective_capability"]["roles"]["SUPPORT"]["receipt_sha256"]="f"*64
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_held_alternative(self):
        p=copy.deepcopy(self.p);m=self.ctx["media"]["LKGA-0003"]
        p["effective_capability"]["roles"]["SUPPORT"].update(asset_id="LKGA-0003",sha256=m["media"]["identity"]["sha256"],receipt_sha256=digest(m["admission_receipt"]))
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_same_goal_wrong_construct(self):
        p=copy.deepcopy(self.p);m=self.ctx["media"]["LKGA-0011"]
        p["effective_capability"]["roles"]["SUPPORT"].update(asset_id="LKGA-0011",sha256=m["media"]["identity"]["sha256"],receipt_sha256=digest(m["admission_receipt"]))
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_evidence_relevance(self):
        p=copy.deepcopy(self.p);p["evidence_event_ids"]=[self.ctx["package"]["events"][0]["event_id"]]
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_no_credit(self):
        p=copy.deepcopy(self.p);p["effective_capability"]["independent_credit"]=True
        with self.assertRaises(ContractError): candidate(self.ctx,p)
    def test_candidate_replay(self):
        self.assertEqual(self.c,candidate(self.ctx))
        self.assertEqual(self.c,verify_candidate(self.ctx,self.c))
        self.assertEqual(self.c["candidate_sha256"],digest({k:v for k,v in self.c.items() if k!="candidate_sha256"}))
        self.assertEqual(self.c["status"],"PROPOSED_NOT_ADOPTED")
    def test_candidate_tamper(self):
        c=copy.deepcopy(self.c);c["delta"]["effective_capability"]["independent_credit"]=True
        c["candidate_sha256"]=digest({k:v for k,v in c.items() if k!="candidate_sha256"})
        with self.assertRaises(ContractError): verify_candidate(self.ctx,c)
    def test_overlay_and_rollback(self):
        old=view(self.ctx);new=view(self.ctx,self.c);back=rollback(self.ctx,self.c)
        self.assertEqual(old["records"],new["records"])
        self.assertEqual(new["records"]["MM02.LISTENING.L1"]["availability"],"HOLD_AUDIO")
        self.assertEqual(new["records"]["MM02.LISTENING.L1"]["qualification"],"DESIGN_ONLY")
        self.assertEqual(set(new["effective_capabilities"]),{"MM02.LISTENING.L1"})
        self.assertEqual(old,back)
        new["records"]["MM02.LISTENING.L1"]["availability"]="mutated copy"
        self.assertEqual(view(self.ctx),old)
    def test_materialize_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a";b=Path(d)/"b"
            self.assertEqual(materialize(self.ctx,a),materialize(self.ctx,b))
            for n in ("graph-r1.json","candidate-r1.json","impact-r1.json"):
                self.assertEqual((a/n).read_bytes(),(b/n).read_bytes())
            with self.assertRaises(ContractError): materialize(self.ctx,a)
    def test_output_inside_source_refused(self):
        with self.assertRaises(ContractError): materialize(self.ctx,self.repo/"must-not-create-ev03-output")
        self.assertFalse((self.repo/"must-not-create-ev03-output").exists())
    def test_original_source_bytes(self):
        self.assertTrue(all(sha((self.repo/p).read_bytes())==h for p,h in self.ctx["source_hashes"].items()))
        self.assertEqual(self.ctx["knowledge"]["MM02.LISTENING.L1"]["availability"],"HOLD_AUDIO")

if __name__=="__main__":
    unittest.main(verbosity=2)
