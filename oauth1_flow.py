"""X OAuth 1.0a flow with localhost callback -> writes xbot/.env (0600). Never prints tokens."""
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import requests
import tweepy

BASE = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE, ".env")
CONSUMER_PATH = os.path.join(BASE, ".consumer")
CONFIG_PATH = os.path.expanduser("~/.config/opencode/opencode.jsonc")
CALLBACK = "http://127.0.0.1:8766/callback"

creds = dict(line.strip().split("=", 1) for line in open(CONSUMER_PATH) if "=" in line)
API_KEY, API_SECRET = creds["API_KEY"], creds["API_SECRET"]

auth = tweepy.OAuth1UserHandler(API_KEY, API_SECRET, callback=CALLBACK)
authorize_url = auth.get_authorization_url()

verifier = {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _html(self, msg, ok=False):
        body = (f"<h1>{'Connected' if ok else 'Failed'}</h1><p>{msg}</p><p>Close this tab.</p>").encode()
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        if "oauth_verifier" not in q:
            self._html("No oauth_verifier received: " + q.get("denied", ["denied"])[0])
        else:
            try:
                access_token, access_secret = auth.get_access_token(verifier=q["oauth_verifier"][0])
                bearer = ""
                try:
                    br = requests.post(
                        "https://api.twitter.com/oauth2/token",
                        auth=(API_KEY, API_SECRET),
                        data={"grant_type": "client_credentials"},
                        timeout=15,
                    )
                    if br.status_code == 200:
                        bearer = br.json().get("access_token", "")
                except Exception:
                    pass
                with open(ENV_PATH, "w") as f:
                    f.write(f"API_KEY={API_KEY}\nAPI_SECRET={API_SECRET}\n")
                    f.write(f"ACCESS_TOKEN={access_token}\nACCESS_SECRET={access_secret}\n")
                    if bearer:
                        f.write(f"BEARER_TOKEN={bearer}\n")
                os.chmod(ENV_PATH, 0o600)
                os.remove(CONSUMER_PATH)
                v = subprocess.run([sys.executable, os.path.join(BASE, "verify.py")], capture_output=True, text=True)
                if v.returncode != 0:
                    self._html("Verify failed: " + v.stderr.strip()[:200])
                else:
                    cfg = open(CONFIG_PATH).read()
                    if '"disabled": true' in cfg:
                        open(CONFIG_PATH, "w").write(cfg.replace('"disabled": true', '"disabled": false', 1))
                    self._html(v.stdout.strip(), ok=True)
            except Exception as e:
                self._html("Token exchange failed: " + str(e)[:200])
        verifier["done"] = True
        threading.Thread(target=server.shutdown, daemon=True).start()


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8766), Handler)
    print("AUTHORIZE_URL=" + authorize_url, flush=True)
    webbrowser.open(authorize_url)
    server.serve_forever()
