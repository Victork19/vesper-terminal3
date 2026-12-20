"""HTTP API + traction dashboard for Vesper on Terminal 3 (stdlib only).

Run:  python -m vesper_t3.server [port]     (default 8770)
Endpoints:
  GET  /                dashboard page (unique DIDs, credits, decisions)
  GET  /api/dashboard   dashboard JSON (the traction proof submitted to DoraHacks)
  POST /api/onboard     {name, mandate} -> creates org+agent, returns agent DID
  POST /api/check       {agent_did, action_type, target, params}
  POST /api/outcome     {agent_did, action_type, target, params, outcome, summary}
  GET  /api/receipt/<id>  verify a signed receipt
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

from .guard import VesperGuard

GUARD = VesperGuard()

DASHBOARD_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>Vesper on Terminal 3 - traction</title>
<style>body{font-family:system-ui,sans-serif;margin:2rem;background:#0b1220;color:#e8eefc}
.card{background:#131f38;border-radius:12px;padding:1rem 1.25rem;margin:0.75rem 0}
.num{font-size:2rem;font-weight:700}table{width:100%;border-collapse:collapse}
td,th{padding:0.4rem;text-align:left;border-bottom:1px solid #26355a}
code{color:#9fd0ff}</style></head><body>
<h1>Vesper on Terminal 3</h1>
<p>Privacy-preserving guardrails for agents that handle private data.
Every guarded action is checked against the agent's mandate and failure
history before execution; the receipt is signed and bound to the agent's DID.</p>
<div class="card"><div class="num" id="dids">-</div>unique agent DIDs</div>
<div class="card"><div class="num" id="credits">-</div>credits consumed</div>
<div class="card"><div class="num" id="checks">-</div>guard checks</div>
<div class="card"><h3>Decisions</h3><div id="decisions">-</div></div>
<div class="card"><h3>Agents</h3><table id="agents">
<tr><th>Agent DID</th><th>Name</th><th>Checks</th><th>Credits</th></tr></table></div>
<p><small>Mode: <span id="mode">-</span>. Live traction data from /api/dashboard.</small></p>
<script>
fetch('/api/dashboard').then(r=>r.json()).then(d=>{
 document.getElementById('dids').textContent=d.unique_dids;
 document.getElementById('credits').textContent=d.credits_consumed;
 document.getElementById('checks').textContent=d.guard_checks;
 document.getElementById('mode').textContent=d.mode;
 document.getElementById('decisions').textContent=
   Object.entries(d.decisions).map(([k,v])=>k+': '+v).join(' | ')||'none yet';
 const t=document.getElementById('agents');
 d.agents.forEach(a=>{const tr=document.createElement('tr');
  tr.innerHTML='<td><code>'+a.did+'</code></td><td>'+a.name+'</td><td>'+a.checks+'</td><td>'+a.credits+'</td>';
  t.appendChild(tr);});
});
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict):
        self._send(code, json.dumps(obj, indent=2).encode(), "application/json")

    def do_GET(self):
        if self.path == "/":
            self._send(200, DASHBOARD_HTML.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/dashboard":
            self._json(200, GUARD.dashboard())
        elif self.path.startswith("/api/receipt/"):
            self._json(200, GUARD.verify_receipt(self.path.rsplit("/", 1)[-1]))
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"error": "invalid JSON"})
        try:
            if self.path == "/api/onboard":
                result = GUARD.onboard_agent(body["name"], body.get("mandate") or {})
            elif self.path == "/api/check":
                result = GUARD.check_action(body["agent_did"], body["action_type"],
                                            body["target"], body.get("params"))
            elif self.path == "/api/outcome":
                result = GUARD.record_outcome(
                    body["agent_did"], body["action_type"], body["target"],
                    body.get("params") or {}, body["outcome"], body["summary"],
                    body.get("severity", "high"))
            else:
                return self._json(404, {"error": "not found"})
        except (KeyError, ValueError, RuntimeError) as exc:
            return self._json(400, {"error": str(exc)})
        self._json(200, result)

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    print(f"Vesper on Terminal 3 listening on http://127.0.0.1:{port} "
          f"(mode={GUARD.t3.mode})")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
