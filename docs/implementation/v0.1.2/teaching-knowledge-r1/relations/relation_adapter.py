"""Exact-ref bounded legacy-relation adapter. Read-only canonical payloads, no inference."""
from __future__ import annotations
import collections,json
KEYS=("package_id","version","kind","owner","stable_id")
TYPES=("antonym_in_dimension","near_synonym_comparison","usage_contrast","collocation_component")
def key(r):return tuple(r[k] for k in KEYS)
def ref_ok(r,kind=None):
 return isinstance(r,dict) and set(r)==set(KEYS) and all(isinstance(r[k],str) and r[k] for k in KEYS) and (kind is None or r["kind"]==kind)
def result(s,ctx=None):return {"query_status":s,"context_result":ctx or s,"status":None}
def choose(matches,holds):
 if len(matches)>1:return result("HOLD_CONFLICT")
 if holds:return result("HOLD_MISSING_CONTEXT" if "HOLD_MISSING_CONTEXT" in holds else "HOLD")
 if matches:return matches[0]
 return result("NOT_APPLICABLE")
def condition_outcome(spec,context,contract):
 if spec.get("combination")!="ALL" or spec.get("unknown")!="HOLD" or not isinstance(spec.get("clauses"),list) or not spec["clauses"]:return "HOLD"
 for clause in spec["clauses"]:
  if not isinstance(clause,dict) or clause.get("op")!="EQ":return "HOLD"
  field=clause.get("field");fields=contract["context_fields"]
  if field not in fields or clause.get("value") not in fields[field]["allowed_values"]:return "HOLD"
  if field not in context:return "HOLD_MISSING_CONTEXT"
  val=context[field]
  if not isinstance(val,str) or val not in fields[field]["allowed_values"]:return "HOLD"
  if val!=clause["value"]:return "NOT_APPLICABLE"
 return "CANDIDATE_CONTEXT_MATCH"
