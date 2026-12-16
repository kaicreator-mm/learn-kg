"""AP03 reference consumer: caller supplies the installed SDK command callable.
No scoring, no source paths, and no persistent answers or payloads.
"""
import copy, json, os, tempfile, time, uuid
from pathlib import Path

SCOPE = "INTERNAL_RESEARCH_ENGINEERING_ONLY"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def same(a,b):
    return json.dumps(a,sort_keys=True,ensure_ascii=False)==json.dumps(b,sort_keys=True,ensure_ascii=False)

class Progress:
    def __init__(self,path):
        self.path=Path(path)
        self.value=json.loads(self.path.read_text()) if self.path.exists() else None
        if self.value and self.value["status"]=="PENDING":
            self.save("INTERRUPTED",self.value["session"],self.value["record_id"],self.value["request_id"])
    def save(self,status,session,record_id,request_id):
        require(status in ("PENDING","INTERRUPTED","HOLD","REJECTED","STOP","OBSERVED","CLOSED"),"progress status")
        v=dict(status=status,session=session,record_id=record_id,request_id=request_id)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(v,f,sort_keys=True);f.flush();os.fsync(f.fileno())
            os.replace(name,self.path)
        finally:
            if os.path.exists(name):os.unlink(name)
        self.value=v

class Consumer:
    def __init__(self,command,validate_request,validate_response,verify_offer,progress,timeout=20):
        self.command=command
        self.validate_request=validate_request
        self.validate_response=validate_response
        self.verify_offer=verify_offer
        self.progress=progress
        self.timeout=timeout
        self.session=None
        self.buffer=None
        self.presented=None
    def call(self,op,_request_id=None,**data):
        rid=_request_id or uuid.uuid4().hex
        req=self.validate_request(dict(op=op,request_id=rid,**data))
        res=self.validate_response(self.command(req))
        require(res["request_id"]==(data["target_request_id"] if op=="POLL" else rid),"response correlation")
        return res
    def open(self,view="ADOPTED"):
        require(self.session is None,"close existing session first")
        r=self.call("OPEN",view=view)
        require(r["status"]=="OPENED","open failed")
        s=r["data"]["session"]
        require(s["version_binding"]["view"]==view,"view mismatch")
        self.session=s;self.presented=None;self.buffer=None
        return s
    def query(self,**query):
        r=self.call("QUERY",query=query)
        require(r["status"]=="CATALOG","query failed")
        return r["data"]["rows"]
    def present(self,row,role="SUPPORT"):
        require(self.session is not None,"open first")
        require(row["route_status"]=="READY" and role in row["roles"],"route held")
        route=dict(record_id=row["record_id"],goal=row["goal"],role=role)
        self.buffer=None;self.presented=None
        rid=uuid.uuid4().hex
        self.progress.save("PENDING",self.session,row["record_id"],rid)
        r=self.call("PRESENT",_request_id=rid,session=self.session,route=route)
        deadline=time.monotonic()+self.timeout
        ticket=None
        display=None
        while True:
            status=r["status"]
            if status=="DELIVERY":
                require(ticket is None,"duplicate delivery")
                data=r["data"];t=data["ticket"]
                require(t["request_id"]==rid and same(t["session"],self.session) and same(t["presentation"]["route"],route),"ticket mismatch")
                raw=self.verify_offer(data)
                # Text payload must match the prompt actually displayed.
                if t["encoding"]=="UTF8_TEXT":
                    require(raw.decode("utf-8")==data["display"]["prompt"],"prompt mismatch")
                self.buffer=bytes(raw)
                display=copy.deepcopy(data["display"]);ticket=copy.deepcopy(t)
                ack=self.call("ACK",session=self.session,ticket=ticket)
                require(ack["status"]=="ACK_ACCEPTED","ack rejected")
            elif status=="PRESENTED":
                d=r["data"]
                require(ticket is not None and same(d["presentation"],ticket["presentation"]) and d["delivery_id"]==ticket["delivery_id"] and d["payload_sha256"]==ticket["payload_sha256"],"presentation correlation")
                self.presented=copy.deepcopy(d["presentation"])
                return display
            elif status in ("HOLD","REJECTED","STOP","INTERRUPTED"):
                self.progress.save(status,self.session,row["record_id"],rid)
                self.buffer=None
                return None
            else:
                require(status=="PENDING","unexpected presentation status")
            if time.monotonic()>=deadline:
                self.progress.save("INTERRUPTED",self.session,row["record_id"],rid)
                self.buffer=None
                raise TimeoutError("presentation timed out; STOP before reopening")
            time.sleep(.02)
            r=self.call("POLL",session=self.session,target_request_id=rid)
    def observe(self,answers):
        require(self.presented is not None,"no presentation")
        p=self.presented
        r=self.call("OBSERVE",session=self.session,presentation=p,response=answers)
        require(r["status"]=="OBSERVED" and same(r["data"]["presentation"],p),"observation correlation")
        self.progress.save("OBSERVED",self.session,p["route"]["record_id"],r["request_id"])
        self.presented=None;self.buffer=None
        return r["data"]["result"]
    def stop(self):
        r=self.call("STOP",session=self.session)
        require(r["status"]=="STOP","stop failed")
        self.progress.save("STOP",self.session,None,r["request_id"])
        self.presented=None;self.buffer=None
        return r
    def switch(self,view):
        previous=self.session
        r=self.call("SWITCH",session=previous,view=view)
        require(r["status"]=="OPENED" and "previous_closure" in r["data"],"switch failed")
        s=r["data"]["session"]
        require(s["version_binding"]["view"]==view and not same(s,previous),"switch identity")
        self.session=s;self.presented=None;self.buffer=None
        self.progress.save("CLOSED",previous,None,r["request_id"])
        return s
    def close(self):
        r=self.call("CLOSE",session=self.session)
        require(r["status"]=="CLOSED","close failed")
        self.progress.save("CLOSED",self.session,None,r["request_id"])
        self.session=None;self.presented=None;self.buffer=None
        return r
