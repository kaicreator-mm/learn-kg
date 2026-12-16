"""AP02 concurrency tests with actual AP00 source catalog; backend fixture only."""
import copy
import hashlib
import pathlib
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from consumer_contract import PREDECESSOR
from prior_adapter import Catalog
from session import SDK

ROOT=pathlib.Path(__file__).resolve().parents[2]
CLOSURE=dict(connections_closed=19,canonical_mutations=0,persistent_sqlite=False)
CANDIDATE="b65c1f99591bb0a714fe03dc51ca674bb5986c97ae58505e1eb99088892482c5"
class Backend:
    def __init__(self,sink):
        self.sink=sink;self.owner=threading.get_ident()
    def check(self): assert self.owner==threading.get_ident()
    def start(self):self.check()
    def present(self,row,route,rid):
        self.check()
        if route["record_id"]=="MM02.LISTENING.L1":
            cap=row["runtime_route"]["roles"][route["role"]]
            target=dict(kind="AUDIO",case_ref=row["positive_case_ref"],asset_id=cap["asset_id"],asset_sha256=cap["sha256"])
            return self.sink(target,dict(question="fixture"),b"\0\0"*8,"PCM_S16LE",dict(sample_rate=8000,channels=1,sample_bits=16,frames=8))
        return self.sink(dict(kind="PRIOR_TASK",task_ref=row["goal"]),dict(prompt="测试",response_slots=["x"],modality="TEXT"),"测试".encode(),"UTF8_TEXT",None)
    def observe(self,p,answer,rid):
        self.check()
        if p["target"]["kind"]=="AUDIO":
            return dict(scope="ENGINEERING_ONLY",content=None,independent_credit=False,prior_route="HOLD",learner_effect="NOT_TESTED",feedback="TRANSPORT_ONLY",no_action=True)
        return dict(scope="EXACT_PRIOR_ENGINEERING_SUPPORT",evaluation="FIXTURE",outcome="UNKNOWN",observation_sha256="a"*64,projection="FIXTURE",projection_sha256="b"*64,decision="HOLD",reason="FIXTURE",decision_sha256="c"*64,independent_credit=False,no_action=True,learner_effect="NOT_TESTED")
    def stop(self):self.check()
    def close(self):self.check();return CLOSURE.copy()
class Factory:
    def selection(self,view):
        return dict(version="0.1.8",predecessor=PREDECESSOR,view=view,candidate_sha256=CANDIDATE if view=="ADOPTED" else None,state_sha256="a"*64),view=="ADOPTED"
    def open(self,enabled,sid,sink):return Backend(sink)
