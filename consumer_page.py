"""Local-only page for xbot API Key + Secret, then launches OAuth 1.0a flow."""
import os
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

BASE = os.path.dirname(os.path.abspath(__file__))
CONSUMER_PATH = os.path.join(BASE, ".consumer")
TOKEN = secrets.token_urlsafe(24)

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>xbot OAuth 1.0a setup</title>
<style>body{font:15px system-ui,sans-serif;max-width:500px;margin:60px auto;padding:0 20px;color:#ddd;background:#141414}
label{display:block;margin:14px 0 5px;color:#aaa}input{width:100%%;padding:10px;box-sizing:border-box;background:#222;border:1px solid #444;color:#fff;border-radius:6px}
button{margin-top:20px;padding:10px 18px;background:#1d9bf0;border:0;color:#fff;border-radius:6px;cursor:pointer;font-weight:600}
small{color:#888}</style></head><body><h1>Connect xbot via OAuth 1.0a</h1>
<p><small>Only your app's API Key + API Secret go here (browser → 127.0.0.1 → disk). Access tokens come from X via OAuth — you never paste them.</small></p>
<form method="post" action="/save"><input type="hidden" name="csrf" value="__TOKEN__">
<label>API Key (Consumer Key)</label><input name="API_KEY" type="password" autocomplete="off">
<label>API Secret (Consumer Secret)</label><input name="API_SECRET" type="password" autocomplete="off">
<button type="submit">Authorize with X</button></form></body></html>""".replace("__TOKEN__", TOKEN)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, code=200):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(PAGE)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        data = parse_qs(self.rfile.read(min(length, 10000)).decode())
        if data.get("csrf", [""])[0] != TOKEN:
            self._send("Bad token", 403)
            return
        key, secret = data.get("API_KEY", [""])[0].strip(), data.get("API_SECRET", [""])[0].strip()
        if not (key and secret):
            self._send("Both fields required", 400)
            return
        with open(CONSUMER_PATH, "w") as f:
            f.write(f"API_KEY={key}\nAPI_SECRET={secret}\n")
        os.chmod(CONSUMER_PATH, 0o600)
        self._send("<h1>Opening X authorization…</h1><p>Approve access on the X tab, then close both tabs.</p>")
        subprocess.Popen([sys.executable, os.path.join(BASE, "oauth1_flow.py")], cwd=BASE)
        threading.Thread(target=server.shutdown, daemon=True).start()


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    print("Ready at http://127.0.0.1:8765", flush=True)
    server.serve_forever()
