import copy,json,tempfile,unittest
from pathlib import Path
import curriculum_contract as c
from jsonschema.exceptions import ValidationError
def ref(kind,id,owner="CT03"):
    return dict(package_id=c.PACKAGE,version=c.VERSION,kind=kind,owner=owner,stable_id=id)
def prior(kind,id,pkg):
    return dict(package_id=pkg,version="v1",kind=kind,owner="X",stable_id=id)
def fixture():
    g=prior("Sense","g","chinese"); a=prior("ApplicationCase","a","teaching")
    f=ref("Flow","f","CT02"); u=ref("Unit","u"); r=ref("Rubric","r")
    src=dict(commit="a"*40,path="fixture.json",sha256="a"*64,locator="/x",expected_id="x",origin="DESIGN")
    def row(id,kind,**kw):
        return dict(ref(kind,id,"CT02" if kind=="Flow" else "CT03"),schema_version=c.SCHEMA,status="CANDIDATE",qualification="SCOPED_RESEARCH_CANDIDATE",rights="HOLD",layer="HSK_PEDAGOGY",provenance=[src],limitations=["test fixture"],**kw)
    rows=[row("f","Flow",steps=["INTRODUCE","MODEL","SUPPORT","FADE","INDEPENDENT","OBSERVE","TRANSFER"],entry="entry",stop="stop",alternative="alt",observation_boundary="boundary")]
    tasks=[];rules=[]
    for i,role in enumerate(c.ROLES):
        t=ref("Task","t"+str(i)); tasks.append(t)
        rows.append(row(t["stable_id"],"Task",unit_ref=u,family_id="fam",role=role,goal_ref=g,rubric_ref=r,construct_key="construct",modality="TEXT",material_status="AVAILABLE",stimulus="stimulus"+str(i),prompt="prompt",response_slots=["x"],support_allowed=role=="SUPPORT",conditions=[]))
        rules.append(dict(task_ref=t,role=role,slots=[dict(slot_id="x",accepted=[str(i)],known_wrong=["bad"])],partial_allowed=False))
    rows.append(row("r","Rubric",unit_ref=u,family_id="fam",construct_key="construct",goal_ref=g,construct_definition="recognition",normalization="TRIM",rules=rules,unknown_policy="UNKNOWN_HOLD",limitations_extra="test"))
    rows.append(row("u","Unit",level=1,goal_refs=[g],teaching_case_refs=[a],flow_ref=f,families=[dict(family_id="fam",goal_ref=g,rubric_ref=r,tasks=tasks)],sequence_rationale="sequence",alternative_route="alternative",conditions=[],completion_observation="observe"))
    prior_rows={c.key(g):dict(g,status="CANDIDATE"),c.key(a):dict(a,status="CANDIDATE",qualification="SCOPED_RESEARCH_CANDIDATE",material_availability="AVAILABLE",goal_refs=[g])}
    return rows,prior_rows
class Test(unittest.TestCase):
    def setUp(self): self.rows,self.priors=fixture()
    def check(self): return c.Contract(self.rows,lambda x:self.priors.get(c.key(x)),lambda x:True)
    def test_positive(self):
        x=self.check()
        for t in self.rows[1:4]:
            rule=x.rule_for(c.own(t),t["rubric_ref"],t["role"])
            self.assertEqual(rule["task_ref"],c.own(t))
            self.assertEqual(rule["slots"][0]["accepted"],[str(c.ROLES.index(t["role"]))])
    def test_family_owner(self):
        self.rows[1]["owner"]="OTHER"
        with self.assertRaises(ValueError): self.check()
    def test_phantom_construct(self):
        self.rows[1]["construct_key"]="phantom"
        with self.assertRaises(ValueError): self.check()
    def test_rule_role(self):
        self.rows[4]["rules"][1]["role"]="TRANSFER"
        with self.assertRaises(ValueError): self.check()
    def test_cross_role(self):
        x=self.check()
        with self.assertRaises(ValueError): x.rule_for(c.own(self.rows[2]),self.rows[2]["rubric_ref"],"TRANSFER")
    def test_missing_rule(self):
        self.rows[4]["rules"].pop()
        with self.assertRaises(ValidationError): self.check()
    def test_bad_rubric(self):
        self.rows[1]["rubric_ref"]["stable_id"]="not-rubric"
        with self.assertRaises(ValueError): self.check()
    def test_bad_version(self):
        self.rows[5]["families"][0]["tasks"][0]["version"]="wrong"
        with self.assertRaises(ValueError): self.check()
    def test_duplicate_stimulus(self):
        self.rows[2]["stimulus"]=self.rows[1]["stimulus"]
        with self.assertRaises(ValueError): self.check()
    def test_overlap(self):
        self.rows[4]["rules"][0]["slots"][0]["known_wrong"]=[" 0 "]
        with self.assertRaises(ValueError): self.check()
    def test_cross_role_complete_vector_reuse(self):
        self.rows[4]["rules"][1]["slots"][0]["accepted"]=[" 0 "]
        with self.assertRaisesRegex(ValueError,"cross-role complete answer vector reuse"): self.check()
    def test_cross_role_shared_token_not_full_vector(self):
        for i,t in enumerate(self.rows[1:4]):
            t["response_slots"].append("y")
            self.rows[4]["rules"][i]["slots"].append(dict(slot_id="y",accepted=["shared"],known_wrong=["bad2"]))
        self.check()
        # Renaming the slot cannot disguise a reused complete answer vector.
        self.rows[2]["response_slots"][0]="z"
        self.rows[4]["rules"][1]["slots"][0].update(slot_id="z",accepted=["0"])
        with self.assertRaisesRegex(ValueError,"cross-role complete answer vector reuse"): self.check()
    def test_bad_source(self):
        with self.assertRaises(ValueError): c.Contract(self.rows,lambda x:self.priors.get(c.key(x)),lambda x:False)
    def test_hold_material(self):
        self.rows[2]["material_status"]="MISSING"
        with self.assertRaises(ValueError): self.check()
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): c.strict_json('{"x":1,"x":2}')
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"rows.jsonl"
            path.write_text("".join(json.dumps(r)+"\n" for r in self.rows))
            h=c.digest(path.read_bytes())
            m=dict(schema_version=c.SCHEMA,package_id=c.PACKAGE,version=c.VERSION,predecessor=c.BASE,input_pins=[dict(id="p",sha256="b"*64)],files=[dict(path=path.name,sha256=h,count=len(self.rows))],record_count=len(self.rows),rights="HOLD")
            load=lambda:c.load_package(tmp,m,{"p":"b"*64},lambda x:self.priors.get(c.key(x)),lambda x:True)
            self.assertEqual(len(load().records),len(self.rows))
            path.write_text("changed")
            with self.assertRaises(ValueError): load()
    def test_schema_files(self):
        root=Path(__file__).resolve().parents[1]
        for name,s in [("curriculum-record.schema.json",c.schema()),("curriculum-manifest.schema.json",c.MANIFEST)]:
            self.assertEqual(json.loads((root/"contract"/name).read_text()),s)
            c.Draft202012Validator.check_schema(s)
        flow=c.strict_json((root/"common"/"flows.jsonl").read_bytes())
        c.Draft202012Validator(c.schema()).validate(flow)
        self.assertEqual(flow["kind"],"Flow")
if __name__=="__main__":unittest.main()
