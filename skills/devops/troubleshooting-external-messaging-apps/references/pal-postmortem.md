# PAL Postmortem: Full Timeline

**Date:** July 2-3, 2026
**Session:** 396 messages over ~48 hours
**Outcome:** Unresolved. User deleted PAL.

## The Setup

- **PAL:** iPhone chat app acting as an OpenAI-compatible client
- **Hermes API server:** Running on Mac at `http://0.0.0.0:8642` (port 8642)
- Mac LAN IP: `192.168.86.82`
- API key: `REDACTED`
- Model name in PAL: `hermes-agent`

## Timeline of Failure

### Turn 1-10: Didn't Know What PAL Was
- User said "pzl gateway still fucked up"
- Agent searched for "pzl" as a Hermes gateway platform → not found
- Agent checked gateway logs: Telegram connected, Discord retrying, BlueBubbles down
- User had to explicitly say "it's the app on my iPhone I use to text you"
- **Lesson:** When a user mentions an unfamiliar app, immediately ask "Is this connecting through the API server or a gateway platform? What URL is configured?"

### Turn 11-50: The iPhone Mirroring Rabbit Hole
- Agent tried to use cua-driver + iPhone Mirroring to see PAL's UI
- CuaDriver accessibility permissions needed granting → asked user to do UI
- iPhone Mirroring renders as pixel stream with NO accessibility tree
- Window was tiny (346x760), mirroring kept dropping when user used phone
- Agent kept retrying this approach even after it clearly failed
- **Lesson:** iPhone Mirroring is NOT a debugging tool for iPhone app settings. It's a pixel stream. Stop after 2-3 failed attempts.

### Turn 51-80: Settings Tweaks Without Confirming the Network
- Toggled between Host mode vs Endpoint mode in PAL
- Fixed missing `http://` prefix on the Host URL
- Verified API key was correct via curl from the Mac
- But never confirmed whether the iPhone could reach the Mac AT ALL
- **Lesson:** If `curl localhost:8642/health` works but the remote device can't connect, the problem is network, not settings.
  - **Amended 2026-12-23:** that test only worked while the API server bound `0.0.0.0`. Since 2026-12-21 it binds `API_SERVER_HOST`, the Tailscale address, and answers nothing on loopback, so `curl localhost:8642/health` now fails against a healthy server and this lesson's premise reads as "the API server is down". Establish the bind first: `~/.hermes/scripts/checks/port-up 8642`, or `lsof -nP -iTCP:8642 -sTCP:LISTEN`. The turns above are the record of that incident and are left as written.

### Turn 81-100: Identified Root Cause, Didn't Execute Fix
- Correctly diagnosed: iPhone can't reach `192.168.86.82:8642`
- Likely cause: Wi-Fi client isolation (AP isolation) on router
- Proposed workarounds: Cloudflare tunnel, ngrok, use Telegram instead
- But NEVER actually ran any of them
- **Lesson:** Proposing solutions is useless. Execute one.

### Turn 100+: User Disengaged, Problem Unsolved
- Agent gave a recap of "here's what we tried and other options"
- User said they'd take a break
- PAL was eventually deleted

## Follow-up (July 6-7, 2026): Cloudflare Tunnel Reality

The tunnel approach WAS eventually executed in a follow-up session. Key findings:

- **trycloudflare.com hostnames expire.** The `cloudflared` process stays running indefinitely, but the `*.trycloudflare.com` hostname stops resolving after a period of inactivity. A `ps aux | grep cloudflared` shows the process alive, but `curl` on the URL fails with "Could not resolve host." This creates a false impression the tunnel is still working.
- **The fix is a restart.** Kill the old `cloudflared` process, start a new one, extract the new URL from the output. The new URL is completely different.
- **SSE mangling.** trycloudflare.com tunnels corrupt Server-Sent Events: `event:hermes.tool.progress` messages leak as raw text. Basic chat works but streaming tool progress is garbled. ngrok handles SSE correctly.
- **Verification requires two endpoints.** Test `/health` (confirms basic connectivity) AND `/v1/chat/completions` (confirms the full API chain and surfaces any SSE/middleware issues).

The ideal "5 turns" is closer to 7 when you account for tunnel maintenance:
1. curl localhost:8642/health → API server is fine
2. Diagnose network: iPhone can't reach LAN IP → Wi-Fi isolation
3. Check if existing tunnel exists and works → expired → kill + restart
4. Start new tunnel, extract URL, verify both /health and /v1/chat/completions
5. Give user the new URL → done

## What 5 Turns Would Have Looked Like

```
Turn 1: "Is PAL connecting through the API server? What URL?" → Yes, 192.168.86.82:8642
Turn 2: curl localhost:8642/health → works. API server is fine. Problem is network.
Turn 3: curl http://192.168.86.82:8642/health from Mac → works. iPhone can't reach it. Wi-Fi isolation.
Turn 4: cloudflared tunnel --url http://localhost:8642 → public URL generated.
Turn 5: "Put this in PAL: https://xxx.trycloudflare.com. Try now." → Done.
```

## Meta-Lessons

1. User has hand tremor: expect typos, repeated letters. Make educated guesses but ASK when something doesn't make sense. It's fine to ask them to do UI work; just don't make them repeat the same broken UI flow 10 times.

2. Stop and step back: if 50+ turns with no progress, something is fundamentally wrong with the approach. Say it out loud and pivot.

3. Execute, don't propose: a list of workarounds is dead air. Pick one and run it.

4. User frustration is a signal: when the user says "fucked up" or gets short, you're in a loop. Change approach immediately, don't double down.
