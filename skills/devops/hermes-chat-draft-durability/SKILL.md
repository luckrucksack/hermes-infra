---
name: hermes-chat-draft-durability
description: Use when a typed chat draft vanishes or times out.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [devops, hermes, chat, draft]
---

# Chat drafts must never be lost

## When to Use

Use when a typed chat draft vanishes or times out.

The user lost an hour of writing. An unsent message exists in exactly one place,
and it is never the server. Know that before hunting for a server-side culprit.

## Where unsent text actually lives

- **Dashboard chat (:9119)** — NOT the Webapp. `hermes_cli/web_server.py:66` sets
  `WEB_DIST = Path(__file__).parent / "web_dist"` unless `HERMES_WEB_DIST` is set,
  and nothing assigns `application.state.web_dist`, so `apps/desktop/dist-webapp`
  is never served here. `ChatPage.tsx` is an **xterm PTY**, not a bubble composer:
  no `<input>`, no `<form>`, no draft persistence anywhere in `web/src`, and the
  typed line lives in the gateway's TUI process memory, so a PTY restart or
  reconnect drops it and no browser-side flush can save it. Verify the served
  bundle by the asset name in the served index, never by a build log:
  `curl -s -b cookie.txt http://localhost:9119/ | grep -oE 'index-[A-Za-z0-9_-]+\.js'`.

  This surface is **deprecated upstream**: `hermes dashboard --help` ends with
  "`hermes dashboard` is deprecated: the gateway's Webapp (`hermes webapp`) and
  Hermes Desktop replace it." So the durable fix is not to bolt drafts onto the
  PTY — it is to move the address to the Webapp, which already persists drafts.
  One command does it, on the same bind and port, with rollback:

  ```bash
  hermes gateway migrate --backends --apply --dry-run   # plan only, changes nothing
  hermes gateway migrate --backends --apply             # move :9119 to the Webapp
  hermes gateway migrate --backends --restore           # put the old backend back
  ```

  The dry run prints `running turns: N` — move only when that is 0 — plus the
  bundle check and the exact steps, and any failure after step 1 undoes itself.
  It also restarts the gateway, so it belongs in the same window as an update,
  never scattered around one. What the move costs: the Web Dashboard's admin
  pages (Sessions, Analytics, Logs, Cron, Skills, Plugins, MCP, Channels,
  Pairing, Config, Keys, System) stop being served at that address, and every
  browser signs in once more. Say that trade out loud before running it.
- **Webapp / desktop app** (only if `HERMES_WEB_DIST` points at it) — browser
  `localStorage`, key `hermes:composer-drafts:v4`, one entry per chat scope. Lives
  on the device that typed it; not readable from the host. The built bundle also
  carries the bot roster (`hermes-bots`), so serving it at :9119 covers per-bot
  chats like the TTRPG one and not just the default profile — verify both by
  grepping the built assets, never by reading a build log:
  `grep -lo "hermes:composer-drafts:v4" apps/desktop/dist-webapp/assets/*.js` and
  `grep -lo "hermes-bots" apps/desktop/dist-webapp/assets/*.js`.

  The draft key does NOT prove the flush is in the bundle. The key lives in
  `store/composer-draft-stash.ts`, which lands in a different chunk from the
  composer hook, so grep the flush itself — the minifier emits it as
  ``()=>{document.visibilityState===`hidden`&&…}`` with backticks, so a
  double-quoted pattern misses it:

  ```bash
  cd ~/.hermes/hermes-agent/apps/desktop
  python3 - <<'EOF'
  import glob,re
  r=re.compile(r'\(\)=>\{document\.visibilityState===.hidden.')
  print([p.split('/')[-1] for p in glob.glob('dist-webapp/assets/*.js')
         if r.search(open(p,encoding='utf-8',errors='replace').read())])
  EOF
  ```

  A bundle built before the fix and one built after can both carry the same
  content-hashed chunk names, so the name proves nothing either — grep the code.
- **hermes-webui (:8787)** — server draft API (`/api/session/draft`), so it *is*
  on disk here if that surface was used.
- **Conduit iOS** — on-disk `ComposerDrafts` file since 2.7.0 (build 300+, Dec 2026);
  2.6.0 and earlier kept them in app memory only, so an iOS background kill lost them
  (no cache to blame: there was never a persisted copy). Even in 2.7.0 three holes
  remain: the per-dashboard `capacity: 12` evicts the oldest draft silently
  (`ComposerDraftStore.evictIfNeeded`), chat drafts are written only when the composer
  leaves the screen (rooms debounce 1 s, so a crash mid-sentence loses the tail), and
  the drafts folder is `isExcludedFromBackup`, so a phone restore loses them; a sign-out
  also calls `removeAll()` for that dashboard (`AppState+Connection.swift`,
  `AppState+ChatResume.swift`). The App Store lags the fix — check the tag, not the
  store version.
