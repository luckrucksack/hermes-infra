---
name: troubleshooting-external-messaging-apps
description: "Use when an outside client cannot reach Hermes."
license: MIT
version: 1.1.0
author: Hermes Agent (post-mortem from PAL debugging failure)
tags: [troubleshooting, gateway, api-server, connectivity, networking, lessons-learned, anti-patterns]
metadata:
  hermes:
    tags: [troubleshooting, gateway, api-server, connectivity, networking, lessons-learned, anti-patterns]
    related_skills: [interactive-troubleshooting]
---

# Gateway & Connectivity Troubleshooting

## When to Use

Use when an outside client cannot reach Hermes.

**This skill exists because of a failure.** A user spent 2 days trying to connect the PAL iPhone chat app to Hermes. The debugging was circular, inefficient, and ultimately unsuccessful. **Full postmortem:** `references/pal-postmortem.md`.

## When To Load This Skill

Load when:
- A user reports an external app/client/chat can't connect to Hermes
- API server health checks pass locally but remote devices fail
- You're about to use iPhone Mirroring or screen sharing to debug an app's settings
- The user mentions an unfamiliar messaging app/platform name
- You've spent 10+ turns on the same connectivity problem with no progress

## The PAL Failure: What Happened

User had PAL (an iPhone chat app) configured to connect to Hermes via the API server's OpenAI-compatible endpoint (`http://192.168.86.82:8642/v1/chat/completions`). It stopped working. Over 396 messages and 2 days, we:

1. Didn't know what PAL was at first: wasted turns searching for "pzl" as a gateway platform
2. Got stuck in an iPhone Mirroring + cua-driver rabbit hole trying to see PAL's UI
3. Kept tweaking settings (Host vs Endpoint mode, http:// prefix) without fixing the real problem
4. Identified the likely root cause (iPhone can't reach Mac's IP: Wi-Fi client isolation) but NEVER executed a fix
5. Proposed workarounds (Cloudflare tunnel, Telegram) but didn't actually set any up
6. User has a hand tremor: kept asking them to do precise UI interactions

**Root cause:** Network connectivity between iPhone and Mac. The API server was running fine. The iPhone simply couldn't reach the Mac's LAN IP.

**Why it failed:** Instead of methodically confirming the network issue and then executing a workaround, we bounced between iPhone Mirroring attempts, URL format tweaks, and mode switches.

## The Protocol: What To Do Instead

### Phase 1: Understand the Setup (2-3 turns max)

When a user says a messaging/chat app is broken, FIRST determine how it connects:

```
ASK (in this order):
1. "Is this app connecting through the Hermes API server, or is it a gateway platform?"
2. "What URL/host is configured in the app?"
3. "What error do you see when you try to send a message?"
```

**Key insight:** An app missing from `hermes gateway setup`'s platform list is almost certainly connecting through the API server (port 8642 by default). Treat it as an API server connectivity problem, NOT a gateway platform problem.

### Phase 2: Diagnose the API Server (1-2 turns)

Confirm the API server is actually working:

```bash
API_HOST=$(sed -n 's/^API_SERVER_HOST=//p' ~/.hermes/.env | tail -1)

# Check it's running (any HTTP answer means alive)
~/.hermes/scripts/checks/port-up 8642 && echo "API server listening"
curl -s --max-time 5 "http://$API_HOST:8642/health"

# Test with the API key the app is using
curl -s "http://$API_HOST:8642/v1/chat/completions" \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"model":"hermes-agent","messages":[{"role":"user","content":"ping"}]}'

# Check what IP:port it's bound to
lsof -nP -iTCP:8642 -sTCP:LISTEN
```

**Probe the address it bound to, not loopback.** Since 2026-12-21 the API server binds
`API_SERVER_HOST`, the Tailscale address on this machine, and answers NOTHING on
127.0.0.1: `curl localhost:8642/health` fails against a perfectly healthy server, so a
diagnosis that starts there reports "the API server is down" for a machine that is fine.
`scripts/checks/port-up` asks every address a service may bind, so use it (or `lsof`, which
shows the real bind) rather than assuming localhost.

If the API server works locally but the remote device can't reach it → **network connectivity issue.**

### Phase 3: Diagnose Network Connectivity (1 turn)

```bash
# Get Mac's local IP
ifconfig en0 | grep "inet " | awk '{print $2}'

# Check if API server is bound to 0.0.0.0 (accessible from network) vs 127.0.0.1 (localhost only)
lsof -i :8642 | grep LISTEN
```

Common causes of "can't reach Mac's IP":
- Wi-Fi client isolation (AP isolation): most common. Router prevents LAN device-to-device communication
- **macOS firewall** blocking incoming connections on port 8642
- Different subnets/VLANs
- iPhone on cellular, not WiFi

### Phase 4: EXECUTE a Workaround (not just list them)

CRITICAL: Do NOT just propose workarounds. PICK ONE AND EXECUTE IT.

Options, in order of reliability:

A) Cloudflare Tunnel (best for persistent public access):
```bash
# Install cloudflared if not present
brew install cloudflared

# Create a tunnel to expose the API server (run in background).
# Target the bind address, not loopback: API_HOST is from Phase 2.
API_HOST=$(sed -n 's/^API_SERVER_HOST=//p' ~/.hermes/.env | tail -1)
cloudflared tunnel --url "http://$API_HOST:8642" 2>&1
# This gives a public URL like https://xxx.trycloudflare.com
# Extract the URL from the output — it prints a prominent box with the URL
```
Then have the user configure the client to use `https://xxx.trycloudflare.com` as the host. This bypasses all LAN connectivity issues.

