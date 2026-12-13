#!/usr/bin/env python3
"""TK03: Build human-readable teaching candidates using the accepted contract and actual frozen registry.
Usage: build_form.py canonical repo_root output_dir
"""
import json,sys,pathlib,sqlite3,collections
P=pathlib.Path
ROOT="docs/implementation/v0.1.2/teaching-knowledge-r1/"
BASE="b0b7b7e4ad36bddcf9ecbdf485513c7969b4ecf7"
DESIGN="a8e354a31e38a69e897e18c4498a7b4991c9e9bb"
CATS=("vocabulary","characters","grammar")
def main():
 canonical,repo,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 sys.path.insert(0,str(repo/ROOT/"validation"));import teaching_contract as tc
 sys.path.insert(0,str(canonical));from tools.knowledge_import import importer as imp
 def read(rel):return json.loads((repo/rel).read_bytes())
 def write(name,v):(out/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf8")
 def auxref(commit,path,pointer,id):return dict(commit=commit,path=path,sha256=tc.digest((repo/path).read_bytes()),json_pointer=pointer,expected_id=id)
 def trim(r):return {k:r[k] for k in ("commit","path","sha256","json_pointer","expected_id")}
 cat=json.loads((canonical/"import-catalog.json").read_bytes());imp.DB01=canonical/cat["schema_dir"];imp.IF01=canonical/cat["interface"]
 pins={(p["package_id"],p["version"]):imp.ManifestPin(p["path"],p["sha256"]) for p in cat["catalog"]}
 im=imp.Importer(canonical,mode="research",catalog=pins);im.run(tuple(cat["target"]));conns=list(im.connections.values());before=[c.total_changes for c in conns]
 assert len(conns)==19
 registry=tc.Registry(im.connections,tc.digest((canonical/"import-catalog.json").read_bytes()))
 matrix=read(ROOT+"research/coverage-input-matrix.json");intake=read(ROOT+"research/evidence-intake.json");design=read(ROOT+"content/form/design-input.json")
 source_map={c["id"]:trim(c["ref"]) for c in intake["inherited_claim_dispositions"]}
 for i,s in enumerate(intake["new_sources"]):
  for j,c in enumerate(s["claims"]):source_map[c["id"]]=auxref(BASE,ROOT+"research/evidence-intake.json",f"/new_sources/{i}/claims/{j}",c["id"])
 roots={BASE:repo,DESIGN:repo}
 for x in source_map.values():roots[x["commit"]]=repo
 rows={x["id"]:x for x in matrix["cells"] if x["category"] in CATS};assert len(rows)==18
 for r in rows.values():
  for v in r["representative_goal_refs"]:roots[v["commit"]]=repo
 aux=tc.Aux(roots)
 owner="TK03";records=[];evidence={};runs=[];ledger=[];names=set()
 def common(id,kind,refs,limitations,qual="SCOPED_RESEARCH_CANDIDATE",layer="HSK_PEDAGOGY"):
  return dict(stable_id="TK.TK03."+id,kind=kind,schema_version=tc.SCHEMA,package_id=tc.PACKAGE,version=tc.VERSION,owner=owner,status="CANDIDATE",qualification=qual,rights="HOLD",layer=layer,provenance_refs=refs,limitations=limitations)
 def make_evidence(id):
  if id in evidence:return tc.own(evidence[id])
  ar=source_map[id];s=aux.get(ar)
  summary=s.get("claim",s.get("summary"));boundary=s["boundary"];assert summary
  if id=="R5.045.VOCAB.01":population="73名中级学习者（63正式、10先导）";method="16词线上比较、即时及三日延时测；继承文章报告，未复算"
  elif id.startswith("TK01.CHAR"):population="二语汉字研究综述，非本项目样本";method="限定章节综述/研究问题"
  else:population="原文章限定对象；非本项目学习者";method="限定章节教学建议，非本项目对照实验"
  loc=s.get("locator") or ("PDF页 "+",".join(map(str,s["pages"])))
  ev={**common("E."+id,"Evidence",[ar],[boundary],"NONE","LANGUAGE_PEDAGOGY"),"source_id":id,"source_ref":ar,"evidence_kind":"STUDY_REPORT","reading_scope":loc,"claim_summary":summary,"applicability":"作为限定教学设计依据，按实际目标和语境检验；不推出跨级效果。","population":population,"method":method,"outcome_limit":boundary,"conflicting_evidence_refs":[]}
  evidence[id]=ev;records.append(ev);return tc.own(ev)
 try:
  for idx,d in enumerate(design["cases"]):
   l,c=d["level"],d["category"];cell=f"L{l}:{c}";assert cell in rows and cell not in names;names.add(cell);source=rows[cell]
   # Resolve by explicit navigation identity/kind + actual frozen registry. Never join on surface text.
   candidates=[]
   for pointer in source["representative_goal_refs"]:
    ar=trim(pointer);v=aux.get(ar)
    for rr in v.get("refs",[]):
     if rr["id"]==d["canonical_id"]:
      expected={"vocabulary":"Sense","characters":"HanCharacter","grammar":"Construction"}[c];assert rr["kind"]==expected
      g=dict(package_id=cat["target"][0],version=cat["target"][1],kind=rr["kind"],owner=rr["id"].split(".")[0],stable_id=rr["id"])
      candidates.append((ar,g,v))
   assert len(candidates)==1,(cell,candidates)
   ar,g,nav=candidates[0];assert registry.get(g)=="CANDIDATE",(cell,g)
   assert nav["raw"].get("form",d["target"])==d["target"],(cell,nav)
   dr=auxref(DESIGN,ROOT+"content/form/design-input.json",f"/cases/{idx}",d["id"]);assert aux.get(dr)==d
   ids=source["research_candidate_refs"];er=[make_evidence(x) for x in ids]
   prov=[ar,dr];limit=[d["scope"],"仅项目原创练习设计，未进行真实学习效果或独立专业核定。","HSK级别来自冻结大纲成员；不扩大到全部义项、笔顺、发音或官方评分。"]+source["gaps"]
   if l>=4:limit+=["上级教材缺口继承；此条仅有实际考纲目标，非教材全课覆盖。"]
   token=f"L{l}.{c}";mode={"vocabulary":"UNDERSTAND","characters":"RECOGNIZE","grammar":"PRODUCE"}[c]
   conditions=[{"field":"goal_mode","op":"EQ","value":mode}]
   contra=[{"field":"support_allowed","op":"EQ","value":True}]
   m={**common(token+".M","Method",prov,limit),"category":c,"goal_refs":[g],"general_goal_id":"GENERAL:"+c,"levels":[l],"audience":["ADULT"],"prerequisites":[],"conditions":conditions,"contraindications":contra,"steps":[{"action":d["method"],"material":d["support"]},{"action":"撤去原提示，使用新情境独立完成并记录观察项。","material":d["independent"]}],"support_steps":[{"action":"按目标提供对比例与必要提示，不作独立成绩。","material":d["support"]}],"independent_transfer":d["independent"],"observation_criteria":[d["observation"]],"positive_case_refs":[],"negative_case_refs":[],"stop_criteria":[d["negative"],"若材料缺失、目标不符、仍有提示或关键条件未知，停止独立推荐。"],"evidence_refs":er}
   p={**common(token+".P","ApplicationCase",prov,limit),"method_ref":tc.own(m),"category":c,"level":l,"goal_refs":[g],"case_type":"POSITIVE","conditions":[],"material_refs":[dr,ar],"material_availability":"AVAILABLE","modality":"TEXT","support_task":d["support"],"independent_task":d["independent"],"expected_observation":[d["observation"]],"contraindication":d["negative"],"observation_rubric":[d["observation"],"区分提示与独立作答，不自动授分。"],"evidence_refs":er,"origin":"DESIGN_NOT_EFFECT","learner_effect":"NOT_TESTED"}
   n={**common(token+".N","ApplicationCase",prov,limit),"method_ref":tc.own(m),"category":c,"level":l,"goal_refs":[g],"case_type":"NEGATIVE","conditions":contra,"material_refs":[dr,ar],"material_availability":"AVAILABLE","modality":"TEXT","support_task":d["negative"],"independent_task":"撤除提示或补足条件后才另行使用新任务；不得将该反例计入独立观察。","expected_observation":["识别反例的适用边界："+d["scope"]],"contraindication":d["negative"],"observation_rubric":["反例不作独立迁移或官方分数。"],"evidence_refs":er,"origin":"DESIGN_NOT_EFFECT","learner_effect":"NOT_TESTED"}
   m["positive_case_refs"]=[tc.own(p)];m["negative_case_refs"]=[tc.own(n)]
   row={**common(token+".C","CoverRow",prov,limit,"NONE"),"category":c,"level":l,"goal_refs":[g],"input_status":source["input_status"],"required_journeys":[source["required_journey"]],"case_refs":[tc.own(p),tc.own(n)],"evidence_refs":er,"coverage_status":"PARTIAL","reason":"真实目标已解析、正反设计；待独立专业及TK06实际消费者收据，非DEMONSTRATED。","consumer_receipt":None,"independent_semantic_judgment":"NOT_RUN","release_authority":"NONE"}
   records.extend([m,p,n,row]);runs.append((cell,g,m,p,mode));ledger.append({"id":cell,"level":l,"category":c,"canonical_goal":g,"nav_ref":ar,"method":tc.own(m),"positive":tc.own(p),"negative":tc.own(n),"coverage_row":tc.own(row),"coverage_status":"PARTIAL","independent_semantic_judgment":"NOT_RUN","gaps":source["gaps"]})
  assert names==set(rows)
  sc=tc.Sidecar(records,registry,aux)
  checks=[]
  for cell,g,m,p,mode in runs:
   level=m["levels"][0];category=m["category"];ctx={"goal_mode":mode,"material":"TEXT","support_allowed":False,"audience":"ADULT"}
   queries=[("positive",ctx,"MATCHED_CANDIDATE"),("negative",{**ctx,"support_allowed":True},"NOT_APPLICABLE"),("missing",{k:v for k,v in ctx.items() if k!="goal_mode"},"HOLD_MISSING_CONTEXT"),("wrong_mode",{**ctx,"goal_mode":"INTERACT"},"NOT_APPLICABLE")]
   for label,context,expected in queries:
    a=sc.lookup(g,category,level,context);assert a["status"]==expected,(cell,label,a["status"])
    if label=="positive":assert len(a["matches"])==1 and tc.own(a["matches"][0]["method"])==tc.own(m) and [tc.own(x) for x in a["matches"][0]["cases"]]==[tc.own(p)]
    else:assert not a["matches"]
    checks.append({"cell":cell,"journey":label,"goal":g,"context":context,"status":a["status"],"result_sha256":tc.payload_hash(a)})
  assert len(checks)==72
  for c in conns:assert c.execute("pragma query_only").fetchone()==(1,) and c.execute("pragma integrity_check").fetchone()==("ok",) and not c.execute("pragma foreign_key_check").fetchall()
  assert [c.total_changes for c in conns]==before
 finally:im.close()
 for c in conns:
  try:c.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("connection remained open")
 assert not im.connections
 records.sort(key=tc.key);(out/"form-records.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records),encoding="utf8")
 write("coverage-input.json",{"status":"PARTIAL_CANDIDATE_NOT_DEMONSTRATED","fixed_cells":18,"cells":ledger,"general_method_rows":[{"id":"GENERAL:"+c,"category":c,"status":"PARTIAL","method_refs":[r["method"] for r in ledger if r["category"]==c],"reason":"实际HSK目标的候选应用，尚未独立跨级/跨语言核定；不计已展示。"} for c in CATS],"actual_demonstrated":0})
 write("validation-receipt.json",{"status":"PASS_TK03_ACTUAL_REGISTRY_AND_QUERY","records":len(records),"kinds":dict(collections.Counter(r["kind"] for r in records)),"fixed_cells":18,"partial_cells":18,"actual_demonstrated":0,"checks":checks,"actual_registry_connections":19,"connections_closed":19,"canonical_mutations":0,"canonical_catalog_sha256":registry.input_pin_sha256,"design_commit":DESIGN,"accepted_contract_base":BASE,"rights":"HOLD","learner_effect":"NOT_TESTED","independent_semantic_judgment":"NOT_RUN","limits":["actual positive/negative query contract, not independent professional or learner outcome evidence","recognition only for character goals, no handwriting or acoustic qualification","TK06 owns actual coverage witness; source gaps preserved"]})
 print(json.dumps({"status":"PASS_TK03_ACTUAL_REGISTRY_AND_QUERY","records":len(records),"kinds":dict(collections.Counter(r["kind"] for r in records)),"cells":18,"query_checks":72,"connections_closed":19,"canonical_mutations":0,"actual_demonstrated":0},ensure_ascii=False))
if __name__=="__main__":main()
