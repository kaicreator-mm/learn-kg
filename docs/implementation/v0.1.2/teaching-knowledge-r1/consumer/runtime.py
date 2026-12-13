"""Verified read-only Learn-KG teaching consumer, Python library.
Inputs: frozen B049 ZIP, exact accepted teaching package root, immutable auxiliary roots.
No model, network, persistent SQLite, learner state or official scoring.
"""
from __future__ import annotations
import collections,contextlib,hashlib,json,pathlib,sqlite3,subprocess,sys,tempfile,zipfile
P=pathlib.Path
ROOT="docs/implementation/v0.1.2/teaching-knowledge-r1"
ARCHIVE="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
ARCHIVE_MANIFEST="9b02b8d100f2ba357ccf4471c646205d815fe5605583c20d13a56213f067231b"
CATALOG="50716746450e51c84677000f5013b309d1f7d8c284a5203971bb762df93f20e3"
BASE="8e7c424fe2089c8f65cff3158baf07ee4bf2450a"
FILES=("content/form/form-records.jsonl","content/skills/skills-records.jsonl","relations/relation-dispositions.jsonl")
COUNTS=(79,129,268)
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def restore(archive,dest):
 if sha(archive)!=ARCHIVE:raise ValueError("archive hash mismatch")
 with zipfile.ZipFile(archive) as z:
  a=z.infolist()
  if len(a)!=243 or len({i.filename for i in a})!=243 or any(i.is_dir() or P(i.filename).is_absolute() or ".." in P(i.filename).parts or (i.external_attr>>16)&0o170000==0o120000 for i in a):raise ValueError("unsafe archive")
  z.extractall(dest)
 if sha(dest/"manifest.json")!=ARCHIVE_MANIFEST:raise ValueError("archive manifest hash mismatch")
 m=json.loads((dest/"manifest.json").read_bytes())
 if len(m["files"])!=242 or set(m["files"])|{"manifest.json"}!={str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()}:raise ValueError("archive denominator")
 for path,h in m["files"].items():
  p=(dest/path).resolve(strict=True)
  if not p.is_relative_to(dest.resolve()) or sha(p)!=h:raise ValueError("archive payload mismatch")
 if sha(dest/"canonical/import-catalog.json")!=CATALOG:raise ValueError("canonical catalog mismatch")
 return dest/"canonical"
def collect_aux(records):
 def walk(x):
  if isinstance(x,dict):
   if set(x)=={"commit","path","sha256","json_pointer","expected_id"}:yield (x["commit"],x["path"],x["sha256"])
   else:
    for v in x.values():yield from walk(v)
  elif isinstance(x,list):
   for v in x:yield from walk(v)
 return sorted(set(walk(records)))
def materialize_git_aux(package,checkout,output):
 """Read exact Git objects (no branch guesses). Source lock is committed with the package."""
 package,checkout,output=map(P,(package,checkout,output))
 lock=json.loads((package/"consumer/source-lock.json").read_bytes())
 if lock["accepted_base"]!=BASE:raise ValueError("wrong accepted base")
 for entry in lock["accepted_files"]:
  p=entry["path"];b=subprocess.check_output(["git","-C",str(checkout),"show",BASE+":"+ROOT+"/"+p])
  if hashlib.sha256(b).hexdigest()!=entry["sha256"] or (package/p).read_bytes()!=b:raise ValueError("accepted file differs")
 for a in lock["auxiliary"]:
  p=output/a["commit"]/a["path"];p.parent.mkdir(parents=True,exist_ok=True)
  b=subprocess.check_output(["git","-C",str(checkout),"show",a["commit"]+":"+a["path"]])
  if hashlib.sha256(b).hexdigest()!=a["sha256"]:raise ValueError("auxiliary pin")
  p.write_bytes(b)