**PITFALL: trycloudflare.com hostnames are EPHEMERAL.** They expire after a period of inactivity even though the `cloudflared` process stays running. A process check (`ps aux | grep cloudflared`) will show it alive, but the hostname won't resolve. Always verify the tunnel is actually functional:
```bash
# Test the tunnel URL directly — don't trust ps output alone
curl -s --max-time 10 https://xxx.trycloudflare.com/health
# Also test the full chat endpoint to catch SSE/middleware issues:
curl -s --max-time 10 -X POST https://xxx.trycloudflare.com/v1/chat/completions \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"model":"hermes-agent","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

To restart an expired tunnel:
```bash
# Kill the old process
pkill cloudflared
# Start a new one in background
API_HOST=${API_HOST:-$(sed -n 's/^API_SERVER_HOST=//p' ~/.hermes/.env | tail -1)}
cloudflared tunnel --url "http://$API_HOST:8642" 2>&1 &
# Wait 5 seconds for it to initialize, then extract the new URL from logs
sleep 5
# The new URL will be in the format https://<random>-words.trycloudflare.com
```

**Caveat:** trycloudflare.com tunnels mangle SSE (Server-Sent Events): `event:hermes.tool.progress` messages leak as raw text in API server mode. Streaming chat works but tool progress updates will be garbled. For a cleaner experience use ngrok or switch to a gateway platform (Telegram, Discord).

B) ngrok (quick alternative):
```bash
brew install ngrok
API_HOST=${API_HOST:-$(sed -n 's/^API_SERVER_HOST=//p' ~/.hermes/.env | tail -1)}
ngrok http "$API_HOST:8642"
```

C) Use an existing gateway platform:
Check what's already connected: `hermes gateway status` or check `~/.hermes/logs/gateway.log`
If Telegram/Discord/etc. is working, suggest using that instead of PAL.

**Discord setup:** See `references/discord-gateway-setup.md` for full instructions including bot token config, Message Content Intent requirement, reusing existing bots from other frameworks, and common 401/silent-bot fixes.

D) Check if it's actually a firewall issue:
```bash
# Check macOS firewall status
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate

