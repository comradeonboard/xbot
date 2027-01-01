# xbot — X API setup & OpenCode integration log

Goal: connect OpenCode to the `@comradeonboard` X Developer account and use `comradeonboard/x-algorithm` signals to improve For You reach.

**Security:** No API keys, secrets, or tokens are stored in this repo. Credentials live only in the gitignored `/home/comrade/xbot/.env` (mode `0600`). Helper input files `.consumer` and `.client_id` are also gitignored and deleted/kept locally only.

## Roadmap status

- [x] 1. Get X API credentials (OAuth 1.0a user context)
- [x] 2. Verify access with `GET /2/users/me`
- [x] 3. Build local X MCP server (post, reply, read timeline, post metrics, search)
- [x] 4. Register MCP in `~/.config/opencode/opencode.jsonc` and confirm connected
- [ ] 5–12. See `/home/comrade/x-growth-roadmap.md`

## Files added

| File | Purpose |
| --- | --- |
| `verify.py` | Calls `GET /2/users/me`; prints `@handle` and ID only, never secrets |
| `x_mcp.py` | Local stdio MCP server (`x`) with 5 tools: `get_me`, `get_my_posts`, `get_post_metrics`, `post_tweet`, `search_recent` |
| `setup_server.py` | Local-only form on `127.0.0.1:8765` (unused; rejected in favor of direct OAuth) |
| `oauth_flow.py` | OAuth 2.0 PKCE localhost flow (unused; app is OAuth 1.0a only) |
| `consumer_page.py` | Local-only `127.0.0.1:8765` page for app Consumer Key/Secret, then launches `oauth1_flow.py` |
| `oauth1_flow.py` | OAuth 1.0a authorize + localhost callback on `127.0.0.1:8766/callback`, writes `.env` |

## Step-by-step log (failures included)

### Step 1 — Credentials

- **FAIL** — Searched `/home/comrade/.env`, shell/service environments, and project `.env` files: no X credentials existed (only `GEMINI_API_KEY`, `DISCORD_TOKEN`, etc.).
- **PASS** — Cloned `comradeonboard/xbot` shallow into `/home/comrade/xbot`. `bot.py` expects `API_KEY`, `API_SECRET`, `BEARER_TOKEN`, `ACCESS_TOKEN`, `ACCESS_SECRET` via `python-dotenv`.
- **PASS** — Created `.venv` and installed `tweepy==4.17.0`, `mcp[cli]`, `python-dotenv`.
- **FAIL → FIX** — First version of `setup_server.py` crashed with `KeyError: 'font'` because `.format()` interpreted CSS `{...}` braces. Fixed by switching to `__TOKEN__`/`__FIELDS__` `.replace()`.
- **REJECTED** — Local 5-field paste form was rejected by the user: wanted a direct X OAuth connection instead. Server stopped.

### OAuth 2.0 attempt (abandoned)

- **PASS** — User supplied the public OAuth 2.0 Client ID from the X Developer Portal; saved to gitignored `.client_id` (0600). Wrote `oauth_flow.py` (PKCE + `127.0.0.1:8766/callback`, scopes `tweet.read tweet.write users.read offline.access`).
- **FAIL** — X returned: *"You weren't able to give access to the App. Go back and try logging in again."*
- **CAUSE** — The xbot app has no OAuth 2.0 option in the portal (OAuth 1.0a only); later a stale browser tab for this flow also showed *"You don't have access to xbot-comrade"*. This error is unrelated to the final working connection.
- **ACTION** — Switched to OAuth 1.0a.

### OAuth 1.0a setup & retries

- **PASS** — User confirmed app set to Native App with Callback URL `http://127.0.0.1:8766/callback`, then regenerated Consumer Key/Secret.
- **PASS** — `consumer_page.py` served `127.0.0.1:8765`; user entered the two consumer credentials → written to `.consumer` (0600).
- **FAIL** — Helper process `oauth1_flow.py` launched via `subprocess.Popen` died when the parent background shell exited.
- **FAIL** — On relaunch, an HTTP health-check `curl` to `/callback` (no `oauth_verifier`) triggered the callback handler's shutdown path and killed the listener.
- **ACTION** — User asked to stop sending multiple requests; all processes cancelled and no further requests sent until explicit **go**. Removed the health-check call.

### Final successful OAuth 1.0a connection

- **PASS** — Sent exactly one `oauth1_flow.py` request → opened `https://api.twitter.com/oauth/authorize?oauth_token=...` once.
- **PASS** — User clicked **Authorize**; X redirected to `http://127.0.0.1:8766/callback` with `oauth_token` + `oauth_verifier`.
- **PASS** — Exchanged verifier for `ACCESS_TOKEN` + `ACCESS_SECRET`; fetched app-only `BEARER_TOKEN` via `POST https://api.twitter.com/oauth2/token` (`client_credentials`).
- **PASS** — Wrote all 5 keys to `/home/comrade/xbot/.env` (mode `0600`, 348 bytes); deleted `.consumer`.

### Step 2 — Verify

- **PASS** — `verify.py` called `GET /2/users/me` successfully (OAuth 1.0a user context + bearer fallback in `verify.py` and `x_mcp.py`).

### Steps 3 & 4 — MCP server

- **PASS** — `x_mcp.py` implemented with `FastMCP("x")` and 5 tools; registered globally in `~/.config/opencode/opencode.jsonc` under `mcp.servers.x` as `type: local`, `protocol: legacy`, initially `disabled: true`.
- **FAIL** — OpenCode popup: *"MCP failed"*. Log showed `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` — `mcp` 2.x had been installed, where `FastMCP` was renamed to `MCPServer`.
- **FIX** — Pinned `mcp<2` (resolved to `1.30.0`), then ran `opencode service restart` to clear the cached failed connection.
- **PASS** — `x` MCP connected with 5 tools exposed in OpenCode Code Mode (`tools.x.*`).

## Notes for next steps

- Posting requires the X app's **Read and write** permission; user-context OAuth 1.0a tokens were minted after that permission was set.
- X API free/basic tier rate limits apply to `search_recent` and write endpoints.
- Do not automate engagement (likes/follows/replies at scale): `x-algorithm`'s `visibility-filtering`, `botmaker`, and `scarecrow` suppress bot-like behavior.
