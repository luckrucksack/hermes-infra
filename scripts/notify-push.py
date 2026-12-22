#!/Users/chriscoon/.hermes/hermes-agent/venv/bin/python
"""Send one notification to Chris's phone through the Conduit relay.

Conduit is the app on his phone, and the profile this runs for is paired with
it, so this is the surface he actually reads. It is a library call into the
conduit_push plugin rather than a hand-rolled relay client: the relay speaks an
encrypted, key-rotated protocol, and reimplementing that would be a second
thing to break.

Which bot the push comes from is NOTIFY_PROFILE (default music, the profile it
was first written for). A caller whose alert must arrive as the bot he was
expecting names itself -- the 7am briefing's failure notice comes from Daily
Briefing, not from Music. NOTIFY_LEVEL is the interruption level: the relay can
carry a push past a Focus mode as `time-sensitive`, and a briefing that never
arrived is not passive news.

Every path returns what the relay or the sender answered, never a bare
"sent". A push that raised no exception is not evidence it arrived: the relay
can accept an event and still not deliver it (delivery preferences, a Focus
filter) and it says so in the answer, so `delivered: true` is the only success.
A caller that logs "notified" without reading the answer is logging an attempt.

Exit 0 only when something reported delivery.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

DEFAULT_HOME = "/Users/chriscoon/.hermes"
PLUGINS = os.path.join(DEFAULT_HOME, "plugins")
LEVELS = ("passive", "active", "time-sensitive")


def log(msg: str) -> None:
    sys.stderr.write("notify-push: %s\n" % msg)


def profile() -> str:
    return (os.environ.get("NOTIFY_PROFILE") or "music").strip() or "music"


def profile_home(name: str) -> str:
    return DEFAULT_HOME if name in ("", "default") else os.path.join(DEFAULT_HOME, "profiles", name)


def level() -> str:
    wanted = (os.environ.get("NOTIFY_LEVEL") or "active").strip()
    return wanted if wanted in LEVELS else "active"


def conduit(title: str, body: str) -> dict:
    """One push through the profile's Conduit pairing, and the relay's answer.

    The answer is the point. `accepted` means the relay took the event; only
    `delivered` says it reached the phone, so anything else is a refusal this
    returns as one -- and the caller then falls through to the banner rather
    than reporting a delivery that did not happen.
    """
    name = profile()
    os.environ["HERMES_HOME"] = profile_home(name)
    sys.path.insert(0, PLUGINS)
    from conduit_push import client, session_titles  # noqa: PLC0415 — needs HERMES_HOME set first
    from conduit_push.events import event_id, push_event  # noqa: PLC0415

    state = client.load_state()
    if not state:
        return {"ok": False, "via": "conduit", "error": "profile %r is not paired" % name}
    event = push_event(
        "response.ready",
        identifier=event_id("ci"),
        profile=name,
        profile_name=session_titles.shown_name(session_titles.bot_name(), name),
        title=title[:120],
        body=body[:400],
        level=level(),
    )
    answer = client.send_now(event)
    delivered = answer.get("delivered") is True
    result = {"ok": delivered, "via": "conduit", "relay": answer}
    if not delivered:
        result["error"] = "the relay answered %s" % json.dumps(answer, sort_keys=True)[:200]
    return result


def discord(title: str, body: str) -> dict:
    """The bot-token path the rest of this machine uses, pinned to the profile
    that actually holds Discord credentials."""
    p = subprocess.run(
        ["hermes", "-p", "default", "send", "--to", "discord", "-q", "--subject", title, body],
        capture_output=True, text=True, timeout=120,
    )
    return {"ok": p.returncode == 0, "via": "discord", "rc": p.returncode,
            "stderr": (p.stderr or "").strip()[-300:]}


def banner(title: str, body: str) -> dict:
    """The macOS banner, which is off by default on this machine.

    mac-banner owns the decision: it posts only when config.yaml says
    display.mac_notifications: 'on'. Suppressed is its own answer, so a caller
    can tell "he turned the banners off" from "the banner failed" — the two
    look identical if you only read `ok: false`.
    """
    p = subprocess.run(
        [os.path.join(DEFAULT_HOME, "bin", "mac-banner"), title, body],
        capture_output=True, text=True, timeout=30,
    )
    if p.returncode == 3:
        return {"ok": False, "via": "banner", "suppressed": True,
                "reason": "display.mac_notifications is not 'on'"}
    return {"ok": p.returncode == 0, "via": "banner", "rc": p.returncode}


def main() -> int:
    if len(sys.argv) < 3:
        log("usage: notify-push.py TITLE BODY")
        return 2
    title, body = sys.argv[1], sys.argv[2]
    tried = []
    for path in (conduit, discord, banner):
        try:
            result = path(title, body)
        except Exception as exc:  # noqa: BLE001 — a fallback must survive anything
            result = {"ok": False, "via": path.__name__, "error": repr(exc)[:300]}
        tried.append(result)
        if result.get("ok"):
            print(json.dumps({"delivered": result, "attempts": tried}))
            return 0
    print(json.dumps({"delivered": None, "attempts": tried}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