class RelationAdapter:
 """Callers supply verified canonical payload map, actual read-only registry and pinned migration index.
 A record with absent/unapproved migration is not an eligible relation. Never join by label or stable_id.
 """
 def __init__(self,records,registry,migration,contract):
  from teaching_contract import payload_hash
  self.records=records;self.registry=registry;self.contract=contract;self.entries={};self.pairs=collections.defaultdict(list)
  if migration.get("scope")!="LEGACY_B16_51_51_32" or migration.get("canonical_catalog_sha256")!=registry.input_pin_sha256:raise ValueError("migration scope/catalog mismatch")
  self.symmetric=set(contract["lookup"]["symmetric_types"]);self.ordered=set(contract["lookup"]["ordered_types"])
  if self.symmetric&self.ordered or self.symmetric|self.ordered!=set(TYPES):raise ValueError("relation type contract")
  for e in migration["entries"]:
   old=e["old_ref"];new=e["new_ref"]
   if not ref_ok(old) or not ref_ok(new) or key(new) in self.entries:raise ValueError("duplicate or invalid migration identity")
   if any(old[k]!=new[k] for k in KEYS if k!="version") or old["version"]!="0.1.2-hsk-integrated-b16" or (new["package_id"],new["version"])!=("chinese","0.1.1-hsk-integrated-r5-batch032-candidate"):raise ValueError("unsupported migration mapping")
   if e["disposition"] not in ("REUSE","REVISE","HOLD"):raise ValueError("invalid disposition")
   record=records.get(key(new))
   if record is None or payload_hash(record)!=e["new_payload_sha256"] or registry.get(new)!=record["status"]:raise ValueError("migration payload/registry mismatch")
   self.entries[key(new)]=e
  if collections.Counter(k[2] for k in self.entries)!={"Relation":51,"Claim":51,"ConditionSpec":32}:raise ValueError("migration denominator")
  for k,e in self.entries.items():
   if k[2]!="Relation":continue
   r=records[k];typ=r["relation_type"]
   if typ not in TYPES or not ref_ok(r.get("from_ref"),"Sense") or not ref_ok(r.get("to_ref"),"Sense"):raise ValueError("malformed relation")
   if e.get("endpoint_refs")!=[r["from_ref"],r["to_ref"]] or e.get("claim_refs")!=r["claim_refs"] or e.get("condition_refs")!=r["condition_refs"]:raise ValueError("relation migration dependency mismatch")
   if any(self.registry.get(p) not in ("CANDIDATE","HOLD") for p in e["endpoint_refs"]):raise ValueError("endpoint missing")
   for f,kind in (("claim_refs","Claim"),("condition_refs","ConditionSpec")):
    if not r[f] or any(not ref_ok(p,kind) or key(p) not in self.entries for p in r[f]):raise ValueError("missing migrated dependency")
   self.pairs[(typ,self.pair(typ,r["from_ref"],r["to_ref"]))].append(k)
 def pair(self,typ,a,b):
  p=(key(a),key(b));return tuple(sorted(p)) if typ in self.symmetric else p
 def resolve(self,ref,kind):
  if not ref_ok(ref,kind):return None
  k=key(ref);entry=self.entries.get(k);row=self.records.get(k)
  if entry is None or entry["disposition"] not in ("REUSE","REVISE") or row is None or row.get("status")!="CANDIDATE" or self.registry.get(ref)!="CANDIDATE" or not row.get("provenance"):return None
  return row
 def lookup(self,typ,a,b,context):
  if typ not in TYPES:return result("REJECT_UNSUPPORTED_RELATION_TYPE","HOLD")
  if not ref_ok(a,"Sense") or not ref_ok(b,"Sense"):return result("REJECT_INVALID_ENDPOINT")
  for p in (a,b):
   if (p["package_id"],p["version"],p["owner"])!=("chinese","0.1.1-hsk-integrated-r5-batch032-candidate","H03") or key(p) not in self.records or self.registry.get(p) not in ("CANDIDATE","HOLD"):return result("REJECT_INVALID_ENDPOINT")
   if self.registry.get(p)=="HOLD":return result("HOLD")
  context=context if isinstance(context,dict) else {}
  candidates=self.pairs.get((typ,self.pair(typ,a,b)),[])
  if not candidates:return result("NO_MATCH","NOT_APPLICABLE")
  matches=[];holds=[]
  for k in candidates:
   r=self.resolve(dict(zip(KEYS,k)),"Relation")
   if r is None or r.get("direction")!="DIRECTED" or r.get("automatic_inverse") is not False or r.get("automatic_transitive") is not False or not r.get("negative_boundary"):holds.append("HOLD");continue
   if typ in self.symmetric and key(r["from_ref"])>key(r["to_ref"]):holds.append("HOLD");continue
   if any(self.registry.get(p)!="CANDIDATE" for p in (r["from_ref"],r["to_ref"])):holds.append("HOLD");continue
   specs=[self.resolve(p,"ConditionSpec") for p in r["condition_refs"]];claims=[self.resolve(p,"Claim") for p in r["claim_refs"]]
   if not specs or not claims or any(x is None for x in specs+claims):holds.append("HOLD");continue
   outcomes=[condition_outcome(s,context,self.contract) for s in specs]
   if "HOLD_MISSING_CONTEXT" in outcomes:holds.append("HOLD_MISSING_CONTEXT");continue
   if "HOLD" in outcomes:holds.append("HOLD");continue
   if "NOT_APPLICABLE" in outcomes:continue
   if any(x!="CANDIDATE_CONTEXT_MATCH" for x in outcomes):holds.append("HOLD");continue
   # Current shared condition may have more claim backlinks. Verify them, but only
   # return the relation's exact own claims; never activate extra relations.
   wanted={key(p) for p in r["claim_refs"]}
   if any(not s.get("claim_refs") or any(not ref_ok(p,"Claim") or key(p) not in self.records or self.registry.get(p)!="CANDIDATE" for p in s["claim_refs"]) or not wanted<={key(p) for p in s["claim_refs"]} for s in specs):holds.append("HOLD");continue
   def pick(row,fields):return {f:row[f] for f in fields}
   matches.append({"query_status":"FOUND","context_result":"CANDIDATE_CONTEXT_MATCH","status":r["status"],"relation_type":typ,"relation":pick(r,("stable_id","direction","from_ref","to_ref","conditions","negative_boundary","provenance")),"claim_refs":r["claim_refs"],"condition_refs":r["condition_refs"],"claims":[pick(c,("stable_id","statement","status","source_status","conditions","negative_boundary","provenance")) for c in claims],"condition_specs":[pick(s,("stable_id","combination","clauses","unknown","claim_refs","negative_boundary","provenance")) for s in specs],"provenance":r["provenance"],"inverse_materialized":False,"transitive_closure":False})
  return choose(matches,holds)
