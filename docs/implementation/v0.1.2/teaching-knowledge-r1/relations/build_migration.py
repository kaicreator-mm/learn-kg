#!/usr/bin/env python3
"""TK05 migration against actual frozen package and historical exact payloads.
Usage: build_migration.py canonical repo_root old_H03.jsonl old_query_relations.py output_dir
"""
import collections,hashlib,importlib.util,json,pathlib,sqlite3,sys
P=pathlib.Path
ROOT="docs/implementation/v0.1.2/teaching-knowledge-r1/"
BASE="be4f08e73a3eecbca3db63d853e13736af2d4afd"
OLD="0.1.2-hsk-integrated-b16"
NEW="0.1.1-hsk-integrated-r5-batch032-candidate"
OLD_SHA="bd808f43d9a86f0f7fc76b451255e607a44f9bbc712b5fd65c06c46ad4cf500a"
TYPES={"antonym_in_dimension":11,"near_synonym_comparison":7,"usage_contrast":7,"collocation_component":26}
GROUPS={"relations":"Relation","claims":"Claim","condition_specs":"ConditionSpec"}
def main():
 canonical,repo,legacy_file,old_adapter_file,out=map(P,sys.argv[1:]);out.mkdir(exist_ok=True)
 sys.path.insert(0,str(repo/ROOT/"validation"));import teaching_contract as tc
 from relation_adapter import RelationAdapter,choose,result,ref_ok,key
 sys.path.insert(0,str(canonical));from tools.knowledge_import import importer as imp
 def read(p):return tc.strict_json(p.read_bytes())
 def write(name,v):(out/name).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf8")
 def ref(r,p,v):return dict(package_id=p,version=v,kind=r["kind"],owner=r["owner"],stable_id=r["stable_id"])
 def norm(x):
  if isinstance(x,dict):
   y={k:norm(v) for k,v in x.items()}
   if ref_ok(y) and y["package_id"]=="chinese" and y["version"]==OLD:y["version"]=NEW
   return y
  if isinstance(x,list):return [norm(y) for y in x]
  return x
 def canon_set(xs):return {tc.payload_hash(x) for x in xs}
 def load_rows(raw,p,v):
  rr={}
  for ln in raw.splitlines():
   r=tc.strict_json(ln);k=key(ref(r,p,v));assert k not in rr;rr[k]=r
  return rr
 legacy_raw=legacy_file.read_bytes();assert tc.digest(legacy_raw)==OLD_SHA
 legacy=load_rows(legacy_raw,"chinese",OLD);assert len(legacy)==4462
 catalog=read(canonical/"import-catalog.json");assert tuple(catalog["target"])==("chinese",NEW)
 imp.DB01=canonical/catalog["schema_dir"];imp.IF01=canonical/catalog["interface"]
 pins={};records={}
 for x in catalog["catalog"]:
  p=canonical/x["path"];assert tc.digest(p.read_bytes())==x["sha256"]
  pins[(x["package_id"],x["version"])]=imp.ManifestPin(x["path"],x["sha256"])
  for f in read(p)["files"]:
   if f["format"]!="JSONL_RECORDS":continue
   b=(p.parent/f["path"]).read_bytes();assert tc.digest(b)==f["sha256"]
   rows=load_rows(b,x["package_id"],x["version"]);assert not records.keys()&rows.keys();records.update(rows)
 assert len(records)>=53808 and len(pins)==19
 im=imp.Importer(canonical,mode="research",catalog=pins);im.run(tuple(catalog["target"]));conns=list(im.connections.values());before=[c.total_changes for c in conns];assert len(conns)==19 and im.connections[tuple(catalog["target"])].execute("select count(*) from local_registry").fetchone()==(53808,)
 registry=tc.Registry(im.connections,tc.digest((canonical/"import-catalog.json").read_bytes()))
 inv_path=ROOT+"intake/legacy-migration-inventory.json";inv=read(repo/inv_path)
 old_hashes={key(x["old_ref"]):x["old_record_sha256"] for group in GROUPS for x in inv[group]};assert len(old_hashes)==134
 contract=read(repo/ROOT/"relations/context-query-contract.json")
 aux=tc.Aux({BASE:repo});sidecar=[];entries=[];provenance={};pointer_checks=set();expanded_claims=set();endpoints=set()
 def auxref(group,i,which,r):
  return dict(commit=BASE,path=inv_path,sha256=tc.digest((repo/inv_path).read_bytes()),json_pointer=f"/{group}/{i}/{which}",expected_id=r["stable_id"])
 def verify_provenance(row):
  assert row["provenance"]
  for x in row["provenance"]:
   path=x["source_path"];sha=x["source_sha256"];ptr=x["json_pointer"];assert x["source_status"]
   if (path,sha) not in provenance:
    f=tc.inside(canonical,path);raw=f.read_bytes();assert tc.digest(raw)==sha,(path,sha);provenance[(path,sha)]=tc.strict_json(raw)
   if (path,sha,ptr) not in pointer_checks:
    v=provenance[(path,sha)]
    if ptr:
     assert ptr.startswith("/")
     for t in ptr.split("/")[1:]:
      t=t.replace("~1","/").replace("~0","~");v=v[int(t)] if isinstance(v,list) else v[t]
    assert v is not None,(path,ptr)
    pointer_checks.add((path,sha,ptr))
 def verified(x,kind=None):
  assert ref_ok(x,kind);r=records[key(x)];assert r["kind"]==x["kind"] and r["owner"]==x["owner"] and registry.get(x)==r["status"]=="CANDIDATE",x
  return r
 def check_pair(x):
  old,new=x["old_ref"],x["candidate_ref"];assert new==norm(old)
  a,b=legacy[key(old)],verified(new);assert tc.payload_hash(a)==x["old_record_sha256"] and tc.payload_hash(b)==x["candidate_record_sha256"]
  return a,b
 def common(id,kind,provs,limit):
  return dict(stable_id=id,kind=kind,schema_version=tc.SCHEMA,package_id=tc.PACKAGE,version=tc.VERSION,owner="TK05",status="CANDIDATE",qualification="NONE",rights="HOLD",layer="HSK_PEDAGOGY",provenance_refs=provs,limitations=limit)
 try:
  for group,kind in GROUPS.items():
   for i,x in enumerate(inv[group]):
    old,new=x["old_ref"],x["candidate_ref"];assert old["kind"]==kind
    a,b=check_pair(x);an=norm(a);verify_provenance(a);verify_provenance(b)
    changed=sorted(k for k in an.keys()|b.keys() if an.get(k)!=b.get(k))
    related=[];newrefs=[new];details={};disp="REUSE"
    if changed:
     # Nine actual shared condition specs only append additional backlinks and provenance.
     assert kind=="ConditionSpec" and changed==["claim_refs","provenance"],(old,changed)
     assert canon_set(an["claim_refs"])<canon_set(b["claim_refs"]) and canon_set(an["provenance"])<canon_set(b["provenance"])
     extra=[q for q in b["claim_refs"] if q not in an["claim_refs"]]
     extrap=[p for p in b["provenance"] if p not in an["provenance"]]
     extra_rows=[verified(q,"Claim") for q in extra]
     for er in extra_rows:verify_provenance(er)
     assert all(any(p in er["provenance"] for er in extra_rows) for p in extrap)
     expanded_claims.update(key(q) for q in extra)
     details={"changed_fields":changed,"added_claim_refs":extra,"added_provenance":extrap,"clauses_unchanged":True,"combination_unknown_negative_boundary_unchanged":True,"extra_relations_activated":False}
     disp="REVISE";reason="共享条件规范追加已核定字节的Claim回链与来源；EQ/ALL、未知、否定边界及原Claim子集不变。仅修订映射记录，不把新增关系纳入历史51范围。"
    else:reason="新旧完整身份一一对应，仅精确版本重绑定后完整载荷相同；原条件、范围、候选状态和来源不变。"
    if kind=="Relation":
     assert b["direction"]=="DIRECTED" and not b["automatic_inverse"] and not b["automatic_transitive"] and b["negative_boundary"] and b["conditions"]
     assert b["relation_type"]==x["relation_type"] and b["relation_type"] in TYPES
     related=a["claim_refs"]+a["condition_refs"]
     assert all(key(q) in old_hashes for q in related)
     ep=[]
     for j,z in enumerate(x["endpoints"]):
      ea,eb=check_pair(z);assert norm(ea)==eb and z["candidate_ref"]==b[("from_ref","to_ref")[j]]
      verify_provenance(eb);endpoints.add(key(z["candidate_ref"]));ep.append(z["candidate_ref"])
     assert ep[0]!=ep[1]
     for q in b["claim_refs"]:verified(q,"Claim")
     for q in b["condition_refs"]:
      cs=verified(q,"ConditionSpec");assert set(map(key,b["claim_refs"]))<=set(map(key,cs["claim_refs"]))
      assert cs["combination"]=="ALL" and cs["unknown"]=="HOLD" and cs["clauses"] and all(cl["op"]=="EQ" and cl["field"] in contract["context_fields"] and cl["value"] in contract["context_fields"][cl["field"]]["allowed_values"] for cl in cs["clauses"])
     newrefs+=ep+b["claim_refs"]+b["condition_refs"]
     details={"endpoint_refs":ep,"claim_refs":b["claim_refs"],"condition_refs":b["condition_refs"],"relation_type":b["relation_type"],"endpoint_glosses":[records[key(q)]["gloss"] for q in ep],"conditions":b["conditions"],"negative_boundary":b["negative_boundary"]}
    elif kind=="ConditionSpec":
     related=a["claim_refs"];assert all(key(q) in old_hashes for q in related)
     newrefs+=norm(related)
     for q in b["claim_refs"]:verified(q,"Claim")
    elif kind=="Claim":
     assert a["statement"]==b["statement"] and a["negative_boundary"]==b["negative_boundary"] and a["source_status"]==b["source_status"]
     details={"statement":b["statement"],"conditions":b["conditions"],"negative_boundary":b["negative_boundary"],"source_status":b["source_status"]}
    ar=auxref(group,i,"old_ref",old);nr=auxref(group,i,"candidate_ref",new);assert aux.get(ar)==old and aux.get(nr)==new
    eid="TK.TK05.E."+old["stable_id"];did="TK.TK05.D."+old["stable_id"]
    limit=["仅历史B16 HSK1–3限定候选迁移，不授专业正式资格、真实学习效果、权利或官方分数。","不生成逆向实体、传递闭包或新关系；当前规范数据不修改。",b["negative_boundary"]]
    ev={**common(eid,"Evidence",[ar,nr],limit),"source_id":old["stable_id"],"source_ref":ar,"evidence_kind":"SOURCE_FACT","reading_scope":"TK00 exact inventory and actual restored old/new record payloads, canonical source path SHA/pointer readback.","claim_summary":reason,"applicability":"限该精确记录及当前冻结catalog，不推广其他义项或关系。","population":"非学习者实验","method":"完整五元身份、版本重绑定、实际registry、原新载荷与来源定位对照","outcome_limit":"只验证迁移及边界，不提升历史CANDIDATE状态。","conflicting_evidence_refs":[]}
    item={**common(did,"RelationDisposition",[ar,nr],limit),"old_ref":old,"old_payload_sha256":x["old_record_sha256"],"related_old_refs":related,"new_refs":newrefs,"disposition":disp,"reason":reason,"semantic_diff":json.dumps(details,ensure_ascii=False,sort_keys=True,separators=(",",":")) if details else "仅版本重绑定；无语义变化。","evidence_refs":[tc.own(ev)],"reviewer_subject":"INDEPENDENT_SCOPED_REVIEW_PENDING"}
    sidecar.extend([ev,item])
    ent={"old_ref":old,"new_ref":new,"old_payload_sha256":x["old_record_sha256"],"new_payload_sha256":x["candidate_record_sha256"],"disposition":disp,"disposition_ref":tc.own(item),"details":details}
    if kind=="Relation":ent.update(endpoint_refs=details["endpoint_refs"],claim_refs=details["claim_refs"],condition_refs=details["condition_refs"])
    entries.append(ent)
  assert len(endpoints)==86 and len(entries)==134
  assert collections.Counter(e["disposition"] for e in entries)=={"REUSE":125,"REVISE":9}
  assert collections.Counter(e["details"]["relation_type"] for e in entries if e["new_ref"]["kind"]=="Relation")==TYPES
  tc.Sidecar(sidecar,registry,aux,old_hashes)
  migration={"scope":"LEGACY_B16_51_51_32","canonical_catalog_sha256":registry.input_pin_sha256,"old_h03_sha256":OLD_SHA,"rights":"HOLD","qualification":"RESEARCH_ONLY","entries":entries}
  adapter=RelationAdapter(records,registry,migration,contract)
  spec=importlib.util.spec_from_file_location("legacy_relation_adapter",old_adapter_file);oldmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(oldmod)
  checks=[];types=collections.Counter();shape=contract["output"]["response_shapes"]
  def assert_shape(v):
   s=shape[v["query_status"]];assert set(v)==set(s["required_fields"]) and v["context_result"]==s["context_result"] and v["status"] in s["status_values"]
   if v["query_status"]=="FOUND":
    assert v["status"]=="CANDIDATE" and not v["inverse_materialized"] and not v["transitive_closure"]
    for label,k in (("claims[]","claims"),("condition_specs[]","condition_specs")):
     assert v[k] and all(set(x)==set(contract["output"]["found_nested_required_fields"][label]) for x in v[k])
    assert set(v["relation"])==set(contract["output"]["found_nested_required_fields"]["relation"])
   else:assert set(v)=={"query_status","context_result","status"} and v["status"] is None
  def check(e,label,a,b,ctx,expected):
   typ=e["details"]["relation_type"];v=adapter.lookup(typ,a,b,ctx);assert_shape(v);assert v["query_status"]==expected,(e["new_ref"]["stable_id"],label,v["query_status"],expected)
   checks.append({"relation":e["new_ref"],"journey":label,"from_ref":a,"to_ref":b,"context":ctx,"status":v["query_status"],"result_sha256":tc.payload_hash(v)})
   return v
  for e in entries:
   if e["new_ref"]["kind"]!="Relation":continue
   r=records[key(e["new_ref"])];a,b=e["endpoint_refs"];typ=r["relation_type"];types[typ]+=1
   ctx={}
   for cr in e["condition_refs"]:
    for cl in records[key(cr)]["clauses"]:assert cl["field"] not in ctx or ctx[cl["field"]]==cl["value"];ctx[cl["field"]]=cl["value"]
   field=next(iter(ctx));wrong=next(v for v in contract["context_fields"][field]["allowed_values"] if v!=ctx[field])
   v=check(e,"positive",a,b,ctx,"FOUND");assert v["relation"]["stable_id"]==r["stable_id"] and v["claim_refs"]==r["claim_refs"] and v["condition_refs"]==r["condition_refs"]
   oldr=legacy[key(e["old_ref"])]
   prev=oldmod.lookup_relation(legacy.values(),typ,oldr["from_ref"],oldr["to_ref"],ctx,{"relation_types":TYPES},contract);assert prev["query_status"]=="FOUND"
   baseline=norm(prev)
   # Shared condition expansion is the sole allowed observable payload delta.
   for x,y in zip(baseline["condition_specs"],v["condition_specs"]):
    assert all(x[k]==y[k] for k in x if k not in ("claim_refs","provenance"))
    assert canon_set(x["claim_refs"])<=canon_set(y["claim_refs"]) and canon_set(x["provenance"])<=canon_set(y["provenance"])
   assert {k:x for k,x in baseline.items() if k!="condition_specs"}=={k:x for k,x in v.items() if k!="condition_specs"}
   check(e,"reverse",b,a,ctx,"FOUND" if typ in adapter.symmetric else "NO_MATCH")
   check(e,"mismatch",a,b,{**ctx,field:wrong},"NOT_APPLICABLE")
   check(e,"missing",a,b,{k:x for k,x in ctx.items() if k!=field},"HOLD_MISSING_CONTEXT")
   check(e,"unknown",a,b,{**ctx,field:"UNRECOGNIZED_VALUE"},"HOLD")
   for f,bad in (("version",OLD),("owner","INVALID"),("kind","Claim"),("package_id","INVALID")):check(e,"invalid_"+f,{**a,f:bad},b,ctx,"REJECT_INVALID_ENDPOINT")
  assert types==TYPES
  first=next(e for e in entries if e["new_ref"]["kind"]=="Relation");r=records[key(first["new_ref"])];a,b=first["endpoint_refs"];typ=r["relation_type"];ctx={cl["field"]:cl["value"] for q in first["condition_refs"] for cl in records[key(q)]["clauses"]}
  v=adapter.lookup("UNSUPPORTED",a,b,ctx);assert_shape(v);assert v["query_status"]=="REJECT_UNSUPPORTED_RELATION_TYPE"
  # Branch-test conflict with a duplicated eligible actual result; not a claimed real corpus conflict.
  match=adapter.lookup(typ,a,b,ctx);conflict=choose([match,match],[]);assert_shape(conflict);assert conflict["query_status"]=="HOLD_CONFLICT"
  assert choose([match],["HOLD"])==result("HOLD")
  assert choose([match],["HOLD_MISSING_CONTEXT"])==result("HOLD_MISSING_CONTEXT")
  # Each supported shape exercises the complete adapter's conflict path using
  # controlled duplicate enumeration of an actual candidate, not a corpus conflict.
  shape_checks=[]
  for typ2 in TYPES:
   e=next(e for e in entries if e["new_ref"]["kind"]=="Relation" and e["details"]["relation_type"]==typ2)
   x,y=e["endpoint_refs"];context={cl["field"]:cl["value"] for q in e["condition_refs"] for cl in records[key(q)]["clauses"]}
   pair=(typ2,adapter.pair(typ2,x,y));original=list(adapter.pairs[pair]);assert len(original)==1
   try:
    adapter.pairs[pair]=original+original
    c=adapter.lookup(typ2,x,y,context);assert_shape(c);assert c["query_status"]=="HOLD_CONFLICT"
   finally:adapter.pairs[pair]=original
   n=adapter.lookup(typ2,x,x,context);assert_shape(n);assert n["query_status"]=="NO_MATCH"
   shape_checks.append({"relation_type":typ2,"actual_relation_ref":e["new_ref"],"conflict_test_only_duplicate_enumeration":c,"no_self_inference":n})

  # Simulate a held disposition on actual migrated row; no source/registry mutation.
  import copy
  held=copy.deepcopy(migration);next(x for x in held["entries"] if x["new_ref"]==first["new_ref"])["disposition"]="HOLD"
  h=RelationAdapter(records,registry,held,contract).lookup(typ,a,b,ctx);assert_shape(h);assert h["query_status"]=="HOLD"
  for c in conns:assert c.execute("pragma query_only").fetchone()==(1,) and c.execute("pragma integrity_check").fetchone()==("ok",) and not c.execute("pragma foreign_key_check").fetchall()
  assert [c.total_changes for c in conns]==before
 finally:im.close()
 for c in conns:
  try:c.execute("select 1")
  except sqlite3.ProgrammingError:pass
  else:raise AssertionError("connection remained open")
 assert not im.connections
 sidecar.sort(key=tc.key);(out/"relation-dispositions.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for x in sidecar),encoding="utf8")
 write("migration-index.json",migration)
 receipt={"status":"PASS_TK05_ACTUAL_SCOPED_RELATION_MIGRATION","canonical_catalog_sha256":registry.input_pin_sha256,"relations":51,"claims":51,"condition_specs":32,"distinct_endpoints":86,"dispositions":{"REUSE":125,"REVISE":9,"HOLD":0},"relation_types":TYPES,"symmetric_reverse":25,"ordered_reverse":26,"extra_condition_claim_identities_verified":len(expanded_claims),"provenance_path_sha_pairs":len(provenance),"provenance_pointer_checks":len(pointer_checks),"actual_relation_checks":len(checks),"checks":checks,"historical_positive_differential":51,"per_type_conflict_and_no_inference_checks":shape_checks,"synthetic_branch_checks":{"conflict":conflict,"valid_plus_held":result("HOLD"),"valid_plus_missing":result("HOLD_MISSING_CONTEXT"),"held_disposition":h},"unsupported_type":v,"records":len(sidecar),"canonical_mutations":0,"connections_closed":19,"rights":"HOLD","qualification":"RESEARCH_ONLY","independent_review":"NOT_RUN","limits":["No new relation activation outside fixed 51, no inverse materialization or transitive closure.","9 changed shared conditions add actual verified claim backlinks and provenance only; extra claims not promoted by relation query.","Historical candidate status retained; no professional/learner/official qualification.","Conflict branch uses duplicate actual positive result as test-only competing result; no corpus conflict claim."]}
 write("validation-receipt.json",receipt)
 print(json.dumps({k:v for k,v in receipt.items() if k not in ("checks","synthetic_branch_checks","limits","unsupported_type","per_type_conflict_and_no_inference_checks")},ensure_ascii=False))
if __name__=="__main__":main()
