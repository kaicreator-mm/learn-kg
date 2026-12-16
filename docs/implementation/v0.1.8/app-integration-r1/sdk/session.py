"""AP02 owner-thread session and atomic delivery reservation."""
import base64
import copy
import hashlib
import queue
import threading
import uuid
from concurrent.futures import Future
from consumer_contract import (command, ContractError, require, match_session, match_route,
                               match_ticket, match_presentation)
from response_contract import envelope, offer, closure
from prior_adapter import Catalog, PriorFactory

def uid(): return uuid.uuid4().hex

class Session:
    def __init__(self, factory, view, generation, timeout):
        self.factory=factory; self.timeout=timeout; self.cv=threading.Condition()
        self.queue=queue.Queue(); self.active=None; self.pending=None
        self.presented=None; self.results={}; self.used=set()
        self.stopped=False; self.closing=False; self.exposures=0
        self.binding=None; self.backend=None; self.receipt=None
        self.thread=threading.Thread(target=self._worker,daemon=True)
        self.thread.start()
        self._submit(self._open,view,generation).result(timeout=120)
    def _worker(self):
        while True:
            item=self.queue.get()
            if item is None: return
            future,fn,args=item
            try:future.set_result(fn(*args))
            except BaseException as exc:future.set_exception(exc)
    def _submit(self,fn,*args):
        f=Future();self.queue.put((f,fn,args));return f
    def _open(self,view,generation):
        binding,enabled=self.factory.selection(view)
        self.binding=dict(session_id=uid(),generation=generation,version_binding=binding)
        self.backend=self.factory.open(enabled,self.binding["session_id"],self._sink)
        self.backend.binding=binding
    def _sink(self,target,display,raw,encoding,fmt):
        with self.cv:
            if self.stopped or self.closing or self.active is None or self.pending is not None:return False
            rid,route=self.active
            p=dict(presentation_id=uid(),route=copy.deepcopy(route),target=target)
            ticket=dict(session=self.binding,request_id=rid,presentation=p,delivery_id=uid(),
                payload_sha256=hashlib.sha256(raw).hexdigest(),payload_bytes=len(raw),encoding=encoding,format=fmt)
            data=dict(ticket=ticket,display=display,payload_b64=base64.b64encode(raw).decode("ascii"))
            offer(data)
            pending=dict(data=data,decision=None);self.pending=pending
            self.cv.notify_all()
            self.cv.wait_for(lambda:pending["decision"] is not None,timeout=self.timeout)
            if pending["decision"] is None:pending["decision"]="TIMEOUT"
            self.pending=None
            self.cv.notify_all()
            if pending["decision"]=="ACK":
                self._acked=ticket
                return True
            return False
    def _run_present(self,row,route,rid):
        try:
            ok=self.backend.present(row,route,rid)
            with self.cv:
                if ok and self._acked is not None:
                    t=self._acked;self.exposures+=1;self.presented=t["presentation"]
                    out=envelope(rid,"PRESENTED","ACTUAL_TRANSPORT_ACKNOWLEDGED",dict(
                        presentation=self.presented,delivery_id=t["delivery_id"],
                        payload_sha256=t["payload_sha256"],exposure_count=self.exposures))
                else:out=envelope(rid,"HOLD","PRIOR_PRESENTATION_UNAVAILABLE")
        except Exception:
            out=envelope(rid,"REJECTED","PRIOR_PRESENTATION_ERROR")
        with self.cv:
            self.results[rid]=out;self.active=None;self._acked=None;self.cv.notify_all()
    def _run_observe(self,p,answer,rid):
        try:
            result=self.backend.observe(p,answer,rid)
            return envelope(rid,"OBSERVED","ACTUAL_PRIOR_RESULT",dict(presentation=p,result=result)) if result is not None else envelope(rid,"HOLD","PRIOR_OBSERVATION_UNAVAILABLE")
        except Exception:return envelope(rid,"REJECTED","PRIOR_OBSERVATION_ERROR")
        finally:
            with self.cv:self.active=None;self.cv.notify_all()
    def _cancel(self):
        if self.pending is not None and self.pending["decision"] is None:
            self.pending["decision"]="CANCEL"
        self.cv.notify_all()
    def dispatch(self,req,catalog):
        op=req["op"];rid=req["request_id"]
        with self.cv:
            match_session(req["session"],self.binding)
            require(not self.closing,"closing")
            require(rid not in self.used,"duplicate request")
            self.used.add(rid)
            if op=="POLL":
                target=req["target_request_id"]
                if target in self.results:return copy.deepcopy(self.results[target])
                if self.active and self.active[0]==target:
                    if self.pending and self.pending["decision"] is None:return envelope(target,"DELIVERY","VERIFY_AND_ACK",self.pending["data"])
                    return envelope(target,"PENDING","WORKER_ACTIVE")
                return envelope(target,"REJECTED","UNKNOWN_REQUEST")
            if op in ("ACK","REFUSE"):
                require(not self.stopped and self.pending is not None and self.pending["decision"] is None,"no pending delivery")
                match_ticket(req["ticket"],self.pending["data"]["ticket"])
                self.pending["decision"]="ACK" if op=="ACK" else "REFUSE"
                self.cv.notify_all()
                return envelope(rid,"ACK_ACCEPTED" if op=="ACK" else "HOLD","DELIVERY_DECISION_RECORDED")
            if op=="STOP":
                require(not self.stopped,"already stopped")
                self.stopped=True;self._cancel();self.presented=None
                f=self._submit(self.backend.stop)
            else:
                require(not self.stopped and self.active is None,"session busy or stopped")
                if op=="PRESENT":
                    require(self.presented is None,"prior presentation not observed")
                    route=req["route"];row=catalog.row(route)
                    if match_route(route,row,self.binding["version_binding"])!="READY":return envelope(rid,"HOLD","ROUTE_UNAVAILABLE")
                    self.active=(rid,route);self._acked=None # reserve before enqueue
                    self._submit(self._run_present,row,route,rid)
                    return envelope(rid,"PENDING","WORKER_RESERVED")
                if op=="OBSERVE":
                    require(self.presented is not None,"no actual presentation")
                    match_presentation(req["presentation"],self.presented)
                    p=self.presented;self.presented=None
                    self.active=(rid,p["route"])
                    f=self._submit(self._run_observe,p,req["response"],rid)
                else:raise ContractError("unsupported operation")
        result=f.result(timeout=120)
        if op=="STOP":
            with self.cv:self.presented=None
            return envelope(rid,"STOP","ACTUAL_PRIOR_STOP")
        return result
    def close(self):
        with self.cv:
            self.closing=True;self._cancel()
            f=self._submit(self.backend.close)
        receipt=f.result(timeout=120);closure(receipt)
        self.queue.put(None);self.thread.join(5)
        require(not self.thread.is_alive(),"worker not closed")
        return receipt

