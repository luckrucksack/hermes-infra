# Telephony — what Hermes has, and how to prove a feature claim

## Verify a claimed feature before agreeing to set it up

Cheapest first; each rung catches a different blind spot.

```bash
# 1. One line per shipped feature — fastest "does Hermes do X?"
curl -s https://hermes-agent.nousresearch.com/docs/llms.txt | grep -i -E "<kw>"

# 2. Whole docs set in one file — grep it, never read it
curl -s https://hermes-agent.nousresearch.com/docs/llms-full.txt -o /tmp/llmsfull.txt
grep -i -n "<kw>" /tmp/llmsfull.txt

# 3. Page inventory: /docs/plugins/<slug> per catalog plugin + optional-skill pages
curl -s https://hermes-agent.nousresearch.com/docs/sitemap.xml | grep -o "<loc>[^<]*</loc>"

# 4. Installer catalog (~350 entries) — grep descriptions programmatically
python3 - <<'EOF'
import json, os
d = json.load(open(os.path.expanduser('~/.hermes/cache/plugin-catalog.json')))
print([e['name'] for e in d['entries'] if 'KEYWORD' in json.dumps(e).lower()])
EOF
hermes plugins search <kw>      # curated catalog lookup
hermes plugins browse           # full table; columns wrap, so read it via python/SQL not by eye

# 5. Repo truth — the local checkout IS the repo
ls ~/.hermes/hermes-agent/optional-skills/*/ | grep -i <kw>
grep -ril "<kw>" ~/.hermes/hermes-agent
```

Pitfalls that cost time:

- **`llms-full.txt` is not the whole doc set.** It omits the `/docs/plugins/*`
  pages and the optional-skills pages (the Telephony skill page is one of the
  omitted ones). A keyword missing there is not proof of absence — finish on the
  sitemap, the catalog JSON, and the local checkout before telling the user a
  feature does not exist.
- **Scope recursive greps.** `grep -ril <kw> ~/.hermes` walks caches, sessions,
  logs and transcripts and exceeds the 120s timeout; grep
  `~/.hermes/hermes-agent`, or the single file you already downloaded.
- **The browse snapshot and the installer catalog are different files.** The
  docs-host `/docs/api/plugins.json` returns a 302; the working alias is
  `https://nousresearch.github.io/hermes-agent/docs/api/plugins.json`. The
  installer's own catalog lives at `~/.hermes/cache/plugin-catalog.json`.
- `gh api "search/code?q=<kw>+repo:NousResearch/hermes-agent"` is a third
  opinion only — the local checkout already answers it.

## Verified phone/telephony landscape

- **Optional telephony skill** (`official/productivity/telephony`, source
  `optional-skills/productivity/telephony`, ships `scripts/telephony.py`):
  saves provider credentials to `${HERMES_HOME}/.env`, searches for and buys a
  Twilio number, remembers the owned number across sessions, sends SMS/MMS,
  polls inbound SMS over the REST API (no webhook server needed), places direct
  TwiML `<Say>`/`<Play>` calls, imports the number into Vapi, and places
  outbound AI calls through Bland.ai or Vapi. Excluded on purpose, in its own
  words: real-time inbound call answering, webhook-pushed SMS into the agent
  loop, guaranteed third-party 2FA over VoIP.
- **SMS gateway adapter** (built into the gateway, Twilio): inbound texts drive
  the agent like any messaging platform. Shares `TWILIO_ACCOUNT_SID`,
  `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` with the skill; `SMS_WEBHOOK_URL`
  must match the carrier-side webhook or the adapter refuses to start, and the
  URL must be publicly reachable (cloudflared / ngrok / Tailscale Funnel).
- **Real-time calls with barge-in: not a Hermes feature.** No catalog plugin
  covers carrier calls; the community voice plugins are mic/desktop or Discord
  based. Delivering it means building the bridge — carrier audio streaming
  (Twilio Media Streams, Plivo Audio Streaming) → websocket → STT → agent → TTS
  — plus the public webhook and per-minute carrier cost. Price it, then decide.
- **OpenClaw parity, context only:** OpenClaw ships a `voice-call` plugin whose
  providers are `mock`, `plivo`, `telnyx`, and `twilio`, with streaming or
  realtime audio mode, inbound calls behind allowlists, status callbacks, and
  barge-in. Users who read those docs will ask for the same thing by name. Port
  the requirement; never repeat the claim as if Hermes had it.
