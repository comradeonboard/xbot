"""X OAuth 2.0 PKCE flow: browser authorize -> localhost callback -> xbot/.env.

Needs only the public Client ID in xbot/.client_id (or X_CLIENT_ID env).
Never prints or logs tokens.
"""
import base64
import hashlib
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE, ".env")
CONFIG_PATH = os.path.expanduser("~/.config/opencode/opencode.jsonc")
CLIENT_ID_FILE = os.path.join(BASE, ".client_id")
REDIRECT = "http://127.0.0.1:8766/callback"
SCOPES = "tweet.read tweet.write users.read offline.access"

CLIENT_ID = os.getenv("X_CLIENT_ID") or (open(CLIENT_ID_FILE).read().strip() if os.path.exists(CLIENT_ID_FILE) else "")
if not CLIENT_ID:
    raise SystemExit("Put your xbot app's public Client ID in /home/comrade/xbot/.client_id then run this again")

VERIFIER = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()
STATE = secrets.token_urlsafe(24)
server = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _html(self, msg, ok=False):
        body = (f"<h1>{'Connected' if ok else 'Failed'}</h1><p>{msg}</p>"
                "<p>You can close this tab.</p>").encode()
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        if q.get("state", [""])[0] != STATE:
            self._html("State mismatch")
            return
        if "error" in q:
            self._html(q["error"][0])
        elif "code" not in q:
            self._html("No code received")
            return
        else:
            r = requests.post(
                "https://api.twitter.com/2/oauth2/token",
                data={
                    "grant_type": "authorization_code",
                    "code": q["code"][0],
                    "redirect_uri": REDIRECT,
                    "client_id": CLIENT_ID,
                    "code_verifier": VERIFIER,
                },
                timeout=20,
            )
            if r.status_code != 200:
                self._html(f"Token exchange failed ({r.status_code})")
            else:
                token = r.json().get("access_token")
                if not token:
                    self._html("No access_token in response")
                else:
                    with open(ENV_PATH, "w") as f:
                        f.write(f"BEARER_TOKEN={token}\n")
                    os.chmod(ENV_PATH, 0o600)
                    v = subprocess.run([sys.executable, os.path.join(BASE, "verify.py")], capture_output=True, text=True)
                    if v.returncode != 0:
                        os.remove(ENV_PATH)
                        self._html("Verification failed: " + v.stderr.strip()[:200])
                    else:
                        cfg = open(CONFIG_PATH).read()
                        if '"disabled": true' in cfg:
                            open(CONFIG_PATH, "w").write(cfg.replace('"disabled": true', '"disabled": false', 1))
                        self._html(v.stdout.strip(), ok=True)
        threading.Thread(target=server.shutdown, daemon=True).start()


if __name__ == "__main__":
    url = "https://twitter.com/i/oauth2/authorize?" + urlencode({
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT,
        "scope": SCOPES,
        "state": STATE,
        "code_challenge": CHALLENGE,
        "code_challenge_method": "S256",
    })
    server = HTTPServer(("127.0.0.1", 8766), Handler)
    print("AUTHORIZE_URL=" + url, flush=True)
    webbrowser.open(url)
    server.serve_forever()
