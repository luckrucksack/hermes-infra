---
name: hermes-voice-mode
description: "Set up and debug Hermes voice mode (Discord/Telegram VC)."
version: 1.0.0
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [voice, discord, telegram, stt, tts, gateway]
    category: devops
    related_skills: [troubleshooting-external-messaging-apps]
---

# Hermes Voice Mode

Voice mode = the bot joins a voice channel, transcribes speech (local STT when
configured — zero keys), and speaks back (TTS). Three moving parts: platform
permissions, local audio/STT deps, and a running gateway. Verify all three
BEFORE telling the user it works.

## When to Use

- User asks to turn on / set up Discord (or other platform) voice mode
- `/voice join` fails, the bot doesn't hear, or replies aren't spoken
- User asks what STT/TTS costs — local STT + default TTS are free/keyless
- User asks for **phone calls, a phone number, or real-time phone conversations**
  — that is telephony, not voice mode (see the section below)
- User pastes a feature blurb and says "let's set this up" — establish that the
  feature exists in Hermes before planning anything

## Procedure

### 1. Verify local deps (agent side — do this first, it's checkable)

```bash
VENV=~/.hermes/hermes-agent/venv
$VENV/bin/python -c "import nacl, discord; print(discord.__version__, nacl.__version__)"   # voice support + opus bindings
ls /opt/homebrew/lib/libopus*.dylib 2>/dev/null || ls /usr/local/lib/libopus* 2>/dev/null # native opus codec (required)
which ffmpeg                                                                               # audio conversion
$VENV/bin/python -c "import faster_whisper; print('stt ok')"                               # optional: local, free, keyless STT
```

TTS defaults to a free backend (edge) — no vendor key needed.

### 2. Platform permissions (the one step only the user can do)

**Discord:** voice needs **Connect + Speak**, which a text-only bot invite does
not grant. Re-invite with the updated permissions URL — this UPDATES
permissions, it does not remove the bot:

`https://discord.com/oauth2/authorize?client_id=<APP_ID>&scope=bot+applications.commands&permissions=309240908864`

- `309240908864` = combined text + voice integer (from the Hermes voice-mode
docs' permissions table; if it fails, re-derive with a Discord permissions
calculator).
- **Derive the app ID from the bot token WITHOUT printing the token** — the
token's first segment is base64 of the app ID:

```bash
python3 -c "import base64; s='<FIRST_TOKEN_SEGMENT>'; print(base64.b64decode(s+'='*(-len(s)%4)).decode())"
```

- Send the invite URL as its OWN chat message — never bundled with other text
or links (mobile copy-paste).

### 3. Commands (user side)

- `/voice join` — bot joins the voice channel the user is in. **A DM has no
  voice channel**; VC features need a guild where the bot is present.
- `/voice tts` — voice-bubble reply to every message; `/voice on` — only when
the user sends voice notes; `/voice off` — never.
- Commands flow through the gateway: a down or restarting gateway makes the
  bot ignore/leave the channel.

## Phone calls are not voice mode (telephony)

A pasted feature blurb is a claim, not a spec — and text from another agent's
docs (OpenClaw and friends) reads exactly like Hermes docs. A blurb promising
real-time phone conversations over Plivo with inbound/outbound calling and
barge-in is OpenClaw's `voice-call` plugin, not a Hermes feature. Check where a
claim lives before agreeing to set it up.

What Hermes actually has for phone, and nothing more:

- **Optional telephony skill** — `hermes skills install official/productivity/telephony`.
  An agent-owned Twilio number: SMS/MMS out, inbound-SMS polling, direct TwiML
  calls, and outbound AI calls via Bland.ai or Vapi. By its own docs it does
  NOT answer inbound calls in real time.
- **SMS gateway adapter** (built into the gateway, Twilio) — people text the
  number and the agent answers like any platform. Shares the same `TWILIO_*`
  credentials as the skill and requires a publicly reachable webhook.
- **No real-time call plugin exists.** A live inbound/outbound voice bridge is a
  build (carrier audio streaming — Twilio Media Streams or Plivo Audio Streaming
  — into websocket → STT → agent → TTS), not a config toggle. Say that plainly
  instead of agreeing to "set it up".

Every phone path adds recurring cost (number rental + per-message/per-minute,
plus realtime model tokens if it is live voice) and a public webhook URL —
carrier webhooks cannot reach loopback or private address space. Quote the
requirement, not just the feature.

Verification ladder (how to prove a claimed Hermes feature does or does not
exist) and the full landscape: `references/telephony-landscape.md`.

## Pitfalls

- **Text-only invite is the default failure mode** — `/voice join` errors with
a missing-permissions message until Connect + Speak are granted.
- **Deps installed AFTER the gateway started may not be loaded by the running
process** — an attribute/library error on join (rather than a permissions
error) means one gateway restart fixes it. The agent cannot restart its own
gateway; the user runs it.
- **Don't promise it works from dep checks alone** — permission grant + a real
`/voice join` in a guild are the only end-to-end proof; ask for the error text
if it fails.
- Platform capability differs: Discord = real-time voice channels; other
platforms may support voice notes only. Check the voice-mode docs page for the
platform in question rather than assuming parity.
- **Absence from the docs dump is not absence from Hermes** — `llms-full.txt`
omits the `/docs/plugins/*` pages and the optional-skills pages, so a keyword
missing there proves nothing. Check the sitemap, the plugin catalog JSON, and
the local checkout before answering "Hermes can't do that".
- **Verify a pasted feature blurb against a real page before planning it** —
otherwise you scope, price, and set up something that does not exist, and the
user finds out after the work.
