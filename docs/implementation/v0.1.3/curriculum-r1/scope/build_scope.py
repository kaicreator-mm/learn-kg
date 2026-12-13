"""Source-bound curriculum scope; does not author tasks or award coverage."""
import hashlib,json,pathlib,sys,collections
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def key(r):return tuple(r[k] for k in ("package_id","version","kind","owner","stable_id"))
def ref(r):return {k:r[k] for k in ("package_id","version","kind","owner","stable_id")}
def pointer(j,p):
    for k in p.split("/")[1:]:
        k=k.replace("~1","/").replace("~0","~")
        j=j[int(k)] if isinstance(j,list) else j[k]
    return j
def main(repo,restore,out):
    base=repo/"docs/implementation/v0.1.2/teaching-knowledge-r1"
    intake=repo/"docs/implementation/v0.1.3/curriculum-r1/intake"
    idx={key(x):x for x in load(restore/"canonical-index.json")}
    receipt=load(intake/"restore-receipt.json");assert receipt==load(restore/"restore-receipt.json") and receipt["canonical"]==53808
    ledger=load(intake/"applicability-summary.json")
    assert sha((intake/"applicability.jsonl").read_bytes())==ledger["ledger_sha256"]
    inputs=[json.loads(x) for x in (intake/"applicability.jsonl").read_bytes().splitlines()]
    input_ids={(x["family"],x["origin_id"]):x for x in inputs}
    rs={}; locations={}
    for p in base.rglob("*.jsonl"):
        for line,x in enumerate(p.read_bytes().splitlines(),1):
            r=json.loads(x)
            if r.get("schema_version")!="learn-kg-teaching-1":continue
            k=key(r);assert k not in rs
            rs[k]=r;locations[k]={"path":str(p.relative_to(repo)),"line":line,"sha256":sha(p.read_bytes())}
    assert len(rs)==476
    pinset={};checked={}
    def source(p):
        k=(p["commit"],p["path"]);file=restore/"aux"/k[0]/k[1]
        b=file.read_bytes();assert sha(b)==p["sha256"],p
        j=pointer(json.loads(b),p["json_pointer"])
        assert p["expected_id"] in [j.get(x) for x in ("id","fixture_id","stable_id","source_id")] or p["json_pointer"].split("/")[-1]==p["expected_id"],p
        pinset[k]=p["sha256"];checked[(k,p["json_pointer"])]=p["expected_id"]
        return j
    cats={"FORM":"characters","GRAMMAR":"grammar","READING":"reading","CONTROLLED_TEXT_PRODUCTION":"writing"}
    selected={
        (1,"FORM"):("CT.FAM.L1.FORM","CT.UNIT.L1","定位字形爱；不同文本中辨形并报告所在位置","不测试词义、读音或手写"),
        (1,"GRAMMAR"):("CT.FAM.L1.GRAMMAR","CT.UNIT.L1","用第+数词表达次序并区分数量","日常排队及编号；与认字目标分别计证据"),
        (2,"CONTROLLED_TEXT_PRODUCTION"):("CT.FAM.L2.WRITE","CT.UNIT.L2","按虚构个人资料完成限定键盘文字信息表达","姓名、年龄、日期字段明确；不评开放写作及手写"),
        (3,"READING"):("CT.FAM.L3.READ","CT.UNIT.L3","根据两项文字条件识别人物并给出文本依据","有唯一匹配人物及可定位的两项条件"),
        (4,"GRAMMAR"):("CT.FAM.L4.GRAMMAR","CT.UNIT.L4","明确比较维度，用不如表达低于关系，区分相等","有明确可比较维度及数值或关系，非总体评价"),
        (5,"READING"):("CT.FAM.L5.READ","CT.UNIT.L5","从书面事务通知提取必要信息和下一步，区分登记与办结","虚构通知，明确条件、待确认状态，不作政策指导"),
        (6,"GRAMMAR"):("CT.FAM.L6.GRAMMAR","CT.UNIT.L6","用到……为止表达终点，不从日期推出精确时刻","明确起止范围；限定通知句式，不作真实政策判断")}
    prior={r["id"]:r for r in load(base/"coverage/internal-coverage-r2.json")["cells"]}
    rows=[]
    for level in range(1,7):
      for cat,c in cats.items():
        oldrow=prior[f"L{level}:{c}"]
        row=dict(id=f"L{level}:{cat}",level=level,category=cat,previous_coverage=oldrow["coverage_status"],previous_cover_ref=oldrow["coverage_ref"],qualification="NONE",rights="HOLD",learner_effect="NOT_TESTED")
        if level==1 and c=="writing":
            assert oldrow["coverage_status"]=="SOURCE_GAP"
            row.update(status="SOURCE_GAP",reason=oldrow["reason"],selected=False,goal_refs=[],source_refs=[],method_ref=None,case_ref=None,family_id=None,unit_id=None)
            rows.append(row);continue
        sid=f"TK.TK{'03' if c in ('characters','grammar') else '04'}.L{level}.{c}.P"
        case=next(r for r in rs.values() if r["stable_id"]==sid)
        method=rs[key(case["method_ref"])]
        assert case["material_availability"]=="AVAILABLE" and case["status"]=="CANDIDATE" and case["qualification"]=="SCOPED_RESEARCH_CANDIDATE"
        assert case["modality"] in ("TEXT","KEYBOARD") and method["goal_refs"]==case["goal_refs"]
        assert ref(case) in method["positive_case_refs"] and method["status"]=="CANDIDATE" and method["qualification"]=="SCOPED_RESEARCH_CANDIDATE"
        assert all(idx[key(g)]["status"]=="CANDIDATE" for g in case["goal_refs"])
        nav=None
        for p in case["material_refs"]:
            j=source(p)
            if "unified-navigation" in p["path"]:nav=j;navref=p
        assert nav is not None and int(nav["level"])==level
        goal=case["goal_refs"][0];g=goal["stable_id"]
        if c in ("characters","grammar"):
            assert any(x["id"]==g and x["kind"]==goal["kind"] for x in nav["refs"])
        else:
            assert nav["task_member_id"]==g and nav["modality"]==("READ" if c=="reading" else "WRITE")
            assert input_ids[("ability_fixture",nav["fixture_id"])]["disposition"]=="ADAPT"
        es=[]
        for er in case["evidence_refs"]:
            e=rs[key(er)];source(e["source_ref"])
            es.append(dict(evidence_ref=er,source_ref=e["source_ref"],summary=e["claim_summary"],limit=e["outcome_limit"],reading_scope=e["reading_scope"]))
        for p in method["provenance_refs"]:source(p)
        choice=selected.get((level,cat))
        row.update(status="SELECTED" if choice else "ELIGIBLE_DEFERRED",selected=bool(choice),reason="固定核心目标" if choice and level<=3 else "高频代表性上级延伸；实际来源与方法已核" if choice else "有界本版优先代表目标；非缺源或已交付",goal_refs=case["goal_refs"],case_ref=ref(case),method_ref=ref(method),case_locator=locations[key(case)],method_locator=locations[key(method)],source_refs=case["material_refs"],source_navigation=navref,source_navigation_sha256=sha(json.dumps(nav,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()),research=es,conditions=method["conditions"],contraindications=method["contraindications"],limitations=case["limitations"],family_id=choice[0] if choice else None,unit_id=choice[1] if choice else None,objective=choice[2] if choice else "；".join(case["expected_observation"]),scope_boundary=choice[3] if choice else "候选设计不授实际教学或评分资格")
        rows.append(row)
    assert len(rows)==24 and len({r["id"] for r in rows})==24
    assert sum(r["selected"] for r in rows)==7
    assert {r["id"] for r in rows if r["selected"]}=={f"L{l}:{c}" for l,c in selected}
    handoff=load(base/"release/residual-handoff-r2.json")
    relevant=[x for x in handoff["legacy_obligations"] if x["id"] in ("H01","H05")]
    assert len(relevant)==2 and all(x["status"]=="OPEN" for x in relevant)
    source_ledger=repo/"docs/implementation/v0.1.1/full-source/r5-b048/current-source-ledger.jsonl"
    sources=[json.loads(x) for x in source_ledger.read_bytes().splitlines()]
    assert len(sources)==1587
    h01=[x for x in sources if x.get("evidence_state")=="DETAILED_RECEIPT_RECONCILIATION_REQUIRED"]
    handoff_info={"legacy":relevant,"source_ledger":{"path":str(source_ledger.relative_to(repo)),"sha256":sha(source_ledger.read_bytes()),"rows":len(sources),"detailed_receipt_required":len(h01),"ct01_related":sum("0.1.3"==x.get("planned_owner_version") for x in sources)},"current_intake":"actual frozen extracted source and research claims re-resolved; no new full PDF read or evidence promotion","remaining":"H01/H05 retain OPEN and original owner; H02–H04 unchanged; no official/learner/rights qualification"}
    out.mkdir(parents=True,exist_ok=True)
    dump(out/"coverage-scope.json",{"version":"0.1.3-curriculum-r1","status":"CANDIDATE_SCOPE_AWAITING_INDEPENDENT_ACCEPTANCE","rows":rows,"fixed_denominator":24,"counts":dict(collections.Counter(x["status"] for x in rows)),"selected_core":4,"selected_extensions":3,"units":6,"families":7,"minimum_tasks":21,"prior_coverage":"48+8 unchanged","intake_sha256":ledger["ledger_sha256"],"restore_receipt_sha256":sha((intake/"restore-receipt.json").read_bytes()),"source_pins":[{"commit":k[0],"path":k[1],"sha256":v} for k,v in sorted(pinset.items())],"verified_unique_source_locators":len(checked),"handoff":handoff_info})
    print("SCOPE_PASS",len(rows),collections.Counter(x["status"] for x in rows),"source_pins",len(pinset),"locators",len(checked),"H01",len(h01))
if __name__=="__main__":main(*(pathlib.Path(x) for x in sys.argv[1:]))
