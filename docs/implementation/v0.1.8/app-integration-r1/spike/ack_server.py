"""L2 seam spike only: actual MM04/EV04 blocking sink + separate HTTP client.
Local loopback, one isolated session, synthetic commands. Not product server.
"""
import argparse,base64,hashlib,json,threading,time,uuid,queue,sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
p=argparse.ArgumentParser()
for k in ("repo","restored","ready","report"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args()
root=a.repo/"docs/implementation/v0.1.7/evolution-r1"
sys.path.insert(0,str(root/"release"))
import finalize as f
from evolution_consumer import KnowledgeEvolutionConsumer
from types import SimpleNamespace
repo=a.repo.resolve();r=a.restored
args=SimpleNamespace(repo=repo,archive=r/"archive.zip",inputs=r/"inputs",media=r/"media")
ctx=f.load(repo);c=f.verify_candidate(ctx,f.read("evolution/candidate-r1.json"))
pre=f.read("release/pre-validation.json");adopt=f.read("release/adoption-r1.json")
assert f.resolve(args,ctx,c,pre,adopt) is True
session="L2.SPIKE";generation=1
cv=threading.Condition();work=queue.Queue();pending=None;finished={};used=set();stopped=False;ready=False;clock=0
active=None;fatal=None;closure=None
def sink(meta,payload):
    global pending
    with cv:
        assert pending is None and active is not None
        h=hashlib.sha256(payload).hexdigest()
        assert h==meta["transport"]["payload_sha256"]
        ticket=dict(session=session,generation=generation,request_id=active["request_id"],role=active["role"],delivery_id=uuid.uuid4().hex,payload_sha256=h,bytes=len(payload),candidate_sha256=c["candidate_sha256"])
        pending={"ticket":ticket,"payload":base64.b64encode(payload).decode(),"decision":None}
        cv.notify_all()
        cv.wait_for(lambda:pending["decision"] is not None,timeout=12)
        ok=pending["decision"]=="ACK"
        pending=None;cv.notify_all()
        return ok
def worker():
    global active,ready,clock,fatal,closure
    rt=None
    try:
        rt=KnowledgeEvolutionConsumer(repo,args.archive,args.inputs,args.media,sink,candidate_enabled=True,session_id=session)
        with rt as x:
            with cv:ready=True;cv.notify_all()
            while True:
                cmd=work.get()
                if cmd is None:break
                with cv:active=cmd
                role=cmd["role"];b=ctx["tasks"]["LKGA-0001" if role=="SUPPORT" else "LKGA-0002"]["binding"]
                clock+=2;q={k:v for k,v in b.items() if k!="prior_exact_eligible"}
                q.update(request_id=cmd["request_id"],subject_id="SYNTHETIC.EV04",session_id=session,operation=cmd["operation"],at_ms=clock)
                g,m=x.present("MM02.LISTENING.L1",role,q)
                # Actual MM04 exposure receipt is inaccessible after STOP; snapshot before it.
                exp=x.exposure_receipt() if cmd["operation"]!="STOP" else None
                with cv:
                    finished[cmd["request_id"]]=dict(status=g["status"],reason=g["reason"],exposures=len(exp) if exp is not None else None)
                    active=None;cv.notify_all()
        closure=rt.closed_receipt
    except Exception as e:
        with cv:fatal=type(e).__name__+":"+str(e);cv.notify_all()
th=threading.Thread(target=worker);th.start()
with cv:
    assert cv.wait_for(lambda:ready or fatal,timeout=120) and not fatal,fatal
class H(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def sendj(self,n,x):
        raw=json.dumps(x,separators=(",",":")).encode()
        self.send_response(n);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        global stopped
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<4096:return self.sendj(400,{"error":"size"})
            q=json.loads(self.rfile.read(n))
            with cv:
                if self.path=="/start":
                    if stopped or active or pending or not work.empty() or set(q)!={"request_id","role"} or q["request_id"] in used or q["role"] not in ("SUPPORT","INDEPENDENT"):return self.sendj(409,{"error":"state"})
                    used.add(q["request_id"]);work.put({**q,"operation":"PRESENT"});return self.sendj(202,{"accepted":True})
                if self.path=="/ack":
                    if stopped or pending is None or pending["decision"] is not None or q!=pending["ticket"]:return self.sendj(409,{"error":"stale_or_mismatched"})
                    pending["decision"]="ACK";cv.notify_all();return self.sendj(200,{"accepted":True})
                if self.path=="/stop":
                    if stopped or set(q)!={"session","generation"} or q!={"session":session,"generation":generation}:return self.sendj(409,{"error":"state"})
                    stopped=True
                    if pending and pending["decision"] is None:pending["decision"]="CANCEL"
                    work.put({"request_id":"stop","role":"SUPPORT","operation":"STOP"});cv.notify_all();return self.sendj(202,{"accepted":True})
                return self.sendj(404,{})
        except Exception:return self.sendj(400,{"error":"invalid"})
    def do_GET(self):
        with cv:
            if self.path=="/pending":return self.sendj(200,{"pending":None if pending is None or pending["decision"] is not None else {"ticket":pending["ticket"],"payload":pending["payload"]}})
            if self.path=="/results":return self.sendj(200,{"finished":finished,"fatal":fatal})
        return self.sendj(404,{})
srv=ThreadingHTTPServer(("127.0.0.1",0),H);srv.timeout=.2
a.ready.write_text(str(srv.server_address[1]))
deadline=time.monotonic()+90
while time.monotonic()<deadline:
    srv.handle_request()
    with cv:
        if "stop" in finished or fatal:break
# allow client to read terminal/late-ACK checks before shutdown
end=time.monotonic()+3
while time.monotonic()<end:srv.handle_request()
srv.server_close();work.put(None);th.join(10)
assert not th.is_alive() and not fatal
assert finished["ok"]["status"]=="PRESENTABLE" and finished["ok"]["exposures"]==1
assert finished["cancel"]["status"]=="HOLD" and finished["cancel"]["exposures"]==1
assert finished["stop"]["status"]=="STOP"
assert closure=={"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False}
a.report.write_text(json.dumps(dict(status="PASS_ACTUAL_CROSS_PROCESS_ACK",results=finished,closure=closure,candidate=c["candidate_sha256"],native_app="NOT_RUN",human_hearing="NOT_TESTED",learner_effect="NOT_TESTED"),sort_keys=True)+"\n")
