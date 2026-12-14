"""DP00 exact restore and bounded evidence disposition. No predecessor oracle replay."""
import argparse, collections, hashlib, json, pathlib, sqlite3, subprocess, sys
P=pathlib.Path
ROOT=P(__file__).resolve().parent
V=ROOT.parent
DOCS=V.parents[1]
PRIOR=DOCS/"v0.1.4/learner-r1"
CUR=DOCS/"v0.1.3/curriculum-r1"
REPO=next(p for p in V.parents if (p/".git").exists())
sys.path.insert(0,str(PRIOR/"consumer"))
import learner_runtime as lr
c=lr.c
BASE="9eaf38ae7d330526a689a8077a7f274e775d4cc5"
TREE="b1043efeb03c25a552c0bc5c85573d17a49fce5b"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return c.strict_json(p.read_bytes())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def gitbytes(commit,path):return subprocess.check_output(["git","show",commit+":"+path],cwd=REPO)
def pointer(x,p):return lr.rt.pointer(x,p)
def check(b,h):assert sha(b)==h
def historical_key(ref):
 # Historical identities include legacy colon-suffixed case/validation IDs.
 # Preserve exact five-part historical identity, do not normalize into new wire.
 assert type(ref) is dict and set(ref)==set(c.REF_FIELDS)
 assert all(type(ref[k]) is str and ref[k] for k in c.REF_FIELDS)
 return tuple(ref[k] for k in c.REF_FIELDS)