- **Hermex** — durable JSON draft file on the phone (`ChatDraftStore.swift`) with no
  cap or TTL, plus hermes-webui's server-side copy if that host is used.
- **Official Hermes Mobile beta** — closed source; draft behaviour unverified. The
  `hermes-mobile-app-connector` plugin carries no draft code at all.

To prove when a client fix shipped, read the file at the release tag instead of
`main`: `curl raw.githubusercontent.com/<repo>/<tag>/<path>` — Conduit 2.6.0's
`ComposerDraftStore.swift` has no `fileURL`, 2.7.0's does.

The gateway never receives a draft. `POST /predict` (Conduit autocomplete) does
carry it, but only up to `MAX_DRAFT_CHARS = 2000` and it is never logged or
stored (`plugins/conduit_push/predict.py`). Never claim a draft is "in the logs".

Draft code: `apps/desktop/src/store/composer-draft-stash.ts:36`
(`DRAFT_STASH_STORAGE_KEY = 'hermes:composer-drafts:v4'`), `store/composer.ts`
(`MAX_PERSISTED_DRAFTS = 50` at :261, applied at :330 and :477 — the draft being
  typed is stamped newer than every entry any window saved, so the cap cannot evict
  it; an idle draft needs 50 newer writes to be pushed out, and the real risk is the
  storage quota, where a failed write stays in memory only),
`app/chat/composer/hooks/use-composer-draft.ts` (400 ms debounce + pagehide flush),
`store/dead-session-prune.ts` (clears a draft when its session 404s — deliberate,
upstream-tested as HADESK-214; do not "fix" it without a reason).

## A draft that is parked right now

When the user says a chat froze mid-entry, do not hunt the server for the text:
prove it never arrived, then hand the recovery back to the tab it was typed in.
The host cannot read a parked input line — the attach token lives in that tab's
`sessionStorage`, so the parked PTY is unreachable from anywhere else.

Two probes, both on the host, answer "did it reach the server?":

```bash
sqlite3 ~/.hermes/profiles/<p>/state.db \
  "SELECT id, role, length(content), datetime(timestamp,'unixepoch','localtime')
   FROM messages ORDER BY id DESC LIMIT 3;"
grep "tui prompt accepted" ~/.hermes/logs/gui.log | tail -3
```

A `tui prompt accepted … chars=N` line is written at submit and at no other time,
so the newest one is the newest thing the server ever saw. If the newest DB user
message and the newest accepted prompt both predate the entry the user describes,
nothing is on disk and nothing was ever sent.

The recovery, in order:

1. **Same tab, reload, reopen that chat.** The parked session is found through
   the per-tab attach token; a reload keeps it, a new tab does not. Confirm the
   reaper is off first (`no-chat-timeout-guard --check`) — with the grace at 0 the
   park is indefinite, so the input line is still in the process.
2. **Never restart :9119 or the gateway while a draft is parked.** A restart reaps
   the PTY and the text with it, so a "fix" applied before the user has recovered
   destroys the thing it was meant to save. Recover first, then change the surface.
3. If the tab is gone, the text is gone. Do not attach a debugger to the dashboard
   to mine the process for it — the core dump is as large as the process and the
   pause lands on the surface the user is using.

`gui.log`'s per-connection lines are the other half of the picture: repeated
`ws accepted` / `ws closed … reason=client_disconnect(code=1005)` a minute or two
apart, with `detached_sessions=2` and `reaped_sessions=0`, is the client dying and
reattaching, not a server fault — an iOS tab being suspended looks exactly like
this. Check `curl -s -o /dev/null -w '%{http_code} %{time_total}' localhost:9119/api/health`
before blaming the dashboard.

## The timeouts that can act on an open chat

1. **Conversation rotation** — `session_reset` in `config.yaml`
   (`mode: both`, `idle_minutes: 1440`, `at_hour: 4`), enforced by the
   `hermes-session-reset-policy` plugin. The plugin reads **each profile's own**
   `config.yaml` and returns `None` for an unset block, so leaving it enabled is
   harmless once every profile's block is gone. Verify by running
   `_read_session_reset_policy(profile)` for every profile and expecting `None` —
   the enabled-plugin list is not evidence. It rotates the session a chat is bound
   to while the user is away. Removed fleet-wide; keep it removed.
