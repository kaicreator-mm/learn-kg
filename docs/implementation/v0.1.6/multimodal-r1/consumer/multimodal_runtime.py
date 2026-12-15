"""Read-only scoped research facade. No real learner or general media permission."""
import copy,hashlib,io,json,pathlib,sys,wave
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
PRIOR=ROOT.parents[1]/"v0.1.5/decision-r1"
PINS={
"resources/g05-resource-delta.json":"bfcdb87f6b784bc64cc69500066a2fe4dd182834c68c4ebba8a9d0cd2a22e33a",
"tasks/audio-task-candidates.json":"7ce5bb87bbeada51924455a44b571aad8ec38614f9b2de77485383071cfa7731",
"tasks/character-resource-candidates.json":"90559dd19b4e260a745adcde83ffe462a957313d98f46b2ccd7ebb3e4eba28a7",
"resources/synthetic-trace.json":"4d36a011d1ce4c38c59de5a6979f1dfaa940e1ad8fa8c778bc6818795a90a5af",
"knowledge/skill-knowledge.json":"6a860529489a6ca21d6a19d3c1d085f98de175f8e8a6c2fdca2cd773b7190811",
"contract/wire.schema.json":"77a55e89613d02ca2a53caf90dfe28295785e493676178badc925abaf66e8292",
"common/rubric.py":"199ba533de4b39faee27bc5a4c330004d68d9d9895e17f2e5a1770612501fcac",
"validation/modality_contract.py":"2289cb5c46e1ff42a26f36b8d3d19eaa969b2792a1a36b881f9ade83651604fb"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pinned():
    out={}
    for name,h in PINS.items():
        raw=(ROOT/name).read_bytes()
        if sha(raw)!=h:raise ValueError("source drift: "+name)
        out[name]=raw
    return out
pinned()
sys.path.insert(0,str(ROOT/"validation"))
sys.path.insert(0,str(ROOT/"common"))
from modality_contract import gate,valid,digest,result,presentation_fields,strict_json
from rubric import score
sys.path.insert(0,str(PRIOR/"consumer"))
from decision_runtime import DecisionConsumer,c
from jsonschema.exceptions import ValidationError
BAD=(ValueError,TypeError,KeyError,AttributeError,ValidationError,RecursionError)
FAMILIES={"CT.FAM.L3.READ":("MM02.READING.L3","TEXT"),"CT.FAM.L2.WRITE":("MM02.WRITING.L2","KEYBOARD")}
def require(ok,message):
    if not ok:raise ValueError(message)
class MultimodalConsumer:
    """Only authorized local bytes, caller-installed trusted sink, isolated in-memory engineering session.
    Sink receives redacted metadata and actual decoded payload; True acknowledges transport,
    not human perception. Requests cannot supply binding, receipt, or exposure history.
    """
    def __init__(self,archive,aux,history,media_root,sink,subject_id="SYNTHETIC.MM04",session_id="MM04.R1"):
        require(isinstance(subject_id,str) and subject_id.startswith("SYNTHETIC.") and isinstance(session_id,str) and bool(session_id),"engineering session")
        require(callable(sink),"trusted sink required")
        self.archive=P(archive);self.aux=P(aux);self.history=P(history);self.media_root=P(media_root).resolve()
        self._sink=sink;self._subject=subject_id;self._session=session_id;self._prior=None
        self._assets=None;self._tasks=None;self._knowledge=None;self._events=[];self._last=-1;self._seen=set();self._legacy={};self._stopped=False;self.closed_receipt=None
    def __enter__(self):
        try:return self.open()
        except BaseException:self.close();raise
    def __exit__(self,*args):self.close()
    def open(self):
        require(self._prior is None and self._assets is None,"already open")
        data=pinned();d=strict_json(data["resources/g05-resource-delta.json"])
        all_assets=d["existing_dispositions"]+d["new_demo_candidates"]
        require(len(all_assets)==24 and len({x["asset_id"] for x in all_assets})==24,"asset denominator")
        self._assets={x["asset_id"]:x for x in all_assets}
        require({k for k,x in self._assets.items() if x["admission_receipt"]}=={"LKGA-0001","LKGA-0002","LKGA-0011"},"scoped receipt set")
        for k,x in self._assets.items():
            m,b,a=(x[q] for q in ("media","binding","admission_receipt"))
            valid("media",m);valid("task_binding",b)
            require(k==m["identity"]["asset_id"] and b["stimulus"]==m["identity"] and all(b[q]==m[q] for q in ("target","goal","role")),"binding mismatch")
            if a:
                valid("admission",a)
                require(a["media_sha256"]==digest(m) and a["purpose"]=="INTERNAL_RESEARCH" and a["rights_evidence_sha256"]==digest({"policy":d["policy"],"asset_id":k,"source":x["source_row_sha256"],"provenance":x["source_provenance_sha256"],"role":m["role"]}),"scope receipt mismatch")
            else:require(m["admission"]=="HOLD","unexpected admission")
        self._tasks={x["asset_id"]:x for x in strict_json(data["tasks/audio-task-candidates.json"])["tasks"]}
        f=strict_json(data["tasks/character-resource-candidates.json"])["trace_fixture"]
        self._assets[f["media"]["identity"]["asset_id"]]={"media":f["media"],"binding":f["binding"],"admission_receipt":f["admission"]}
        self._knowledge={x["id"]:x for x in strict_json(data["knowledge/skill-knowledge.json"])["records"]}
        self._events=[];self._last=-1;self._seen=set();self._legacy={};self._stopped=False;self.closed_receipt=None
        self._prior=DecisionConsumer(self.archive,self.aux,self.history)
        try:self._prior.__enter__();return self
        except BaseException:self.close();raise
    def close(self):
        p=self._prior;self._prior=None;self._assets=None;self._tasks=None;self._knowledge=None;self._events=[];self._legacy={};self._seen=set()
        if p is not None:
            p.close();self.closed_receipt=p.closed_receipt
    def _require(self):require(self._prior is not None and self._assets is not None,"consumer closed")
    def binding(self,asset_id):
        self._require()
        return copy.deepcopy(self._assets[asset_id]["binding"])
    def _lookup(self,q,operation):
        self._require();valid("request",q);require(not self._stopped,"session stopped")
        require(q["subject_id"]==self._subject and q["session_id"]==self._session and q["purpose"]=="INTERNAL_RESEARCH" and q["operation"]==operation,"session/operation/purpose")
        require(q["at_ms"]>=self._last and q["request_id"] not in self._seen,"time or request reuse")
        if q["stimulus"] is None:raise ValueError("missing stimulus identity")
        x=self._assets[q["stimulus"]["asset_id"]]
        return x
    def _bytes(self,x):
        m=x["media"]
        if not x["admission_receipt"]:return None
        if m["modality"]=="STROKE_TRACE":return (ROOT/"resources/synthetic-trace.json").read_bytes()
        if m["modality"]!="AUDIO":return None
        f=self.media_root/(m["identity"]["sha256"]+".wav")
        if f.is_symlink() or not f.is_file():return None
        require(f.resolve().parent==self.media_root,"resource escape")
        return f.read_bytes()
    def _decode(self,m,raw):
        if m["modality"]=="STROKE_TRACE":return raw,{"encoding":"STROKE_TRACE_JSON","payload_sha256":sha(raw)}
        with wave.open(io.BytesIO(raw),"rb") as w:
            fmt={"sample_rate":w.getframerate(),"channels":w.getnchannels(),"sample_bits":w.getsampwidth()*8,"frames":w.getnframes()}
            require(w.getcomptype()=="NONE" and fmt==m["pcm"],"PCM metadata drift")
            pcm=w.readframes(w.getnframes())
            require(len(pcm)==fmt["frames"]*fmt["channels"]*fmt["sample_bits"]//8,"truncated PCM")
        return pcm,dict(fmt,encoding="PCM_S16LE",payload_sha256=sha(pcm))
    def _deliver(self,public,payload):
        try:return self._sink(copy.deepcopy(public),payload) is True
        except Exception:return False
    def present(self,q):
        try:
            self._require()
            if q.get("operation")=="STOP":
                valid("request",q);require(q["subject_id"]==self._subject and q["session_id"]==self._session and q["purpose"]=="INTERNAL_RESEARCH","stop scope")
                self._stopped=True
                return result("STOP","USER_STOP"),None
            x=self._lookup(q,"PRESENT");m,b,a=(x[k] for k in ("media","binding","admission_receipt"));raw=self._bytes(x)
            g,fields=presentation_fields(q,b,media=m,admission=a,raw=raw,events=self._events)
            if g["status"]!="PRESENTABLE":return g,None
            payload,info=self._decode(m,raw)
            # The question is the only content permitted outside the restricted map.
            t=self._tasks.get(m["identity"]["asset_id"]);question=None
            if t and t["overlay"]:question=t["overlay"]["display_question"]
            public=dict(fields,transport=info,question=question)
            # Sink is a trusted installed dependency; no user-supplied success receipt.
            if not self._deliver(public,payload):return result("HOLD","TRANSPORT_NOT_ACKNOWLEDGED"),None
            self._events.append(dict(event_id="present:"+q["request_id"],subject_id=self._subject,session_id=self._session,stimulus=copy.deepcopy(m["identity"]),target=copy.deepcopy(b["target"]),at_ms=q["at_ms"],role=b["role"],kind="PRESENTED"))
            self._seen.add(q["request_id"]);self._last=q["at_ms"]
            return g,copy.deepcopy(public)
        except (wave.Error,EOFError,OSError):return result("HOLD","DECODE_OR_IO_UNAVAILABLE"),None
        except BAD:return result("REJECTED","INVALID_RESOLVER_REQUEST"),None
    def observe(self,q,o):
        try:
            x=self._lookup(q,"OBSERVE");m,b,a=(x[k] for k in ("media","binding","admission_receipt"))
            # This facade serves engineering fixtures only; never upgrades real learner claims.
            if o is not None:
                valid("observation",o)
                if o["origin"]!="ENGINEERING_FIXTURE":return result("HOLD","REAL_OR_PROXY_OBSERVATION_UNQUALIFIED"),None
            g=gate(q,b,media=m,admission=a,raw=self._bytes(x),events=self._events,observation=o)
            if g["status"]!="OBSERVATION_SCOPED":return g,None
            t=self._tasks.get(m["identity"]["asset_id"]);out=None
            if t and t["overlay"]:
                overlay=t["overlay"];require(overlay["asset_sha256"]==m["identity"]["sha256"] and overlay["original_qa_sha256"]==digest(t["restricted_qa"]),"rubric drift")
                out=score(t["restricted_qa"],overlay["original_qa_sha256"],overlay["asked_rules"],o["payload"].get("slots"))
            self._seen.add(q["request_id"]);self._last=o["at_ms"]
            return g,{"scope":"ENGINEERING_ONLY","content":out,"independent_credit":False,"prior_route":"HOLD","learner_effect":"NOT_TESTED","feedback":"REVIEW_ASKED_SLOTS" if out else "TRANSPORT_ONLY","no_action":True}
        except OSError:return result("HOLD","RESOURCE_UNAVAILABLE"),None
        except BAD:return result("REJECTED","INVALID_RESOLVER_REQUEST"),None
    def exposure_receipt(self):
        self._require();return copy.deepcopy(self._events)
    def unsupported(self,knowledge_id):
        self._require()
        k=self._knowledge[knowledge_id]
        return {"knowledge_id":knowledge_id,"construct":k["construct"],"status":"HOLD","reason":"NO_QUALIFIED_ACTUAL_PERFORMANCE_SCORER","independent_credit":False,"learner_effect":"NOT_TESTED","no_action":True}
    def _legacy_route(self,family):
        self._require();require(not self._stopped,"session stopped");kid,mod=FAMILIES[family];k=self._knowledge[kid]
        l=self._prior._prior;ct=l._prior
        b=next(l.binding(v) for v in l._contract.bindings.values() if l.binding(v)["family_id"]==family)
        require(b["goal_ref"]==k["goal"] and b["modality"]==mod,"legacy source binding")
        t=next(e["task_ref"] for e in b["tasks"] if e["role"]=="SUPPORT")
        task=ct._task(t);require(task["goal_ref"]==k["goal"] and task["modality"]==mod and task["role"]=="SUPPORT","legacy exact task")
        ctx=dict(audience="ADULT",goal_mode=ct._selected[family]["conditions"][0]["value"],material=mod,material_available=True,support_allowed=task["support_allowed"])
        return l,ct,b,t,ctx
    def present_prior(self,family):
        """Exact frozen support tasks, not new multimodal observations."""
        l,ct,b,t,ctx=self._legacy_route(family)
        r=ct.present(t,ctx)
        require(r["status"]=="READY" and r["task_ref"]==t,"prior presentation")
        public={k:r[k] for k in ("task_ref","role","stimulus","prompt","response_slots","modality")}
        if not self._deliver(public,r["stimulus"].encode("utf-8")):return {"status":"HOLD","reason":"TRANSPORT_NOT_ACKNOWLEDGED"}
        self._legacy[family]=t
        return dict(public,status="READY",learner_effect="NOT_TESTED")
    def observe_prior(self,family,task_ref,response):
        """Synthetic engineering response to exact previously delivered legacy task.
        Calls actual old APIs; never upgrades fixture to learner evidence.
        """
        l,ct,b,t,ctx=self._legacy_route(family)
        require(self._legacy.get(family)==t and c.eq(task_ref,t),"prior task not presented or mismatch")
        req=dict(task_ref=t,response=copy.deepcopy(response),support_state="ASSISTED",context=ctx)
        ob=ct.evaluate(req);ex=ct.explain(req,ob)
        require(ob.get("independent_credit") is False and ex.get("independent_credit") is False,"prior support credit")
        q=dict(subject_id=self._subject,binding_ref=c.own(b),as_of=100,policy_ref=l._policy["policy_ref"])
        event=dict(event_id="MM04."+family,subject_id=self._subject,occurred_at=1,available_at=1,task_ref=t,kind="ATTEMPT",prior_exposure="NONE_REPORTED",request=req)
        events=[event];snap=l.project(events,q);require(snap["status"]=="PROJECTED" and c.eq(l.explain(snap,events,q),snap),"prior projection")
        dc=dict(intent="CONTINUE",goal_state="CONFIRMED",goal_ref=b["goal_ref"],priority="AUTO",audience="ADULT",goal_mode=ctx["goal_mode"],remaining_seconds=120,support_permission="ALLOW",motivation_preference="NONE",task_resources=[dict(task_ref=e["task_ref"],availability="AVAILABLE",modality=b["modality"],estimated_seconds=20) for e in b["tasks"]])
        dec=self._prior.decide(events,q,dc);require(c.eq(self._prior.explain(dec,events,q,dc),dec),"prior explanation")
        del self._legacy[family]
        return {"scope":"EXACT_PRIOR_ENGINEERING_SUPPORT","evaluation":ob["evaluation_state"],"outcome":ob["response_outcome"],"observation_sha256":c.digest(ob),"projection":snap["status"],"projection_sha256":c.digest(snap),"decision":dec["status"],"reason":dec["reason_code"],"decision_sha256":c.digest(dec),"independent_credit":False,"no_action":True,"learner_effect":"NOT_TESTED"}
