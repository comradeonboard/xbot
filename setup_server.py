"""Local-only X credential setup page. Keys go browser -> 127.0.0.1 -> xbot/.env (0600)."""
import os
import secrets
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

BASE = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE, ".env")
CONFIG_PATH = os.path.expanduser("~/.config/opencode/opencode.jsonc")
KEYS = ["API_KEY", "API_SECRET", "BEARER_TOKEN", "ACCESS_TOKEN", "ACCESS_SECRET"]
TOKEN = secrets.token_urlsafe(24)

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>xbot X setup</title>
<style>body{font:15px system-ui,sans-serif;max-width:520px;margin:60px auto;padding:0 20px;color:#ddd;background:#141414}
h1{font-size:20px}label{display:block;margin:14px 0 5px;color:#aaa}input{width:100%;padding:10px;box-sizing:border-box;background:#222;border:1px solid #444;color:#fff;border-radius:6px}
button{margin-top:20px;padding:10px 18px;background:#1d9bf0;border:0;color:#fff;border-radius:6px;cursor:pointer;font-weight:600}
small{color:#888}pre{background:#222;padding:12px;border-radius:6px;white-space:pre-wrap}</style></head><body>
<h1>Connect xbot to X</h1>
<p><small>Keys go from this browser to <code>127.0.0.1</code> → <code>/home/comrade/xbot/.env</code> (mode 600). Never sent to chat or any remote server.</small></p>
<form method="post" action="/save"><input type="hidden" name="csrf" value="__TOKEN__">
__FIELDS__<button type="submit">Save &amp; verify</button></form>
<p id="out"></p><script>
if(location.search.includes('ok=1'))document.getElementById('out').textContent='Connected. You can close this tab.';
if(location.search.includes('err='))document.getElementById('out').textContent='Error: '+decodeURIComponent(location.search.split('err=')[1]);
</script></body></html>""".replace("__TOKEN__", TOKEN).replace(
    "__FIELDS__",
    "".join(f'<label for="{k}">{k}</label><input id="{k}" name="{k}" type="password" autocomplete="off">' for k in KEYS),
)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # never log request contents

    def _send(self, body: str, code: int = 200):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/shutdown"):
            self._send("bye")
            threading_shutdown()
            return
        self._send(PAGE)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 10000:
            self._send("Too large", 413)
            return
        data = parse_qs(self.rfile.read(length).decode())
        if data.get("csrf", [""])[0] != TOKEN:
            self._send("Bad token", 403)
            return
        vals = {k: data.get(k, [""])[0].strip() for k in KEYS}
        missing = [k for k in KEYS if not vals[k]]
        if missing:
            self._redirect("err=Missing: " + ",".join(missing))
            return
        with open(ENV_PATH, "w") as f:
            for k in KEYS:
                f.write(f"{k}={vals[k]}\n")
        os.chmod(ENV_PATH, 0o600)
        p = subprocess.run([sys.executable, os.path.join(BASE, "verify.py")], capture_output=True, text=True)
        if p.returncode != 0:
            os.remove(ENV_PATH)
            self._redirect("err=" + p.stderr.strip().replace("#", "%23").replace("&", "%26")[:300])
            return
        cfg = open(CONFIG_PATH).read()
        if '"disabled": true' in cfg:
            open(CONFIG_PATH, "w").write(cfg.replace('"disabled": true', '"disabled": false', 1))
        self._redirect("ok=1&" + p.stdout.strip().replace("@", "%40").replace(" ", "+"))

    def _redirect(self, query: str):
        self.send_response(303)
        self.send_header("Location", "/?" + query)
        self.end_headers()


server = None


def threading_shutdown():
    import threading
    threading.Thread(target=server.shutdown, daemon=True).start()


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8765), Handler)
    print("Setup page ready at http://127.0.0.1:8765", flush=True)
    server.serve_forever()