# Temporarily disable to test (re-enable after)
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate off
```

### Phase 5: Verify (1 turn)

After executing a fix, verify end-to-end:
1. Confirm the tunnel/alternative is running
2. Have user test from their device
3. Check gateway logs for connection attempts: `tail -f ~/.hermes/logs/gateway.log`

## Conduit / app client: chat "stuck" with no reply

Symptom: the phone app sends a message and nothing comes back, no error shown. The link looks fine (app_seen_at fresh), so it reads like the agent is wedged, it isn't.

Diagnose in `~/.hermes/logs/agent.log`:
```
grep -E 'tui_gateway.(ws|server)' ~/.hermes/logs/agent.log | tail -20
```
Signature: `ws closed peer=<tailscale-ip> ... detached_sessions=1` followed by `session-scoped RPC rejected: method=prompt.submit session_id='<ui-id>' not in memory (detached/reaped runtime; client should resume the stored session)`. Each ws connection has its own in-memory ui-session registry; a reconnect (code 1005 = app backgrounded/network blip) detaches the runtime, the reaper drops it, and the client keeps submitting into the dead handle instead of resuming. Sends die silently, nothing reaches the agent.

Fix, in order:
1. In the app: leave the chat and reopen it (forces `session.resume`), or force-quit and relaunch Conduit. This clears it in practice.
2. Only if the rejection repeats after a fresh resume, bounce the gateway (`hermes-restart`).

Do NOT diagnose this as a model/gateway hang: check the rejected-RPC line first, a completed turn plus rejected submits means client-side stale handle, not a wedged turn.

## Conduit / app client: the phone freezes and needs a force-quit

Symptom: the user says Conduit keeps freezing and they restart it. The host
will look healthy and it usually is: turns finish (`tui turn finished ...
status=complete`), there are no sqlite/disk/OOM errors, and the phone's socket
closes with `client_disconnect(code=1005)` every few minutes, each close
leaving `detached_sessions=N` behind. 1005 means the client vanished without a
close frame, that is the force-quit or an iOS suspension, i.e. the effect of
the freeze, never its cause.

Host-side contributors that ARE provable, and worth naming:
- `session.context_breakdown` (tui_gateway/methods_session.py) takes the
  session's `history_lock` and builds the whole prompt context. While a turn
  runs it cannot answer, so the app's Context sheet spins for the length of
  that turn, minutes in a big chat. A `ws response send failed ...
  method=session.context_breakdown` line means the request arrived and the
  socket died before the answer could go out.
- A chat that is mostly compacted rows (query `select count(*) from messages
  where session_id=? and compacted=1`) is the shape the app's own chat trace
  calls `blank` or `rebuild`.

App-side, and the only way to actually diagnose a freeze: Conduit posts a
MetricKit freeze diagnostic to the developer's relay (`POST /v1/crash-reports`
on the relay, `push.milim.dev` by default), and the user can send a chat trace
on its own from **Settings > Connection > Diagnostics & logs** (kind `chat`).
The trace records row counts, sizes, offsets and what moved the chat, never
message text, and names the mode: `jump`, `stall`, `storm`, `rebuild`,
`blank`, `manual`. Ask for that trace; do not conclude "app bug" or "gateway
bug" from the host's logs alone. A receipt that the gateway is healthy is not
evidence about why the screen stopped drawing.

## Conduit / app client: boards hang, or nothing loads at all

Symptom: Conduit's boards (or the app generally) take minutes to load or never
load, while notifications still arrive. Check the phone's LINK first, it costs
one command and it is the whole answer more often than not:

```bash
tailscale status | grep -i iphone
tailscale ping --timeout=5s --c 1 <phone-tailscale-ip>
```

`offline, last seen Nh ago` plus a `no reply` ping is the diagnosis. Conduit
draws boards over a live socket to the gateway on its Tailscale address (and
since 2026-12-21 that is the ONLY address the API server binds), so with the
phone's Tailscale off the app has no path to the host:
`~/.hermes/conduit-link-status.json` shows `app_seen_at` stale by exactly that
long, and the mobile connector logs `clients=0[]`. Push notifications still work
because they take a different road, gateway -> relay (`push.milim.dev`) -> APNs,
which is what makes a total link failure look like a board bug.

Fix, and check BOTH ends. The Mac's Tailscale stops the same way and looks
identical from the phone, so never conclude "phone-side" from the phone alone.
- Phone: Tailscale on, same account (toggle off/on).
- Mac: `tailscale status` says `Tailscale is stopped`, `ifconfig` has no
  `inet 100.x` address, and `~/.hermes/logs/gateway.log` repeats
  `Could not bind <tailscale-ip>:8642: could not bind on any address` every
  300 s. The API server binds ONLY that one address, so a stopped Tailscale on
  the Mac takes Conduit down while push notifications still flow. Bring it back
  with `tailscale up`, then confirm `inet 100.x` is present and the API server
  binds (`lsof -nP -iTCP:8642 -sTCP:LISTEN` shows the tailnet address).
Only when the link is UP on both ends and boards still fail do you reach
for the app's own Diagnostics trace (the freeze section above).

**The Mac end is now watched**, so this failure announces itself instead of
waiting to be noticed. `scripts/checks/peer-health.sh` (the 900 s
`com.hermes.peer-health` job, same tick as the disk guard) checks the local
tailnet address, the API bind and the gateway PID, runs `tailscale up` when the
address is gone, and speaks once per episode and once on recovery. A run that
had to heal the link always speaks, so a flapping Tailscale cannot be fixed
quietly. It rides the existing job because a new launchd job cannot be loaded
from inside the supervised gateway: `launchctl submit`/`bootstrap` is blocked
there by design ("do this from a separate shell outside the gateway"), and the
block is not to be worked around by another verb or by hiding it in a script.
When a check needs a timer, extend an already-loaded job.

## Conduit: a host's URL is the gateway's Webapp, not the dashboard

A Conduit host entry must point at the gateway-served Webapp (the listener
on `127.0.0.1:9120`, exposed as `webapp.public_url`), never at the standalone
dashboard (`hermes dashboard`, port 9119). Pointed at the dashboard the app
shows the dashboard's own banner: "The Web Dashboard is deprecated: the
gateway's Webapp (`hermes webapp`) and Hermes Desktop replace it."

A second host (here Hermina) needs three things, all on that host:

1. `tailscale serve --bg http://127.0.0.1:9120` (with `sudo` on Linux unless
   the user is the tailscale operator), giving `https://<host>.<tailnet>.ts.net`.