class Tests(unittest.TestCase):
    def setUp(self):
        self.sdk=SDK(Catalog(ROOT/"intake/source/catalog-r2.json"),Factory(),delivery_timeout=.3)
        self.n=0;self.s=self.call("OPEN",view="ADOPTED")["data"]["session"]
    def call(self,op,**kw):
        self.n+=1
        if op not in ("OPEN","QUERY") and "session" not in kw:kw["session"]=self.s
        return self.sdk.command(dict(op=op,request_id="r"+str(self.n),**kw))
    def route(self,record="MM02.READING.L3",role="SUPPORT"):
        rows=self.call("QUERY",query={"record_id":record})["data"]["rows"]
        return dict(record_id=record,goal=rows[0]["goal"],role=role)
    def present(self,record="MM02.READING.L3",role="SUPPORT"):
        r=self.call("PRESENT",route=self.route(record,role))
        self.assertEqual(r["status"],"PENDING");return r["request_id"]
    def poll(self,rid,wanted):
        until=time.monotonic()+3
        while time.monotonic()<until:
            r=self.call("POLL",target_request_id=rid)
            if r["status"]==wanted:return r
            time.sleep(.005)
        self.fail(str(r))
    def tearDown(self):
        if self.sdk.session is not None:
            self.s=self.sdk.session.binding
            self.assertEqual(self.call("CLOSE")["status"],"CLOSED")
    def test_actual_catalog(self):
        rows=self.call("QUERY",query={})["data"]["rows"]
        self.assertEqual(len(rows),32)
        self.assertEqual(sum(r["route_status"]=="READY" for r in rows),3)
        self.assertEqual(self.call("QUERY",query={"level":3,"construct":"READING"})["data"]["rows"][0]["level"],3)
    def test_ack_observe(self):
        rid=self.present()
        t=self.poll(rid,"DELIVERY")["data"]["ticket"]
        wrong=copy.deepcopy(t);wrong["payload_sha256"]="f"*64
        self.assertEqual(self.call("ACK",ticket=wrong)["status"],"REJECTED")
        self.assertEqual(self.call("ACK",ticket=t)["status"],"ACK_ACCEPTED")
        self.assertEqual(self.call("ACK",ticket=t)["status"],"REJECTED")
        p=self.poll(rid,"PRESENTED")["data"]
        self.assertEqual(p["exposure_count"],1)
        self.assertEqual(self.call("OBSERVE",presentation=p["presentation"],response={"x":"a"})["status"],"OBSERVED")
        self.assertEqual(self.call("OBSERVE",presentation=p["presentation"],response={"x":"a"})["status"],"REJECTED")
    def test_concurrent_reservation(self):
        route=self.route()
        def start(i):return self.sdk.command(dict(op="PRESENT",request_id="parallel"+str(i),session=self.s,route=route))["status"]
        with ThreadPoolExecutor(2) as pool: statuses=list(pool.map(start,range(2)))
        self.assertEqual(sorted(statuses),["PENDING","REJECTED"])
    def test_timeout_no_exposure(self):
        rid=self.present()
        t=self.poll(rid,"DELIVERY")["data"]["ticket"]
        self.poll(rid,"HOLD")
        self.assertEqual(self.call("ACK",ticket=t)["status"],"REJECTED")
        self.assertEqual(self.sdk.session.exposures,0)
    def test_stop_cancels(self):
        rid=self.present("MM02.LISTENING.L1","INDEPENDENT")
        t=self.poll(rid,"DELIVERY")["data"]["ticket"]
        self.assertEqual(self.call("STOP")["status"],"STOP")
        self.assertEqual(self.call("ACK",ticket=t)["status"],"REJECTED")
        self.assertEqual(self.sdk.session.exposures,0)
    def test_switch_cancels_and_refuses_old_session(self):
        rid=self.present("MM02.LISTENING.L1")
        t=self.poll(rid,"DELIVERY")["data"]["ticket"];old=self.s
        r=self.call("SWITCH",view="ROLLBACK")
        self.assertEqual(r["status"],"OPENED");self.s=r["data"]["session"]
        self.assertEqual(r["data"]["previous_closure"],CLOSURE)
        self.assertEqual(self.call("ACK",session=old,ticket=t)["status"],"REJECTED")
        self.assertEqual(self.call("PRESENT",route=self.route("MM02.LISTENING.L1"))["status"],"HOLD")
        self.assertEqual(self.call("PRESENT",route=self.route())["status"],"PENDING")
class FaultBackend(Backend):
    def __init__(self,sink,factory):
        super().__init__(sink);self.factory=factory
        self.acquired=False;self.closed=False
    def start(self):
        self.check();self.acquired=True
        self.factory.entered.set()
        if self.factory.mode=="DELAY":self.factory.release.wait(3)
        if self.factory.mode=="PARTIAL_FAIL":raise RuntimeError("injected enter failure")
    def close(self):
        self.check();assert not self.closed
        self.closed=True;self.factory.closed.append(self)
        return CLOSURE.copy()

