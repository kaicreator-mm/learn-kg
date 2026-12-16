"""Developer fixture, not real SDK runtime. Exact catalog row; synthetic PCM."""
import base64,copy,hashlib,json,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/"contract"),str(root/"examples")]
import consumer_contract as c
import response_contract as rc
from reference_consumer import Consumer,Progress
row=next(x for x in json.loads((root/"intake/source/catalog-r2.json").read_text())["records"] if x["id"]=="MM02.LISTENING.L1")
cap=row["runtime_route"]
s=dict(session_id="fixture",generation=1,version_binding=dict(version="0.1.8",predecessor=c.PREDECESSOR,view="ADOPTED",candidate_sha256=cap["candidate_sha256"],state_sha256="a"*64))
item=dict(record_id=row["id"],level=row["level"],construct=row["construct"],goal=row["goal"],qualification=row["qualification"],availability=row["availability"],route_status="READY",roles=["SUPPORT","INDEPENDENT"])
route=dict(record_id=item["record_id"],goal=item["goal"],role="SUPPORT")
p=dict(presentation_id="fixture-p",route=route,target=dict(kind="AUDIO",case_ref=row["positive_case_ref"],asset_id=cap["roles"]["SUPPORT"]["asset_id"],asset_sha256=cap["roles"]["SUPPORT"]["sha256"]))
raw=bytes(32)
t=dict(session=s,request_id="fixture-r",presentation=p,delivery_id="fixture-d",payload_sha256=hashlib.sha256(raw).hexdigest(),payload_bytes=32,encoding="PCM_S16LE",format=dict(sample_rate=16000,channels=1,sample_bits=16,frames=16))
offer=dict(ticket=t,display=dict(question="测试"),payload_b64=base64.b64encode(raw).decode())
res=dict(scope="ENGINEERING_ONLY",content=None,independent_credit=False,prior_route="HOLD",learner_effect="NOT_TESTED",feedback="TRANSPORT_ONLY",no_action=True)
def cmd(q):
    global ack
    op=q["op"];rid=q["request_id"]
    if op=="OPEN":return rc.envelope(rid,"OPENED","OK",{"session":s})
    if op=="QUERY":return rc.envelope(rid,"CATALOG","OK",{"rows":[item]})
    if op=="PRESENT":
        d=copy.deepcopy(offer);d["ticket"]["request_id"]=rid if mode!="stale" else "wrong"
        r=rc.envelope(rid,"DELIVERY","WAIT",d)
        if mode=="corrupt":r["data"]["payload_b64"]=base64.b64encode(b"x"*32).decode()
        return r
    if op=="ACK":
        assert client.buffer==raw;ack+=1
        return rc.envelope(rid,"ACK_ACCEPTED","OK")
    if op=="POLL":return rc.envelope(q["target_request_id"],"PRESENTED","OK",dict(presentation=p,delivery_id=t["delivery_id"],payload_sha256=t["payload_sha256"],exposure_count=1))
    if op=="OBSERVE":return rc.envelope(rid,"OBSERVED","OK",dict(presentation=p,result=res))
    raise AssertionError(op)
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/"progress.json"
    for mode in ("normal","corrupt","stale"):
        ack=0;client=Consumer(cmd,c.command,rc.response,rc.offer,Progress(path));client.open()
        item=client.query(level=1)[0]
        if mode=="normal":
            assert client.present(item)==offer["display"] and ack==1
            assert client.observe({"slot":"synthetic"})==res
            assert "synthetic" not in path.read_text()
        else:
            try:client.present(item)
            except ValueError:pass
            else:raise AssertionError("invalid offer accepted")
            assert ack==0 and client.presented is None
    Progress(path).save("PENDING",s,item["record_id"],"interrupted")
    assert Progress(path).value["status"]=="INTERRUPTED"
print("PYTHON_FIXTURE_PASS normal corrupt stale restart")
Path(sys.argv[1]).write_text(json.dumps(dict(session=s,item=item,offer=offer,result=res)))
