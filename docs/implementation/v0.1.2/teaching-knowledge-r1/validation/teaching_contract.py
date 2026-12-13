"""Learn-KG 0.1.2 teaching sidecar contract. Research-only, deterministic, no mutation."""
import hashlib,json,pathlib,re,collections
from jsonschema import Draft202012Validator
P=pathlib.Path
VERSION="0.1.2-teaching-r1"; PACKAGE="teaching"; SCHEMA="learn-kg-teaching-1"
CATEGORIES=("vocabulary","characters","grammar","listening","speaking","reading","writing","communicative_task")
LAYERS=("GENERAL_PEDAGOGY","LANGUAGE_PEDAGOGY","HSK_PEDAGOGY","SUBJECT_REF")
KEYS=("package_id","version","kind","owner","stable_id")
CONTEXT={"goal_mode":["RECOGNIZE","UNDERSTAND","PRODUCE","INTERACT","TRANSFER"],"material":["TEXT","ACTUAL_AUDIO","LIVE_SPEECH","HANDWRITING","KEYBOARD","TEXT_PROXY"],"support_allowed":[True,False],"prerequisite_observed":[True,False],"audience":["CHILD","ADOLESCENT","ADULT"]}
MODALITY=["TEXT","ACTUAL_AUDIO_REQUIRED","LIVE_SPEECH_REQUIRED","HANDWRITING","KEYBOARD","TEXT_PROXY"]
HEX={"type":"string","pattern":"^[a-f0-9]{64}$"}
STR={"type":"string","minLength":1}
def enum(*x):return {"enum":list(x)}
def arr(s,minimum=0):return {"type":"array","items":s,"minItems":minimum,"uniqueItems":True}
def obj(p,optional=()):return {"type":"object","properties":p,"required":[k for k in p if k not in optional],"additionalProperties":False}
def ref(name):return {"$ref":"#/$defs/"+name}
def schema():
 typed=obj({k:STR for k in KEYS})
 aux=obj({"commit":{"type":"string","pattern":"^[a-f0-9]{40}$"},"path":STR,"sha256":HEX,"json_pointer":{"type":"string","pattern":"^(|/.*)$"},"expected_id":STR})
 condition={"oneOf":[obj({"field":enum(k),"op":enum("EQ"),"value":enum(*v)}) for k,v in CONTEXT.items()]}
 step=obj({"action":STR,"material":STR})
 common={"stable_id":{"type":"string","pattern":"^TK\\.[A-Za-z0-9_.-]+$"},"schema_version":enum(SCHEMA),"package_id":enum(PACKAGE),"version":enum(VERSION),"owner":STR,"status":enum("CANDIDATE","HOLD"),"qualification":enum("NONE","SCOPED_RESEARCH_CANDIDATE"),"rights":enum("HOLD"),"layer":enum(*LAYERS),"provenance_refs":arr(ref("aux"),1),"limitations":arr(STR,1)}
 def record(kind,p):return obj({**common,"kind":enum(kind),**p})
 levels=arr({"type":"integer","minimum":1,"maximum":6},1)
 ids=arr(ref("typed"),1)
 schemas={
 "Method":record("Method",{"category":enum(*CATEGORIES),"goal_refs":ids,"general_goal_id":STR,"levels":levels,"audience":arr(enum(*CONTEXT["audience"]),1),"prerequisites":arr(ref("typed")),"conditions":arr(ref("condition"),1),"contraindications":arr(ref("condition")),"steps":arr(step,1),"support_steps":arr(step),"independent_transfer":STR,"observation_criteria":arr(STR,1),"positive_case_refs":ids,"negative_case_refs":ids,"stop_criteria":arr(STR,1),"evidence_refs":ids}),
 "ApplicationCase":record("ApplicationCase",{"method_ref":ref("typed"),"category":enum(*CATEGORIES),"level":{"type":"integer","minimum":1,"maximum":6},"goal_refs":ids,"case_type":enum("POSITIVE","NEGATIVE"),"conditions":arr(ref("condition")),"material_refs":arr(ref("aux"),1),"material_availability":enum("AVAILABLE","MISSING","UNKNOWN"),"modality":enum(*MODALITY),"support_task":STR,"independent_task":STR,"expected_observation":arr(STR,1),"contraindication":STR,"observation_rubric":arr(STR,1),"evidence_refs":ids,"origin":enum("DESIGN_NOT_EFFECT","SOURCE_BOUND_DESIGN"),"learner_effect":enum("NOT_TESTED")}),
 "Evidence":record("Evidence",{"source_id":STR,"source_ref":ref("aux"),"evidence_kind":enum("SOURCE_FACT","STUDY_REPORT","PROFESSIONAL_DISPOSITION","PROJECT_DESIGN","SYNTHETIC_OBSERVATION"),"reading_scope":STR,"claim_summary":STR,"applicability":STR,"population":STR,"method":STR,"outcome_limit":STR,"conflicting_evidence_refs":arr(ref("typed"))}),
 "RelationDisposition":record("RelationDisposition",{"old_ref":ref("typed"),"old_payload_sha256":HEX,"related_old_refs":arr(ref("typed")),"new_refs":arr(ref("typed")),"disposition":enum("REUSE","REVISE","HOLD"),"reason":STR,"semantic_diff":STR,"evidence_refs":arr(ref("typed"),1),"reviewer_subject":STR}),
 "CoverRow":record("CoverRow",{"category":enum(*CATEGORIES),"level":{"type":"integer","minimum":1,"maximum":6},"goal_refs":arr(ref("typed")),"input_status":enum("SOURCE_IDENTIFIED_LIMITED","SOURCE_GAP"),"required_journeys":arr(STR,1),"case_refs":arr(ref("typed")),"evidence_refs":arr(ref("typed")),"coverage_status":enum("NOT_STARTED","SOURCE_GAP","PARTIAL","HOLD","DEMONSTRATED"),"reason":STR,"consumer_receipt": {"oneOf":[ref("aux"),{"type":"null"}]},"independent_semantic_judgment":enum("NOT_RUN","HOLD","SCOPED_ACCEPTED"),"release_authority":enum("NONE")})
 }
 return {"$schema":"https://json-schema.org/draft/2020-12/schema","$defs":{"typed":typed,"aux":aux,"condition":condition,**schemas},"oneOf":[ref(k) for k in schemas]}
