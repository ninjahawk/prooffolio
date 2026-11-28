"""Local web UI (standard library only). Binds to 127.0.0.1: whoever sits at this machine is the human."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .app import Session
from .repo import PermissionDenied, RepoError

UI = Path(__file__).with_name("ui.html")


def make_server(session: Session, port: int = 8765) -> ThreadingHTTPServer:
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                self._send(200, UI.read_bytes(), "text/html")
            elif self.path == "/api/state":
                self._send(200, session.view())
            elif self.path == "/portfolio.md":
                self._send(200, (session.portfolio.dir / "PORTFOLIO.md").read_bytes(), "text/plain")
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            try:
                q = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
                human = (q.get("human") or "").strip()
                with lock:
                    if self.path == "/api/analyze":
                        session.analyze(q["source"], q.get("student") or None, q.get("rev") or None,
                                    course=q.get("course") or None)
                    elif self.path == "/api/claim":
                        session.add_claim(q["text"])
                    elif self.path == "/api/respond":
                        session.respond(q["claim_id"], q["kind"], q.get("value", ""), human)
                    elif self.path == "/api/approve":       # approve, then the agent publishes
                        session.approve(q["claim_id"], f"human:{human}")
                        session.publish(q["claim_id"], "agent")
                    elif self.path == "/api/agent_publish":  # demo button: the agent tries without approval
                        session.publish(q["claim_id"], "agent")
                    elif self.path == "/api/undo":
                        session.undo(q["claim_id"], human, q.get("reason", ""))
                    else:
                        return self._send(404, {"error": "not found"})
                self._send(200, session.view())
            except PermissionDenied as ex:
                self._send(403, {"error": f"Permission denied: {ex}", "state": session.view()})
            except (RepoError, ValueError, KeyError) as ex:
                self._send(400, {"error": str(ex)})
            except Exception as ex:  # report, never crash the server
                self._send(500, {"error": f"{type(ex).__name__}: {ex}"})

    return ThreadingHTTPServer(("127.0.0.1", port), H)
