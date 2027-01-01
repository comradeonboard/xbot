"""X MCP server for OpenCode, using xbot credentials from xbot/.env."""
import os
from dotenv import load_dotenv
import tweepy
from mcp.server.fastmcp import FastMCP

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

oauth1 = all(os.getenv(k) for k in ("API_KEY", "API_SECRET", "ACCESS_TOKEN", "ACCESS_SECRET"))
bearer = os.getenv("BEARER_TOKEN")
if not (oauth1 or bearer):
    raise RuntimeError("xbot/.env is missing X API credentials")

client = tweepy.Client(
    bearer_token=bearer,
    consumer_key=os.getenv("API_KEY") if oauth1 else None,
    consumer_secret=os.getenv("API_SECRET") if oauth1 else None,
    access_token=os.getenv("ACCESS_TOKEN") if oauth1 else None,
    access_token_secret=os.getenv("ACCESS_SECRET") if oauth1 else None,
    wait_on_rate_limit=False,
)

mcp = FastMCP("x")


def _check():
    return client


@mcp.tool()
def get_me() -> dict:
    """Get the authenticated X account."""
    r = _check().get_me(user_fields=["username", "name", "description", "public_metrics"])
    if r.errors:
        return {"errors": [str(e) for e in r.errors]}
    return r.data


@mcp.tool()
def get_my_posts(max_results: int = 20) -> list:
    """Get recent posts from the authenticated account with public metrics."""
    me = _check().get_me()
    if me.errors or not me.data:
        return [{"errors": [str(e) for e in (me.errors or [])]}]
    r = _check().get_users_tweets(
        me.data.id,
        max_results=max(5, min(100, max_results)),
        tweet_fields=["created_at", "public_metrics", "conversation_id", "author_id"],
    )
    if r.errors:
        return [{"errors": [str(e) for e in r.errors]}]
    return r.data or []


@mcp.tool()
def get_post_metrics(post_ids: list[str]) -> list:
    """Fetch public metrics for up to 100 post IDs."""
    r = _check().get_tweets(
        post_ids[:100],
        tweet_fields=["created_at", "public_metrics", "conversation_id"],
    )
    if r.errors:
        return [{"errors": [str(e) for e in r.errors]}]
    return r.data or []


@mcp.tool()
def post_tweet(text: str, reply_to_id: str | None = None) -> dict:
    """Post a tweet, optionally as a reply to reply_to_id."""
    r = _check().create_tweet(text=text, in_reply_to_tweet_id=reply_to_id)
    if r.errors:
        return {"errors": [str(e) for e in r.errors]}
    return r.data


@mcp.tool()
def search_recent(query: str, max_results: int = 10) -> list:
    """Search recent X posts (last 7 days, tier-dependent)."""
    r = _check().search_recent_tweets(
        query,
        max_results=max(10, min(100, max_results)),
        tweet_fields=["created_at", "public_metrics", "author_id"],
    )
    if r.errors:
        return [{"errors": [str(e) for e in r.errors]}]
    return r.data or []


if __name__ == "__main__":
    mcp.run(transport="stdio")
