"""DP02 source-bound decision knowledge. No decision engine or sealed oracle."""
import argparse, pathlib, sys, json, hashlib, subprocess, collections, sqlite3
P=pathlib.Path;ROOT=P(__file__).resolve().parents[1];DOCS=ROOT.parents[1]
PRIOR=DOCS/"v0.1.4/learner-r1"
REPO=next(p for p in ROOT.parents if (p/".git").exists())
sys.path.insert(0,str(ROOT/"validation"))
import decision_contract as dc
sys.path.insert(0,str(PRIOR/"consumer"))
import learner_runtime as lr
c=dc.lc
BASE="445e1bb0206444e143f7534b527554eb4c2603e2"
HISTORY="c88b85a4c5a76b685eac800e4ede926bb72e1e2b"
def read(p):return c.strict_json(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def ref(r):return c.own(r)
def git(p):return subprocess.check_output(["git","show",BASE+":"+str(p.relative_to(REPO))],cwd=REPO)
def pin(p):b=p.read_bytes();assert b==git(p),p;return sha(b)
def rows(p):return [c.strict_json(l) for l in p.read_bytes().splitlines()]
def source(x):
 l=x["locator"];return dict(origin="HISTORICAL",commit=l["commit"],path=l["path"],file_sha256=l["file_sha256"],line=l["line"],stable_id=l["ref"]["stable_id"],record_sha256=l["record_sha256"],status=l["source_status"],disposition="ADAPT_BOUNDED")
def external(x):return dict(origin="PREDECESSOR",commit=dc.BASE,ref=ref(x),record_sha256=c.digest(x))
TOPICS=[
 ("GOAL_CHOICE","DIAGNOSTIC",["K08.04.01.PT.01","K10.05.03.TR.01"],"先确认目标、任务和学习者选择；未知或冲突先澄清。","推荐不得替换当前目标；目标不由表现推断。","学习者明确选择当前目标，资源可行时提供诊断。","目标未确认或冲突时拒绝自动换课。"),
 ("PRACTICE_PROGRESSION","PRACTICE",["K05.05.05.PT.01","K06.03.03.PT.01"],"根据实际独立表现选择同目标练习，隔离重复和新刺激。","看懂示例、一次正确或固定次数不证明掌握。","独立完成一项后，可选择同构练习，保持限定目标。","只有辅助正确时，不升级掌握或级别。"),
 ("SPACED_REVIEW","REVIEW",["K05.02.01.PT.01","K11.02.02.TR.01"],"显式复习请求或描述性时效边界之外可建议重新观察。","学习间隔与保持间隔不同；时距不等遗忘或最优复习。","已有观察过时，资源允许时重新观察同目标。","仅经过时间且没有新观察，不认定保持或遗忘。"),
 ("CORRECTION_FEEDBACK","CORRECTION",["K05.01.04.PT.01","K06.06.01.PT.01","K06.06.02.PT.01"],"最新可用且确定的错误槽位触发具体过程反馈；后续独立重取另行观察。","给分、给答案、模仿及未知反应均不等独立纠正；不推断人格或原因。","指出目标步骤差距，不给答案，另提交实际复测。","最新未知反应不能沿用旧错或编造错因。"),
 ("SCAFFOLD_FADING","FADING_CHECK",["K05.05.05.PT.01","K06.03.03.PT.01"],"辅助正确后，在允许条件下选择独立核查或不同刺激；支架按证据渐撤。","不能按固定次数撤除；答案披露或实际帮助不计独立。","辅助成功后可建议不提供提示的不同刺激。","同一已披露刺激的辅助模仿不能作为新独立证据。"),
 ("TRANSFER","TRANSFER",["K05.05.05.PT.01","K06.03.03.PT.01"],"在相同目标和已核定可比范围内，选择不同未披露刺激进行独立策略核查。","TRANSFER角色不保证新颖、迁移或级别晋升。","兼容且不同的刺激可以作为候选迁移观察。","重命名原刺激不能使其变成新刺激。"),
 ("MOTIVATION_HELP_EXIT","STOP_SESSION",["K08.05.03.PT.01","K08.05.04.PT.01","K11.05.04.TR.01"],"允许本人选择鼓励、小步、休息、求助或退出；只支持本人完成。","不从时长、错误、请求帮助推断努力质量或动机，不联系外部人员。","用户选择小步支持时提供中性鼓励；明确停止则停止。","不得用连续学习奖励或惩罚迫使继续。"),
 ("RESOURCE_CONFLICT_FALLBACK","DIAGNOSTIC",["K08.05.05.PT.01","K11.01.04.D4.02","K11.02.04.TR.01","K11.05.01.D4.01","K11.06.03.D4.01","K11.06.04.D4.01"],"先排除未知或不可行动作，算全部预估成本；冲突时由本人选择。","不得猜测状态、超预算、静默换目标或绕过授权回退。","两种可行不同目的，呈现理由并请求选择。","材料未知或预算不足，澄清或拒绝，不偷换动作。")
]
# Family-specific feedback names a process, never the stimulus answer or accepted literal.
FAMILY={
 "CT.FAM.L1.FORM":("按题目指定的方向逐字计数，先核对目标字形，再核对位置输入格式。","辨认字形位置；不推断读音、含义或书写。","先在辅助材料中核对计数步骤；另用不同字串独立定位。","若材料不可用或该刺激已披露，不把辅助模仿作为独立定位。"),
 "CT.FAM.L1.GRAMMAR":("先分清询问的是队列位置还是总人数，再核对两个输出槽位各自的格式。","次序与数量分别记录，不从其中一个正确推出另一项。","先反馈槽位区别，再提交新情境下的实际独立作答。","只抄示例或答对数量，不认定独立掌握次序。"),
 "CT.FAM.L2.WRITE":("逐项比对虚构资料与所要求的字段，核对数字、日期及介绍句的对应关系。","仅受控键盘文本；不推断手写、开放写作或真实身份。","按缺失或错误字段指导核对，再由学习者独立输入另一份虚构资料。","系统代写或照抄整句，不计独立文本产出。"),
 "CT.FAM.L3.READ":("先逐项找出题干的限制条件，再检查同一候选是否同时满足所有条件；最后核对照录字段。","只核定给定文本中条件匹配，不外推阅读水平。","对漏掉条件给出过程反馈，再独立读取另一组材料。","只依据一个条件或直接给出人物姓名，不计独立匹配。"),
 "CT.FAM.L4.GRAMMAR":("确定比较维度及双方关系，再核对句中主客顺序与相等情形的判断是否一致。","仅明确可比较维度；非总体评价，不推断全级能力。","条件和材料明确时建议同目标练习并观察实际产出。","维度不明或材料缺失时，不生成任意比较句。"),
 "CT.FAM.L5.READ":("把通知中的必要信息、后续步骤和当前状态分别定位，核对是否把条件误作结果。","仅虚构通知，不作真实政策或保证。","资源可用时建议按条件、步骤、状态重新核对。","不能从提交或受理推断批准，也不替学习者补出保证。"),
 "CT.FAM.L6.GRAMMAR":("从材料定位截止范围，区分明确给出的时间单位和额外精度；检查句式与材料一致。","仅给定截止表达，不推出材料未提供的钟点。","材料明确时建议重新观察截止表达与精度槽位。","未给时间精度时不可填造钟点或假定政策。")
}
def run(a):
 out=a.output;out.mkdir(parents=True,exist_ok=True)
 # Read exact integrated immutable inputs, including shared DP01 schemas and prior DP00 source receipt.
 paths=[ROOT/"architecture-l2.md",ROOT/"intake/dependency-pins.json",ROOT/"intake/selected-evidence.json",ROOT/"intake/historical-dispositions.jsonl",ROOT/"intake/restore-receipt.json",ROOT/"common/rules.jsonl",ROOT/"common/policy.json",ROOT/"validation/decision_contract.py"]+sorted((ROOT/"contract").glob("*.schema.json"))
 pins={str(p.relative_to(ROOT)):pin(p) for p in paths}
 intake=read(ROOT/"intake/selected-evidence.json");anchors={x["locator"]["ref"]["stable_id"]:x for x in intake["anchors"]};assert len(anchors)==18
 # Recheck admitted historical source bytes, selected row and direct supporting refs, plus exact authoring pointers.
 checked={}
 def historical(l):
  path=a.history/l["commit"]/l["path"];key=(l["commit"],l["path"])
  if key not in checked:
   b=path.read_bytes();assert sha(b)==l["file_sha256"];checked[key]=b.splitlines()
  raw=checked[key][l["line"]-1];assert sha(raw)==l["record_sha256"]
  r=c.strict_json(raw);assert all(r[k]==l["ref"][k] for k in ("kind","owner","stable_id")) and r["status"]==l["source_status"] and c.digest(r)==l["canonical_record_sha256"]
  return r
 for x in anchors.values():
  r=historical(x["locator"]);assert r["statement"]==x["statement"] and r["negative_boundary"]==x["negative_boundary"] and c.eq(r["conditions"],x["conditions"])
  for d in x["direct_dependencies"]:historical(d["locator"])
  for q in x["authoring_provenance"]:
   b=subprocess.check_output(["git","show",q["commit"]+":"+q["path"]],cwd=REPO)
   assert sha(b)==q["sha256"] and c.digest(lr.rt.pointer(c.strict_json(b),q["json_pointer"]))==q["selected_value_sha256"]
 src={k:source(v) for k,v in anchors.items()}
 design=dict(origin="DESIGN",commit="28d71e0f09357e73957c324abcb77ea478eb8a5b",path="docs/implementation/v0.1.5/decision-r1/architecture-l2.md",sha256=pins["architecture-l2.md"],locator="## Scope and knowledge representation",expected_id="## Scope and knowledge representation")
 common=rows(ROOT/"common/rules.jsonl");rules={r["topic"]:r for r in common if r["kind"]=="StrategyRule"}
 def rec(i,k,topic,prov,**fields):
  return dict(schema_version="learn-kg-decision-1",package_id="decision-knowledge",version="0.1.5-decision-r1",stable_id=i,kind=k,owner="DP02",status="CANDIDATE",rights="HOLD",qualification="DESIGN_ONLY",provenance=prov,limitations=["限定项目规则或设计例；未测试真实学习者、实证效果或官方资格。"],topic=topic,**fields)
 records=[];applied={};recipes={};present_checks=0;present_denials=0
 for i,(topic,purpose,ids,cond,neg,positive,negative) in enumerate(TOPICS):
  prov=[design]+[src[x] for x in ids]
  r=rec("DP.APPLIED."+topic,"StrategyRule",topic,prov,condition=cond,purpose=purpose,precedence=i,action_kinds=rules[topic]["action_kinds"],reason_code=topic,negative_boundary=neg)
  applied[topic]=r;records.append(r)
  for v,s in (("POSITIVE",positive),("NEGATIVE",negative)):
   records.append(rec("DP.APPLIED.EX."+topic+"."+v,"DecisionExample",topic,prov,rule_refs=[ref(rules[topic]),ref(r)],recipe_refs=[],view=v,scenario=s,expected_property=s,actual_status="NOT_RUN"))
 for i,(topic,statement,neg,ids) in enumerate([
  ("GOAL_CHOICE","以本人确认的目标为权威，冲突请求选择。","不替代目标。",["K10.05.03.TR.01","K08.05.05.PT.01"]),
  ("MOTIVATION_HELP_EXIT","允许中性鼓励、小步、自主停止和工具性求助。","不推断人格或实际联系他人。",["K08.05.03.PT.01","K08.05.04.PT.01"]),
  ("RESOURCE_CONFLICT_FALLBACK","可行性、权限和全部预算先于排序。","未知不猜测；回退不绕过权限。",["K11.01.04.D4.02","K11.02.04.TR.01","K11.06.03.D4.01"]) ]):
  records.append(rec("DP.PREF."+str(i+1),"PreferenceRule",topic,[design]+[src[x] for x in ids],condition="当前已明确的学习者选择与可行资源",statement=statement,negative_boundary=neg))
 rt=lr.LearnerEvidenceConsumer(a.archive,a.aux,manifest=read(PRIOR/"manifest.json"),history_root=a.history)
 with rt as x:
  handles=list(x._prior._old.connections)
  for f in intake["families"]:
   family=f["family_id"];hint,bound,pos,neg=FAMILY[family]
   b=x.binding(f["binding_ref"]);m=x._external(f["method_ref"]);case=x._external(f["case_ref"]);goal=x._external(f["goal_ref"])
   assert c.digest(m)==f["method_sha256"] and c.digest(case)==f["case_sha256"]
   for tref in f["task_refs"]:
    t=x._external(tref);role=t["role"]
    scope=x._prior._selected[family]
    ctx=dict(audience="ADULT",goal_mode=scope["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
    presentation=x._prior.present(tref,ctx)
    assert presentation["status"]=="READY" and c.eq(presentation["task_ref"],tref) and set(presentation)=={"status","task_ref","role","stimulus","prompt","response_slots","support_allowed","modality","learner_effect"}
    present_checks+=1
    denial=x._prior.present(tref,dict(ctx,material_available=False))
    assert denial["evaluation_state"]=="HOLD" and denial["independent_credit"] is False and denial["response_outcome"]=="UNKNOWN" and "stimulus" not in denial
    present_denials+=1
    entry=next(q for q in b["tasks"] if c.eq(q["task_ref"],tref));assert c.digest(t)==entry["task_sha256"]
    prov=[design,src["K05.01.04.PT.01"],src["K06.06.02.PT.01"],src["K06.03.03.PT.01"],external(b),external(t),external(m),external(case),external(goal)]
    # Learner binding resolved separately from the predecessor external resolver.
    conditions=t["conditions"]+[bound,"实际资源与目标模式须通过前版 present gate。","辅助意图必须显式允许；观察声明与实际帮助一致。","不直接给出答案；不同刺激才可能成为新的独立候选。"]
    r=rec("DP.RECIPE."+t["stable_id"],"ActionRecipe","CORRECTION_FEEDBACK",prov,family_id=family,goal_ref=f["goal_ref"],binding_ref=f["binding_ref"],method_ref=f["method_ref"],case_ref=f["case_ref"],task_ref=tref,task_sha256=entry["task_sha256"],stimulus_sha256=entry["stimulus_sha256"],role=role,modality=t["modality"],conditions=conditions,action_kind="TASK",feedback_template=hint,allowed_observations=["ASSISTED"] if role=="SUPPORT" else ["INDEPENDENT","ASSISTED"],feedback_only={"cost_seconds":30,"expected_observation":"NO_OBSERVATION"},non_disclosure_guard=True)
    recipes[(family,role)]=r;records.append(r)
   topic="CORRECTION_FEEDBACK" if family in list(FAMILY)[:4] else "RESOURCE_CONFLICT_FALLBACK"
   rr=[ref(recipes[(family,k)]) for k in ("SUPPORT","INDEPENDENT","TRANSFER")]
   for v,s in (("POSITIVE",pos),("NEGATIVE",neg)):
    records.append(rec("DP.FAMILY.EX."+family+"."+v,"DecisionExample",topic,[design,src["K05.01.04.PT.01"],external(b),external(m),external(case)],rule_refs=[ref(applied[topic])],recipe_refs=rr,view=v,scenario=s,expected_property=s,actual_status="NOT_RUN"))
  # Validate full package using actual predecessor records and verified selected source identity, not stub callbacks.
  raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in records).encode()
  # shared loader expects package paths relative to root, use a staging root.
  staging=out/"stage";(staging/"common").mkdir(parents=True,exist_ok=True);(staging/"content").mkdir(exist_ok=True)
  (staging/"common/rules.jsonl").write_bytes((ROOT/"common/rules.jsonl").read_bytes());(staging/"content/records.jsonl").write_bytes(raw)
  manifest=dict(schema_version="learn-kg-decision-manifest-1",package_id="decision-knowledge",version="0.1.5-decision-r1",predecessor=dict(commit=dc.BASE,tree="b1043efeb03c25a552c0bc5c85573d17a49fce5b",manifest_sha256=dc.BASE_MANIFEST),input_pins=pins,files=[dict(path="common/rules.jsonl",sha256=sha((ROOT/"common/rules.jsonl").read_bytes()),count=len(common)),dict(path="content/records.jsonl",sha256=sha(raw),count=len(records))],record_count=len(common)+len(records),rights="HOLD")
  def resolve(q):
   if q["kind"]=="ConstructBinding":return x.binding(q)
   return x._external(q)
  def provenance(q):
   if q["origin"]=="DESIGN":
    return q["commit"]==design["commit"] and q["path"]==design["path"] and q["sha256"]==design["sha256"] and q["locator"]==q["expected_id"] and q["locator"] in (ROOT/"architecture-l2.md").read_text()
   if q["origin"]=="HISTORICAL":return q in src.values()
   if q["origin"]=="PREDECESSOR":
    r=resolve(q["ref"]);return q["commit"]==dc.BASE and r is not None and c.eq(ref(r),q["ref"]) and c.digest(r)==q["record_sha256"]
   return False
  loaded=dc.load_package(staging,manifest,pins,resolve,provenance)
  assert len(loaded)==manifest["record_count"] and len(recipes)==21
  # Validate source-derived constraints beyond generic record schema: scope/task mapping and exact feedback template.
  for f in intake["families"]:
   for role in ("SUPPORT","INDEPENDENT","TRANSFER"):
    r=recipes[(f["family_id"],role)]
    assert all(c.eq(r[k],f[k]) for k in ("family_id","binding_ref","goal_ref","method_ref","case_ref"))
    assert r["feedback_template"]==FAMILY[f["family_id"]][0]
    assert r["feedback_only"]=={"cost_seconds":30,"expected_observation":"NO_OBSERVATION"}
  # Static tamper controls (no independent reference or runtime).
  negatives=0
  for bad in (dict(manifest,record_count=manifest["record_count"]+1),dict(manifest,input_pins={}),dict(manifest,files=[dict(manifest["files"][0],sha256="0"*64),manifest["files"][1]])):
   try:dc.load_package(staging,bad,pins,resolve,provenance)
   except Exception:negatives+=1
   else:raise AssertionError("bad manifest accepted")
  try:dc.load_package(staging,manifest,pins,resolve,lambda q:False)
  except Exception:negatives+=1
  else:raise AssertionError("unverified provenance accepted")
  assert negatives==4
  # Change one semantic field, rehash the candidate to exercise actual resolver guards.
  target=next(i for i,r in enumerate(records) if r["kind"]=="ActionRecipe" and r["role"]=="SUPPORT")
  original=records[target]
  for change in (dict(task_sha256="0"*64),dict(role="INDEPENDENT",allowed_observations=["INDEPENDENT"]),dict(method_ref=intake["families"][1]["method_ref"]),dict(allowed_observations=["INDEPENDENT"])):
   altered=list(records);altered[target]=dict(original,**change)
   rb="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in altered).encode()
   (staging/"content/records.jsonl").write_bytes(rb)
   bm=dict(manifest,files=[manifest["files"][0],dict(manifest["files"][1],sha256=sha(rb))])
   try:dc.load_package(staging,bm,pins,resolve,provenance)
   except Exception:negatives+=1
   else:raise AssertionError("bad recipe accepted")
  (staging/"content/records.jsonl").write_bytes(raw)
  assert negatives==8 and present_checks==21 and present_denials==21
 assert rt.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 for h in handles:
  try:h.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("unclosed handle")
 (out/"records.jsonl").write_bytes(raw);dump(out/"validation-manifest.json",manifest)
 counts=collections.Counter(r["kind"] for r in records)
 receipt=dict(new_records=len(records),total_records=manifest["record_count"],record_kinds=dict(counts),topics=8,families=7,task_recipes=21,core_families=list(FAMILY)[:4],extension_families=list(FAMILY)[4:],anchors=18,direct_supporting_rows=74,negative_controls=negatives,prior_present_ready=present_checks,prior_present_material_hold=present_denials,closure=rt.closed_receipt,decision_examples="DESIGN_ONLY_NOT_RUN",actual_decision_runtime="NOT_RUN",learner_effect="NOT_TESTED",rights="HOLD",official="NONE",files_sha256={f:sha((out/f).read_bytes()) for f in ("records.jsonl","validation-manifest.json")})
 dump(out/"validation-receipt.json",receipt);print(json.dumps(receipt,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","output"):p.add_argument(k,type=P)
 run(p.parse_args())
