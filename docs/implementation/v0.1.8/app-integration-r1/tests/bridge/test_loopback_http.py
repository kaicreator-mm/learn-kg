"""Actual HTTP boundary test; dispatch fixture is NOT a teaching runtime."""
import http.client
import json
import threading
import unittest
from loopback_http import build_server, CAPABILITY_HEADER
from response_contract import envelope

class TestBridge(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def dispatch(req):
            self.calls.append(req)
            if req["request_id"] == "bad-response":
                return envelope("other", "HOLD", "FIXTURE")
            if req["request_id"] == "crash":
                raise RuntimeError("internal detail")
            rid = req.get("target_request_id", req["request_id"])
            return envelope(rid, "HOLD", "FIXTURE")
        self.server, self.token = build_server(dispatch)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)
        self.assertFalse(self.thread.is_alive())
    def post(self, payload, token=True, path="/command", media="application/json"):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        h = {"Content-Type": media}
        if token: h[CAPABILITY_HEADER] = self.token
        try:
            c.request("POST", path, body=payload, headers=h)
            r = c.getresponse()
            return r.status, json.loads(r.read())
        finally:
            c.close()
    def query(self, rid="q"):
        return json.dumps({"op":"QUERY","request_id":rid,"query":{}}).encode()
    def test_real_loopback(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        s, r = self.post(self.query())
        self.assertEqual((s,r["request_id"],r["status"]), (200,"q","HOLD"))
        self.assertEqual(len(self.calls), 1)
    def test_header_missing(self):
        self.assertEqual(self.post(self.query(), False)[0],403)
        self.assertEqual(self.calls,[])
    def test_wrong_path(self):
        self.assertEqual(self.post(self.query(), path="/other")[0],404)
        self.assertEqual(self.calls,[])
    def test_invalid_json(self):
        self.assertEqual(self.post(b'{"op":"QUERY","op":"QUERY"}')[0],400)
        self.assertEqual(self.calls,[])
    def test_oversized(self):
        self.assertEqual(self.post(b"x"*32769)[0],400)
        self.assertEqual(self.calls,[])
    def test_wrong_content_type(self):
        self.assertEqual(self.post(self.query(),media="text/plain")[0],400)
        self.assertEqual(self.calls,[])
    def test_bad_response(self):
        s,r=self.post(self.query("bad-response"))
        self.assertEqual((s,r["request_id"],r["status"]),(400,"bad-response","REJECTED"))
    def test_internal_error_redaction(self):
        s,r=self.post(self.query("crash"))
        self.assertEqual((s,r["reason"]),(500,"SDK_ERROR"))
        self.assertNotIn("internal detail",str(r))
    def test_poll_correlation(self):
        session={"session_id":"s","generation":1,"version_binding":{
          "version":"0.1.8","predecessor":"7f0ca97937d6d1a3b25131bd6af47a5a13772715",
          "view":"ROLLBACK","candidate_sha256":None,"state_sha256":"a"*64}}
        p={"op":"POLL","request_id":"poll","target_request_id":"presentation","session":session}
        s,r=self.post(json.dumps(p).encode())
        self.assertEqual((s,r["request_id"]),(200,"presentation"))
if __name__=="__main__":
    unittest.main(verbosity=2)
