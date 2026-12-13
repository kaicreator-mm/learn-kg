"""Generate selected original curriculum records from the accepted scope."""
import json,hashlib,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"validation"))
import curriculum_contract as c
def load(p):return json.loads(p.read_bytes())
def ref(kind,id,owner="CT03"):return dict(package_id=c.PACKAGE,version=c.VERSION,kind=kind,owner=owner,stable_id=id)
def main(out):
    scope=load(ROOT/"scope/coverage-scope.json")
    rows=[r for r in scope["rows"] if r["selected"]]
    authored={k:(v,ts) for k,v,ts in load(ROOT/"content/authoring.json")}
    assert set(authored)=={r["family_id"] for r in rows}
    def origin(r):
        return dict(commit="e2763d702cc71c3e6d93331d2744122ba3afef0d",path="docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json",sha256=hashlib.sha256((ROOT/"scope/coverage-scope.json").read_bytes()).hexdigest(),locator=f"/rows/{scope['rows'].index(r)}",expected_id=r["id"],origin="DESIGN")
    def rec(kind,id,rr,**kw):
        return dict(ref(kind,id),schema_version=c.SCHEMA,status="CANDIDATE",qualification="SCOPED_RESEARCH_CANDIDATE",rights="HOLD",layer="HSK_PEDAGOGY",provenance=[origin(r) for r in rr],limitations=list(dict.fromkeys(["仅项目原创受控任务；无真实学习者或官方评分资格。"]+[r["scope_boundary"] for r in rr]+[x for r in rr for x in r["limitations"]])),**kw)
    units=[];tasks=[];rubrics=[]
    for uid in dict.fromkeys(r["unit_id"] for r in rows):
        rr=[r for r in rows if r["unit_id"]==uid]
        families=[]
        for r in rr:
            fid=r["family_id"];goal=r["goal_refs"][0];definition,items=authored[fid]
            rid=fid+".RUBRIC"; construct=fid+".CONSTRUCT"; taskrefs=[];rules=[]
            assert len(items)==3
            for role,(stimulus,prompt,slots) in zip(c.ROLES,items):
                tid=fid+"."+role;tr=ref("Task",tid);taskrefs.append(tr)
                tasks.append(rec("Task",tid,[r],unit_ref=ref("Unit",uid),family_id=fid,role=role,goal_ref=goal,rubric_ref=ref("Rubric",rid),construct_key=construct,modality="KEYBOARD" if r["category"]=="CONTROLLED_TEXT_PRODUCTION" else "TEXT",material_status="AVAILABLE",stimulus=stimulus,prompt=prompt,response_slots=[s[0] for s in slots],support_allowed=role=="SUPPORT",conditions=[f"goal_mode={r['conditions'][0]['value']}","audience=ADULT","题干与输入格式明确；独立和迁移不提供答案提示；未知条件不得计独立。"]))
                rules.append(dict(task_ref=tr,role=role,slots=[dict(slot_id=s[0],accepted=s[1],known_wrong=s[2]) for s in slots],partial_allowed=len(slots)>1))
            rubrics.append(rec("Rubric",rid,[r],unit_ref=ref("Unit",uid),family_id=fid,construct_key=construct,goal_ref=goal,construct_definition=definition,normalization="TRIM",rules=rules,unknown_policy="UNKNOWN_HOLD",limitations_extra="仅列举限定可接受值和已知错误；其他文本未知；辅助正确不计独立。"))
            families.append(dict(family_id=fid,goal_ref=goal,rubric_ref=ref("Rubric",rid),tasks=taskrefs))
        level=rr[0]["level"]
        sequence="日常有序活动中先识认文字，再区分编号与数量；两个目标分别观察，无教材同课或先修断言。" if level==1 else "明确本级限定目标，示范支架，撤除提示后独立完成，再换新情境观察迁移。"
        units.append(rec("Unit",uid,rr,level=level,goal_refs=[r["goal_refs"][0] for r in rr],teaching_case_refs=[r["case_ref"] for r in rr],flow_ref=ref("Flow","CT.FLOW.SCAFFOLD_TRANSFER","CT02"),families=families,sequence_rationale=sequence,alternative_route="已有经验者先做独立任务；需辅助时另用支架题，重新独立时须新刺激，不重计原题。",conditions=["成人；实际文本可见；目标条件明确；不依赖音频/真人"],completion_observation="每个任务族分别记录角色、槽位、结果与支持状态；不将一次表现推断为掌握。"))
    out.mkdir(parents=True,exist_ok=True)
    for name,records in [("units",units),("tasks",tasks),("rubrics",rubrics)]:
        (out/(name+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records))
    print("AUTHORED",len(units),len(tasks),len(rubrics))
if __name__=="__main__":main(pathlib.Path(sys.argv[1]))