class FaultFactory(Factory):
    def __init__(self):
        self.mode="OK";self.entered=threading.Event();self.release=threading.Event()
        self.opens=[];self.closed=[];self.selections=0
    def selection(self,view):
        self.selections+=1
        if self.mode=="SELECTION_FAIL":raise ValueError("injected selection refusal")
        return super().selection(view)
    def open(self,enabled,sid,sink):
        if self.mode=="FACTORY_FAIL":raise RuntimeError("injected acquisition failure")
        b=FaultBackend(sink,self);self.opens.append(b);return b

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.f=FaultFactory();self.sdk=SDK(Catalog(ROOT/"intake/source/catalog-r2.json"),self.f,open_timeout=.08)
        self.n=0;self.before=set(threading.enumerate())
    def call(self,op,**data):
        self.n+=1
        return self.sdk.command(dict(op=op,request_id="life"+str(self.n),**data))
    def assert_no_worker(self):
        self.assertFalse([t for t in threading.enumerate() if t not in self.before and t.name.endswith("(_worker)")])
        self.assertIsNone(self.sdk._initializing)
    def good(self):
        self.f.mode="OK"
        r=self.call("OPEN",view="ADOPTED")
        self.assertEqual(r["status"],"OPENED")
        s=r["data"]["session"]
        self.assertEqual(self.call("CLOSE",session=s)["status"],"CLOSED")
        self.assert_no_worker()
    def test_selection_refusal_no_orphans(self):
        self.f.mode="SELECTION_FAIL"
        for _ in range(2):
            self.assertEqual(self.call("OPEN",view="ADOPTED")["status"],"REJECTED")
            self.assertIsNone(self.sdk.session);self.assert_no_worker()
        self.assertEqual(self.f.opens,[]);self.good()
    def test_factory_acquisition_failure(self):
        self.f.mode="FACTORY_FAIL"
        self.assertEqual(self.call("OPEN",view="ADOPTED")["status"],"REJECTED")
        self.assertIsNone(self.sdk.session);self.assert_no_worker()
        self.good()
    def test_partial_enter_failure_closes_on_owner(self):
        self.f.mode="PARTIAL_FAIL"
        self.assertEqual(self.call("OPEN",view="ADOPTED")["status"],"REJECTED")
        self.assertEqual(len(self.f.closed),1);self.assertTrue(self.f.closed[0].acquired)
        self.assertIsNone(self.sdk.session);self.assert_no_worker()
        self.good()
    def test_timeout_retains_owner_and_drains_late_success(self):
        self.f.mode="DELAY"
        try:
            t=time.monotonic();r=self.call("OPEN",view="ADOPTED")
            self.assertEqual(r["status"],"HOLD");self.assertLess(time.monotonic()-t,1)
            self.assertTrue(self.f.entered.is_set())
            pending=self.sdk._initializing
            self.assertIsNotNone(pending);self.assertTrue(pending.thread.is_alive())
            self.assertIsNone(self.sdk.session)
            self.assertEqual(self.call("OPEN",view="ADOPTED")["reason"],"INITIALIZATION_DRAINING")
            self.assertEqual(self.f.selections,1)
            self.assertTrue(all(row["route_status"]=="HOLD" for row in self.call("QUERY",query={})["data"]["rows"]))
            self.assertEqual(self.call("CLOSE",session=pending.binding)["status"],"REJECTED")
        finally:self.f.release.set()
        pending.thread.join(2)
        self.assertFalse(pending.thread.is_alive());self.assertTrue(pending.drained())
        self.assertEqual(len(self.f.closed),1);self.assertTrue(self.f.closed[0].acquired)
        self.good()
    def test_failed_switch_old_session_closed_and_reopen(self):
        r=self.call("OPEN",view="ADOPTED");s=r["data"]["session"]
        self.f.mode="PARTIAL_FAIL"
        r=self.call("SWITCH",session=s,view="ROLLBACK")
        self.assertEqual(r["status"],"REJECTED")
        self.assertEqual(len(self.f.closed),2)
        self.assertIsNone(self.sdk.session);self.assert_no_worker()
        self.assertEqual(self.call("CLOSE",session=s)["status"],"REJECTED")
        self.good()

if __name__=="__main__":unittest.main(verbosity=2)