def run(a):
 out=a.output;out.mkdir(parents=True,exist_ok=True)
 m=read(PRIOR/"release/candidate-manifest.json")
 files=m["package_files_sha256"];assert len(files)==61 and len(m["external_inputs"])==24
 for p,h in files.items():check((PRIOR/p).read_bytes(),h)
 check(a.archive.read_bytes(),m["archive_sha256"])
 for x in m["external_inputs"]:check(((a.aux if x["root"]=="aux" else a.history)/x["commit"]/x["path"]).read_bytes(),x["sha256"])
 source=read(V/"l1-intake.json")["historical_inventory"];commit=source["commit"]
 index={};rows=[];manifest_pins=[];filemap={}
 for folder,name in (("practice-teaching-r10","learning-core"),("trace-adaptation-resources-r1","learning-core"),("learning-process-cumulative-r4","learning-process")):
  base=f"knowledge/v0.1.0/{folder}/";path=base+name+".manifest.json";raw=gitbytes(commit,path);mm=c.strict_json(raw)
  manifest_pins.append(dict(commit=commit,path=path,sha256=sha(raw),package_id=mm["package_id"],version=mm["version"]))
  for f in mm["files"]:filemap[base+f["path"]]=(mm["package_id"],mm["version"],f)
 for f in source["files"]:
  path=f["path"];pkg,ver,mf=filemap[path];assert mf["sha256"]==f["sha256"] and mf["record_count"]==f["records"]
  raw=(a.history/commit/path).read_bytes();check(raw,f["sha256"]);lines=raw.splitlines();assert len(lines)==f["records"]
  for i,l in enumerate(lines,1):
   r=c.strict_json(l);ref=dict(package_id=pkg,version=ver,kind=r["kind"],owner=r["owner"],stable_id=r["stable_id"])
   k=historical_key(ref);assert k not in index
   loc=dict(commit=commit,path=path,file_sha256=f["sha256"],line=i,record_sha256=sha(l),canonical_record_sha256=c.digest(r),ref=ref,source_status=r["status"])
   index[k]=(loc,r);rows.append((loc,r))
 assert len(rows)==3707 and len(source["files"])==50
 anchors=[];chosen=set();related=set();extra={}
 for a0 in source["selected"]:
  k=next(k for k,(l,r) in index.items() if l["path"]==a0["path"] and l["line"]==a0["line"])
  l,r=index[k];assert l["record_sha256"]==a0["record_sha256"] and r["stable_id"]==a0["stable_id"] and r["status"]==a0["status"] and r["statement"]==a0["statement"] and r["negative_boundary"]==a0["negative_boundary"]
  chosen.add(k);deps=[]
  for field in ("case_refs","locator_refs","validation_refs"):
   for ref in r.get(field,[]):
    kk=historical_key(ref);assert kk in index,(a0["stable_id"],field,ref)
    dl,dr=index[kk];related.add(kk);deps.append(dict(field=field,locator=dl,actual_status=dr.get("actual_status"),boundary=dr.get("negative_boundary")))
  prov=[]
  for pr in r["provenance"]:
   p=pr["source_path"];b=gitbytes(commit,p);check(b,pr["source_sha256"]);v=pointer(c.strict_json(b),pr["json_pointer"])
   extra[p]=sha(b);prov.append(dict(commit=commit,path=p,sha256=sha(b),json_pointer=pr["json_pointer"],selected_value_sha256=c.digest(v),source_status=pr["source_status"]))
  anchors.append(dict(locator=l,statement=r["statement"],conditions=r["conditions"],negative_boundary=r["negative_boundary"],source_status=r["source_status"],disposition="ADAPT",qualification="BOUNDED_PROJECT_RULE_NOT_EMPIRICAL",direct_dependencies=deps,authoring_provenance=prov))
 assert len(anchors)==18
 ledger=[];counts=collections.Counter()
 for l,r in rows:
  k=historical_key(l["ref"])
  if r["status"]=="HOLD":d,reason="HOLD","historical hold unchanged"
  elif k in chosen:d,reason="ADAPT","explicit selected bounded project rule"
  elif k in related:d,reason="REUSE","direct supporting reference only; preserve original status and actual_status, not execution authority"
  else:d,reason="DEFER","not selected for finite 0.1.5 decision scope"
  counts[d]+=1;ledger.append(dict(**l,disposition=d,reason=reason,qualification="NO_UPGRADE"))
 assert sum(counts.values())==3707 and counts["ADAPT"]==18
 # Actual predecessor open: validates underlying exact 49/10 and canonical/teaching/curriculum counts internally.
 rt=lr.LearnerEvidenceConsumer(a.archive,a.aux,manifest=read(PRIOR/"manifest.json"),history_root=a.history)
 scope=read(CUR/"scope/coverage-scope.json");sc=[s for s in scope["rows"] if s["selected"]];families=[]
 with rt as x:
  old=x._prior._old;handles=list(old.connections)
  count=old.im.connections[("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")].execute("select count(*) from local_registry").fetchone()[0]
  assert (count,len(old.rows),len(x._prior._contract.records),len(x._contract.records),len(x._contract.bindings),len(x._tasks),len(handles))==(53808,476,35,85,7,21,19)
  for s in sc:
   mr=x._external(s["method_ref"]);cr=x._external(s["case_ref"])
   assert c.eq(c.own(mr),s["method_ref"]) and c.eq(c.own(cr),s["case_ref"]) and c.eq(cr["method_ref"],s["method_ref"])
   bref=next(v for v in x._contract.bindings.values() if x.binding(v)["family_id"]==s["family_id"])
   b=x.binding(bref);assert len(b["tasks"])==3
   q=dict(subject_id="SYNTHETIC.DP00",binding_ref=bref,as_of=0,policy_ref=x._policy["policy_ref"])
   snap=x.project([],q);assert snap["evidence_class"]=="NO_DETERMINATE_CONTENT"
   families.append(dict(family_id=s["family_id"],binding_ref=bref,goal_ref=b["goal_ref"],method_ref=s["method_ref"],method_sha256=c.digest(mr),case_ref=s["case_ref"],case_sha256=c.digest(cr),task_refs=[t["task_ref"] for t in b["tasks"]],cold_snapshot_sha256=c.digest(snap)))
 assert len(families)==7
 assert rt.closed_receipt=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
 for h in handles:
  try:h.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("open handle")
 pins=dict(predecessor_commit=BASE,predecessor_tree=TREE,archive_sha256=m["archive_sha256"],predecessor_manifest_sha256=sha((PRIOR/"release/candidate-manifest.json").read_bytes()),payload_manifest_sha256=sha((PRIOR/"manifest.json").read_bytes()),package_files_sha256=files,external_inputs=m["external_inputs"],history_commit=commit,historical_manifests=manifest_pins,historical_files=source["files"],authoring_pins=[dict(commit=commit,path=p,sha256=h) for p,h in sorted(extra.items())])
 dump(out/"dependency-pins.json",pins)
 (out/"historical-dispositions.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for x in ledger),encoding="utf-8")
 dump(out/"selected-evidence.json",dict(anchors=anchors,families=families,qualification="BOUNDED_PROJECT_RULE_NOT_EMPIRICAL",rights="HOLD"))
 receipt=dict(predecessor_pins=61,external_pins=24,underlying_package_pins=49,underlying_auxiliary_pins=10,canonical=53808,teaching=476,curriculum=35,learner=85,families=7,tasks=21,teaching_refs=14,history_files=50,history_records=3707,selected_anchors=18,dispositions=dict(counts),direct_supporting_rows=len(related),authoring_files=len(extra),closure=rt.closed_receipt,old_joint_replay="NOT_RUN_REUSE_ACCEPTED",learner_effect="NOT_TESTED",rights="HOLD",official="NONE",comparison="NOT_RUN_NEW_DECISIONS",payload_hashes={f:sha((out/f).read_bytes()) for f in ("dependency-pins.json","historical-dispositions.jsonl","selected-evidence.json")})
 dump(out/"restore-receipt.json",receipt);print(json.dumps(receipt,ensure_ascii=False,sort_keys=True))
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","output"):p.add_argument(k,type=P)
 run(p.parse_args())
