"""LM02 deterministic actual source-bound knowledge construction, not a reducer."""
import argparse,collections,copy,hashlib,json,pathlib,shutil,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1"
sys.path.insert(0,str(ROOT/"validation"))
import learner_contract as c
sys.path.insert(0,str(PRIOR/"consumer"))
import curriculum_runtime as rt
from jsonschema.exceptions import ValidationError
P=pathlib.Path
DESIGN="49e6c1102630606252b08c8ae93345e01ae5f0c7"
DESIGN_PATH="docs/implementation/v0.1.4/learner-r1/architecture-l2.md"
ARCHIVE="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
def read(p):return c.strict_json(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError("pin mismatch "+str(p))
 return b
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def ref(kind,id,owner="LM02"):
 return dict(package_id=c.PACKAGE,version=c.VERSION,kind=kind,owner=owner,stable_id=id)
def rule(k):return ref("EvidenceRule","LM.RULE."+k,"LM01")
def design(section="D. Evidence/state algebra"):
 return dict(origin="DESIGN",commit=DESIGN,path=DESIGN_PATH,sha256=c.sha(ROOT/"architecture-l2.md"),locator=section,expected_id=section)
def prev(record):
 return dict(origin="PREDECESSOR",commit=c.BASE,ref=c.own(record),record_sha256=c.digest(record))
def base(kind,id,provs):
 return dict(ref(kind,id),schema_version=c.SCHEMA,status="CANDIDATE",qualification="NONE",rights="HOLD",provenance=provs,limitations=["限定知识设计及实际身份验证；非真实学习者效果或官方测量资格。"])
def example(id,view,scenario,prop,rule_key,provs,binding=None):
 return dict(base("Example",id,provs),view=view,scenario=scenario,expected_property=prop,rule_refs=[rule(rule_key)],binding_ref=binding,actual_status="NOT_RUN",learner_effect="NOT_TESTED")
def file_rows(p,rows):
 p.write_bytes(b"".join(c.canonical(x)+b"\n" for x in rows))
def run(archive,aux,history,out):
 out.mkdir(parents=True,exist_ok=True)
 selected=read(ROOT/"intake/selected-evidence.json");old_receipt=read(ROOT/"intake/restore-receipt.json");auth=read(ROOT/"content/authoring.json")
 ha={a["locator"]["ref"]["stable_id"]:a for a in selected["historical_anchors"]}
 pa={a["id"]:a for a in selected["archive_policy_anchors"]}
 assert len(ha)==8 and len(pa)==3 and len(auth["knowledge"])==14 and len(auth["patterns"])==4
 # Verify exact accepted source bytes for all selected anchors and dependency rows.
 hist_cache={};checked_hist=set();checked_authoring=set()
 def hrow(loc):
  k=(loc["commit"],loc["path"],loc["sha256"])
  if k not in hist_cache:hist_cache[k]=pin(history/loc["commit"]/loc["path"],loc["sha256"]).splitlines()
  line=loc["line"];assert 1<=line<=len(hist_cache[k])
  r=rt.c.strict_json(hist_cache[k][line-1])
  assert r["stable_id"]==loc["ref"]["stable_id"] and r["kind"]==loc["ref"]["kind"] and r["owner"]==loc["ref"]["owner"] and sha(rt.canonical(r))==loc["record_sha256"]
  checked_hist.add((k,line));return r
 history_prov={}
 for id,a in sorted(ha.items()):
  l=a["locator"];r=hrow(l);assert r["status"]==a["status"] and r["negative_boundary"]==a["boundary"]
  for d in a["direct_dependencies"]:
   q=hrow(d["locator"]);assert q["status"]==d["status"]
   for s in d["source_links"]:hrow(s)
  for p in a["authoring_provenance"]:
   b=pin(history/l["commit"]/p["path"],p["sha256"])
   v=rt.pointer(rt.c.strict_json(b),p["json_pointer"]);assert sha(rt.canonical(v))==p["selected_value_sha256"]
   checked_authoring.add((p["path"],p["json_pointer"]))
  history_prov[id]=dict(origin="HISTORICAL_GIT",commit=l["commit"],path=l["path"],sha256=l["sha256"],locator="line:"+str(l["line"]),expected_id=id)
 pin(archive,ARCHIVE)
 delivery=rt.c.strict_json(pin(PRIOR/"release/candidate-manifest-r2.json",c.BASE_MANIFEST))
 for p,h in delivery["package_files_sha256"].items():pin(PRIOR/p,h)
 for a in delivery["prior_auxiliary_files"]:pin(aux/a["commit"]/a["path"],a["sha256"])
 assert len(delivery["package_files_sha256"])==49 and len(delivery["prior_auxiliary_files"])==10
 curriculum=rt.CurriculumConsumer(archive,aux,manifest=read(PRIOR/"manifest.json"))
 with zipfile.ZipFile(archive) as z,curriculum as x:
  old=x._old;assert len(old.rows)==476 and len(old.connections)==19 and len(x._contract.records)==35
  assert old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()==(53808,)
  def external(r):
   if r["package_id"]=="curriculum":return x._contract.local(r,r["kind"])
   if r["package_id"]=="teaching":return old.sidecar.local(r,r["kind"])
   got=old.canonical_record(r)["record"]
   return dict(got,**r) if got is not None else None
  archive_prov={};claim_count=0;locator_count=0
  for id,a in sorted(pa.items()):
   raw=z.read(a["member"]);assert sha(raw)==a["member_sha256"]
   v=rt.pointer(rt.c.strict_json(raw),a["json_pointer"]);assert v["id"]==id and v["boundary"]==a["boundary"]
   for q in a["source_claims"]:
    record=old.canonical_record(q["ref"])["record"];assert record["stable_id"]==q["ref"]["stable_id"] and sha(rt.canonical(record))==q["record_sha256"] and record["status"]==q["status"]
    claim_count+=1
    for pr in q["provenance"]:
     b=z.read(pr["member"]);assert sha(b)==pr["member_sha256"] and sha(rt.canonical(rt.pointer(rt.c.strict_json(b),pr["json_pointer"])))==pr["value_sha256"]
    for loc in q["locators"]:
     rr=old.canonical_record(loc["locator_ref"])["record"];sr=old.canonical_record(loc["source_ref"])["record"]
     assert sha(rt.canonical(rr))==loc["locator_sha256"] and sha(rt.canonical(sr))==loc["source_record_sha256"] and rr["source_ref"]==loc["source_ref"]
     locator_count+=1
   archive_prov[id]=dict(origin="ARCHIVE",archive_sha256=ARCHIVE,member=a["member"],member_sha256=a["member_sha256"],json_pointer=a["json_pointer"],expected_id=id)
  scope_doc=read(PRIOR/"scope/coverage-scope.json")
  scopes=c.selected_scope();bindings=[];examples=[];knowledge=[];hypotheses=[];bound={};task_records={}
  for a in old_receipt["bindings"]:
   fid=a["family_id"];scope=scopes[fid];ts=[]
   for t in a["tasks"]:
    actual=x._task(t["task_ref"]);rub=external(actual["rubric_ref"]);unit=external(actual["unit_ref"]);goal=external(actual["goal_ref"])
    assert c.eq(c.own(goal),actual["goal_ref"])
    for k in ("role","goal_ref","construct_key","modality","response_slots","unit_ref","rubric_ref"):assert c.eq(actual[k],t[k])
    assert c.digest(actual)==t["task_sha256"] and c.digest(actual["stimulus"])==t["stimulus_sha256"] and c.digest(rub)==t["rubric_sha256"]
    task_records[(fid,t["role"])]=actual
    ts.append({k:t[k] for k in ("task_ref","role","task_sha256","stimulus_sha256")})
   first=a["tasks"][0];idx=next(i for i,s in enumerate(scope_doc["rows"]) if s["id"]==scope["id"])
   provenance=[dict(origin="DESIGN",commit=rt.SCOPE_COMMIT,path="docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json",sha256=rt.PINS["scope"],locator="/rows/"+str(idx),expected_id=scope["id"]),prev(unit),prev(rub)]+[prev(task_records[(fid,t["role"])]) for t in ts]
   b=dict(base("ConstructBinding","LM.BIND."+fid,provenance),unit_ref=first["unit_ref"],family_id=fid,construct_key=first["construct_key"],goal_ref=first["goal_ref"],rubric_ref=first["rubric_ref"],rubric_sha256=first["rubric_sha256"],scope_id=scope["id"],modality=first["modality"],tasks=ts)
   b["limitations"]+=scope["limitations"]+[scope["scope_boundary"]];b["limitations"]=list(dict.fromkeys(b["limitations"]))
   bindings.append(b);bound[fid]=b
  used_h=set();used_p=set()
  for a in auth["knowledge"]:
   ps=[design()]+[history_prov[h] for h in a["historical"]]+[archive_prov[p] for p in a["policies"]]
   used_h.update(a["historical"]);used_p.update(a["policies"])
   ids=["LM.EX.K."+a["id"]+"."+v for v in ("POS","NEG")]
   for id,v,sc in zip(ids,("POSITIVE","NEGATIVE"),(a["positive"],a["negative"])):examples.append(example(id,v,sc,a["statement"],a["rule"],ps))
   # All statements are current bounded design adaptations; historical report is not requalified.
   model_status="HOLD" if a["id"] in ("IRT","CDM","BKT","CTT") else "DESIGN_ONLY"
   k=dict(base("CognitionMeasurement","LM.K."+a["id"],ps),capability=a["capability"],topic=a["topic"],statement=a["statement"],evidence_kind="PROJECT_RULE",applicability=a["applicability"],exclusions=a["exclusions"],model_status=model_status,rule_refs=[rule(a["rule"])],example_refs=[ref("Example",id) for id in ids])
   k["limitations"]+=["历史来源未作本轮原论文复读或实证升格。"] if a["historical"] or a["policies"] else []
   knowledge.append(k)
  for a in auth["patterns"]:
   b=bound[a["family"]];t=task_records[(a["family"],a["role"])];r=external(t["rubric_ref"])
   ps=[design(),prev(t),prev(r)]+[archive_prov[p] for p in a["policies"]]
   used_p.update(a["policies"])
   ids=["LM.EX.H."+a["id"]+"."+v for v in ("POS","NEG")]
   examples.append(example(ids[0],"POSITIVE",a["observation"],"匹配已知错误槽才列两种解释及条件，因果仍UNKNOWN。",a["rule"],ps,c.own(b)))
   examples.append(example(ids[1],"NEGATIVE","同任务角色的未知响应、拒绝、正确槽或其他未登记错误；不得匹配此模式。","不返回此模式的原因候选，不把未知当错。",a["rule"],ps,c.own(b)))
   hypotheses.append(dict(base("ErrorHypothesis","LM.H."+a["id"],ps),binding_ref=c.own(b),task_ref=c.own(t),rubric_ref=c.own(r),role=a["role"],slot_id=a["slot"],known_wrong=a["wrong"],observation=a["observation"],alternatives=a["alternatives"],causal_status="UNKNOWN",example_refs=[ref("Example",id) for id in ids]))
  assert used_h==set(ha) and used_p==set(pa)
  # Known provenance keys checked above; resolve design and predecessor independently.
  known={c.digest(v) for v in list(history_prov.values())+list(archive_prov.values())}
  def provenance(v):
   if v["origin"] in ("HISTORICAL_GIT","ARCHIVE"):return c.digest(v) in known
   if v["origin"]=="DESIGN":
    if v["commit"]==DESIGN:
     return v["path"]==DESIGN_PATH and v["sha256"]==c.sha(ROOT/"architecture-l2.md") and v["expected_id"]==v["locator"] and "## "+v["locator"] in (ROOT/"architecture-l2.md").read_text()
    if v["commit"]==rt.SCOPE_COMMIT and v["path"]=="docs/implementation/v0.1.3/curriculum-r1/scope/coverage-scope.json" and v["sha256"]==rt.PINS["scope"]:
     q=rt.pointer(scope_doc,v["locator"]);return q["id"]==v["expected_id"] and q["selected"]
    return False
   if v["origin"]=="PREDECESSOR":
    q=external(v["ref"]);return v["commit"]==c.BASE and q is not None and c.eq(c.own(q),v["ref"]) and c.digest(q)==v["record_sha256"]
   return False
  sets={"bindings":bindings,"knowledge":knowledge,"hypotheses":hypotheses,"examples":examples}
  for name,rows in sets.items():file_rows(out/(name+".jsonl"),rows)
  common=[c.strict_json(l) for p in ("rules","examples") for l in (ROOT/("common/"+p+".jsonl")).read_bytes().splitlines()]
  all_rows=common+[v for rows in sets.values() for v in rows]
  con=c.Contract(all_rows,external,provenance)
  assert len(con.bindings)==7 and len(con.task_bindings)==21 and len(con.patterns)==4
  assert {k["capability"] for k in knowledge}=={"M1","M2","M3","M4","M5"}
  assert len({h["binding_ref"]["stable_id"] for h in hypotheses})==4 and all(len(h["alternatives"])>=2 for h in hypotheses)
  # Actual manifest loading in isolated root; final delivery manifest remains LM05.
  import tempfile
  with tempfile.TemporaryDirectory() as temp:
   p=P(temp);(p/"common").mkdir();(p/"content").mkdir()
   for f in ("rules.jsonl","examples.jsonl"):shutil.copyfile(ROOT/"common"/f,p/"common"/f)
   for n in sets:shutil.copyfile(out/(n+".jsonl"),p/"content"/(n+".jsonl"))
   pins={"policy":c.sha(ROOT/"common/policy.json"),"intake-selected-evidence":c.sha(ROOT/"intake/selected-evidence.json"),"intake-restore":c.sha(ROOT/"intake/restore-receipt.json"),"architecture":c.sha(ROOT/"architecture-l2.md"),"authoring":c.sha(ROOT/"content/authoring.json")}
   fs=[dict(path=str(f.relative_to(p)),sha256=c.sha(f),count=len(f.read_bytes().splitlines())) for f in sorted(p.rglob("*.jsonl"))]
   manifest=dict(schema_version=c.SCHEMA,package_id=c.PACKAGE,version=c.VERSION,predecessor=dict(commit=c.BASE,tree=c.TREE,manifest_sha256=c.BASE_MANIFEST),input_pins=pins,files=fs,record_count=len(all_rows),rights="HOLD")
   loaded=c.load_package(p,manifest,pins,external,provenance);assert len(loaded.records)==len(all_rows)
   negatives=[]
   def reject(name,f):
    try:f()
    except (ValueError,ValidationError,KeyError,TypeError,IndexError):negatives.append(name)
    else:raise AssertionError("negative accepted "+name)
   for fld,val in [("stimulus_sha256","0"*64),("task_sha256","0"*64),("role","SUPPORT")]:
    bad=copy.deepcopy(all_rows);q=next(r for r in bad if r["kind"]=="ConstructBinding");q["tasks"][1][fld]=val
    reject("binding_"+fld,lambda:c.Contract(bad,external,provenance))
   for fld,val in [("known_wrong","unlisted"),("slot_id","unlisted"),("role","TRANSFER"),("causal_status","CONFIRMED")]:
    bad=copy.deepcopy(all_rows);q=next(r for r in bad if r["kind"]=="ErrorHypothesis");q[fld]=val
    reject("hypothesis_"+fld,lambda:c.Contract(bad,external,provenance))
   bad=copy.deepcopy(all_rows);q=next(r for r in bad if r["kind"]=="CognitionMeasurement");q["provenance"][0]["sha256"]="0"*64
   reject("source_pin",lambda:c.Contract(bad,external,provenance))
   bad=copy.deepcopy(manifest);bad["files"][0]["sha256"]="0"*64
   reject("manifest_pin",lambda:c.load_package(p,bad,pins,external,provenance))
   reject("wrong_external_identity",lambda:c.Contract(all_rows,lambda r:None if r["package_id"]=="chinese" else external(r),provenance))
   assert len(negatives)==10
  dump(out/"validation-manifest.json",manifest)
 assert curriculum.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 dump(out/"validation-receipt.json",dict(predecessor=c.BASE,tree=c.TREE,archive_sha256=ARCHIVE,package_pins=49,auxiliary_pins=10,canonical=53808,teaching=476,curriculum=35,records=len(all_rows),new_records=sum(map(len,sets.values())),kinds=dict(collections.Counter(r["kind"] for r in all_rows)),families=7,tasks=21,rubrics=7,matched_patterns=4,hypothesis_alternatives=8,capabilities=["M1","M2","M3","M4","M5"],historical_anchors=sorted(used_h),archive_policy_anchors=sorted(used_p),historical_exact_rows=len(checked_hist),authoring_pointers=len(checked_authoring),archive_claim_links=claim_count,archive_locator_links=locator_count,negative_checks=negatives,close=curriculum.closed_receipt,original_source_reread="NOT_RUN",actual_learner="NOT_TESTED",actual_new_evaluation="NOT_RUN_LM04",empirical_qualification="NONE",official="NONE",rights="HOLD"))
 print("LM02_ACTUAL_BINDING_PASS",len(all_rows),sum(map(len,sets.values())),len(con.bindings),len(con.task_bindings),len(con.patterns),"negative",len(negatives),"historical",len(checked_hist),"archive links",claim_count,locator_count,curriculum.closed_receipt)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","out"):p.add_argument(k,type=P)
 a=p.parse_args();run(a.archive,a.aux,a.history,a.out)
