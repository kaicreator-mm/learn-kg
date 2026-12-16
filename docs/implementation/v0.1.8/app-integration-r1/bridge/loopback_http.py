"""AP02 loopback transport. The injected SDK command owns teaching/session state."""
import hmac
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from consumer_contract import MAX_REQUEST, ContractError, command, decode
from response_contract import envelope, response

MAX_RESPONSE = 12_000_000
CAPABILITY_HEADER = "X-Learn-KG-Capability"

def build_server(dispatch, *, port=0, socket_timeout=5):
    """Return (server, capability). No network bind other than IPv4 loopback."""
    capability = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(socket_timeout)

        def log_message(self, *_):
            pass

        def send_result(self, status, result):
            raw = json.dumps(result, ensure_ascii=False, allow_nan=False,
                             separators=(",", ":")).encode("utf-8")
            if len(raw) > MAX_RESPONSE:
                raise ContractError("response too large")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(raw)
            self.close_connection = True

        def do_POST(self):
            rid = "invalid-request"
            try:
                supplied = self.headers.get(CAPABILITY_HEADER, "")
                if not hmac.compare_digest(supplied.encode("utf-8"), capability.encode("utf-8")):
                    self.send_result(403, envelope(rid, "REJECTED", "CAPABILITY_REQUIRED"))
                    return
                if self.path != "/command":
                    self.send_result(404, envelope(rid, "REJECTED", "UNKNOWN_ENDPOINT"))
                    return
                sizes = self.headers.get_all("Content-Length") or []
                if (self.headers.get("Transfer-Encoding") is not None or len(sizes) != 1
                        or not sizes[0].isascii() or not sizes[0].isdigit()
                        or len(sizes[0]) > 6
                        or not 0 < int(sizes[0]) <= MAX_REQUEST
                        or self.headers.get_content_type() != "application/json"):
                    self.send_result(400, envelope(rid, "REJECTED", "INVALID_REQUEST"))
                    return
                size = int(sizes[0])
                raw = self.rfile.read(size)
                if len(raw) != size:
                    raise ContractError("incomplete body")
                req = command(decode(raw))
                rid = req["target_request_id"] if req["op"] == "POLL" else req["request_id"]
                result = response(dispatch(req))
                if result["request_id"] != rid:
                    raise ContractError("response correlation")
                self.send_result(200, result)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True
            except (ContractError, ValueError, TypeError, KeyError, OSError, RecursionError):
                self.send_result(400, envelope(rid, "REJECTED", "INVALID_REQUEST_OR_RESPONSE"))
            except Exception:
                self.send_result(500, envelope(rid, "REJECTED", "SDK_ERROR"))

    class Server(ThreadingHTTPServer):
        daemon_threads = True

    return Server(("127.0.0.1", port), Handler), capability
