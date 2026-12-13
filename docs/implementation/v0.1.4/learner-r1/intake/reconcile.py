"""LM00 exact historical admission and actual predecessor read-only restore."""
import argparse,collections,hashlib,json,pathlib,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.3/curriculum-r1"
sys.path.insert(0,str(PRIOR/"consumer"))
import curriculum_runtime as rt
import curriculum_contract as c
def read(p):return c.strict_json(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(path,h):
 b=path.read_bytes()
 if sha(b)!=h:raise ValueError("pin mismatch: "+str(path))
 return b
def key(ref):return tuple(ref[k] for k in ("package_id","version","kind","owner","stable_id"))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def run(archive,aux,history,out):
 out.mkdir(parents=True,exist_ok=True);l=read(ROOT/"l1-intake.json");hist=history/l["historical_commit"];extra=read(ROOT/"intake/dependency-pins.json")
 checked(archive,l["archive"]["sha256"])
 for p,h in extra.items():checked(hist/p,h)
 manifests={}
 for name,m in l["manifests"].items():
  j=c.strict_json(checked(hist/m["path"],m["sha256"]));root=m["path"].rsplit("/",1)[0]
  for f in j["files"]:manifests[root+"/"+f["path"]]=(j,f)
  ep=root+"/evidence.manifest.json"
  if ep in extra:
   ej=c.strict_json(checked(hist/ep,j["dependencies"][0]["manifest_sha256"]))
   for f in ej["files"]:manifests[root+"/"+f["path"]]=(ej,f)
 index={};origin={};base=[];additional=[]
 for p in sorted({x["path"] for x in l["read_files"]}|{p for p in extra if p.endswith(".jsonl")}):
  m,f=manifests[p];b=checked(hist/p,f["sha256"]);rr=[c.strict_json(q) for q in b.splitlines()]
  assert len(rr)==f["record_count"]
  for line,x in enumerate(rr,1):
   ref=dict(package_id=m["package_id"],version=m["version"],kind=x["kind"],owner=x["owner"],stable_id=x["stable_id"]);k=key(ref)
   assert k not in index
   index[k]=x;origin[k]=dict(commit=l["historical_commit"],path=p,sha256=f["sha256"],line=line,ref=ref,record_sha256=sha(rt.canonical(x)))
   (base if p in {a["path"] for a in l["read_files"]} else additional).append(k)
 assert len(base)==854
 def refs(obj):
  if isinstance(obj,dict):
   if set(obj)=={"package_id","version","kind","owner","stable_id"}:yield key(obj)
   else:
    for v in obj.values():yield from refs(v)
  elif isinstance(obj,list):
   for v in obj:yield from refs(v)
 anchors={}
 for a in l["selected_boundary_anchors"]:
  k=next(k for k in base if origin[k]["path"]==a["path"] and origin[k]["line"]==a["line"])
  x=index[k];assert x["stable_id"]==a["stable_id"] and x["negative_boundary"]==a["boundary"]
  direct=sorted(set(refs(x)));missing=[d for d in direct if d not in index]
  assert not missing,(x["stable_id"],missing)
  linked=[]
  for d in direct:
   loc=index[d];nested=[]
   # Actual source identity from a selected Locator; do not claim original source read.
   if loc["kind"]=="Locator":
    sk=key(loc["source_ref"]);assert sk in index
    nested.append(origin[sk])
   linked.append(dict(locator=origin[d],status=loc["status"],source_links=nested))
  pv=[]
  for q in x["provenance"]:
   obj=c.strict_json(checked(hist/q["source_path"],q["source_sha256"]))
   v=rt.pointer(obj,q["json_pointer"]);assert v is not None
   pv.append(dict(path=q["source_path"],sha256=q["source_sha256"],json_pointer=q["json_pointer"],selected_value_sha256=sha(rt.canonical(v)),source_status=q["source_status"]))
  disp="REUSE_BOUNDED" if x["kind"]=="Claim" and x["status"]=="CANDIDATE" and x.get("source_status")=="ACTUAL_OBSERVED_BOUNDED_SOURCE_BUILDER_ONLY" else "ADAPT" if x["kind"] in ("ModelSpec","Case") else "HOLD"
  anchors[k]=dict(locator=origin[k],disposition=disp,status=x["status"],kind=x["kind"],boundary=x["negative_boundary"],historical_source_status=x.get("source_status","HISTORICAL_DESIGN"),direct_dependencies=linked,authoring_provenance=pv,empirical_qualification="NONE",original_source_reread="NOT_RUN",allowed_use="historical constraint or project design; not fresh empirical claim" if disp!="HOLD" else "preserve uncertainty and boundary; no assertion of unverified scientific result")
 ledger=[]
 for k in base+additional:
  x=index[k];a=anchors.get(k)
  d=a["disposition"] if a else "HOLD" if x["status"]=="HOLD" else "DEFER"
  ledger.append(dict(**origin[k],original_status=x["status"],disposition=d,scope="L1_READ_SET" if k in base else "DEPENDENCY_EXPANSION",qualification="NONE",reason="selected anchor; see selected evidence" if a else "historical source/qualification HOLD retained" if d=="HOLD" else "not selected for bounded current construction; retained without qualification change"))
 with zipfile.ZipFile(archive) as z:
  member=l["archive"]["member"];b=z.read(member);assert sha(b)==l["archive"]["member_sha256"]
  policies=c.strict_json(b)["policies"];assert len(policies)==15
  source_member="canonical/docs/implementation/v0.1.1/full-source/b19b-source-claims.json";sb=z.read(source_member);source=c.strict_json(sb)
  source_hash=sha(sb)
  selected=[]
  for i,x in enumerate(policies):
   chosen=x["id"] in l["archive"]["selected_ids"]
   ledger.append(dict(archive_sha256=l["archive"]["sha256"],member=member,member_sha256=sha(b),json_pointer="/policies/"+str(i),stable_id=x["id"],original_status="PROJECT_CANDIDATE",disposition="ADAPT" if chosen else "DEFER",scope="ARCHIVE_POLICY",qualification="NONE",reason="observation boundary only, not decision policy" if chosen else "defer intervention policy to 0.1.5"))
   if chosen:selected.append((i,x))
  # Read exact canonical Claim and Locator/Source records via actual Consumer, not only archive index.
 delivery=c.strict_json(checked(PRIOR/"release/candidate-manifest-r2.json",l["predecessor"]["manifest_sha256"]))
 for p,h in delivery["package_files_sha256"].items():checked(PRIOR/p,h)
 assert len(delivery["package_files_sha256"])==49 and len(delivery["prior_auxiliary_files"])==10
 for a in delivery["prior_auxiliary_files"]:checked(aux/a["commit"]/a["path"],a["sha256"])
 x=rt.CurriculumConsumer(archive,aux,manifest=read(PRIOR/"manifest.json"))
 policy_anchors=[];bindings=[]
 with x:
  old=x._old;assert len(old.rows)==476 and len(old.connections)==19 and len(x._contract.records)==35
  assert old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()==(53808,)
  for i,p in selected:
   links=[]
   for id in p["sources"]:
    ref=dict(package_id="chinese",version="0.1.1-hsk-integrated-r5-batch032-candidate",kind="Claim",owner="H04",stable_id=id)
    record=old.canonical_record(ref)["record"];assert record and record["stable_id"]==id
    provenance=[]
    for v in record["provenance"]:
     if v["source_path"]==source_member.removeprefix("canonical/"):
      assert v["source_sha256"]==source_hash
      q=rt.pointer(source,v["json_pointer"]);assert q is not None
      provenance.append(dict(member=source_member,member_sha256=source_hash,json_pointer=v["json_pointer"],value_sha256=sha(rt.canonical(q))))
    assert provenance
    locs=[]
    for lr in record["locator_refs"]:
     loc=old.canonical_record(lr)["record"];assert loc and loc["stable_id"]==lr["stable_id"]
     sr=loc.get("source_ref")
     src=old.canonical_record(sr)["record"] if sr else None
     assert src and src["stable_id"]==sr["stable_id"]
     locs.append(dict(locator_ref=lr,locator_sha256=sha(rt.canonical(loc)),source_ref=sr,source_record_sha256=sha(rt.canonical(src))))
    links.append(dict(ref=ref,record_sha256=sha(rt.canonical(record)),status=record["status"],provenance=provenance,locators=locs))
   policy_anchors.append(dict(id=p["id"],member=member,member_sha256=sha(b),json_pointer="/policies/"+str(i),boundary=p["boundary"],source_claims=links,allowed_use="bounded observation only, no decision policy or actual diagnosis",qualification="NONE"))
  for family,rows in sorted(l["predecessor"]["groups"].items()):
   tasks=[]
   for a in rows:
    t=x._task(a["task"]);r=x._contract.local(t["rubric_ref"],"Rubric");u=x._contract.local(t["unit_ref"],"Unit")
    assert t["family_id"]==family and t["role"]==a["role"] and t["goal_ref"]==a["goal_ref"] and t["construct_key"]==a["construct_key"]
    scope=x._selected[family]
    ctx=dict(audience="ADULT",goal_mode=scope["conditions"][0]["value"],material=t["modality"],material_available=True,support_allowed=t["support_allowed"])
    assert x.present(c.own(t),ctx)["status"]=="READY"
    tasks.append(dict(task_ref=c.own(t),role=t["role"],task_sha256=sha(rt.canonical(t)),stimulus_sha256=sha(rt.canonical(t["stimulus"])),rubric_ref=c.own(r),rubric_sha256=sha(rt.canonical(r)),unit_ref=c.own(u),goal_ref=t["goal_ref"],construct_key=t["construct_key"],modality=t["modality"],response_slots=t["response_slots"]))
   assert len(tasks)==3 and len({t["stimulus_sha256"] for t in tasks})==3
   bindings.append(dict(family_id=family,tasks=tasks))
 assert x.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 # Negative pin mutation test without modifying originals.
 try:checked(ROOT/"l1-intake.json","0"*64)
 except ValueError:pass
 else:raise AssertionError("pin mismatch accepted")
 ledger.sort(key=lambda a:(a["scope"],a.get("path",a.get("member")),a.get("line",a.get("json_pointer"))))
 (out/"historical-dispositions.jsonl").write_bytes(b"".join(rt.canonical(q)+b"\n" for q in ledger))
 dump(out/"selected-evidence.json",dict(historical_anchors=list(anchors.values()),archive_policy_anchors=policy_anchors,original_source_reread="NOT_RUN",learner_effect="NOT_TESTED",qualification="NONE",rights="HOLD"))
 dump(out/"restore-receipt.json",dict(predecessor=l["predecessor"]["commit"],tree=l["predecessor"]["tree"],delivery_manifest_sha256=l["predecessor"]["manifest_sha256"],archive_sha256=l["archive"]["sha256"],package_file_pins=49,auxiliary_pins=10,canonical_target=53808,teaching_records=476,curriculum_records=35,presentations=21,families=7,bindings=bindings,close=x.closed_receipt,l1_read_records=854,additional_dependency_records=len(additional),archive_policies=15,ledger_rows=len(ledger),dispositions=dict(collections.Counter(q["disposition"] for q in ledger)),selected_historical=len(anchors),selected_policies=len(policy_anchors),negative_pin_check="PASS",prior_reference_matrix="NOT_RUN_INHERITED",new_learner_trajectory="NOT_RUN",rights="HOLD",learner_effect="NOT_TESTED",official="NONE"))
 print("LM00_ACTUAL_RESTORE_PASS 49+10 pins 53808+476+35, 21 presentations, 7 families",x.closed_receipt)
 print("HISTORICAL",len(base),"+",len(additional),"+15 policies",dict(collections.Counter(q["disposition"] for q in ledger)))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","out"):p.add_argument(k,type=pathlib.Path)
 a=p.parse_args();run(a.archive,a.aux,a.history,a.out)
