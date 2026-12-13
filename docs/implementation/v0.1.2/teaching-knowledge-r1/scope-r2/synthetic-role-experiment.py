#!/usr/bin/env python3
"""R2 Product scope experiment only; no real speech, learner, or independent qualification."""
import json,sys,pathlib,hashlib,copy
P=pathlib.Path
def h(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def require(ok,msg):
 if not ok:raise AssertionError(msg)
# Simulated facilitator and deterministic role handlers. Private projections are
# separate Python values, not a security sandbox or real human card distribution.
class Simulation:
 def __init__(self,kind,stage,cards,candidates=None):
  self.kind=kind;self.stage=stage;self.cards=copy.deepcopy(cards);self.candidates=copy.deepcopy(candidates);self.events=[];self.shared={};self.withdrawn=stage=="support";self.public_candidates=None;self.answer_visible=False
 def start(self,withdrawn=True,leak=False):
  self.withdrawn=withdrawn
  if self.stage=="independent" and not withdrawn:return "HOLD_SCAFFOLD_RETAINED"
  if set(self.cards)!={"A","B"} or any(not x for x in self.cards.values()):return "HOLD_MISSING_PRIVATE_CARD"
  if leak:return "HOLD_PRIVATE_CARD_LEAK"
  self.events.append({"event":"simulated_private_distribution","views":{r:sorted(self.cards[r]) for r in ("A","B")},"stage":self.stage})
  return "READY"
 def exchange(self,skip=False):
  if skip:return "HOLD_NO_SIMULATED_EXCHANGE"
  for ask,respond in (("A","B"),("B","A")):
   view=copy.deepcopy(self.cards[respond]);self.events.append({"event":"simulated_request","from":ask,"to":respond})
   self.shared.update(view) if self.kind=="communication" else self.shared.update({ask:view["name"]})
   self.events.append({"event":"simulated_response","from":respond,"to":ask,"fields":view})
  return "EXCHANGED"
 def reveal(self,early=False,answer=False):
  if answer:return "HOLD_ANSWER_LEAK"
  if self.kind!="communication":return "READY"
  if early or len([x for x in self.events if x["event"]=="simulated_response"])!=2:return "HOLD_EARLY_CANDIDATES"
  if not isinstance(self.candidates,list) or len(self.candidates)!=2:return "HOLD_MISSING_CANDIDATES"
  self.public_candidates=copy.deepcopy(self.candidates);self.events.append({"event":"simulated_candidate_release","count":len(self.candidates)})
  return "READY"
 def finish(self):
  if len([e for e in self.events if e["event"]=="simulated_response"])!=2:return "HOLD_NO_SIMULATED_EXCHANGE",None
  if self.kind=="speaking":
   result={"A_confirms_B":self.shared.get("A"),"B_confirms_A":self.shared.get("B")}
   if result!={"A_confirms_B":self.cards["B"]["name"],"B_confirms_A":self.cards["A"]["name"]}:return "HOLD_WRONG_CONFIRMATION",result
  else:
   if self.public_candidates is None:return "HOLD_MISSING_CANDIDATES",None
   matches=[x for x in self.public_candidates if all(x.get(k)==v for k,v in self.shared.items())]
   if len(matches)!=1:return "HOLD_AMBIGUOUS_OR_NO_RESULT",None
   result={"selected":matches[0]["name"],"criteria":self.shared,"excluded":[{"name":x["name"],"mismatched_fields":[k for k,v in self.shared.items() if x.get(k)!=v]} for x in self.public_candidates if x!=matches[0]]}
  self.events.append({"event":"simulated_confirmation","result":result})
  return "PASS_SYNTHETIC_WORKFLOW",result
def test():
 tests=[]
 def run(kind,stage,cards,choices=None,*,withdrawn=True,leak=False,skip=False,early=False,answer=False,expected="PASS_SYNTHETIC_WORKFLOW",result_expected=None):
  sim=Simulation(kind,stage,cards,choices)
  status=sim.start(withdrawn,leak)
  if status=="READY":
   if early or answer:status=sim.reveal(early,answer)
   else:
    status=sim.exchange(skip)
    if status=="EXCHANGED":status=sim.reveal()
   if status=="READY":status,result=sim.finish()
   else:result=None
  else:result=None
  require(status==expected,(kind,stage,status,expected))
  if result_expected is not None:require(result==result_expected,(result,result_expected))
  tests.append({"kind":kind,"stage":stage,"status":status,"events":sim.events,"result":result,"synthetic":True})
 s0={"A":{"name":"林安"},"B":{"name":"周乐"}};s1={"A":{"name":"李文"},"B":{"name":"陈雪"}}
 require(s0!=s1,"new speaking materials")
 run("speaking","support",s0,result_expected={"A_confirms_B":"周乐","B_confirms_A":"林安"})
 run("speaking","independent",s1,result_expected={"A_confirms_B":"陈雪","B_confirms_A":"李文"})
 for kw,st in [({"withdrawn":False},"HOLD_SCAFFOLD_RETAINED"),({"leak":True},"HOLD_PRIVATE_CARD_LEAK"),({"skip":True},"HOLD_NO_SIMULATED_EXCHANGE")]:run("speaking","independent",s1,expected=st,**kw)
 run("speaking","independent",{"A":s1["A"]},expected="HOLD_MISSING_PRIVATE_CARD")
 a0={"A":{"class":"一班"},"B":{"hair":"戴眼镜","clothes":"灰上衣"}};a1={"A":{"class":"二班"},"B":{"hair":"短发","clothes":"蓝外套"}}
 c0=[{"name":"林同学","class":"一班","hair":"戴眼镜","clothes":"灰上衣"},{"name":"周同学","class":"一班","hair":"不戴眼镜","clothes":"绿上衣"}]
 c1=[{"name":"陈同学","class":"二班","hair":"短发","clothes":"蓝外套"},{"name":"方同学","class":"二班","hair":"长发","clothes":"白外套"}]
 require(a0!=a1 and c0!=c1,"new communication materials")
 run("communication","support",a0,c0)
 run("communication","independent",a1,c1,result_expected={"selected":"陈同学","criteria":{"class":"二班","hair":"短发","clothes":"蓝外套"},"excluded":[{"name":"方同学","mismatched_fields":["hair","clothes"]}]})
 for kw,st in [({"withdrawn":False},"HOLD_SCAFFOLD_RETAINED"),({"leak":True},"HOLD_PRIVATE_CARD_LEAK"),({"skip":True},"HOLD_NO_SIMULATED_EXCHANGE"),({"early":True},"HOLD_EARLY_CANDIDATES"),({"answer":True},"HOLD_ANSWER_LEAK")]:run("communication","independent",a1,c1,expected=st,**kw)
 run("communication","independent",{"A":a1["A"]},c1,expected="HOLD_MISSING_PRIVATE_CARD")
 run("communication","independent",a1,c1[:1],expected="HOLD_MISSING_CANDIDATES")
 run("communication","independent",a1,[c1[0],{**c1[0],"name":"另一同学"}],expected="HOLD_AMBIGUOUS_OR_NO_RESULT")
 return tests
def main():
 archive,package,aux,out=map(P,sys.argv[1:]);sys.path.insert(0,str(package/"consumer"))
 from runtime import Consumer
 design=json.loads((package/"content/skills/design-input.json").read_bytes())
 selected={d["id"]:d for d in design["cases"] if d["id"] in ("TK04.L1.speaking.DESIGN","TK04.L3.communicative_task.DESIGN")}
 assert len(selected)==2
 # Source-bound literal values are verified before the deterministic experiment.
 for id,terms in [("TK04.L1.speaking.DESIGN",("林安","周乐","李文","陈雪")),("TK04.L3.communicative_task.DESIGN",("一班","戴眼镜","灰上衣","林同学","周同学","二班","短发","蓝外套","陈同学","方同学"))]:
  d=selected[id];assert d["modality"]=="LIVE_SPEECH_REQUIRED" and all(t in d["support"]+" "+d["independent"] for t in terms)
 tests=test()
 # Actual query paths, not speech. No real audio needed for this focused experiment.
 c=Consumer(archive,package,aux)
 with c:
  tc=c.tc;v=tc.strict_json((package/"coverage/consumer-validation.json").read_bytes());queries=[];bindings=[]
  for cell,cat,level in [("L1:speaking","speaking",1),("L3:communicative_task","communicative_task",3)]:
   selected=[x for x in v["teaching_checks"] if x["cell"]==cell];assert len(selected)==4
   for x in selected:
    r=c.teaching(x["goal"],cat,level,x["context"]);assert r["status"]==x["status"] and tc.payload_hash(r)==x["result_sha256"];queries.append({"cell":cell,"journey":x["journey"],"status":r["status"],"result_sha256":tc.payload_hash(r)})
    if x["journey"]=="positive":
     assert len(r["matches"])==1 and len(r["matches"][0]["cases"])==1
     m=r["matches"][0]["method"];p=r["matches"][0]["cases"][0]
     pre=c.execution_preflight(x["goal"],cat,level,x["context"]);assert pre["status"]=="HOLD" and pre["actual_modality"] is None
     bindings.append({"cell":cell,"goal_ref":x["goal"],"method_ref":tc.own(m),"positive_case_ref":tc.own(p),"negative_case_refs":m["negative_case_refs"],"actual_live_preflight":"HOLD","synthetic_workflow_scope":"DESIGN_ONLY"})
  assert len(queries)==8
 receipt={"status":"PASS_SYNTHETIC_PRODUCT_EXPERIMENT_NOT_ACTUAL_SPEECH","candidate_head":"f16fc98718e60b3160b14c1bf42545ecde2a44a9","source_design_sha256":hashlib.sha256((package/"content/skills/design-input.json").read_bytes()).hexdigest(),"actual_query_replays":queries,"bindings":bindings,"simulation_cases":tests,"simulation_case_count":len(tests),"actual_human_sessions":0,"learner_effect":"NOT_TESTED","actual_spoken_skill":"NOT_TESTED","independent_review":"NOT_RUN","release_authority":"NONE","limitations":["Deterministic role handlers and test cases are authored synthetic workflows, not AI or human proficiency evaluations.","Logical role projections not security isolation; no human speech or physical distribution was observed.","No modification to original records, coverage, or actual live preflight."]}
 receipt.update(c.closed_receipt);assert c.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 out.write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8");print(json.dumps({"status":receipt["status"],"synthetic_cases":len(tests),"positive":sum(t["status"]=="PASS_SYNTHETIC_WORKFLOW" for t in tests),"negative":sum(t["status"]!="PASS_SYNTHETIC_WORKFLOW" for t in tests),"actual_query_replays":len(queries),"actual_human_sessions":0,"connections_closed":19,"canonical_mutations":0}))
if __name__=="__main__":main()

