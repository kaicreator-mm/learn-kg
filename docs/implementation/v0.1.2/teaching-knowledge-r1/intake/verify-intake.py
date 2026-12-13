#!/usr/bin/env python3
"""TK00 exact source inventory; never modifies imported canonical data."""
import argparse, hashlib, json, pathlib, sqlite3, subprocess, sys, zipfile, collections, os
P=pathlib.Path
def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def ref_for(r,p,v):return {"package_id":p,"version":v,"kind":r["kind"],"owner":r["owner"],"stable_id":r["stable_id"]}
def key(r):return tuple(r[k] for k in ("package_id","version","kind","owner","stable_id"))
def main():
 ap=argparse.ArgumentParser();ap.add_argument("archive",type=P);ap.add_argument("legacy_h03",type=P);ap.add_argument("work",type=P);a=ap.parse_args()
 assert a.archive.stat().st_size==7762457
 assert sha(a.archive.read_bytes())=="2b259e4fdf1bd79e77ad2009d945060b3423759c689858cd77fdd33e2a63cd0d"
 root=a.work/"restore";root.mkdir()
 with zipfile.ZipFile(a.archive) as z:
  files=z.infolist();assert len(files)==243 and len({i.filename for i in files})==243
  assert all(not i.is_dir() and not P(i.filename).is_absolute() and ".." not in P(i.filename).parts and (i.external_attr>>16)&0o170000!=0o120000 for i in files)
  z.extractall(root)
 m=json.loads((root/"manifest.json").read_text())
 assert sha((root/"manifest.json").read_bytes())=="9b02b8d100f2ba357ccf4471c646205d815fe5605583c20d13a56213f067231b"
 assert len(m["files"])==242 and set(m["files"])|{"manifest.json"}=={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
 for p,h in m["files"].items():assert (root/p).resolve().is_relative_to(root.resolve()) and sha((root/p).read_bytes())==h,p
 c=root/"canonical"; catalog=json.loads((c/"import-catalog.json").read_text())
 assert len(catalog["catalog"])==19 and catalog["expected_records"]==53808
 old_version="0.1.2-hsk-integrated-b16"; target=tuple(catalog["target"])
 assert target==("chinese","0.1.1-hsk-integrated-r5-batch032-candidate")
 raw=a.legacy_h03.read_bytes(); assert sha(raw)=="bd808f43d9a86f0f7fc76b451255e607a44f9bbc712b5fd65c06c46ad4cf500a"
 legacy={}
 for line in raw.splitlines():
  r=json.loads(line); k=key(ref_for(r,"chinese",old_version)); assert k not in legacy; legacy[k]=r
 assert len(legacy)==4462
 types={"antonym_in_dimension":11,"near_synonym_comparison":7,"usage_contrast":7,"collocation_component":26}
 rels=[r for r in legacy.values() if r.get("relation_type") in types]
 assert collections.Counter(r["relation_type"] for r in rels)==types
 claim_refs={key(x) for r in rels for x in r["claim_refs"]}; cond_refs={key(x) for r in rels for x in r["condition_refs"]}
 assert len(claim_refs)==51 and len(cond_refs)==32 and all(k in legacy for k in claim_refs|cond_refs)
 assert all(k[2]=="Claim" for k in claim_refs) and all(k[2]=="ConditionSpec" for k in cond_refs)
 assert {key(x) for k in cond_refs for x in legacy[k]["claim_refs"]}==claim_refs
 records={}
 for p in catalog["catalog"]:
  mf=c/p["path"]; assert sha(mf.read_bytes())==p["sha256"]
  package=json.loads(mf.read_text()); assert (package["package_id"],package["version"])==(p["package_id"],p["version"])
  for entry in package["files"]:
   if entry["format"]!="JSONL_RECORDS": continue
   b=(mf.parent/entry["path"]).read_bytes();assert sha(b)==entry["sha256"]
   for line in b.splitlines():
    r=json.loads(line); k=key(ref_for(r,p["package_id"],p["version"])); assert k not in records; records[k]=r
 sys.path.insert(0,str(c))
 from tools.knowledge_import import importer as imp
 imp.DB01=c/catalog["schema_dir"];imp.IF01=c/catalog["interface"]
 pins={(p["package_id"],p["version"]):imp.ManifestPin(p["path"],p["sha256"]) for p in catalog["catalog"]}
 im=imp.Importer(c,mode="research",catalog=pins)
 checked=collections.Counter(); state_counts={}; db_receipt={}
 def actual(ref):
  k=key(ref);p=k[:2];db=im.connections.get(p)
  if db is None:return False
  # Registry identity is per-package connection; inspect schema, never use stable_id alone.
  cols={x[1] for x in db.execute("pragma table_info(local_registry)")}
  assert {"stable_id","kind","owner","status"}<=cols,cols
  fields=["stable_id","kind","owner"]
  vals=[ref[f] for f in fields]
  if "package_id" in cols:fields.append("package_id");vals.append(ref["package_id"])
  if "version" in cols:fields.append("version");vals.append(ref["version"])
  found=db.execute("select status from local_registry where "+" and ".join(f+'=?' for f in fields),vals).fetchall()
  assert len(found)<=1
  if found:
   assert k in records and found[0][0]==records[k]["status"]
  checked["registry_lookups"]+=1
  return bool(found)
 def norm(x):
  if isinstance(x,dict):
   y={k:norm(v) for k,v in x.items()}
   if set(y)=={"package_id","version","kind","owner","stable_id"} and y["package_id"]=="chinese" and y["version"]==old_version:y["version"]=target[1]
   return y
  if isinstance(x,list):return [norm(y) for y in x]
  return x
 def lookup(old):
  k=key(old);assert k in legacy
  new={**old,"version":target[1]}
  nk=key(new); r=records.get(nk);exists=actual(new)
  assert exists==(r is not None)
  if r is None:state="NO_EXACT_IDENTITY_CANDIDATE_HOLD"
  elif r.get("status")=="HOLD":state="EXACT_IDENTITY_HELD"
  elif norm(legacy[k])==r:state="EXACT_IDENTITY_PAYLOAD_EQUAL_AFTER_VERSION_REBIND"
  else:state="EXACT_IDENTITY_PAYLOAD_CHANGED_REVIEW_REQUIRED"
  return {"old_ref":old,"old_record_sha256":sha(canonical(legacy[k])),"candidate_ref":new if r is not None else None,"candidate_record_sha256":sha(canonical(r)) if r is not None else None,"candidate_status":r.get("status") if r else None,"inventory_status":state,"semantic_disposition":"NOT_PERFORMED_TK05"}
 try:
  im.run(target);db=im.connections[target]
  assert db.execute("select count(*) from local_registry").fetchone()==(53808,)
  state_counts=dict(db.execute("select status,count(*) from local_registry group by status"));assert state_counts=={"CANDIDATE":52350,"HOLD":1458}
  assert len(im.connections)==19
  before={k:d.total_changes for k,d in im.connections.items()}
  for k,d in im.connections.items():
   assert d.execute("pragma integrity_check").fetchone()==("ok",) and not d.execute("pragma foreign_key_check").fetchall() and d.execute("pragma query_only").fetchone()==(1,)
   assert d.execute("pragma foreign_keys").fetchone()==(1,)
   assert not any(x[2] for x in d.execute("pragma database_list"))
   db_receipt["/".join(k)]={"records":d.execute("select count(*) from local_registry").fetchone()[0],"integrity":"ok","fk":"PASS","query_only":True}
  rows=[]; endpoints={}
  for r in sorted(rels,key=lambda x:x["stable_id"]):
   item=lookup(ref_for(r,"chinese",old_version)); item["relation_type"]=r["relation_type"]; item["claim_refs"]=r["claim_refs"];item["condition_refs"]=r["condition_refs"];item["provenance"]=[{k:v for k,v in p.items() if k in {"source_path","source_sha256","json_pointer","source_status"}} for p in r["provenance"]]
   item["endpoints"]=[]
   for x in (r["from_ref"],r["to_ref"]):
    k=key(x)
    if k not in endpoints:endpoints[k]=lookup(x)
    item["endpoints"].append(endpoints[k])
   rows.append(item)
  claims=[lookup(ref_for(legacy[k],"chinese",old_version)) for k in sorted(claim_refs)]
  conditions=[lookup(ref_for(legacy[k],"chinese",old_version)) for k in sorted(cond_refs)]
  sample=next(x["candidate_ref"] for x in endpoints.values() if x["candidate_ref"])
  assert actual(sample) and not actual({**sample,"version":old_version}) and not actual({**sample,"owner":"INVALID_OWNER"}) and not actual({**sample,"kind":"INVALID_KIND"}) and not actual({**sample,"package_id":"INVALID_PACKAGE"})
  dep=next(k for k in records if k[:2]!=target); dep_ref=dict(zip(("package_id","version","kind","owner","stable_id"),dep));assert actual(dep_ref)
  assert not actual({**dep_ref,"package_id":target[0],"version":target[1]})
  assert all(d.total_changes==before[k] for k,d in im.connections.items())
  endpoint_counts=dict(collections.Counter(x["inventory_status"] for x in endpoints.values()))
  receipt={"status":"PASS_TK00_INVENTORY_VALIDATION_NOT_SEMANTIC_MIGRATION","archive_sha256":sha(a.archive.read_bytes()),"manifest_files_verified":242,"archive_files":243,"target":list(target),"packages":19,"canonical_records":53808,"record_status_counts":state_counts,"source_paths":catalog["source_paths"],"catalog":catalog["catalog"],"connections":db_receipt,"relation_types":types,"legacy_h03_sha256":sha(raw),"relations":len(rows),"claims":len(claims),"condition_specs":len(conditions),"endpoint_unique":len(endpoints),"endpoint_inventory_counts":endpoint_counts,"representative_target_ref":sample,"representative_dependency_ref":dep_ref,"wrong_version_owner_kind_package_and_dependency_connection_rejected":True,"registry_lookup_count":checked["registry_lookups"],"canonical_mutation_count":0,"rights":"HOLD","qualification":"RESEARCH_ONLY","legacy_head":"2bad0870bfb2e2340519e4f5e04e2d5fbc485867","semantic_disposition":"NOT_PERFORMED_TK05","limits":["Identity and payload comparison only; no semantic equivalence or migrated relation qualification.","Source/claim scope remains historical; H01–H05 retained."]}
 finally:
  im.close()
 for d in im.connections.values():
  try:d.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("connection not closed")
 receipt["connections_closed"]=True
 (a.work/"recovery-receipt.json").write_bytes(canonical(receipt)+b"\n")
 (a.work/"legacy-migration-inventory.json").write_bytes(canonical({"relations":rows,"claims":claims,"condition_specs":conditions})+b"\n")
 print(json.dumps({k:v for k,v in receipt.items() if k not in {"catalog","connections","representative_target_ref","representative_dependency_ref"}},ensure_ascii=False))
if __name__=="__main__": main()
