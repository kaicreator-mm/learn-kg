"""EV04 source-attested research route adapter over the unchanged MM04 facade."""
from pathlib import Path
import copy, sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"evolution"))
from evolution import load, view, verify_candidate, strict_json, require, ContractError
sys.path.insert(0,str(ROOT.parents[2]/"v0.1.6/multimodal-r1/consumer"))
from multimodal_runtime import MultimodalConsumer, result, valid

class KnowledgeEvolutionConsumer:
    """Fixed view per isolated engineering session; never adopts or edits knowledge.
    Caller supplies actual local archive/input/media roots and trusted sink, not context.
    """
    def __init__(self,repo,archive,inputs,media,sink,*,candidate_enabled=False,subject_id="SYNTHETIC.EV04",session_id="EV04.R1"):
        self._ctx=load(repo)
        c=None
        if candidate_enabled:
            c=strict_json((Path(repo)/"docs/implementation/v0.1.7/evolution-r1/evolution/candidate-r1.json").read_bytes())
            c=verify_candidate(self._ctx,c)
        self._view=view(self._ctx,c)
        self.candidate_sha256=self._view["candidate_sha256"]
        self._prior=MultimodalConsumer(archive,Path(inputs)/"aux",Path(inputs)/"history",media,sink,subject_id=subject_id,session_id=session_id)
        self._subject=subject_id
        self._session=session_id
        self._opened=False
        self._stopped=False
        self._presented=set()
    def __enter__(self):
        self._prior.__enter__();self._opened=True
        return self
    def __exit__(self,*args):
        try:self._prior.__exit__(*args)
        finally:self._opened=False
    @property
    def closed_receipt(self):
        return copy.deepcopy(self._prior.closed_receipt)
    def exposure_receipt(self):
        return self._prior.exposure_receipt()
    def _select(self,knowledge_id,role):
        require(self._opened and not self._stopped,"closed or stopped")
        require(role in ("SUPPORT","INDEPENDENT"),"unsupported role")
        rec=self._view["records"].get(knowledge_id)
        require(rec is not None and rec["construct"]=="LISTENING","unsupported knowledge")
        cap=self._view["effective_capabilities"].get(knowledge_id)
        if cap is None:return None
        row=cap["roles"][role]
        b=self._prior.binding(row["asset_id"])
        require(b["stimulus"]==dict(asset_id=row["asset_id"],sha256=row["sha256"]) and b["goal"]==cap["goal"] and b["target"].get("source_ref")==cap["case"] and b["role"]==role and b["construct"]=="LISTENING" and b["purpose"]=="INTERNAL_RESEARCH","actual binding mismatch")
        return b
    def _route(self,knowledge_id,role,q,operation):
        valid("request",q)
        require(q["subject_id"]==self._subject and q["session_id"]==self._session and q["purpose"]=="INTERNAL_RESEARCH" and q["operation"]==operation and q["role"]==role,"request scope mismatch")
        b=self._select(knowledge_id,role)
        if b is None:return None
        require(all(q[k]==v for k,v in b.items() if k!="prior_exact_eligible"),"request binding mismatch")
        return b
    def present(self,knowledge_id,role,q):
        try:
            if q.get("operation")=="STOP":
                require(self._opened,"closed")
                g,m=self._prior.present(q)
                if g["status"]=="STOP":self._stopped=True
                return g,m
            b=self._route(knowledge_id,role,q,"PRESENT")
            if b is None:return result("HOLD","NO_EFFECTIVE_KNOWLEDGE_ROUTE"),None
            g,m=self._prior.present(q)
            if g["status"]=="PRESENTABLE":
                self._presented.add((knowledge_id,role,b["stimulus"]["asset_id"]))
            return g,m
        except (ValueError,TypeError,KeyError,AttributeError):
            return result("REJECTED","INVALID_EVOLUTION_ROUTE"),None
    def observe(self,knowledge_id,role,q,o):
        try:
            b=self._route(knowledge_id,role,q,"OBSERVE")
            if b is None:return result("HOLD","NO_EFFECTIVE_KNOWLEDGE_ROUTE"),None
            if (knowledge_id,role,b["stimulus"]["asset_id"]) not in self._presented:
                return result("HOLD","NO_ACTUAL_ROUTE_PRESENTATION"),None
            return self._prior.observe(q,o)
        except (ValueError,TypeError,KeyError,AttributeError):
            return result("REJECTED","INVALID_EVOLUTION_ROUTE"),None
    def binding(self,knowledge_id,role):
        """Read selected binding only. No delivery, exposure or qualification."""
        return copy.deepcopy(self._select(knowledge_id,role))
    def present_prior(self,family):
        require(self._opened and not self._stopped,"closed or stopped")
        return self._prior.present_prior(family)
    def observe_prior(self,family,task_ref,response):
        require(self._opened and not self._stopped,"closed or stopped")
        return self._prior.observe_prior(family,task_ref,response)
