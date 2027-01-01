"""Verify xbot X API credentials (prints handle/id only, never secrets)."""
import os
from dotenv import load_dotenv
import tweepy

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

oauth1 = all(os.getenv(k) for k in ("API_KEY", "API_SECRET", "ACCESS_TOKEN", "ACCESS_SECRET"))
bearer = os.getenv("BEARER_TOKEN")
if not (oauth1 or bearer):
    raise SystemExit("Missing X credentials in xbot/.env")

client = tweepy.Client(
    bearer_token=bearer,
    consumer_key=os.getenv("API_KEY") if oauth1 else None,
    consumer_secret=os.getenv("API_SECRET") if oauth1 else None,
    access_token=os.getenv("ACCESS_TOKEN") if oauth1 else None,
    access_token_secret=os.getenv("ACCESS_SECRET") if oauth1 else None,
    wait_on_rate_limit=False,
)
resp = client.get_me(user_fields=["username", "name", "public_metrics"])
if resp.errors:
    raise SystemExit("X API errors: " + str(resp.errors))
u = resp.data
print(f"CONNECTED: @{u.username} (id={u.id}, name={u.name})")