class SDK:
    def __init__(self,catalog,factory,*,delivery_timeout=12):
        require(0<delivery_timeout<=60,"invalid timeout")
        self.catalog=catalog;self.factory=factory;self.timeout=delivery_timeout
        self.session=None;self.generation=0;self.lifecycle=threading.Lock()
        self.lifecycle_ids=set()
    @classmethod
    def configured(cls,repo,restored,catalog_path,**kwargs):
        return cls(Catalog(catalog_path),PriorFactory(repo,restored),**kwargs)
    def _open(self,view):
        self.generation+=1
        self.session=Session(self.factory,view,self.generation,self.timeout)
        return copy.deepcopy(self.session.binding)
    def command(self,raw):
        rid="invalid-request"
        try:
            req=command(raw);op=req["op"];rid=req.get("target_request_id",req["request_id"]) if op=="POLL" else req["request_id"]
            if op in ("OPEN","SWITCH","CLOSE"):
                with self.lifecycle:
                    require(req["request_id"] not in self.lifecycle_ids,"duplicate lifecycle request")
                    self.lifecycle_ids.add(req["request_id"])
                    if op=="OPEN":
                        require(self.session is None,"session already open")
                        return envelope(rid,"OPENED","VALIDATED_VIEW",dict(session=self._open(req["view"])))
                    s=self.session;require(s is not None,"no session")
                    match_session(req["session"],s.binding)
                    c=s.close();self.session=None
                    if op=="CLOSE":return envelope(rid,"CLOSED","ACTUAL_RESOURCE_CLOSURE",dict(closure=c,exposure_count=s.exposures))
                    return envelope(rid,"OPENED","VALIDATED_SWITCH",dict(session=self._open(req["view"]),previous_closure=c))
            s=self.session
            if op=="QUERY":
                b=None if s is None or s.closing or s.stopped else s.binding["version_binding"]
                return envelope(rid,"CATALOG","SOURCE_CATALOG",dict(rows=self.catalog.query(req["query"],b)))
            require(s is not None,"no session")
            return s.dispatch(req,self.catalog)
        except (ContractError,ValueError,KeyError,TypeError):
            return envelope(rid,"REJECTED","INVALID_OR_STALE_REQUEST")
        except Exception:
            return envelope(rid,"REJECTED","SDK_RUNTIME_ERROR")
