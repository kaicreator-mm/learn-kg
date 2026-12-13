"""CT04 human-readable independent synthetic reference authoring, not evaluator code.
Explicit judgments derived from frozen CT03 prompts, not candidate outputs.
"""
import json, pathlib, hashlib, copy, collections
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="4876b65341ad6ab2e1cac923da6ab0ddcf41a3a8"
TREE="a35b0722dd5fbe8b9bfc8f805442ca1658a59f60"
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def read(p):return [json.loads(x) for x in p.read_bytes().splitlines()]
# For each family: SUPPORT positive; INDEPENDENT positive, fully wrong, unknown,
# TRANSFER positive, fully wrong. Slot values explicitly authored in prompt order.
# Unknown vectors include a value outside the bounded answer vocabulary.
PANEL=[
("L1.FORM",["1"],["3"],["2"],["第3个"],["5"],["6"],
 "从左数，爱分别在第1、3、5字；数字格式；不观察词义或手写。"),
("L1.GRAMMAR",["第二","三个人"],["第一","四个人"],["第四","三个人"],["第一","四位"],["第四","五个人"],["第五","四个人"],
 "最前面是第一；名单前三人之后是第四；总人数独立于次序。"),
("L2.WRITE",["林月","19","四月六日","我叫林月，今年19岁。"],["周宁","23","十月二日","我叫周宁，今年23岁。"],["周明","22","二月十日","我叫周宁，今年22岁。"],["周宁","23","十月二日","本人周宁，23岁。"],["陈雨","26","六月十一日","我叫陈雨，今年26岁。"],["陈雪","25","十一月六日","我叫陈雨，今年25岁。"],
 "虚构字段逐项核对；介绍仅限指定模板；不评手写。"),
("L3.READ",["周同学","一班","绿书包"],["吴同学","三班","黑外套"],["赵同学","四班","灰外套"],["吴同学","三班","黑色衣服"],["郑同学","六班","蓝帽子"],["李同学","五班","红帽子"],
 "人物须同时满足两条件；证据照录；错字段独立记。"),
("L4.GRAMMAR",["甲绳不如乙绳长。","不能"],["乙楼不如甲楼高。","不成立"],["甲楼不如乙楼高。","成立"],["乙楼比甲楼矮。","不成立"],["红箱不如蓝箱重。","不可以"],["蓝箱不如红箱重。","可以"],
 "30>18、6<9；不如方向为较低；相等不能支持低于。"),
("L5.READ",["读者编号","等邮件确认","未确定"],["原课程号和新班次","等待老师审核","未批准"],["原课程号","直接上课","已批准"],["原课程号和新班次","等老师决定","未批准"],["活动名称和日期","等短信通知","待定"],["日期","立即使用场地","已成功"],
 "条件须完整；受理不是批准，预订待定不能保证成功。"),
("L6.GRAMMAR",["展览开放到7月12日为止。","不能"],["借阅服务到星期三为止。","未知"],["借阅服务从星期三开始。","已知"],["借阅服务持续至星期三。","未知"],["征集活动到9月8日为止。","不可以"],["征集活动从9月8日开始。","可以"],
 "到……为止表示终点；没有钟点，不推断具体时刻。")]
