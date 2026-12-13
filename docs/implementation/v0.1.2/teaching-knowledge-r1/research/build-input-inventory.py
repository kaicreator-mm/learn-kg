#!/usr/bin/env python3
"""Reconcile frozen inputs only; no new official membership or coverage pass."""
import argparse, collections, hashlib, json, pathlib, sys
P=pathlib.Path
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def esc(s):return s.replace("~","~0").replace("/","~1")
def main():
 ap=argparse.ArgumentParser();ap.add_argument("inputs",type=P);ap.add_argument("out",type=P);a=ap.parse_args()
 p=a.inputs;out=a.out;out.mkdir(exist_ok=True)
 nav=load(p/"nav.json");plan=load(p/"plan.json");b45=load(p/"b45.json");b46=load(p/"b46.json");new=load(p/"new-evidence.json")
 assert len(nav["members"])==8833 and len(nav["tasks"])==136 and len(nav["fixtures"])==589
 assert len(plan["coverage"]["cells"])==48 and len(plan["coverage"]["general_method_rows"])==8
 base="a1a3f3f682400dd513b035ef7eddc98ec0f705cd"
 root="docs/implementation/v0.1.1/full-source/"
 srcs={"nav":(root+"r5-b044/unified-navigation.json",p/"nav.json"),"b45":(root+"r5-b045/research-evidence.json",p/"b45.json"),"b46":(root+"r5-b046/research-application.json",p/"b46.json"),"residual":(root+"r5-b050/residual-handoff.json",p/"residual.json")}
 def ptr(src,pointer,expected_id):
  path,file=srcs[src];return {"commit":base,"path":path,"sha256":sha(file.read_bytes()),"json_pointer":pointer,"expected_id":expected_id,"kind":"AUXILIARY_ARTIFACT_REF_NOT_CANONICAL"}
 def entry(src,path,old_id,decision,reason):
  return {"id":old_id,"ref":ptr(src,path,old_id),"disposition":decision,"reason":reason,"qualification":"NONE"}
 old_claims=[];old_apps=[]
 for i,c in enumerate(b45["claims"]):
  old_claims.append(entry("b45","/claims/"+str(i),c["id"],"REUSE_BOUNDED_REPORTED_EVIDENCE","preserve original kind/pages/boundary, no new qualification"))
 for i,c in enumerate(b45["applications"]):
  old_apps.append(entry("b45","/applications/"+str(i),c["id"],"REUSE_CANDIDATE_DESIGN","preserve support/independent separation and actual input constraints"))
 for k,c in b46["claims"].items():
  old_claims.append(entry("b46","/claims/"+esc(k),k,"REUSE_BOUNDED_REPORTED_EVIDENCE","preserve original kind/pages/boundary; retain WRITE.02 adverse fit result"))
 for k,c in b46["applications"].items():
  old_apps.append(entry("b46","/applications/"+esc(k),k,"REUSE_CANDIDATE_DESIGN","project-authored not tested; retain exact target fixture"))
 assert len(old_claims)==17 and len({x["id"] for x in old_claims})==17 and len(old_apps)==6
 sources=[]
 for src,doc in [("b45",b45),("b46",b46)]:
  for k,s in doc["sources"].items():
   sources.append({"id":src.upper()+"."+k,"ref":ptr(src,"/sources/"+esc(k),k),"sha256":s["sha256"],"read_status":"INHERITED_LIMITED_READ_RECEIPT","scope":s["scope"],"qualification":"NONE"})
 assert len(sources)==8 and len({s["sha256"] for s in sources})==7 # shared standard, 6 articles
 # input research selection is not a teaching coverage result
 evidence_map={
  "vocabulary":["R5.045.VOCAB.01","R5.045.VOCAB.02","R5.046.TOPIC.02"],
  "characters":["TK01.CHAR.01","TK01.CHAR.02"],
  "grammar":["R5.045.GRAM.01","R5.045.GRAM.02"],
  "listening":["R5.045.LISTEN.01","R5.045.LISTEN.02"],
  "speaking":["TK01.TASK.02","R5.046.TOPIC.03"],
  "reading":["TK01.READ.01","TK01.READ.02"],
  "writing":["R5.046.WRITE.01","R5.046.WRITE.02","R5.046.REGISTER.01","R5.046.REGISTER.02"],
  "communicative_task":["TK01.TASK.01","R5.046.TOPIC.03"]
 }
 goals={
  "vocabulary":"词义、语境选用与辨析；不以回忆替代迁移",
  "characters":"识读、输入、手写分开；认写联合级不强拆",
  "grammar":"形式、意义、语境使用与独立表达",
  "listening":"真实声源、隐藏脚本、理解和反馈；代理不算听辨",
  "speaking":"有声产出、实际交际与人工观察；文本不算口语",
  "reading":"字词识读、文本理解、证据与推理；区分支架",
  "writing":"实际文字产出、语体及信息保持；不授正式评分",
  "communicative_task":"完成交际目的和信息交换；独立任务与支架分离"
 }
 mods={"listening":"LISTEN","speaking":"SPEAK","reading":"READ","writing":"WRITE"}
 allids={x["id"] for x in old_claims}|{c["id"] for s in new for c in s["claims"]}
 assert all(set(v)<=allids for v in evidence_map.values())
 cells=[]
 for cell in plan["coverage"]["cells"]:
  l=cell["level"];cat=cell["category"]
  if cat in mods:
   hits=sorted((k,v) for k,v in nav["fixtures"].items() if v["level"]==l and v["modality"]==mods[cat])
   refs=[ptr("nav","/fixtures/"+esc(k),k) for k,v in hits[:3]]
   source_count=len(hits);basis="ability_descriptor_fixture"; shared=[]
  elif cat=="communicative_task":
   hits=sorted((k,v) for k,v in nav["tasks"].items() if v["level"]==l)
   refs=[ptr("nav","/tasks/"+esc(k),k) for k,v in hits[:3]];source_count=len(hits);basis="task_member"
   shared=[]
  else:
   prefix={"vocabulary":"HSK词汇大纲","characters":"HSK汉字大纲","grammar":"HSK语法大纲"}[cat]
   hits=sorted((k,v) for k,v in nav["members"].items() if v["level"]==l and v["section"].startswith(prefix))
   refs=[ptr("nav","/members/"+esc(k),k) for k,v in hits[:3]];source_count=len(hits);basis="syllabus_member"
   shared=[]
   if cat=="characters" and l in (1,2):
    h=sorted((k,v) for k,v in nav["members"].items() if v["level"]=="1-2" and "/write/" in v["section"])
    shared=[{"count":len(h),"scope":"joint L1–2 write, not split or added to separate level counts","ref":ptr("nav","/members/"+esc(h[0][0]),h[0][0])}]
  gaps=[]
  if l==1:gaps.append("H02 L1 missing textbook pages")
  if l==2:gaps.append("H02 L2 grammar/copybook residual")
  if l==4:gaps.append("H02 L4 280 textbook positions unresolved")
  if l>=5:gaps.append("H02 L5/6 textbooks absent; syllabus/project candidate only")
  if cat in ("listening","speaking"):gaps.append("H04 actual media/response evidence required; fixture identity is not actual observed modality")
  if l==3 and cat=="listening":gaps.append("H04 L3 listening receipt/independent listening unresolved")
  if l==4 and cat in ("listening","speaking","characters"):gaps.append("H04 L4 pronunciation/missing audio unresolved")
  if l>=5:gaps.append("H03 upper exclusions retained; do not infer mapping")
  if not source_count:gaps.append("No exact source member/fixture of category at this level in selected navigation; scope/goal review needed")
  cells.append({"id":cell["id"],"level":l,"category":cat,"priority":"PRIMARY_1_3" if l<=3 else "FOLLOWUP_4_6","goal":goals[cat],"input_status":"SOURCE_IDENTIFIED_LIMITED" if source_count else "SOURCE_GAP","coverage_status":"NOT_STARTED","source_count":source_count,"source_count_basis":basis,"representative_goal_refs":refs,"shared_scope":shared,"research_candidate_refs":evidence_map[cat],"research_applicability":"NOT_YET_CONFIRMED_FOR_LEVEL","gaps":gaps,"required_journey":"actual goal/condition, positive and negative case, support/independent activity and real consumer evidence","qualification":"NONE"})
 assert len(cells)==48 and len({x["id"] for x in cells})==48
 general=[]
 for row in plan["coverage"]["general_method_rows"]:
  cat=row["category"];general.append({"id":row["id"],"category":cat,"method_candidate":goals[cat],"research_candidate_refs":evidence_map[cat],"coverage_status":"NOT_STARTED","boundary":"cross-level and cross-language applicability not demonstrated; retain evidence restrictions"})
 assert len(general)==8
 residual=load(p/"residual.json");assert {x["id"] for x in residual["obligations"] if x["status"]=="OPEN"}=={"H01","H02","H03","H04","H05"}
 # resolve every auxiliary pointer against actual bytes
 def resolve(r):
  src=next(k for k,(name,file) in srcs.items() if r["path"]==name)
  path,file=srcs[src];assert sha(file.read_bytes())==r["sha256"];v=load(file) if src not in ("nav","b45","b46") else {"nav":nav,"b45":b45,"b46":b46}[src]
  for token in r["json_pointer"].split("/")[1:]:
   token=token.replace("~1","/").replace("~0","~");v=v[int(token)] if isinstance(v,list) else v[token]
  return v
 for r in old_claims+old_apps:
  v=resolve(r["ref"]);assert isinstance(v,dict) and (v.get("id")==r["id"] or r["ref"]["json_pointer"].endswith("/"+esc(r["id"])))
 for row in cells:
  for r in row["representative_goal_refs"]:
   v=resolve(r);assert v.get("level")==row["level"] and r["expected_id"] in (v.get("id"),v.get("fixture_id"),v.get("task_member_id"))
  for s in row["shared_scope"]:resolve(s["ref"])
 assert all(x["coverage_status"]=="NOT_STARTED" for x in cells+general)
 dump(out/"evidence-intake.json",{"status":"CANDIDATE_EVIDENCE_INTAKE_NOT_QUALIFICATION","inherited_sources":sources,"inherited_claim_dispositions":old_claims,"inherited_design_dispositions":old_apps,"new_sources":new,"new_claim_count":sum(len(x["claims"]) for x in new),"reading_identity":"Drive provider SHA256 + actual text fetch; no local raw-byte recomputation for new articles","rights":"HOLD","unread_inventory":"Remaining research catalog not exhaustively read; 1515 historical source groups pending detailed linkage are not asserted unread.","learning_effect":"NOT_TESTED"})
 dump(out/"coverage-input-matrix.json",{"status":"INPUT_RECONCILIATION_NOT_TEACHING_COVERAGE","cells":cells,"general_method_rows":general,"category_counts":dict(collections.Counter(x["category"] for x in cells)),"level_counts":dict(collections.Counter(x["level"] for x in cells)),"source_inventory_counts":dict(collections.Counter(x["input_status"] for x in cells)),"source_refs_validation":"PASS_ACTUAL_POINTERS","legacy_obligations":[x["id"] for x in residual["obligations"]],"actual_demonstrated_cells":0,"limits":["Representative pointers not exhaustive source coverage or canonical 5-part identity. TK02 and content owners resolve actual target refs.","L1–2 handwriting shared count never counted twice; category research proposal does not assert HSK applicability.","All 48 cells remain NOT_STARTED for teaching demonstration; evidence source gap is not completion."]})
 print(json.dumps({"status":"PASS_TK01_INPUT_RECONCILIATION","cells":len(cells),"general":len(general),"inherited_claims":len(old_claims),"inherited_designs":len(old_apps),"inherited_research_articles":6,"new_research_articles":len(new),"new_candidate_claims":sum(len(x["claims"]) for x in new),"source_inventory_counts":dict(collections.Counter(x["input_status"] for x in cells)),"demonstrated":0},ensure_ascii=False))
if __name__=="__main__":main()
