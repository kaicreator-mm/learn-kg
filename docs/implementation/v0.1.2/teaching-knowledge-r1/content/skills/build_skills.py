#!/usr/bin/env python3
"""TK04: source-bound skill candidates, actual frozen registry and selected media checks.
Usage: build_skills.py canonical repo_root output_dir
"""
import collections,json,pathlib,sqlite3,sys
P=pathlib.Path
ROOT="docs/implementation/v0.1.2/teaching-knowledge-r1/"
BASE="b0b7b7e4ad36bddcf9ecbdf485513c7969b4ecf7"
MEDIA="e64114e5584e125bb623ac486be9bd40a68972c0"
DESIGN="6d2085823fea51a4a9059f2de2f4980d2e86f5b4"
CATS=("listening","speaking","reading","writing","communicative_task")
MODES={"listening":"UNDERSTAND","speaking":"PRODUCE","reading":"UNDERSTAND","writing":"PRODUCE","communicative_task":"INTERACT"}
MATERIAL={"ACTUAL_AUDIO_REQUIRED":"ACTUAL_AUDIO","LIVE_SPEECH_REQUIRED":"LIVE_SPEECH","KEYBOARD":"KEYBOARD","TEXT":"TEXT"}
def main():
 canonical,repo,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 sys.path.insert(0,str(repo/ROOT/"validation"));import teaching_contract as tc
 sys.path.insert(0,str(canonical));from tools.knowledge_import import importer as imp
 def read(rel):return json.loads((repo/rel).read_bytes())
 def write(name,v):(out/name).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
 def auxref(commit,path,pointer,id):return dict(commit=commit,path=path,sha256=tc.digest((repo/path).read_bytes()),json_pointer=pointer,expected_id=id)
 def trim(r):return {k:r[k] for k in ("commit","path","sha256","json_pointer","expected_id")}
 cat=json.loads((canonical/"import-catalog.json").read_bytes());imp.DB01=canonical/cat["schema_dir"];imp.IF01=canonical/cat["interface"]
 pins={(p["package_id"],p["version"]):imp.ManifestPin(p["path"],p["sha256"]) for p in cat["catalog"]}
 im=imp.Importer(canonical,mode="research",catalog=pins);im.run(tuple(cat["target"]));conns=list(im.connections.values());before=[c.total_changes for c in conns];assert len(conns)==19
 registry=tc.Registry(im.connections,tc.digest((canonical/"import-catalog.json").read_bytes()))
 matrix=read(ROOT+"research/coverage-input-matrix.json");intake=read(ROOT+"research/evidence-intake.json");design=read(ROOT+"content/skills/design-input.json");media=read(ROOT+"content/skills/media-receipt.json")
 fixtures=json.loads((canonical.parent/"learning/fixtures.json").read_bytes())
 members={}
 target_path=canonical/next(p["path"] for p in cat["catalog"] if [p["package_id"],p["version"]]==cat["target"])
 for f in target_path.parent.glob("*.jsonl"):
  for line in f.open():
   v=json.loads(line)
   if v.get("kind")=="SourceMembership":members[v["stable_id"]]=v
 source_map={c["id"]:trim(c["ref"]) for c in intake["inherited_claim_dispositions"]}
 for i,s in enumerate(intake["new_sources"]):
  for j,c in enumerate(s["claims"]):source_map[c["id"]]=auxref(BASE,ROOT+"research/evidence-intake.json",f"/new_sources/{i}/claims/{j}",c["id"])
 roots={BASE:repo,DESIGN:repo,MEDIA:repo}
 for x in source_map.values():roots[x["commit"]]=repo
 rows={x["id"]:(i,x) for i,x in enumerate(matrix["cells"]) if x["category"] in CATS};assert len(rows)==30
 for _,r in rows.values():
  for v in r["representative_goal_refs"]:roots[v["commit"]]=repo
 aux=tc.Aux(roots);records=[];evidence={};runs=[];ledger=[];names=set()
 def common(id,kind,refs,limits,qual="SCOPED_RESEARCH_CANDIDATE",status="CANDIDATE",layer="HSK_PEDAGOGY"):
  return dict(stable_id="TK.TK04."+id,kind=kind,schema_version=tc.SCHEMA,package_id=tc.PACKAGE,version=tc.VERSION,owner="TK04",status=status,qualification=qual,rights="HOLD",layer=layer,provenance_refs=refs,limitations=limits)
 def make_evidence(id):
  if id in evidence:return tc.own(evidence[id])
  ar=source_map[id];s=aux.get(ar);summary=s.get("claim",s.get("summary"));boundary=s["boundary"];assert summary
  if id=="TK01.TASK.01":
   summary="作者提出任务分解课堂模式：任务要素、任务框架、真实任务。任务要素包含语言形式、功能与语用；分解训练与完整交际表现分开观察。"
   boundary+=" TK01独立P2：保留作者术语，不把任务单位窄化为语言形式。"
  if id.startswith("TK01.READ"):population="青少年非母语阅读框架；不直接映射成人HSK或等级";method="限定章节研究框架与文献综合"
  elif id.startswith("TK01.TASK"):population="所读文章及引用研究的限定对象；非本项目学习者";method="作者提出任务设计模式、回顾研究；不推导统一准备时间"
  elif id=="R5.046.WRITE.01":population="248名留学生历史HSK5成绩及标准自评";method="历史成绩与自评相关；原始数据未复算"
  elif id=="R5.046.WRITE.02":population="同一历史写作研究样本";method="双因子模型适配度报告，保留不利拟合及正文矛盾，不以相关作分数转换"
  elif id=="R5.045.LISTEN.01":population="32套历史四级听力题文本，旧大纲";method="文本清洗、词向量、聚类；不是声学验证"
  else:population="原研究限定对象；非本项目学习者";method="限定章节教学建议；非本项目效果实验"
  loc=s.get("locator") or ("PDF页 "+",".join(map(str,s["pages"])))
  ev={**common("E."+id,"Evidence",[ar],[boundary],"NONE",layer="LANGUAGE_PEDAGOGY"),"source_id":id,"source_ref":ar,"evidence_kind":"STUDY_REPORT","reading_scope":loc,"claim_summary":summary,"applicability":"仅作具体教学设计依据，依实际任务条件核定；不推出跨级效果、官方等级或分数。","population":population,"method":method,"outcome_limit":boundary,"conflicting_evidence_refs":[]}
  evidence[id]=ev;records.append(ev);return tc.own(ev)
 media_ar=auxref(MEDIA,ROOT+"content/skills/media-receipt.json","","TK04.MEDIA.L3C10")
 assert aux.get(media_ar)==media and media["status"]=="ACTUAL_AUDIO_DECODED_BOUNDED"
 assert media["source_sha256"]=="baf9aa83ed6a623b664b83e1d3bb1d0637dca9249ac27154a53924678e47f20d"
 windows=media["windows"];assert [w["role"] for w in windows]==["SUPPORT","INDEPENDENT"] and all(w["decoded_samples"]>0 and w["historical_verdict"]=="ACCEPT" for w in windows)
 assert windows[0]["window_seconds"][1]<windows[1]["window_seconds"][0] and windows[0]["pcm_sha256"]!=windows[1]["pcm_sha256"]
 media_refs=[media_ar]+[auxref(MEDIA,ROOT+"content/skills/media-receipt.json",f"/windows/{i}",w["id"]) for i,w in enumerate(windows)]
 ev_media={**common("E.MEDIA.L3C10","Evidence",media_refs,media["limits"],"NONE",layer="SUBJECT_REF"),"source_id":media["id"],"source_ref":media_ar,"evidence_kind":"SOURCE_FACT","reading_scope":"实际原MP3 SHA与两个边界已核定片段实际解码；历史R4 L3语义裁决继承。","claim_summary":"支架与独立听力使用不同原音频片段，均已有历史语义一致性处置；当前重新验证字节与实际解码。","applicability":"仅限L3介绍个人情况的所选人物学习行为信息理解；不得扩展到全册、听力水平或官方评分。","population":"非学习者实验","method":"ffprobe及ffmpeg实际解码；历史独立语义核对","outcome_limit":"无新鲜人工听审、无学习者表现；音频本体留在受限Drive。","conflicting_evidence_refs":[]}
 records.append(ev_media)
 try:
  for idx,d in enumerate(design["cases"]):
   l,c=d["level"],d["category"];cell=f"L{l}:{c}";assert cell in rows and cell not in names;names.add(cell);_,source=rows[cell]
   assert source["input_status"]=="SOURCE_IDENTIFIED_LIMITED" and source["representative_goal_refs"]
   ar=trim(source["representative_goal_refs"][0]);nav=aux.get(ar);member=nav["task_member_id"];memb=members[member]
   g=dict(package_id=cat["target"][0],version=cat["target"][1],kind="SourceMembership",owner=memb["owner"],stable_id=member)
   assert registry.get(g)=="CANDIDATE"
   fields={v["name"]:v["value"] for v in memb["raw_fields"]};assert int(fields["level"])==l and (fields["task_title"].split("、",1)[1] if fields["task_title"].startswith("一、") else fields["task_title"])==d["task_title"],(cell,fields)
   if c!="communicative_task":
    fx=fixtures[nav["fixture_id"]];assert fx["fixture_id"]==nav["fixture_id"] and fx["task_member_id"]==member and fx["level"]==l and fx["descriptor_sha256"]==nav["descriptor_sha256"]
    assert fx["modality"]=={"listening":"LISTEN","speaking":"SPEAK","reading":"READ","writing":"WRITE"}[c]
    fixture_id=fx["fixture_id"];descriptor_sha=fx["descriptor_sha256"]
   else:
    assert all(fixtures[f]["task_member_id"]==member for f in nav["fixture_ids"]);fixture_id=None;descriptor_sha=None
   dr=auxref(DESIGN,ROOT+"content/skills/design-input.json",f"/cases/{idx}",d["id"]);assert aux.get(dr)==d
   er=[make_evidence(x) for x in source["research_candidate_refs"]]
   is_audio=c=="listening" and l==3
   if is_audio:er.append(tc.own(ev_media))
   mat=[dr,ar]+(media_refs if is_audio else [])
   prov=[ar,dr]+(media_refs if is_audio else [])
   held=d["availability"]!="AVAILABLE";status="HOLD" if held else "CANDIDATE";qual="NONE" if held else "SCOPED_RESEARCH_CANDIDATE"
   limit=[memb["negative_boundary"],d["negative"],"任务主题绑定实际大纲成员和技能描述；为原创训练设计，单格不代表整级或真实考试；非正式评分或学习者效果。"]+source["gaps"]
   if c in ("speaking","communicative_task"):limit+=["角色卡可执行；必须有真实现场搭档和实际语音，当前仅实际查询，未实施真人作答。"]
   if c=="writing":limit+=["键盘独立文本产出观察，不推断手写或笔顺。写作相关研究保留旧体系、自评及不利拟合边界。"]
   if is_audio:limit+=["实际媒体只读、两片段分离；继承历史语义处置，不声称新人工听审或学习者作答。"]
   if held:limit+=["实际音频未落实；不将脚本或存在音频目录计为可执行音频。"]
   if c=="communicative_task":limit+=["按作者术语任务要素、任务框架、真实任务；包含功能/语用/语言形式；不是硬先修顺序。"]
   token=f"L{l}.{c}";mode=MODES[c];conditions=[{"field":"goal_mode","op":"EQ","value":mode}];contra=[{"field":"support_allowed","op":"EQ","value":True}]
   m={**common(token+".M","Method",prov,limit,qual,status),"category":c,"goal_refs":[g],"general_goal_id":"GENERAL:"+c,"levels":[l],"audience":["ADULT"],"prerequisites":[],"conditions":conditions,"contraindications":contra,"steps":[{"action":"按该技能目标提供支架材料；单独记录提示阶段。","material":d["support"]},{"action":"撤除原提示，用不同信息完成独立任务；材料/语音缺失时停止。","material":d["independent"]}],"support_steps":[{"action":"展示示例、空栏或角色框架，不提供独立答案。","material":d["support"]}],"independent_transfer":d["independent"],"observation_criteria":[d["observation"]],"positive_case_refs":[],"negative_case_refs":[],"stop_criteria":[d["negative"],"材料缺失或关键上下文未知时停止。"],"evidence_refs":er}
   p={**common(token+".P","ApplicationCase",prov,limit,qual,status),"method_ref":tc.own(m),"category":c,"level":l,"goal_refs":[g],"case_type":"POSITIVE","conditions":[],"material_refs":mat,"material_availability":d["availability"],"modality":d["modality"],"support_task":d["support"],"independent_task":d["independent"],"expected_observation":[d["observation"]],"contraindication":d["negative"],"observation_rubric":[d["observation"],"不自动授分；有支架与独立观察分别记录。"],"evidence_refs":er,"origin":"SOURCE_BOUND_DESIGN" if is_audio else "DESIGN_NOT_EFFECT","learner_effect":"NOT_TESTED"}
   n={**common(token+".N","ApplicationCase",prov,limit,qual,status),"method_ref":tc.own(m),"category":c,"level":l,"goal_refs":[g],"case_type":"NEGATIVE","conditions":contra,"material_refs":mat,"material_availability":d["availability"],"modality":d["modality"],"support_task":d["negative"],"independent_task":"停止独立认定；补足真实材料或撤去答案提示后另用不同任务。","expected_observation":["明确不适用边界："+d["negative"]],"contraindication":d["negative"],"observation_rubric":["不得计为独立表现或官方评分。"],"evidence_refs":er,"origin":"DESIGN_NOT_EFFECT","learner_effect":"NOT_TESTED"}
   m["positive_case_refs"]=[tc.own(p)];m["negative_case_refs"]=[tc.own(n)]
   cov="HOLD" if held else "PARTIAL"
   row={**common(token+".C","CoverRow",prov,limit,"NONE",status),"category":c,"level":l,"goal_refs":[g],"input_status":source["input_status"],"required_journeys":[source["required_journey"]],"case_refs":[tc.own(p),tc.own(n)],"evidence_refs":er,"coverage_status":cov,"reason":"实际媒体未落实，禁止推荐；保留脚本设计。" if held else "真实目标及正反设计；待专业独立复核与TK06实际消费见证。","consumer_receipt":None,"independent_semantic_judgment":"NOT_RUN","release_authority":"NONE"}
   records.extend([m,p,n,row]);runs.append((cell,g,m,p,mode,held,d["modality"]))
   ledger.append({"id":cell,"level":l,"category":c,"canonical_goal":g,"nav_ref":ar,"fixture_id":fixture_id,"descriptor_sha256":descriptor_sha,"method":tc.own(m),"positive":tc.own(p),"negative":tc.own(n),"coverage_row":tc.own(row),"coverage_status":cov,"material_availability":d["availability"],"actual_audio_ref":media_ar if is_audio else None,"live_speech_required":d["modality"]=="LIVE_SPEECH_REQUIRED","independent_semantic_judgment":"NOT_RUN","gaps":source["gaps"]})
  gap="L1:writing";i,source=rows[gap];assert source["input_status"]=="SOURCE_GAP" and not source["representative_goal_refs"] and gap not in names
  ar=auxref(BASE,ROOT+"research/coverage-input-matrix.json",f"/cells/{i}",gap);er=[make_evidence(x) for x in source["research_candidate_refs"]]
  row={**common("L1.writing.C","CoverRow",[ar],["所选冻结导航缺独立写作描述；不等于HSK1没有写作要求。"]+source["gaps"],"NONE","HOLD"),"category":"writing","level":1,"goal_refs":[],"input_status":"SOURCE_GAP","required_journeys":[source["required_journey"]],"case_refs":[],"evidence_refs":er,"coverage_status":"SOURCE_GAP","reason":"没有实际独立写作目标，不擅造映射。","consumer_receipt":None,"independent_semantic_judgment":"NOT_RUN","release_authority":"NONE"}
  records.append(row);names.add(gap);ledger.append({"id":gap,"level":1,"category":"writing","canonical_goal":None,"coverage_row":tc.own(row),"coverage_status":"SOURCE_GAP","gaps":source["gaps"]})
  assert names==set(rows) and len(runs)==29
  sc=tc.Sidecar(records,registry,aux)
  checks=[]
  for cell,g,m,p,mode,held,modality in runs:
   level=m["levels"][0];category=m["category"];ctx={"goal_mode":mode,"material":MATERIAL[modality],"support_allowed":False,"audience":"ADULT"}
   proxy="TEXT_PROXY" if modality!="TEXT" else "KEYBOARD"
   variants=[("positive",ctx,"MATCHED_CANDIDATE"),("negative",{**ctx,"support_allowed":True},"NOT_APPLICABLE"),("missing",{k:v for k,v in ctx.items() if k!="goal_mode"},"HOLD_MISSING_CONTEXT"),("wrong_modality",{**ctx,"material":proxy},"NOT_APPLICABLE")]
   for label,context,expected in variants:
    expected="HOLD" if held else expected
    a=sc.lookup(g,category,level,context);assert a["status"]==expected,(cell,label,a["status"],expected)
    if expected=="MATCHED_CANDIDATE":assert len(a["matches"])==1 and tc.own(a["matches"][0]["method"])==tc.own(m) and [tc.own(x) for x in a["matches"][0]["cases"]]==[tc.own(p)]
    else:assert not a["matches"]
    checks.append({"cell":cell,"journey":label,"goal":g,"context":context,"status":a["status"],"result_sha256":tc.payload_hash(a)})
  assert len(checks)==116
  # Missing descriptor must not be filled by generic membership.
  g=next(x[1] for x in runs if x[0]=="L1:reading");ctx={"goal_mode":"PRODUCE","material":"KEYBOARD","support_allowed":False,"audience":"ADULT"}
  gap_result=sc.lookup(g,"writing",1,ctx);assert gap_result["status"]=="NO_MATCH" and not gap_result["matches"]
  checks.append({"cell":gap,"journey":"missing_descriptor","goal":g,"context":ctx,"status":gap_result["status"],"result_sha256":tc.payload_hash(gap_result)})
  assert sum(x["status"]=="MATCHED_CANDIDATE" for x in checks)==24
  # P1: actual target and explicit material unavailability must fail closed.
  import copy
  selected=next(x for x in runs if x[0]=="L3:communicative_task")
  _,g,m,p,mode,_,_=selected
  ctx={"goal_mode":mode,"material":"LIVE_SPEECH","support_allowed":False,"audience":"ADULT"}
  rs=copy.deepcopy(records)
  target=next(x for x in rs if tc.key(x)==tc.key(p))
  target["material_availability"]="MISSING"
  result=tc.Sidecar(rs,registry,aux).lookup(g,"communicative_task",3,ctx)
  assert result["status"]=="HOLD" and not result["matches"]
  p1_missing={"cell":"L3:communicative_task","goal":g,"context":ctx,"status":result["status"],"result_sha256":tc.payload_hash(result),"mutation":"test-only positive material availability MISSING"}

  for c in conns:assert c.execute("pragma query_only").fetchone()==(1,) and c.execute("pragma integrity_check").fetchone()==("ok",) and not c.execute("pragma foreign_key_check").fetchall()
  assert [c.total_changes for c in conns]==before
 finally:im.close()
 for c in conns:
  try:c.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("connection remained open")
 assert not im.connections
 records.sort(key=tc.key);(out/"skills-records.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records),encoding="utf8")
 ledger.sort(key=lambda r:(r["level"],r["category"]))
 write("coverage-input.json",{"status":"PARTIAL_CANDIDATE_NOT_DEMONSTRATED","fixed_cells":30,"cells":ledger,"general_method_rows":[{"id":"GENERAL:"+c,"category":c,"status":"PARTIAL","method_refs":[r["method"] for r in ledger if r["category"]==c and r["coverage_status"]=="PARTIAL"],"reason":"代表任务设计、独立专业及真实消费见证待定；不推断跨级学习效果。"} for c in CATS],"actual_demonstrated":0})
 receipt={"status":"PASS_TK04_ACTUAL_REGISTRY_AND_QUERY","records":len(records),"kinds":dict(collections.Counter(r["kind"] for r in records)),"fixed_cells":30,"cell_dispositions":dict(collections.Counter(x["coverage_status"] for x in ledger)),"actual_demonstrated":0,"checks":checks,"p1_missing_material_check":p1_missing,"actual_registry_connections":19,"connections_closed":19,"canonical_mutations":0,"canonical_catalog_sha256":registry.input_pin_sha256,"design_commit":DESIGN,"media_commit":MEDIA,"accepted_contract_base":BASE,"rights":"HOLD","learner_effect":"NOT_TESTED","independent_semantic_judgment":"NOT_RUN","limits":["L3 actual audio decoded in separately pinned media receipt; 5 audio cells HOLD, L1 writing SOURCE_GAP.","Speech and interaction role cards require real live partner/channel; no actual human speech session occurred.","Actual program query, not professional or real learner qualification. TK06 owns actual demonstration receipts."]}
 write("validation-receipt.json",receipt)
 print(json.dumps({k:receipt[k] for k in ("status","records","kinds","fixed_cells","cell_dispositions","actual_demonstrated","connections_closed","canonical_mutations")}|{"query_checks":len(checks)},ensure_ascii=False))
if __name__=="__main__":main()