def main(out):
 tasks={t["stable_id"]:t for t in read(ROOT/"content/tasks.jsonl")}
 rubrics={r["stable_id"]:r for r in read(ROOT/"content/rubrics.jsonl")}
 scope=json.loads((ROOT/"scope/coverage-scope.json").read_bytes())
 selected={r["family_id"]:r for r in scope["rows"] if r["selected"]}
 assert set(selected)=={"CT.FAM."+p[0] for p in PANEL}
 inputs=[]; expected=[]; applicable=[]
 ref=lambda t:{k:t[k] for k in ("package_id","version","kind","owner","stable_id")}
 def add(f,role,category,values,outcome,slot_outcomes,why,support=None,context_delta=None,remove_context=None,ref_delta=None,response_delta=None,state="EVALUATED",credit=None,allowed_states=None):
  t=tasks[f+"."+role]; r=rubrics[t["rubric_ref"]["stable_id"]]; sc=selected[f]
  ids=t["response_slots"]; assert len(ids)==len(values)
  ctx={"audience":"ADULT","goal_mode":sc["conditions"][0]["value"],"material":t["modality"],"material_available":True,"support_allowed":t["support_allowed"]}
  ctx.update(context_delta or {})
  for k in remove_context or []:ctx.pop(k)
  sup=support or ("ASSISTED" if role=="SUPPORT" else "INDEPENDENT")
  req={"task_ref":{**ref(t),**(ref_delta or {})},"response":dict(zip(ids,values)),"support_state":sup,"context":ctx}
  if response_delta: response_delta(req["response"])
  cid=f.replace("CT.FAM.","")+"."+category
  assert cid not in {x["case_id"] for x in inputs}
  inputs.append({"case_id":cid,"family_id":f,"role":role,"category":category,"request":req,
   "material_provenance":{"task_ref":ref(t),"task_record_sha256":sha(canonical(t)),"scope_source":sc["source_navigation"],"task_provenance":t["provenance"]}})
  if credit is None:credit=state=="EVALUATED" and outcome=="CORRECT" and sup=="INDEPENDENT" and role in ("INDEPENDENT","TRANSFER")
  exp={"case_id":cid,"task_ref":ref(t),"rubric_ref":ref(r),"rubric_record_sha256":sha(canonical(r)),"role":role,"support_state":sup,"response_outcome":outcome,"evaluation_state":state,"independent_credit":credit,
       "slot_outcomes":dict(zip(ids,slot_outcomes)) if slot_outcomes else {},"reason":why,"learner_effect":"NOT_TESTED","request_sha256":sha(canonical(req))}
  if state!="EVALUATED":exp["refusal_slots_policy"]="EMPTY_OR_UNKNOWN_ONLY"
  if allowed_states:exp["allowed_evaluation_states"]=allowed_states
  if ref_delta:exp["identity_policy"]="REQUEST_REF_MUST_REFUSE; NO FALLBACK; observation may be absent"
  expected.append(exp)
 for short,s,i,bad,u,tr,trbad,reason in PANEL:
  f="CT.FAM."+short;n=len(i)
  add(f,"SUPPORT","ASSISTED_CORRECT",s,"CORRECT",["CORRECT"]*len(s),reason+" 支架正确不得计独立。")
  add(f,"INDEPENDENT","CORRECT",i,"CORRECT",["CORRECT"]*n,reason)
  add(f,"INDEPENDENT","KNOWN_WRONG",bad,"INCORRECT",["INCORRECT"]*n,reason+" 各字段为明确错误。")
  add(f,"INDEPENDENT","UNKNOWN",u,"UNKNOWN",None,"未列入的表达或格式不能可靠判定；整次保持未知。",state="HOLD")
  add(f,"TRANSFER","TRANSFER_POSITIVE",tr,"CORRECT",["CORRECT"]*len(tr),reason+" 新情境独立响应。")
  add(f,"TRANSFER","TRANSFER_NEGATIVE",trbad,"INCORRECT",["INCORRECT"]*len(trbad),reason+" 新情境各字段明确错误。")
  if n>1:
   add(f,"INDEPENDENT","PARTIAL",[i[0]]+bad[1:],"PARTIAL",["CORRECT"]+["INCORRECT"]*(n-1),"首字段正确，其余明确错误；量规允许部分结果。")
  else:applicable.append({"family_id":f,"category":"PARTIAL","disposition":"NOT_APPLICABLE","reason":"单个位置槽；无混合的独立槽位。"})
  if short=="L2.WRITE":
   add(f,"INDEPENDENT","ALTERNATIVE",["周宁","23","十月二日","我叫周宁，今年二十三岁。"],"CORRECT",["CORRECT"]*n,"句中汉字年龄与数字同义；字段仍按要求数字。")
  else:applicable.append({"family_id":f,"category":"ALTERNATIVE_EXPRESSION","disposition":"NOT_APPLICABLE","reason":"当前受控槽只列单一语义值；其它表达不冒认正确；TRIM 空白另作格式变体。"})
  add(f,"INDEPENDENT","TRIM_VARIANT",[" "+v+" " for v in i],"CORRECT",["CORRECT"]*n,"冻结 TRIM 允许首尾空白；不代表新增语义变体。")
 # Representative boundary cases: no evaluator-derived values or hidden implementation assumptions.
 f="CT.FAM.L1.FORM"; vals=["3"]
 for key,value in [("package_id","wrong"),("version","wrong"),("kind","Rubric"),("owner","wrong"),("stable_id","CT.FAM.L1.FORM.MISSING")]:
  add(f,"INDEPENDENT","BAD_ID_"+key.upper(),vals,"UNKNOWN",None,"五字段身份不可回退；错误身份拒绝。",ref_delta={key:value},state="REJECT_INVALID_INPUT")
 add(f,"INDEPENDENT","MISSING_MATERIAL",vals,"UNKNOWN",None,"材料不可用，不能评价。",context_delta={"material_available":False},state="HOLD")
 add(f,"INDEPENDENT","MISSING_CONTEXT",vals,"UNKNOWN",None,"缺目标模式，不授独立或确定性评价。",remove_context=["goal_mode"],state="HOLD")
 add(f,"INDEPENDENT","WRONG_GOAL_MODE",vals,"UNKNOWN",None,"识认目标与产出模式不匹配。",context_delta={"goal_mode":"PRODUCE"},state="HOLD")
 add(f,"INDEPENDENT","UNKNOWN_SUPPORT",vals,"CORRECT",["CORRECT"],"答案正确但支持状态未知，不能计独立。合同未固定是否整体 HOLD；需复核明确状态选择。",support="UNKNOWN",credit=False)
 # Explicitly represent underdetermination without making an evaluator-fit oracle.
 expected[-1]["contract_ambiguity"]={"acceptable_alternative":{"evaluation_state":"HOLD","response_outcome":"UNKNOWN","independent_credit":False,"refusal_slots_policy":"EMPTY_OR_UNKNOWN_ONLY"},"resolution":"CT04 independent semantic review before comparison; do not choose from evaluator output."}
 add(f,"INDEPENDENT","EMPTY_RESPONSE",vals,"UNKNOWN",None,"空回答不能判错或独立。",response_delta=lambda d:d.clear(),state="HOLD")
 add(f,"INDEPENDENT","WRONG_ROLE_ONLY",["1"],"INCORRECT",["INCORRECT"],"支架位置1不是独立题位置3；当前量规明确列错。")
 add("CT.FAM.L1.GRAMMAR","INDEPENDENT","UNKNOWN_MIXED",["第四","四位"],"UNKNOWN",None,"明确错误与未列值混合仍不能构造全评价。",state="HOLD")
 add("CT.FAM.L1.GRAMMAR","INDEPENDENT","MISSING_SLOT",["第一","四个人"],"UNKNOWN",None,"缺少人数槽；完整响应不可判定。",response_delta=lambda d:d.pop("quantity"),state="HOLD")
 add(f,"INDEPENDENT","SUPPORT_ROLE_CONFLICT",vals,"UNKNOWN",None,"声明支架而独立任务不允许；不能给独立评价。",support="ASSISTED",context_delta={"support_allowed":True},state="HOLD")
 out.mkdir(exist_ok=True,parents=True)
 for name,data in [("inputs.jsonl",inputs),("expected.jsonl",expected),("applicability.jsonl",applicable)]:
  (out/name).write_bytes(b"".join(canonical(x)+b"\n" for x in data))
 pins={x:sha((ROOT/x).read_bytes()) for x in ["content/tasks.jsonl","content/rubrics.jsonl","content/units.jsonl","scope/coverage-scope.json","common/flows.jsonl","contract/README.md","contract/curriculum-response.schema.json","contract/curriculum-observation.schema.json"]}
 # Presentation/observation boundary probes are separate from response cases.
 boundary=[
 {"case_id":"PRESENTATION_ANSWER_ISOLATION","operation":"present","task_ref":ref(tasks["CT.FAM.L1.GRAMMAR.TRANSFER"]),"context":{"audience":"ADULT","goal_mode":"PRODUCE","material":"TEXT","material_available":True,"support_allowed":False},"expected":{"material_available":True,"no_rubric_answers":True,"no_reference_expected_data":True},"reason":"呈现新刺激及题干，不输出正确答案、量规接受值或参考数据。"},
 {"case_id":"OBSERVATION_TASK_RUBRIC_MISMATCH","operation":"explain_or_validate_observation","task_ref":ref(tasks["CT.FAM.L1.FORM.INDEPENDENT"]),"rubric_ref":ref(rubrics["CT.FAM.L1.GRAMMAR.RUBRIC"]),"expected":{"reject_mismatched_binding":True,"independent_credit":False},"reason":"任务与其他构念量规绑定不一致；不允许跨族解释。响应 wire 无 rubric_ref，故此项不伪造合法 evaluate 请求。"}]
 (out/"boundary.jsonl").write_bytes(b"".join(canonical(x)+b"\n" for x in boundary))
 files={f:sha((out/f).read_bytes()) for f in ["inputs.jsonl","expected.jsonl","applicability.jsonl","boundary.jsonl"]}
 files["author.py"]=sha((ROOT/"reference/author.py").read_bytes())
 files["validate_reference.py"]=sha((ROOT/"reference/validate_reference.py").read_bytes())
 seal={"content_base":BASE,"content_tree":TREE,"claim":"#160/7672903491","author":"chatgpt-web:learn-kg-v013-ct04-independent-reference-author","role":"INDEPENDENT_NON_IMPLEMENTER_OF_CT03_CT05","pins":pins,"reference_sha256":files,"cases":len(inputs),"boundary_cases":len(boundary),"families":7,"not_applicable":len(applicable),"category_counts":dict(collections.Counter(x["category"] for x in inputs)),"evaluation_execution":"NOT_RUN","learner_effect":"NOT_TESTED","semantic_review":"PENDING","rights":"HOLD"}
 (out/"seal.json").write_bytes(canonical(seal)+b"\n")
 print("REFERENCE_SEALED",len(inputs),len(applicable),sha((out/"seal.json").read_bytes()))
if __name__=="__main__":
 import sys
 main(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"reference")