2. `webapp.enabled: true` and `webapp.public_url: https://<host>.<tailnet>.ts.net`
   in the gateway home's `config.yaml` (`hermes config set webapp.public_url ...`).
3. Restart the gateway (`systemctl --user restart hermes-gateway` on Linux,
   `hermes-restart` on the Mac). It takes ~40 s to recover sessions; `9120`
   answers `503 gateway_not_ready` until then, then `302 /login`.

Verify from another tailnet machine: `/` 302, `/login` 200,
`/api/plugins/conduit_push/capabilities` 401 (reachable, auth-gated). The
`webapp/session-token` file on disk is not an auth credential (expired), so
this is the whole unauthenticated check. The phone signs in with the
dashboard basic-auth username/password (`admin` + the dashboard password).

Pairing per profile: with plugin 0.24+ the app creates the code and posts it
to `/api/plugins/conduit_push/pair?profile=`, so no code is typed. A profile
needs `conduit_push` in its `plugins.enabled` and a `plugins/conduit_push`
symlink to the main install; Conduit's Edit Bot > Turn On does both itself.
`hermes -p <profile> conduit-push status` prints "not paired" (not an error)
when the plugin is loaded and waiting.

Conduit's own connection policy allows plain `http://` for Tailscale hosts
(its sign-in web sheet is iOS Safari, which shows "This Connection Is Not
Secure" for any `http://` page: tap Continue). When the user picks HTTP in
Conduit's Tailscale form, port 80 has to answer too, so serve it:
`sudo tailscale serve --bg --http=80 http://127.0.0.1:9120` (tailnet only).
Then `http://<host>.<tailnet>.ts.net/` 302 -> `/login` 200, same as https.

Conduit's Tailscale host field needs the full MagicDNS name
(`<machine>.<tailnet>.ts.net`, no scheme, no port). Its
`ConnectionURLPolicy.isTailscaleHost` matches only `*.ts.net` or a
100.64.0.0/10 literal, so the short name (`hermina`) falls out of the
Tailscale allowance and, with HTTP picked, raises `insecureTransport`:
"Remote dashboards must use HTTPS; HTTP is allowed only for local networks
(localhost, private LAN, and Tailscale)". With the `.ts.net` ending the app
forces HTTPS itself and the scheme picker disappears (and an https URL for
the short name would fail the cert name anyway).

## Anti-Patterns: What NOT To Do

1. **DO NOT use iPhone Mirroring + cua-driver to debug an iPhone app's settings.** iPhone Mirroring is a pixel stream with no accessibility tree. Cua-driver can't click on elements inside it. This is a time sink that goes nowhere.

2. **Bad instructions, not bad user input.** If the user follows your directions and it still fails, the URL/value/command you gave them is wrong, not their typing or motor abilities. Test the URL yourself locally before asking them to retype it. If it works for you and fails for them, the problem is the delivery channel (use clipboard sync, URL shortener, or a different approach entirely). Do NOT blame the user's tremor or typing, the failure was your instruction, not their execution.

3. **DO NOT toggle between Host/Endpoint/URL-format settings when the real problem is network connectivity.** If the API server answers on the address it binds (`API_SERVER_HOST:8642`, see Phase 2) but the remote device can't reach it, no amount of URL format tweaking will help.

4. **DO NOT propose solutions without executing them.** "We could try a Cloudflare tunnel" is useless. `cloudflared tunnel --url "http://$API_HOST:8642"` is useful.

5. **DO NOT let a debugging session go 396 messages without a structured plan.** If after 10 turns you're not making progress, create a TODO list, identify what you KNOW vs what you're GUESSING, and methodically eliminate variables.

## The Stop-and-Step-Back Rule

This is the meta-rule that prevents all the anti-patterns above. When troubleshooting hits a wall:

Triggers, any one of these means STOP:
- 10+ turns with no concrete progress
- You've tried the same tool/approach 3+ times and it keeps failing
- The user is visibly frustrated (swearing, short responses, "fucked up")
- You're proposing solutions instead of executing them
- The user types something puzzling or unexpected given the context

When triggered:
1. **Say it out loud.** "We've been going in circles. Let me step back."
2. **Separate KNOWN from GUESSED.** List confirmed facts vs untested assumptions.
3. **Abandon the failing approach.** If cua-driver or iOS Mirroring fails 2-3 tries in a row, a fourth will not start it working.
4. **Pick a fundamentally different angle.** Not a variant of the same thing: a genuinely different approach.
5. **If the user said something puzzling, ASK.** "What did you mean by X?" don't guess when the context is ambiguous.
6. **Execute, don't propose.** The next message should contain a tool call, not another list of options.

## Quick Reference: API Server Config

The Hermes API server provides an OpenAI-compatible endpoint:

- **Default port:** 8642
- Health check: `GET /health`
- Chat endpoint: `POST /v1/chat/completions`
- **API key:** Found in gateway logs or `~/.hermes/.env` as `API_SERVER_KEY`
- Model name to use in client: `hermes-agent`

Client apps should be configured as an OpenAI-compatible "Custom Provider" with:
- Base URL: `http://<mac-ip>:8642` (or the tunnel URL)
- API key: (from `API_SERVER_KEY`)
- Model: `hermes-agent`