def verified_audio(path,receipt):
 """Actual source identity and both bounded decoded media windows; never a fresh semantic listening review."""
 if path is None:return None
 p=P(path)
 if sha(p)!=receipt["source_sha256"] or p.stat().st_size!=receipt["source_bytes"]:raise ValueError("actual audio source mismatch")
 windows=[]
 for w in receipt["windows"]:
  a,b=w["window_seconds"]
  pcm=subprocess.check_output(["ffmpeg","-v","error","-nostdin","-ss",str(a),"-i",str(p),"-t",str(b-a),"-map","0:a:0","-ac","1","-ar","16000","-f","s16le","-"])
  h=hashlib.sha256(pcm).hexdigest()
  if len(pcm)//2!=w["decoded_samples"] or h!=w["pcm_sha256"] or not any(pcm):raise ValueError("actual audio decode differs")
  windows.append({"id":w["id"],"role":w["role"],"window_seconds":[a,b],"pcm_sha256":h,"samples":len(pcm)//2})
 if len(windows)!=2 or windows[0]["role"]!="SUPPORT" or windows[1]["role"]!="INDEPENDENT" or windows[0]["window_seconds"][1]>=windows[1]["window_seconds"][0] or windows[0]["pcm_sha256"]==windows[1]["pcm_sha256"]:raise ValueError("audio independence")
 return {"source_sha256":receipt["source_sha256"],"windows":windows,"status":"ACTUAL_DECODE_VERIFIED","learner_effect":"NOT_TESTED","semantic_review":"INHERITED_TK04"}
class Consumer:
 def __init__(self,archive,package,aux_root,audio=None):
  self.archive=P(archive);self.package=P(package);self.aux_root=P(aux_root);self.audio_path=audio
  self.im=None;self.temp=None;self.connections=[];self.closed_receipt=None
 def __enter__(self):
  try:return self.open()
  except BaseException:
   self.close();raise
 def open(self):
  if self.temp is not None:raise ValueError("already open")
  self.temp=tempfile.TemporaryDirectory(prefix="learnkg-tk06-")
  canonical=restore(self.archive,P(self.temp.name))
  sys.path.insert(0,str(self.package/"validation"));import teaching_contract as tc
  sys.path.insert(0,str(self.package/"relations"));from relation_adapter import RelationAdapter
  sys.path.insert(0,str(canonical));from tools.knowledge_import import importer as imp
  self.tc=tc;self.canonical=canonical
  lock=tc.strict_json(tc.inside(self.package,"consumer/source-lock.json").read_bytes())
  if lock["accepted_base"]!=BASE:raise ValueError("accepted base mismatch")
  expected={x["path"]:x["sha256"] for x in lock["accepted_files"]}
  required=set(FILES)|{"validation/teaching_contract.py","contract/teaching-record.schema.json","contract/teaching-manifest.schema.json","intake/legacy-migration-inventory.json","research/coverage-input-matrix.json","content/form/coverage-input.json","content/skills/coverage-input.json","content/skills/media-receipt.json","relations/migration-index.json","relations/relation_adapter.py","relations/context-query-contract.json"}
  if set(expected)!=required or len(expected)!=len(lock["accepted_files"]):raise ValueError("accepted input lock denominator")
  for p,h in expected.items():
   if sha(tc.inside(self.package,p))!=h:raise ValueError("accepted file hash: "+p)
  cat=tc.strict_json((canonical/"import-catalog.json").read_bytes())
  if tuple(cat["target"])!=("chinese","0.1.1-hsk-integrated-r5-batch032-candidate") or len(cat["catalog"])!=19:raise ValueError("canonical target")
  imp.DB01=canonical/cat["schema_dir"];imp.IF01=canonical/cat["interface"]
  pins={};self.payloads={}
  for p in cat["catalog"]:
   mf=tc.inside(canonical,p["path"])
   if sha(mf)!=p["sha256"]:raise ValueError("canonical package manifest")
   identity=(p["package_id"],p["version"])
   pins[identity]=imp.ManifestPin(p["path"],p["sha256"])
   for f in tc.strict_json(mf.read_bytes())["files"]:
    if f["format"]!="JSONL_RECORDS":continue
    raw=tc.inside(mf.parent,f["path"]).read_bytes()
    if tc.digest(raw)!=f["sha256"]:raise ValueError("canonical JSONL hash")
    for ln in raw.splitlines():
     r=tc.strict_json(ln);k=(*identity,r["kind"],r["owner"],r["stable_id"])
     if k in self.payloads:raise ValueError("duplicate canonical payload")
     self.payloads[k]=r
  self.im=imp.Importer(canonical,mode="research",catalog=pins);self.im.run(tuple(cat["target"]))
  self.connections=list(self.im.connections.values())
  if len(self.connections)!=19 or self.im.connections[tuple(cat["target"])].execute("select count(*) from local_registry").fetchone()!=(53808,):raise ValueError("actual registry denominator")
  self.before=[c.total_changes for c in self.connections]
  self.registry=tc.Registry(self.im.connections,sha(canonical/"import-catalog.json"))
  rows=[tc.strict_json(ln) for f in FILES for ln in tc.inside(self.package,f).read_bytes().splitlines()]
  if len(rows)!=476 or [len(tc.inside(self.package,f).read_bytes().splitlines()) for f in FILES]!=list(COUNTS):raise ValueError("sidecar input denominator")
  refs=collect_aux(rows)
  locked=[(r["commit"],r["path"],r["sha256"]) for r in lock["auxiliary"]]
  if refs!=sorted(locked):raise ValueError("auxiliary lock mismatch")
  roots={}
  for commit,path,h in refs:
   root=self.aux_root/commit
   if sha(tc.inside(root,path))!=h:raise ValueError("immutable auxiliary hash mismatch")
   roots[commit]=root
  self.aux=tc.Aux(roots)
  inv=tc.strict_json(tc.inside(self.package,"intake/legacy-migration-inventory.json").read_bytes())
  old={tc.key(x["old_ref"]):x["old_record_sha256"] for group in ("relations","claims","condition_specs") for x in inv[group]}
  if len(old)!=134:raise ValueError("legacy inventory denominator")
  self.pins={"canonical_archive":sha(self.archive),"canonical_archive_manifest":sha(canonical.parent/"manifest.json"),"canonical_catalog":self.registry.input_pin_sha256,"accepted_source_lock":sha(self.package/"consumer/source-lock.json")}
  self.pins.update({"accepted:"+k:v for k,v in expected.items()})
  self.pins.update({"aux:"+c+":"+p:h for c,p,h in refs})
  # Manifest is exact input lock + file hashes; no external unverified receipt allowlist.
  self.sidecar=tc.load_package(self.package,self.registry,self.aux,self.pins,old_inventory=old)
  self.rows=list(self.sidecar.records.values());self.old_inventory=old
  self.migration=tc.strict_json(tc.inside(self.package,"relations/migration-index.json").read_bytes())
  contract=tc.strict_json(tc.inside(self.package,"relations/context-query-contract.json").read_bytes())
  for e in self.migration["entries"]:
   d=self.sidecar.local(e["disposition_ref"],"RelationDisposition")
   if d["old_ref"]!=e["old_ref"] or d["old_payload_sha256"]!=e["old_payload_sha256"] or d["disposition"]!=e["disposition"] or e["new_ref"] not in d["new_refs"]:raise ValueError("migration cross-reference")
  self.relations=RelationAdapter(self.payloads,self.registry,self.migration,contract)
  self.audio=verified_audio(self.audio_path,tc.strict_json(tc.inside(self.package,"content/skills/media-receipt.json").read_bytes()))
  return self
 def teaching(self,goal,category,level,context):
  # Exact frozen lookup; caller context is a declared observation, not a verified human event.
  r=self.sidecar.lookup(goal,category,level,context)
  if r["status"]=="MATCHED_CANDIDATE" and category=="listening" and self.audio is None:
   return {"status":"HOLD","reason":"actual audio unavailable; no text proxy","evidence_refs":r["evidence_refs"],"matches":[]}
  return r
 def explain(self,goal,category,level,context):
  r=self.teaching(goal,category,level,context)
  return {"query":r,"evidence":[self.sidecar.local(e,"Evidence") for e in r["evidence_refs"]],"learner_effect":"NOT_TESTED","execution_observation":"NOT_OBSERVED"}
 def execution_preflight(self,goal,category,level,context):
  r=self.teaching(goal,category,level,context)
  if r["status"]!="MATCHED_CANDIDATE":return {"status":r["status"],"query":r,"actual_modality":None,"learner_effect":"NOT_TESTED"}
  mods={c["modality"] for m in r["matches"] for c in m["cases"]}
  if "LIVE_SPEECH_REQUIRED" in mods:
   # Role card availability and a declared live-speech context are insufficient.
   return {"status":"HOLD","query":r,"actual_modality":None,"reason":"requires facilitator-witnessed private material distribution and actual live interaction; not observed","learner_effect":"NOT_TESTED"}
  actual="ACTUAL_AUDIO" if "ACTUAL_AUDIO_REQUIRED" in mods else "KEYBOARD" if mods=={"KEYBOARD"} else "TEXT" if mods=={"TEXT"} else None
  return {"status":"MATERIAL_READY" if actual else "HOLD","query":r,"actual_modality":actual,"learner_effect":"NOT_TESTED"}
 def relation(self,typ,from_ref,to_ref,context):
  return self.relations.lookup(typ,from_ref,to_ref,context)
 def canonical_record(self,ref):
  if not isinstance(ref,dict) or set(ref)!=set(self.tc.KEYS) or not all(isinstance(ref[k],str) and ref[k] for k in self.tc.KEYS):return {"status":"REJECT_INVALID_REF","record":None}
  st=self.registry.get(ref);r=self.payloads.get(self.tc.key(ref))
  if st is None or r is None or r["status"]!=st:return {"status":"REJECT_INVALID_REF","record":None}
  return {"status":st,"record":r}
 def close(self):
  try:
   if self.im is not None:
    if self.connections and hasattr(self,"before"):
     for c in self.connections:
      if c.execute("pragma query_only").fetchone()!=(1,) or c.execute("pragma integrity_check").fetchone()!=("ok",) or c.execute("pragma foreign_key_check").fetchall() or any(r[2] for r in c.execute("pragma database_list")):raise ValueError("canonical integrity/read-only/memory check")
     if [c.total_changes for c in self.connections]!=self.before:raise ValueError("canonical mutations")
    self.im.close()
    closed=0
    for c in self.connections:
     try:c.execute("select 1")
     except sqlite3.ProgrammingError:closed+=1
     else:raise ValueError("connection not closed")
    if self.im.connections:raise ValueError("registry not closed")
    self.closed_receipt={"connections_closed":closed,"canonical_mutations":0,"persistent_sqlite":False}
  finally:
   if self.im is not None:self.im.close()
   if self.temp is not None:self.temp.cleanup()
   self.temp=None;self.im=None
 def __exit__(self,*args):self.close()
