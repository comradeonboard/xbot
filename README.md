# xbot — X API setup & OpenCode integration log

Goal: connect OpenCode to the `@comradeonboard` X Developer account and use `comradeonboard/x-algorithm` signals to improve For You reach.

**Security:** No API keys, secrets, or tokens are stored in this repo. Credentials live only in the gitignored `/home/comrade/xbot/.env` (mode `0600`). Helper input files `.consumer` and `.client_id` are also gitignored and deleted/kept locally only.

## Roadmap status

- [x] 1. Get X API credentials (OAuth 1.0a user context)
- [x] 2. Verify access with `GET /2/users/me`
- [x] 3. Build local X MCP server (post, reply, read timeline, post metrics, search)
- [x] 4. Register MCP in `~/.config/opencode/opencode.jsonc` and confirm connected
- [x] 5. Clone `comradeonboard/x-algorithm` locally
- [x] 6. Extract scoring weights & filters
- [x] 7. Under the Hood labels (November 2026 JSON export)
- [x] 8. Baseline — **blocked at $0** (no X Premium for `analytics.x.com`; X API reads `402 credits depleted`). Under the Hood used as baseline instead.
- [x] 9. Content playbook → `/home/comrade/x-playbook.md`
- [ ] 10–11. Run & measure
- [x] 12. X Ads — **dropped ($0 budget)**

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

### Step 5 — Clone `x-algorithm`

- **PASS** — `gh repo clone comradeonboard/x-algorithm /home/comrade/x-algorithm -- --depth 1` (33 MB, branch `main`, upstream `xai-org/x-algorithm`).

### Step 6 — Extract scoring weights & filters