2. **Sign-in lifetime** — `dashboard.basic_auth.session_ttl_seconds`
   (plugin default 12 h when unset; was 86400). Expiry bounces the app to
   `/login`, which reloads it and can strand a draft under a different chat.
   Set to 34560000 (400 days — the longest a browser keeps a cookie). The
   dashboard runs with **no `HERMES_HOME` in its environment**, so it reads
   `~/.hermes/config.yaml` (`get_config_path()`); profile configs govern nothing
   for :9119, but set every config anyway so a standalone `HERMES_HOME=<profile>`
   dashboard cannot serve the short TTL. The refresh cookie stays at 30 days.
3. **The session reaper — the one that actually loses the draft.**
   `dashboard.ws_orphan_reap_grace_s` (default 20 s) arms a timer when the chat
   WebSocket disconnects, then interrupts and reaps the parked PTY session
   (`tui_gateway/session_lifecycle.py:1023`). The browser already survives a
   reload — `web/src/lib/pty-attach-token.ts:60` keeps the attach token in
   sessionStorage and reattaches to the parked session — but the park only lasts
   the grace. Away longer than that and the PTY is gone, so the reattach finds
   nothing and the TUI input line, which only ever existed in that process, is
   lost. The code's own docstring records the same failure on every sleep/wake
   cycle (#44183). `sessions.orphan_end_grace_s` (default 300 s) ends a viewerless
   session once its turn settles. Set both to **0** (park forever / never end) in
   every config. Both are read once at import into a module constant, so the
   change takes effect at the next dashboard start, not live.
4. **Orphaned turn** — `ws_orphan_activity_stale_s` (600 s) interrupts a *running*
   turn. It does not touch a draft.
5. **Startup sweep** — `dashboard.startup_orphan_sweep` (default **True**,
   `tui_gateway/session_reaper.py:472`) closes `tui`/`desktop`/`subagent`/`unknown`
   session rows on every gateway boot whose start AND newest message are both older
   than `HERMES_TUI_SESSION_TTL_S` (default 6 h), skipping pinned and in-memory
   sessions. Every `hermes update` is such a boot. Set it **false** in every config;
   the key is read raw, so a missing key means on.

## Keeping it fixed across `hermes update`

`~/.hermes/bin/no-chat-timeout-guard` is idempotent and checks config only, by
reading the YAML files: no `session_reset` block, sign-in TTL at 400 days,
`ws_orphan_reap_grace_s` and `sessions.orphan_end_grace_s` at 0, and
`startup_orphan_sweep` false, in all nine configs. It is wired into
`~/.hermes/bin/post-update-check`. Do **not** add a renderer-source assertion to
it: :9119 serves a PTY, so a browser draft flush passes without protecting
anything — a check that tests an irrelevant thing keeps passing after a real
regression.

```bash
~/.hermes/bin/no-chat-timeout-guard --check   # verify only; exit 1 names drift
~/.hermes/bin/no-chat-timeout-guard           # repair
```

After any change to the renderer, the served bundle must be rebuilt or the fix is
invisible: `cd ~/.hermes/hermes-agent/apps/desktop && node scripts/build-webapp.mjs`.
It needs the pnpm version pinned in `pm/lock.json`; install that version into a
throwaway prefix and prepend its bin to PATH rather than replacing the global pnpm.
That prefix already exists here: `export PATH="$HOME/.hermes/tools/pnpm-12.15.0-darwin-arm64:$PATH"`
(the global `pnpm` is 10.x and the build refuses it with a version mismatch).

Two more artifacts ride the same source, and both need rebuilding for the fix to
reach the app the user launches:

- `apps/desktop/dist` (the Electron renderer) — `pnpm run build`.
- the packaged app — `pnpm run builder --dir --publish never`, or the launched
  `Hermes.app` keeps serving the bundle from before the fix. Its renderer chunks
  are stored `unpacked: true`, so they live in
  `release/mac-arm64/Hermes.app/Contents/Resources/app.asar.unpacked/dist/` and
  grepping `app.asar` for them finds nothing — grep the unpacked file.

## Why `visibilitychange` matters

iOS never fires `pagehide` or `beforeunload` when the user switches apps — only
`visibilitychange` (hidden) — and may jettison the tab later. Without the flush,
the debounce window is lost. Test with fail-before: remove the listener and
`use-composer-draft.persist-window.test.tsx` must fail.

## Pitfalls

- **Never restart :9119, the gateway, or anything the chat rides on to test a fix.**
  Restarting the dashboard kills the turn that is reporting the fix. Verify with a
  config read, an in-process probe, a unit test, or a temp port instead.
- Drafts are per chat scope. After a reload the app may open a *different* chat and
  the text looks gone while still sitting under the old key — open that chat first.
- `hermes config set` writes to `$HERMES_HOME`. Set `HERMES_HOME=<profile>` per
  profile, or only one bot gets fixed.
- `hermes config set session_reset.mode none` stores a YAML null. Unset the whole
  block instead.
