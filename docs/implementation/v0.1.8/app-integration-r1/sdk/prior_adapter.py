"""AP02 source-backed adapter. Original EV04/MM04 owns evaluation and evidence."""
from pathlib import Path
import copy
import hashlib
import json
from consumer_contract import (ContractError, require, canonical, match_route,
                               PREDECESSOR, TREE, digest)
from response_contract import public_catalog_row, public_audio_result, public_legacy_result
from version_selector import load_runtime, select

CATALOG_SHA256 = "339ffc5584f21872962e95deb9c5eceb9988f4573928974d3540a9b95f75b5d2"
SUBJECT = "SYNTHETIC.EV04"
LEGACY = {"MM02.READING.L3":"CT.FAM.L3.READ", "MM02.WRITING.L2":"CT.FAM.L2.WRITE"}

class Catalog:
    def __init__(self, path):
        raw = Path(path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == CATALOG_SHA256, "catalog drift")
        data = json.loads(raw)
        require(data["predecessor"] == PREDECESSOR and data["tree"] == TREE, "source drift")
        self._rows = {x["id"]: x for x in data["records"]}
        require(len(data["records"]) == len(self._rows) == 32, "catalog denominator")
    def row(self, route):
        require(route["record_id"] in self._rows, "unknown route")
        return copy.deepcopy(self._rows[route["record_id"]])
    def query(self, q, binding):
        out = []
        for row in self._rows.values():
            if any(row[k] != q[k] for k in ("level","construct") if k in q): continue
            if "record_id" in q and row["id"] != q["record_id"]: continue
            if "ref" in q and canonical(row["goal"]) != canonical(q["ref"]): continue
            roles = [] if binding is None else [
                role for role in ("SUPPORT","INDEPENDENT")
                if match_route(dict(record_id=row["id"],goal=row["goal"],role=role),row,binding) == "READY"]
            out.append(public_catalog_row(dict(record_id=row["id"],level=row["level"],
                construct=row["construct"],goal=row["goal"],qualification=row["qualification"],
                availability=row["availability"],route_status="READY" if roles else "HOLD",roles=roles)))
        return out

class PriorFactory:
    """Configuration is trusted local input, never a public DTO."""
    def __init__(self, repo, restored):
        self.runtime = load_runtime(repo, restored)
    def selection(self, view):
        return select(self.runtime, view)
    def open(self, enabled, session_id, sink):
        return PriorSession(self.runtime, enabled, session_id, sink)

class PriorSession:
    def __init__(self, runtime, enabled, session_id, sink):
        self.runtime = runtime
        self.session_id = session_id
        self.clock = 0
        self.sink = sink
        self.route = None
        self.consumer = runtime.f.KnowledgeEvolutionConsumer(
            runtime.args.repo,runtime.args.archive,runtime.args.inputs,runtime.args.media,
            self._sink,candidate_enabled=enabled,subject_id=SUBJECT,session_id=session_id)
    def start(self):
        # Session already owns this handle before entering the frozen facade.
        self.consumer.__enter__()
    def _sink(self, meta, raw):
        r = self.route
        require(r is not None and isinstance(raw, bytes), "unbound sink")
        if r["record_id"] in LEGACY:
            # Frozen facade supplies actual stimulus bytes separately from the prompt.
            # Preserve both source fields in the single displayed UTF8 payload.
            stimulus = raw.decode("utf-8")
            require(stimulus == meta["stimulus"] and meta["role"] == r["role"], "legacy source drift")
            prompt = meta["prompt"]
            display = prompt if stimulus == prompt else stimulus + "\n" + prompt
            return self.sink(dict(kind="PRIOR_TASK",task_ref=meta["task_ref"]),
                dict(prompt=display,response_slots=meta["response_slots"],modality=meta["modality"]),
                display.encode("utf-8"),"UTF8_TEXT",None)
        fmt = meta["transport"]
        require(meta["role"] == r["role"] and hashlib.sha256(raw).hexdigest() == fmt["payload_sha256"],"PCM drift")
        target = dict(kind="AUDIO",case_ref=meta["target"]["source_ref"],
            asset_id=meta["stimulus"]["asset_id"],asset_sha256=meta["stimulus"]["sha256"])
        return self.sink(target,dict(question=meta["question"]),raw,"PCM_S16LE",
                         {k:fmt[k] for k in ("sample_rate","channels","sample_bits","frames")})
    def _request(self,b,op,rid):
        self.clock += 2
        q = {k:copy.deepcopy(v) for k,v in b.items() if k != "prior_exact_eligible"}
        q.update(request_id=rid,subject_id=SUBJECT,session_id=self.session_id,
                 operation=op,at_ms=self.clock)
        return q
    def present(self,row,route,rid):
        require(match_route(route,row,self.binding) == "READY","route unavailable")
        self.route = route
        try:
            if route["record_id"] in LEGACY:
                result = self.consumer.present_prior(LEGACY[route["record_id"]])
                return result["status"] == "READY"
            b = self.consumer.binding(route["record_id"],route["role"])
            require(b is not None,"missing actual binding")
            cap = row["runtime_route"]["roles"][route["role"]]
            require(b["goal"] == row["goal"] and b["stimulus"] == dict(asset_id=cap["asset_id"],sha256=cap["sha256"]),"actual source drift")
            g,_ = self.consumer.present(route["record_id"],route["role"],self._request(b,"PRESENT",rid))
            return g["status"] == "PRESENTABLE"
        finally:self.route = None
    def observe(self,presentation,answer,rid):
        r = presentation["route"]
        if r["record_id"] in LEGACY:
            return public_legacy_result(self.consumer.observe_prior(LEGACY[r["record_id"]],
                presentation["target"]["task_ref"],answer))
        b = self.consumer.binding(r["record_id"],r["role"])
        require(b is not None and presentation["target"] == dict(kind="AUDIO",case_ref=b["target"]["source_ref"],
            asset_id=b["stimulus"]["asset_id"],asset_sha256=b["stimulus"]["sha256"]),"observation binding drift")
        q = self._request(b,"OBSERVE",rid)
        payload = dict(slots=copy.deepcopy(answer))
        o = {k:copy.deepcopy(q[k]) for k in ("request_id","subject_id","session_id","target","goal","stimulus","at_ms")}
        o.update(observation_id="obs:"+rid,modality=q["response_modality"],origin="ENGINEERING_FIXTURE",
                 assistance="SUPPORT" if r["role"]=="SUPPORT" else "UNKNOWN",
                 response_evidence_sha256=digest(payload),payload=payload)
        g,out = self.consumer.observe(r["record_id"],r["role"],q,o)
        return public_audio_result(out) if g["status"]=="OBSERVATION_SCOPED" else None
    def stop(self):
        # STOP is supported by original facade before route selection, including rollback.
        b = self.runtime.ctx["tasks"]["LKGA-0001"]["binding"]
        g,_ = self.consumer.present("MM02.LISTENING.L1","SUPPORT",self._request(b,"STOP","stop:"+self.session_id))
        require(g["status"]=="STOP","prior stop failed")
    def close(self):
        self.consumer.__exit__(None,None,None)
        return self.consumer.closed_receipt
