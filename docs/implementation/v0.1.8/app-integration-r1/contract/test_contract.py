"""AP01 actual frozen resolver and public-contract tests; no SDK runtime or grading."""
import argparse,base64,copy,hashlib,json,sys,unittest
from pathlib import Path
import consumer_contract as c
import version_selector as v
import response_contract as rc
P=Path
a=argparse.ArgumentParser()
for k in ("repo","restored","catalog","output"):a.add_argument("--"+k,type=P,required=True)
args=a.parse_args()
RUNTIME=v.load_runtime(args.repo,args.restored)
AD,ENABLED=v.select(RUNTIME,"ADOPTED")
RB,DISABLED=v.select(RUNTIME,"ROLLBACK")
ROWS=json.loads(args.catalog.read_bytes())["records"]
ROW={x["id"]:x for x in ROWS}
S={"session_id":"s-1","generation":1,"version_binding":AD}
ROUTE={"record_id":"MM02.LISTENING.L1","goal":ROW["MM02.LISTENING.L1"]["goal"],"role":"SUPPORT"}
CAP=ROW[ROUTE["record_id"]]["runtime_route"]
TARGET={"kind":"AUDIO","case_ref":ROW[ROUTE["record_id"]]["positive_case_ref"],"asset_id":CAP["roles"]["SUPPORT"]["asset_id"],"asset_sha256":CAP["roles"]["SUPPORT"]["sha256"]}
PRESENT={"presentation_id":"p-1","route":ROUTE,"target":TARGET}
# Small contract fixture, not the actual PCM transport test (AP02).
BYTES=b"\0\0"*16
TICKET={"session":S,"request_id":"r-1","presentation":PRESENT,"delivery_id":"d-1","payload_sha256":hashlib.sha256(BYTES).hexdigest(),"payload_bytes":len(BYTES),"encoding":"PCM_S16LE","format":{"sample_rate":16000,"channels":1,"sample_bits":16,"frames":16}}
def changed(obj,key,val):return dict(copy.deepcopy(obj),**{key:val})
class Tests(unittest.TestCase):
    def reject(self,fn,*args):
        with self.assertRaises((ValueError,TypeError,KeyError)):fn(*args)
    def test_actual_adopted(self):
        self.assertIs(ENABLED,True);self.assertEqual(AD["candidate_sha256"],CAP["candidate_sha256"])
        self.assertEqual(AD["state_sha256"],RUNTIME.terminal["adoption_sha256"])
    def test_actual_rollback(self):
        self.assertIs(DISABLED,False);self.assertIsNone(RB["candidate_sha256"])
        self.assertEqual(RB["state_sha256"],RUNTIME.terminal["rollback_sha256"])
    def test_actual_forged_adoption(self):
        f=RUNTIME.f
        self.reject(f.resolve,RUNTIME.args,RUNTIME.ctx,RUNTIME.candidate,RUNTIME.pre,changed(RUNTIME.adoption,"scope","PRODUCTION"))
    def test_actual_forged_rollback(self):
        f=RUNTIME.f
        self.reject(f.resolve,RUNTIME.args,RUNTIME.ctx,RUNTIME.candidate,RUNTIME.pre,changed(RUNTIME.rollback,"reverted_adoption_sha256","0"*64))
    def test_terminal_bytes_tamper(self):
        x=RUNTIME
        raw=(x.args.repo/v.ROOT_REL/"release/cumulative-r1.json").read_bytes()
        self.reject(v.verify_terminal,x.f,x.manifest,raw+b" ",x.pre,x.adoption,x.rollback,x.candidate)
    def test_terminal_pre_tamper(self):
        x=RUNTIME;raw=(x.args.repo/v.ROOT_REL/"release/cumulative-r1.json").read_bytes()
        self.reject(v.verify_terminal,x.f,x.manifest,raw,changed(x.pre,"tree","0"*40),x.adoption,x.rollback,x.candidate)
    def test_terminal_adoption_tamper(self):
        x=RUNTIME;raw=(x.args.repo/v.ROOT_REL/"release/cumulative-r1.json").read_bytes()
        self.reject(v.verify_terminal,x.f,x.manifest,raw,x.pre,changed(x.adoption,"status","ADOPTED"),x.rollback,x.candidate)
    def test_terminal_rollback_tamper(self):
        x=RUNTIME;raw=(x.args.repo/v.ROOT_REL/"release/cumulative-r1.json").read_bytes()
        self.reject(v.verify_terminal,x.f,x.manifest,raw,x.pre,x.adoption,changed(x.rollback,"status","PASS"),x.candidate)
    def test_select_no_boolean_or_receipt(self):
        for val in (True,False,{},RUNTIME.adoption,"BASELINE","PRODUCTION"):self.reject(v.select,RUNTIME,val)
    def test_query_all_constructs(self):
        for row in ROWS:self.assertEqual(c.query({"level":row["level"],"construct":row["construct"],"ref":row["goal"]})["ref"],row["goal"])
    def test_query_invalid(self):
        for q in ({"level":True},{"level":10},{"construct":"WRITING"},{"ref":{"stable_id":"a"}},{"path":"/tmp/a"}):self.reject(c.query,q)
    def test_typed_identity(self):
        self.assertEqual(c.typed_ref(ROUTE["goal"]),ROUTE["goal"])
        self.reject(c.typed_ref,changed(ROUTE["goal"],"owner",True))
    def test_exact_route(self):
        self.assertEqual(c.match_route(ROUTE,ROW[ROUTE["record_id"]],AD),"READY")
        self.assertEqual(c.match_route(changed(ROUTE,"role","INDEPENDENT"),ROW[ROUTE["record_id"]],AD),"READY")
    def test_rollback_route_hold(self):
        self.assertEqual(c.match_route(ROUTE,ROW[ROUTE["record_id"]],RB),"HOLD")
    def test_route_wrong_candidate(self):
        self.reject(c.match_route,ROUTE,ROW[ROUTE["record_id"]],changed(AD,"candidate_sha256","0"*64))
    def test_route_wrong_source(self):
        self.reject(c.match_route,changed(ROUTE,"goal",changed(ROUTE["goal"],"version","other")),ROW[ROUTE["record_id"]],AD)
    def test_legacy_and_held(self):
        for row in ROWS:
            r={"record_id":row["id"],"goal":row["goal"],"role":"SUPPORT"}
            if row["runtime_route"]["status"]=="HOLD":self.assertEqual(c.match_route(r,row,AD),"HOLD")
            elif row["runtime_route"]["status"]=="EXACT_PRIOR_ENGINEERING_SUPPORT":
                self.assertEqual(c.match_route(r,row,RB),"READY")
                self.assertEqual(c.match_route(changed(r,"role","INDEPENDENT"),row,AD),"HOLD")
    def test_version_strict(self):
        for x in (changed(AD,"version","0.1.7"),changed(AD,"predecessor","0"*40),changed(RB,"candidate_sha256","0"*64),changed(AD,"state_sha256","bad")):self.reject(c.version_binding,x)
    def test_session_stale(self):
        c.match_session(S,S)
        for x in (changed(S,"generation",2),changed(S,"session_id","s-2"),changed(S,"version_binding",RB)):self.reject(c.match_session,x,S)
        self.reject(c.session_binding,changed(S,"generation",True))
    def test_commands(self):
        payloads={"QUERY":{"query":{}},"OPEN":{"view":"ADOPTED"},"PRESENT":{"session":S,"route":ROUTE},"OBSERVE":{"session":S,"presentation":PRESENT,"response":{"姓名":"测试"}},"ACK":{"session":S,"ticket":TICKET},"REFUSE":{"session":S,"ticket":TICKET},"POLL":{"session":S,"target_request_id":"r-1"},"STOP":{"session":S},"SWITCH":{"session":S,"view":"ROLLBACK"},"CLOSE":{"session":S}}
        for op,p in payloads.items():
            cmd=dict(op=op,request_id="r-2",**p)
            self.assertEqual(c.command(c.decode(c.canonical(cmd))),cmd)
    def test_no_authority_fields(self):
        cmd={"op":"PRESENT","request_id":"r-1","session":S,"route":ROUTE}
        for key in ("eligibility","score","origin","path","candidate_enabled","independent_credit","exposures","adoption"):self.reject(c.command,changed(cmd,key,True))
    def test_ack_session_mismatch(self):
        self.reject(c.command,{"op":"ACK","request_id":"r-2","session":changed(S,"generation",2),"ticket":TICKET})
    def test_bad_json(self):
        for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}',b'{"x":1.5}',b'{"x":"\\ud800"}',b'\xff',b'['*40+b']'*40,b' '*32769):self.reject(c.decode,raw)
    def test_ticket(self):
        self.assertEqual(c.ticket(TICKET),TICKET);self.assertEqual(c.verified_payload(TICKET,BYTES),BYTES)
    def test_ticket_mismatch(self):
        for x in (changed(TICKET,"delivery_id","d-2"),changed(TICKET,"request_id","r-2"),changed(TICKET,"payload_sha256","0"*64),changed(TICKET,"presentation",changed(PRESENT,"target",changed(TARGET,"asset_id","LKGA-0002")))):self.reject(c.match_ticket,x,TICKET)
    def test_wrong_bytes(self):
        self.reject(c.verified_payload,TICKET,b"X"*len(BYTES));self.reject(c.verified_payload,TICKET,BYTES[:-1])
    def test_format(self):
        for fmt in (changed(TICKET["format"],"frames",15),changed(TICKET["format"],"sample_bits",True),changed(TICKET["format"],"channels",0)):self.reject(c.ticket,changed(TICKET,"format",fmt))
    def test_target(self):
        self.reject(c.target,{"kind":"AUDIO","asset_id":"LKGA-0001"})
        self.reject(c.presentation,changed(PRESENT,"target",changed(TARGET,"asset_sha256","bad")))
        self.reject(c.match_presentation,changed(PRESENT,"presentation_id","p-2"),PRESENT)
    def test_text(self):
        t=changed(TICKET,"presentation",changed(PRESENT,"target",{"kind":"PRIOR_TASK","task_ref":ROUTE["goal"]}))
        t.update(encoding="UTF8_TEXT",format=None,payload_sha256=hashlib.sha256(b"\xff").hexdigest(),payload_bytes=1)
        self.reject(c.verified_payload,t,b"\xff")
        self.reject(c.ticket,changed(t,"format",TICKET["format"]))
    def test_response(self):
        for x in ({},{"a":True},{"a":None},{"a":"\ud800"},{"a":"a"*2049}):self.reject(c.response_slots,x)
        self.assertEqual(c.response_slots({"姓名":"测试"}),{"姓名":"测试"})
    def test_result_allowlist(self):
        h="a"*64
        r=dict(scope="EXACT_PRIOR_ENGINEERING_SUPPORT",evaluation="EVALUATED",outcome="CORRECT",observation_sha256=h,projection="PROJECTED",projection_sha256=h,decision="HOLD",reason="NO_ACTION",decision_sha256=h,independent_credit=False,no_action=True,learner_effect="NOT_TESTED")
        self.assertEqual(c.public_legacy_result(r),r)
        self.reject(c.public_legacy_result,changed(r,"answer","secret"))
        self.reject(c.public_legacy_result,changed(r,"independent_credit",True))
    def test_refusal(self):
        self.assertEqual(c.refusal("UNSUPPORTED","HOLD")["independent_credit"],False)
        self.reject(c.refusal,"UNSUPPORTED","PASS")
    def test_wire_response_catalog(self):
        row=ROW[ROUTE["record_id"]]
        item=dict(record_id=row["id"],level=row["level"],construct=row["construct"],goal=row["goal"],qualification=row["qualification"],availability=row["availability"],route_status="READY",roles=["SUPPORT","INDEPENDENT"])
        self.assertEqual(rc.envelope("q","CATALOG","OK",{"rows":[item]})["data"]["rows"],[item])
        self.reject(rc.public_catalog_row,changed(item,"roles",["SUPPORT","SUPPORT"]))
        self.reject(rc.public_catalog_row,changed(item,"answer","hidden"))
    def test_wire_response_delivery(self):
        d=dict(ticket=TICKET,display={"question":"问题\\n请作答"},payload_b64=base64.b64encode(BYTES).decode())
        # The actual value contains a newline, not a backslash sequence.
        d["display"]["question"]="问题\n请作答"
        self.assertEqual(rc.offer(d),BYTES)
        self.assertEqual(rc.envelope("r-1","DELIVERY","PENDING_ACK",d)["data"],d)
        self.reject(rc.offer,changed(d,"payload_b64","!!"))
        self.reject(rc.offer,changed(d,"display",{"question":"问题","expected_answer":"hidden"}))
        self.reject(rc.offer,changed(d,"payload_b64",base64.b64encode(b"x"*len(BYTES)).decode()))
    def test_wire_response_state(self):
        self.assertEqual(rc.envelope("r-1","OPENED","OK",{"session":S})["data"]["session"],S)
        r=rc.envelope("r-1","PRESENTED","OK",dict(presentation=PRESENT,delivery_id="d-1",payload_sha256=TICKET["payload_sha256"],exposure_count=1))
        self.reject(rc.response,changed(r,"independent_credit",True))
        self.reject(rc.envelope,"r-1","PENDING","WAIT",{"extra":1})
        self.reject(rc.envelope,"r-1","PRESENTED","OK",{"presentation":PRESENT})
        self.assertEqual(rc.envelope("r-1","CLOSED","OK",{"closure":{"connections_closed":19,"canonical_mutations":0,"persistent_sqlite":False},"exposure_count":1})["status"],"CLOSED")
    def test_wire_audio_result(self):
        result=dict(scope="ENGINEERING_ONLY",content={"outcome":"UNKNOWN","slots":{"姓名":"UNKNOWN"}},independent_credit=False,prior_route="HOLD",learner_effect="NOT_TESTED",feedback="REVIEW_ASKED_SLOTS",no_action=True)
        self.assertEqual(rc.envelope("r-1","OBSERVED","OK",{"presentation":PRESENT,"result":result})["data"]["result"],result)
        self.reject(rc.public_audio_result,changed(result,"prior_route","READY"))
        self.reject(rc.public_audio_result,changed(result,"content",{"outcome":"CORRECT","slots":{"姓名":"expected answer"}}))
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful()
    report={"schema":"learn-kg-v018-ap01-actual-r2","tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"A02":"PASS","A03":"PASS","adopted":AD,"rollback":RB,"resolver":"ACTUAL_FROZEN_EV05","source":c.PREDECESSOR,"terminal_sha256":v.CUMULATIVE_SHA,"actual_sdk_runtime":"NOT_RUN","learner_effect":"NOT_TESTED"}
    with args.output.open("xb") as f:f.write(c.canonical(report)+b"\n")
    print("AP01_ACTUAL_PASS",result.testsRun,hashlib.sha256(args.output.read_bytes()).hexdigest(),flush=True)