MANIFEST=obj({"schema_version":enum(SCHEMA),"package_id":enum(PACKAGE),"version":enum(VERSION),"rights":enum("HOLD"),"qualification":enum("RESEARCH_ONLY"),"input_pins":arr(obj({"id":STR,"sha256":HEX}),1),"files":arr(obj({"path":STR,"sha256":HEX,"format":enum("JSONL"),"count":{"type":"integer","minimum":1}}),1)})
STATUSES=("MATCHED_CANDIDATE","NO_MATCH","NOT_APPLICABLE","HOLD_MISSING_CONTEXT","HOLD_CONFLICT","HOLD","REJECT_INVALID_REF")
def strict_json(b):
 def pairs(x):
  d={}
  for k,v in x:
   if k in d:raise ValueError("duplicate key: "+k)
   d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite: "+x)))
def digest(b):return hashlib.sha256(b).hexdigest()
def payload_hash(v):return digest(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8"))
def key(r):return tuple(r[k] for k in KEYS)
def own(r):return {k:r[k] for k in KEYS}
def inside(root,p):
 if not p or "\\" in p or P(p).is_absolute() or ".." in P(p).parts:raise ValueError("unsafe path")
 v=(root/p).resolve(strict=True)
 if not v.is_relative_to(root.resolve()) or not v.is_file():raise ValueError("unsafe path")
 return v
class Registry:
 """Use actual read-only imported per-package connection, not stable-id-only index."""
 def __init__(self,connections,input_pin_sha256=None):
  self.connections=connections;self.input_pin_sha256=input_pin_sha256
 def get(self,r):
  if set(r)!=set(KEYS) or not all(isinstance(r[k],str) and r[k] for k in KEYS):return None
  p=(r["package_id"],r["version"]); db=self.connections.get(p)
  if db is None:return None
  fields=["kind","owner","stable_id"];cols={x[1] for x in db.execute("pragma table_info(local_registry)")}
  if not set(fields+["status"])<=cols:raise ValueError("registry schema")
  for f in ("package_id","version"):
   if f in cols:fields.append(f)
  if db.execute("pragma query_only").fetchone()!=(1,):raise ValueError("registry not read-only")
  a=db.execute("select status from local_registry where "+" and ".join(f+"=?" for f in fields),[r[f] for f in fields]).fetchall()
  if len(a)>1:raise ValueError("ambiguous canonical ref")
  return a[0][0] if a else None
class Aux:
 """Only pre-pinned immutable artifact roots; check hash and JSON pointer identity."""
 def __init__(self,roots):self.roots=roots;self.cache={}
 def get(self,r):
  root=self.roots.get(r["commit"])
  if root is None:raise ValueError("unbound artifact commit")
  k=(r["commit"],r["path"],r["sha256"])
  if k not in self.cache:
   b=inside(root,r["path"]).read_bytes()
   if digest(b)!=r["sha256"]:raise ValueError("artifact hash mismatch")
   self.cache[k]=strict_json(b)
  v=self.cache[k]
  if r["json_pointer"]:
   for t in r["json_pointer"].split("/")[1:]:
    if re.search(r"~(?![01])",t):raise ValueError("bad pointer escape")
    t=t.replace("~1","/").replace("~0","~")
    if isinstance(v,list):
     if not re.fullmatch(r"0|[1-9][0-9]*",t):raise ValueError("bad array index")
     v=v[int(t)]
    else:v=v[t]
  if not isinstance(v,dict):raise ValueError("artifact target not record")
  # Map key is an identity only when actual pointer selects that exact object.
  ids={v[k] for k in ("id","stable_id","fixture_id","task_member_id","member_id") if isinstance(v.get(k),str)}
  last=r["json_pointer"].rsplit("/",1)[-1].replace("~1","/").replace("~0","~")
  if r["expected_id"] not in ids and not (not ids and last==r["expected_id"] and not last.isdigit()):raise ValueError("artifact identity mismatch")
  return v
def validate_record(r):Draft202012Validator(schema()).validate(r)
class Sidecar:
 def __init__(self,records,registry,aux,old_inventory=None,verified_coverage_receipts=()):
  self.registry=registry;self.aux=aux;self.records={};self.old_inventory=old_inventory or {};self.verified_coverage_receipts=set(verified_coverage_receipts)
  for r in records:
   validate_record(r);k=key(r)
   if k in self.records or any(x["stable_id"]==r["stable_id"] for x in self.records.values()):raise ValueError("duplicate sidecar identity")
   self.records[k]=r
  # Validate dependencies and executable records before coverage replays lookup.
  for r in self.records.values():
   if r["kind"]!="CoverRow":self.check(r)
  self.check_cycles()
  for r in self.records.values():
   if r["kind"]=="CoverRow":self.check(r)
 def resolve(self,r,kind=None,sidecar=False):
  if kind and r["kind"]!=kind:raise ValueError("wrong reference kind")
  v=self.records.get(key(r))
  if v is not None:return v["status"]
  if sidecar:raise ValueError("missing sidecar ref")
  s=self.registry.get(r)
  if s is None:raise ValueError("missing canonical ref")
  return s
 def local(self,r,kind):
  self.resolve(r,kind,True);return self.records[key(r)]
 def coverage_payload_sha256(self,row):
  """Conservative content binding: all executable records + selected row, immutable canonical catalog.
  Exclude only coverage self-attestation fields to avoid receipt/hash circularity.
  Registry pin must be derived by caller from actual verified frozen catalog, not a row claim.
  """
  pin=self.registry.input_pin_sha256
  if not isinstance(pin,str) or not re.fullmatch(r"[a-f0-9]{64}",pin):raise ValueError("missing verified canonical input pin")
  content=[r for _,r in sorted(self.records.items()) if r["kind"]!="CoverRow"]
  row_payload={k:v for k,v in row.items() if k not in ("consumer_receipt","coverage_status","independent_semantic_judgment")}
  return payload_hash({"binding_version":"TK02-COVERAGE-WITNESS-2","schema_sha256":payload_hash(schema()),"canonical_catalog_sha256":pin,"row":row_payload,"records":content})
 def check(self,r):
  for p in r["provenance_refs"]:self.aux.get(p)
  if r["status"]=="HOLD" and r["qualification"]!="NONE":raise ValueError("HOLD qualification")
  if r["layer"]=="SUBJECT_REF" and r["kind"]!="Evidence":raise ValueError("subject layer reference-only")
  for field in ("conditions","contraindications"):
   if len({x["field"] for x in r.get(field,[])})!=len(r.get(field,[])):raise ValueError("conflicting/duplicate condition field")
  for x in r.get("goal_refs",[]):self.resolve(x)
  for x in r.get("evidence_refs",[]):self.local(x,"Evidence")
  k=r["kind"]
  if k=="Evidence":
   self.aux.get(r["source_ref"])
   for x in r["conflicting_evidence_refs"]:self.local(x,"Evidence")
  elif k=="Method":
   for x in r["prerequisites"]:self.local(x,"Method")
   for field,t in (("positive_case_refs","POSITIVE"),("negative_case_refs","NEGATIVE")):
    for x in r[field]:
     c=self.local(x,"ApplicationCase")
     if key(c["method_ref"])!=key(r) or c["case_type"]!=t or c["category"]!=r["category"] or c["level"] not in r["levels"]:raise ValueError("case mismatch")
  elif k=="ApplicationCase":
   m=self.local(r["method_ref"],"Method")
   if r["category"]!=m["category"] or r["level"] not in m["levels"] or not {key(x) for x in r["goal_refs"]}<={key(x) for x in m["goal_refs"]}:raise ValueError("method case goal/scope mismatch")
   for x in r["material_refs"]:self.aux.get(x)
   if r["support_task"]==r["independent_task"]:raise ValueError("support is not independent transfer")
  elif k=="RelationDisposition":
   old=self.old_inventory.get(key(r["old_ref"]))
   if old is None or old!=r["old_payload_sha256"]:raise ValueError("unbound old identity/payload")
   for x in r["related_old_refs"]:
    if key(x) not in self.old_inventory:raise ValueError("unknown historical identity")
   for x in r["new_refs"]:self.resolve(x)
   if r["disposition"]=="HOLD":
    if r["status"]!="HOLD" or r["qualification"]!="NONE":raise ValueError("HOLD disposition upgraded")
   elif not r["new_refs"] or r["status"]=="HOLD":raise ValueError("unresolved migration")
  elif k=="CoverRow":
   cases=[self.local(x,"ApplicationCase") for x in r["case_refs"]]
   if any(c["category"]!=r["category"] or c["level"]!=r["level"] for c in cases):raise ValueError("coverage case scope")
   if r["coverage_status"]=="DEMONSTRATED":
    # TK06 supplies explicitly independently verified receipt identities; no row may self-certify.
    receipt=r["consumer_receipt"]
    if not receipt or r["independent_semantic_judgment"]!="SCOPED_ACCEPTED" or r["input_status"]=="SOURCE_GAP" or r["status"]=="HOLD":raise ValueError("unsupported demonstration")
    self.aux.get(receipt)
    if (receipt["commit"],receipt["path"],receipt["sha256"],receipt["json_pointer"]) not in self.verified_coverage_receipts:raise ValueError("consumer receipt not independently verified")
    if not r["goal_refs"] or not r["evidence_refs"] or not {"POSITIVE","NEGATIVE"}<={c["case_type"] for c in cases}:raise ValueError("incomplete demonstration")
    if any(self.resolve(g)=="HOLD" for g in r["goal_refs"]) or any(self.local(e,"Evidence")["status"]=="HOLD" or self.local(e,"Evidence")["conflicting_evidence_refs"] for e in r["evidence_refs"]):raise ValueError("held goal or evidence cannot demonstrate coverage")
    goals={key(g) for g in r["goal_refs"]}
    def ready_case(c):
     method=self.local(c["method_ref"],"Method")
     ev=[self.local(e,"Evidence") for e in c["evidence_refs"]+method["evidence_refs"]]
     return self.eligible(c) and self.eligible(method) and all(self.eligible(self.local(p,"Method")) for p in method["prerequisites"]) and goals&{key(g) for g in c["goal_refs"]} and all(self.resolve(g)!="HOLD" for g in c["goal_refs"]+method["goal_refs"]) and all(e["status"]!="HOLD" and not e["conflicting_evidence_refs"] for e in ev)
    pos=[c for c in cases if c["case_type"]=="POSITIVE" and ready_case(c) and c["material_availability"]=="AVAILABLE" and (r["category"] not in ("listening","speaking") or c["modality"]=={"listening":"ACTUAL_AUDIO_REQUIRED","speaking":"LIVE_SPEECH_REQUIRED"}[r["category"]])]
    neg=[c for c in cases if c["case_type"]=="NEGATIVE" and ready_case(c)]
    if not any(key(p["method_ref"])==key(n["method_ref"]) and {key(g) for g in p["goal_refs"]}&{key(g) for g in n["goal_refs"]}&goals for p in pos for n in neg):raise ValueError("no eligible positive/negative pair")
    # The external verifier is the trust boundary, not an arbitrary row assertion.
    witness=self.aux.get(receipt)
    if witness.get("coverage_id")!=r["stable_id"] or witness.get("category")!=r["category"] or witness.get("level")!=r["level"] or witness.get("positive_status")!="MATCHED_CANDIDATE" or witness.get("negative_status") not in ("NOT_APPLICABLE","HOLD","HOLD_MISSING_CONTEXT","HOLD_CONFLICT"):raise ValueError("consumer receipt scope mismatch")
    if witness.get("binding_version")!="TK02-COVERAGE-WITNESS-2" or witness.get("payload_sha256")!=self.coverage_payload_sha256(r):raise ValueError("stale coverage witness payload")
    goal=witness.get("goal_ref")
    if not isinstance(goal,dict) or set(goal)!=set(KEYS) or not all(isinstance(v,str) for v in goal.values()) or key(goal) not in goals or self.registry.get(goal)!="CANDIDATE":raise ValueError("coverage witness goal mismatch")
    pairs=[(p,n) for p in pos for n in neg if witness.get("positive_case_ref")==own(p) and witness.get("negative_case_ref")==own(n) and key(p["method_ref"])==key(n["method_ref"]) and key(goal) in {key(g) for g in p["goal_refs"]}&{key(g) for g in n["goal_refs"]}]
    if len(pairs)!=1:raise ValueError("consumer receipt case/goal mismatch")
    p,n=pairs[0];m=self.local(p["method_ref"],"Method")
    if witness.get("method_ref")!=own(m) or own(p) not in m["positive_case_refs"] or own(n) not in m["negative_case_refs"]:raise ValueError("witness case not executable by method")
    pc,nc=witness.get("positive_context"),witness.get("negative_context")
    if not isinstance(pc,dict) or not isinstance(nc,dict) or pc==nc:raise ValueError("witness context mismatch")
    if any(nc.get(c["field"])!=c["value"] for c in n["conditions"]):raise ValueError("negative case context mismatch")
    pr=self.lookup(goal,r["category"],r["level"],pc);nr=self.lookup(goal,r["category"],r["level"],nc)
    if pr["status"]!="MATCHED_CANDIDATE" or nr["status"]!=witness["negative_status"] or nr["matches"] or not any(own(x["method"])==own(m) and any(own(c)==own(p) for c in x["cases"]) for x in pr["matches"]):raise ValueError("witness does not match current executable lookup")
    if witness.get("positive_result_sha256")!=payload_hash(pr) or witness.get("negative_result_sha256")!=payload_hash(nr):raise ValueError("witness consumer result mismatch")
    if r["category"] in ("listening","speaking") and witness.get("actual_modality")!={"listening":"ACTUAL_AUDIO","speaking":"LIVE_SPEECH"}[r["category"]]:raise ValueError("actual modality receipt missing")
   elif r["consumer_receipt"] is not None:self.aux.get(r["consumer_receipt"])
 def check_cycles(self):
  visiting=set();done=set()
  def visit(k):
   if k in visiting:raise ValueError("method prerequisite cycle")
   if k in done:return
   visiting.add(k)
   for p in self.records[k]["prerequisites"]:visit(key(p))
   visiting.remove(k);done.add(k)
  for k,r in self.records.items():
   if r["kind"]=="Method":visit(k)
 def eligible(self,r):return r["status"]=="CANDIDATE" and r["qualification"]=="SCOPED_RESEARCH_CANDIDATE"
 def lookup(self,goal,category,level,context):
  def out(status,reason,evidence=(),matches=()):
   return {"status":status,"reason":reason,"evidence_refs":list(evidence),"matches":list(matches)}
  try:
   Draft202012Validator(schema()["$defs"]["typed"]).validate(goal)
   st=self.registry.get(goal)
   if st is None:return out("REJECT_INVALID_REF","canonical goal absent")
  except (ValueError,KeyError,TypeError):return out("REJECT_INVALID_REF","invalid goal")
  except Exception as e:
   from jsonschema.exceptions import ValidationError
   if isinstance(e,ValidationError):return out("REJECT_INVALID_REF","invalid goal shape")
   raise
  if category not in CATEGORIES or type(level)!=int or not 1<=level<=6 or not isinstance(context,dict):return out("REJECT_INVALID_REF","invalid scope/context")
  if any(k not in CONTEXT or (v is not None and not any(type(v)==type(x) and v==x for x in CONTEXT[k])) for k,v in context.items()):return out("REJECT_INVALID_REF","invalid context field/value")
  if st=="HOLD":return out("HOLD","canonical goal held")
  methods=[r for r in self.records.values() if r["kind"]=="Method" and category==r["category"] and level in r["levels"] and key(goal) in {key(x) for x in r["goal_refs"]}]
  if not methods:return out("NO_MATCH","no method for exact goal/scope")
  def check(cs):
   if any(context.get(c["field"]) is not None and context[c["field"]]!=c["value"] for c in cs):return "NOT_APPLICABLE"
   if any(context.get(c["field"]) is None for c in cs):return "HOLD_MISSING_CONTEXT"
   return "MATCHED_CANDIDATE"
  failures=[];matches=[];evid={}
  for m in sorted(methods,key=key):
   for e in m["evidence_refs"]:evid[key(e)]=e
   if not self.eligible(m) or any(self.resolve(x)=="HOLD" for x in m["goal_refs"]) or any(not self.eligible(self.local(x,"Method")) for x in m["prerequisites"]):failures.append("HOLD");continue
   if m["prerequisites"] and context.get("prerequisite_observed") is not True:failures.append("HOLD_MISSING_CONTEXT" if context.get("prerequisite_observed") is None else "NOT_APPLICABLE");continue
   if context.get("audience") is None:failures.append("HOLD_MISSING_CONTEXT");continue
   if context["audience"] not in m["audience"]:failures.append("NOT_APPLICABLE");continue
   if any(context.get(c["field"])==c["value"] for c in m["contraindications"]):failures.append("NOT_APPLICABLE");continue
   if any(context.get(c["field"]) is None for c in m["contraindications"]):failures.append("HOLD_MISSING_CONTEXT");continue
   x=check(m["conditions"])
   if x!="MATCHED_CANDIDATE":failures.append(x);continue
   positive=[]
   for cr in m["positive_case_refs"]:
    c=self.local(cr,"ApplicationCase")
    if c["level"]!=level or key(goal) not in {key(x) for x in c["goal_refs"]}:continue
    if not self.eligible(c) or c["material_availability"]!="AVAILABLE":failures.append("HOLD");continue
    if any(self.resolve(x)=="HOLD" for x in c["goal_refs"]):failures.append("HOLD");continue
    if category=="listening" and c["modality"]!="ACTUAL_AUDIO_REQUIRED" or category=="speaking" and c["modality"]!="LIVE_SPEECH_REQUIRED":failures.append("HOLD");continue
    required={"ACTUAL_AUDIO_REQUIRED":"ACTUAL_AUDIO","LIVE_SPEECH_REQUIRED":"LIVE_SPEECH","TEXT":"TEXT","TEXT_PROXY":"TEXT_PROXY","HANDWRITING":"HANDWRITING","KEYBOARD":"KEYBOARD"}[c["modality"]]
    if context.get("material")!=required:failures.append("HOLD_MISSING_CONTEXT" if context.get("material") is None else "NOT_APPLICABLE");continue
    x=check(c["conditions"])
    if x!="MATCHED_CANDIDATE":failures.append(x);continue
    negative=[self.local(n,"ApplicationCase") for n in m["negative_case_refs"]]
    negative=[n for n in negative if self.eligible(n) and n["level"]==level and key(goal) in {key(g) for g in n["goal_refs"]} and all(self.resolve(g)!="HOLD" for g in n["goal_refs"])]
    if not negative:failures.append("HOLD");continue
    evidence=[self.local(e,"Evidence") for e in m["evidence_refs"]+c["evidence_refs"]+[e for n in negative for e in n["evidence_refs"]]]
    for e in evidence:evid[key(e)]=own(e)
    if any(e["status"]=="HOLD" for e in evidence):failures.append("HOLD");continue
    if any(e["conflicting_evidence_refs"] for e in evidence):failures.append("HOLD_CONFLICT");continue
    positive.append(c)
   if positive:matches.append({"method":m,"cases":sorted(positive,key=key)})
  ev=[evid[k] for k in sorted(evid)]
  if "HOLD_CONFLICT" in failures:return out("HOLD_CONFLICT","unresolved evidence conflict",ev)
  if matches:return out("MATCHED_CANDIDATE","bounded candidate, not professional or learner qualification",ev,matches)
  for s in ("HOLD","HOLD_MISSING_CONTEXT","NOT_APPLICABLE"):
   if s in failures:return out(s,"no eligible executable candidate",ev)
  return out("NO_MATCH","no eligible case",ev)
def load_package(root,registry,aux,pins,**kwargs):
 root=P(root);m=strict_json(inside(root,"manifest.json").read_bytes());Draft202012Validator(MANIFEST).validate(m)
 if len({x["id"] for x in m["input_pins"]})!=len(m["input_pins"]) or {x["id"]:x["sha256"] for x in m["input_pins"]}!=pins:raise ValueError("input pins mismatch")
 records=[];seen=set()
 for f in m["files"]:
  p=inside(root,f["path"])
  if p in seen:raise ValueError("duplicate file")
  seen.add(p);b=p.read_bytes()
  if digest(b)!=f["sha256"]:raise ValueError("file hash")
  rows=[strict_json(x) for x in b.splitlines()]
  if len(rows)!=f["count"]:raise ValueError("file count")
  records.extend(rows)
 return Sidecar(records,registry,aux,**kwargs)