- **PASS** — Read `home-mixer/params/param.rs`, `xai-value-model/scoring.rs`, and `README.md` from the clone.
- **NOTE** — `visibility-filtering/rules/registry.rs` was not found by that exact path; rule files live under `visibility-filtering/` (`evaluate_tweets.rs`, `bin/vf-gate.rs`, `bin/vf-why.rs`, etc.). To be inspected in a later pass.
- **Key weights** (`Final Score = Σ(weight × P(action))`, weights multiply *predicted probabilities*, NOT raw counts):
  - Positive: `ReplyWeight = 5.0`, `QuoteWeight = 5.0`, `ShareWeight = 2.118`, `RetweetWeight = 1.0`, `FavoriteWeight = 0.708`, `ClickWeight = 0.274`, `OpenLinkWeight = 0.2`, `DwellWeight = 0.05`
  - Boost: `BidirectionalFollowReplyWeightBoost = 15.0` (mutual followers' replies weigh far more)
  - Negative: `ReportWeight = -234.0`, `MuteAuthorWeight = -58.8`, `NotInterestedWeight = -53.07`, `BlockAuthorWeight = -31.2`, `NotDwelledWeight = -0.02`
- **Adjustments** (from README): Author Diversity decay for multiple posts by same author; Out-of-Network Discount (<1 for non-followed authors, replies and reposts); New-Author Boost for low-impression authors; `VMRanker` reordering.
- **Filters**: `AgeFilter` (`home-mixer/filters/age_filter.rs`) drops posts older than 48h; `SelfTweetFilter`, `PreviouslySeenPostsFilter`, `MutedKeywordFilter`, `AuthorSocialgraphFilter`, `NewUserMinEngagementFilter`, `VFFilter`, etc.
- **Strategy implication**: prioritize conversation (replies/quotes), shares/DM shares, and content people read fully; avoid rapid-fire posting and bot-like patterns; build mutual-follow relationships.

### Step 8 — Baseline post metrics (attempt 1)

- **PASS** — `x.get_me()` via MCP returned `@comradeweb3` (connection is live and authenticated).
- **FAIL** — `x.get_my_posts(max_results=30)` returned `402 Payment Required: credits depleted` from X API v2 (`GET /2/users/:id/tweets`). Not an auth or MCP issue; the X Developer account has no remaining read credits on its current tier.
- **NEXT** — Either add API credits / upgrade tier in the X Developer Portal and retry, or gather baseline from `analytics.x.com` (browser), or proceed to step 9 using the extracted weights.

### Budget constraint & pivot ($0)

- **ISSUE** — Project budget is **$0**. X API v2 read endpoints require paid credits (step 8 blocked with `402 credits depleted`); X Ads (step 12) also requires payment.
- **CHECKED** — Google/Gemini API cannot access X account data or analytics; it can only write/analyze numbers supplied to it. Not a substitute for X API reads.
- **DECISION** — Stay $0:
  - Step 7 → `x.com/i/under_the_hood` (free browser UI)
  - Step 8 → `analytics.x.com` (free browser UI; numbers supplied manually)
  - Step 9 → playbook from already-extracted weights (free)
  - Step 10 → `x.post_tweet` free-tier write endpoint, or manual browser posting
  - Step 11 → compare via X Analytics
  - Step 12 (X Ads) → **dropped**

### Step 9 — Content playbook

- **PASS** — Wrote `/home/comrade/x-playbook.md` directly from the extracted `home-mixer/params/param.rs` weights: prioritize replies/quotes (5.0), shares (2.118), reposts (1.0), likes (0.708), dwell/read-through; avoid negative-action triggers and bot-like behavior; 1 strong post/day + 2–3 genuine niche replies; 2-week experiment logging via X Analytics.

### Step 7 — Under the Hood labels

- **PASS** — Found two identical downloads in `/home/comrade/Downloads`: `x-under-the-hood-november-2026.json` and `x-under-the-hood-november-2026 (1).json` (both 2951 bytes, `cmp` identical).
- **Report period:** 2026-11-01 → 2026-11-30 UTC, generated 2026-12-07, **1016 posts**.
- **Account labels: 0** (`totalAccountLabels: 0`) — no account-level suppression.
- **Post labels: 5 types, 11 posts total (~1.08% of 1016):**
  - `SPAM_HIGH_RECALL` — 6 posts (0.59%) — hidden from recommendations to non-followers
  - `SOFT_NSFW` — 2 posts (0.19%) — hidden from non-follower recs for low-activity new accounts
  - `NSFW_HIGH_PRECISION` — 1 (0.09%) — content warning + hidden from non-follower recs (post `2117513617973080328`)
  - `NSFW_HIGH_RECALL` — 1 (0.09%) — hidden from non-follower recs (post `2119441874381348950`)
  - `PROMOTES_CLICKS` — 1 (0.09%) — predicted clicks/dwell ignored in Home ranking (post `2122342112750420237`)
- **Conclusion:** account is clean; no systemic visibility suppression. Aim to keep label count at or below this ~1% baseline; avoid repetitive/spammy and clickbait-link patterns.

### Step 8 — Baseline metrics (final status at $0)

- **FAIL** — `analytics.x.com` requires **X Premium**, which the account does not have. X API v2 reads are blocked (`402 credits depleted`). No free source of per-post impressions/engagement exists.
- **DECISION** — Mark baseline as **blocked**, use Under the Hood label counts as the only quantitative baseline, and track step 11 qualitatively (public metrics visible on each post in the browser + label reports).

### Step 10 — First playbook post (attempt 1)

- **PASS** — Drafted 241-char post from playbook (reply/quote prompt, concrete weight data, no link to avoid `PROMOTES_CLICKS`); user approved.
- **FAIL** — `x.post_tweet()` returned `402 Payment Required: credits depleted`. Write endpoints are also credit-gated on this X Developer tier — **API posting is unavailable at $0**.
- **PIVOT** — All posting is manual via browser (`x.com`); OpenCode supplies drafts and tracks results from public metrics. No automated posting.
- **PASS** — Post #1 published manually by user on x.com (241 chars, playbook draft on ranking weights, no link).
- **PASS** — Post #2 published manually by user on x.com (216 chars, playbook draft on New-Author Boost + Author Diversity, no link).

### Step 10 — Draft queue, count clarification & WhatsApp reminder

- **Draft 1** (241 chars, ranking weights) → **POSTED** manually on x.com.
- **Draft 2** (216 chars, New-Author Boost + Author Diversity) → **POSTED** manually on x.com.
- **Draft 3** (240 chars, Share 2.118 / Retweet 1.0 / Like 0.708 / Not dwelled) → drafted, **not confirmed posted**.
- **Draft 4** (237 chars, Under the Hood label report) → drafted as the "one more post", **awaiting post confirmation**.
- **COUNT CLARIFICATION** — Plan is **1 original post/day × 14 days = 14 posts** (2–3 genuine niche replies/day extra). User posted 2 drafts in one session (one was extra); user requested a **reminder** to pace at 1/day and avoid extra/missed posts.
- **WHATSAPP REMINDER** — User needs the daily draft delivered directly to WhatsApp. No WhatsApp credentials exist locally (`whatsapp-bot` has only `.env.example` with `WHATSAPP_PERMANENT_TOKEN`, `PHONE_NUMBER_ID`; `/home/comrade/.env` has only `GEMINI_API_KEY`). Two free options offered: **A** Meta Cloud API token+Phone ID, **B** `whatsapp-web.js` QR scan (no tokens). Chosen: **B** (free, $0 budget).
- **NEW SESSION** — Launched separate OpenCode session `ses_whatsapp_reminder` in `/home/comrade/whatsapp-reminder` to build the free WhatsApp daily reminder bot (09:00 local, drafts queue, QR auth, test-send before any message, `.env`/session gitignored). It must NOT post to X.
- **FAIL → FIX (session launch)** — First `opencode run --session ses_whatsapp_reminder --dir ... --prompt ...` failed with `Unrecognized flag: --dir` / `--prompt`. Fixed by using shell `workdir=/home/comrade/whatsapp-reminder` and passing the prompt as a positional argument.
- **FAIL (new session execution)** — `ses_whatsapp_reminder` (`build · crux-alpha-free`) exited with: `Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models.` Session was created but could not execute.
- **PASS (built in current session)** — Built `/home/comrade/whatsapp-reminder` with `whatsapp-web.js`, `qrcode-terminal`, `qrcode`, `node-cron`, `dotenv` (198 packages, `npm install` 2m). Files: `index.js`, `drafts.json` (seeded with playbook draft 4), `.env.example`, `.gitignore`, `README.md`, `package.json`. Uses system Chrome `/opt/google/chrome/chrome`, LocalAuth in gitignored `.wwebjs_auth/`, QR scan once, daily 09:00 local delivery to self-chat by default (`TARGET_NUMBER` optional), `test-send` / `add-draft` / `list` commands, marks drafts `sent`, never sends before QR auth, never posts to X. `node index.js list` verified.
- **FAIL → FIX (QR too big)** — Terminal ASCII QR (29 rows, refreshing every ~20s) was too large to scan from chat. Added `qrcode` package; `index.js` now writes `qr.png` (320px) and `qr.html` (auto-refresh 15s, gitignored) and opened `qr.html` in Chrome for easy phone scanning.
- **PASS (independent repo)** — `git init` + `gh repo create comradeonboard/whatsapp-reminder --public --source=. --remote=origin --push` → https://github.com/comradeonboard/whatsapp-reminder (no secrets, `.env`/`.wwebjs_auth`/`qr.png`/`qr.html` gitignored).
- **PASS (QR scan)** — User scanned QR; `start` reported `WhatsApp ready as 2349064539832@c.us` and `Daily reminder scheduled at 09:00 local time`.
- **FAIL (test-send, 2 attempts)** — Running a second `whatsapp-web.js` Chrome instance while `start` was active hit `TimeoutError: Waiting failed: 30000ms exceeded` in `Client.inject`. Added `puppeteer.timeout: 120000` (didn't help; that 30s is internal to `Client.inject`), stopped `start`, retried single-instance `test-send` — still initializing slowly. Fix planned: in-process file trigger on the running `start` process instead of launching a second Chrome instance.

### Open issues / next actions

1. Confirm whether Draft 3 was posted (assume not).
2. Post Draft 4 manually on x.com, say **posted** to log it.
3. Complete WhatsApp reminder bot in `ses_whatsapp_reminder`, scan QR once, confirm target number, run `test-send`.
4. Resume 1 post/day for the remaining days; track public metrics + next monthly Under the Hood report.
