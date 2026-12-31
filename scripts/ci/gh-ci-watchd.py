#!/usr/bin/env python3
"""gh-ci-watchd — keep one live GitHub event stream per watched pull request.

Why a daemon and not a shell loop
    ``gh event listen --follow`` holds a stream open; a subscription expires
    after 24 hours and the stream reconnects after a break. launchd starts this
    once (KeepAlive) and it stays up, re-subscribing before expiry and
    respawning a listener that dies. There is no timer anywhere: the loop below
    only checks its own children and its own deadlines — it never polls GitHub
    for events, because the subscription delivers those.

What it writes
    ~/.hermes/events/github-events.jsonl — one enriched event per line. Each
    line is the CloudEvent exactly as GitHub sent it, plus a ``_watch`` block
    naming the repo, pull request and branch the event belongs to. The daemon
    adds that block because an event body is thin: it carries ``pulls/2`` and a
    repository id, not a repository name.

What it does not do
    Decide anything. The handler, woken by launchd WatchPaths on that file,
    reads the live pull request and acts.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
EVENTS_DIR = os.path.join(HOME, ".hermes", "events")
REGISTRY = os.path.join(EVENTS_DIR, "github-watch.json")
FEED = os.path.join(EVENTS_DIR, "github-events.jsonl")
STATUS = os.path.join(EVENTS_DIR, "gh-ci-watch.status.json")
OFF_SENTINEL = os.path.join(EVENTS_DIR, "gh-ci-off")
LOG = os.path.join(HOME, ".hermes", "logs", "gh-ci-watchd.log")

TICK = 20                  # seconds between local liveness checks (no network)
RESUBSCRIBE_WITHIN = 3 * 3600  # renew a subscription this long before expiry

EVENT_TYPES = ",".join(
    [
        "com.github.pull_request.check_suite.status.changed.v1",
        "com.github.pull_request.head.changed.v1",
        "com.github.pull_request.state.changed.v1",
        "com.github.pull_request.review.submitted.v1",
    ]
)

_stop = threading.Event()
_children: dict[str, dict] = {}
_lock = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    line = "%s %s\n" % (now_iso(), msg)
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError as exc:
        sys.stderr.write("gh-ci-watchd: cannot write %s: %s\n" % (LOG, exc))


def gh(args, timeout=60):
    try:
        p = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        return 124, "", str(exc)


def load_registry() -> dict:
    try:
        with open(REGISTRY, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return {"prs": {}}
    data.setdefault("prs", {})
    return data


def save_registry(data: dict) -> None:
    tmp = REGISTRY + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, REGISTRY)


_subs_cache: dict[str, dict] = {}
_subs_at = 0.0
SUBS_TTL = 1800  # seconds; a 24h subscription does not need asking about every tick


def subscriptions(force: bool = False) -> dict[str, dict]:
    """The subscription list, cached. Asking GitHub every tick would make this
    a poller, which is the one thing it must not be: the subscription delivers
    events, and its expiry is checked locally against a cached timestamp."""
    global _subs_cache, _subs_at
    if not force and time.time() - _subs_at < SUBS_TTL:
        return _subs_cache
    rc, out, err = gh(["event", "subscription", "list", "--json", "id,resourceUrl,expiresAt"])
    if rc != 0:
        log("subscription list failed rc=%s %s" % (rc, err.strip()[:200]))
        return _subs_cache
    try:
        _subs_cache = {s["resourceUrl"]: s for s in json.loads(out or "[]")}
        _subs_at = time.time()
    except (json.JSONDecodeError, KeyError) as exc:
        log("subscription list was not readable (%s): %s" % (type(exc).__name__, exc))
    return _subs_cache


def parse_iso(iso: str | None) -> float | None:
    """Parse a GitHub timestamp. Their fractional part has 9 digits, and
    Python 3.9's fromisoformat only accepts 3 or 6 — it raises on the rest.
    Treating that as "expires now" made the daemon delete and recreate a live
    subscription every tick, which killed the listener it had just started.
    """
    if not iso:
        return None
    text = iso.strip().replace("Z", "+00:00")
    head, _, rest = text.partition(".")
    if rest:
        frac, sign, offset = rest.partition("+")
        if not sign:
            frac, sign, offset = rest.partition("-")
            sign = "-" if sign else ""
        frac = frac[:6].ljust(6, "0")
        text = head + "." + frac + (sign + offset if sign else "")
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return None


def expires_soon(iso: str | None) -> bool:
    ts = parse_iso(iso)
    if ts is None:
        return True
    return ts - time.time() < RESUBSCRIBE_WITHIN


def ensure_subscription(url: str, existing: dict[str, dict]) -> dict | None:
    sub = existing.get(url)
    if sub and not expires_soon(sub.get("expiresAt")):
        return sub
    if sub:
        gh(["event", "subscription", "delete", sub["id"]])
    rc, out, err = gh(
        ["event", "subscription", "create", "--resource", url,
         "--event", EVENT_TYPES, "--json", "id,resourceUrl,expiresAt"]
    )
    if rc != 0:
        log("subscribe failed for %s rc=%s %s" % (url, rc, err.strip()[:300]))
        return None
    try:
        fresh = json.loads(out)
    except json.JSONDecodeError:
        return None
    _subs_cache[url] = fresh
    log("subscribed %s id=%s expires=%s" % (url, fresh.get("id"), fresh.get("expiresAt")))
    return fresh


def append_event(raw: str, watch: dict) -> None:
    raw = raw.strip()
    if not raw:
        return
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        log("unparsable event line: %s" % raw[:120])
        return
    event["_watch"] = watch
    event["_received"] = now_iso()
    os.makedirs(EVENTS_DIR, exist_ok=True)
    with open(FEED, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def run_child(url: str, sub_id: str, watch: dict) -> None:
    """One listener per pull request. Reads stdout, enriches, appends."""
    err_path = os.path.join(HOME, ".hermes", "logs", "gh-ci-listen.err")
    err_fh = open(err_path, "a", encoding="utf-8")
    proc = subprocess.Popen(
        ["gh", "event", "listen", "--subscription", sub_id, "--follow"],
        stdout=subprocess.PIPE,
        stderr=err_fh,
        text=True,
        bufsize=1,
    )
    with _lock:
        _children[url]["proc"] = proc
        _children[url]["started"] = now_iso()
    log("listener up for %s pid=%s" % (url, proc.pid))
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            append_event(line, dict(watch, url=url))
    except Exception as exc:  # noqa: BLE001 - a child must never take the daemon down
        log("listener for %s errored: %r" % (url, exc))
    finally:
        try:
            proc.terminate()
        except OSError as exc:
            log("terminate for %s: %s" % (url, exc))
        with _lock:
            _children[url]["proc"] = None
            _children[url]["exits"] = _children[url].get("exits", 0) + 1
        log("listener down for %s rc=%s" % (url, proc.poll()))
        try:
            err_fh.close()
        except OSError as exc:
            log("closing the error log for %s: %s" % (url, exc))


def write_status(reg: dict) -> None:
    with _lock:
        children = {
            url: {
                "pid": (c.get("proc").pid if c.get("proc") else None),
                "subscription": c.get("subscription"),
                "expiresAt": c.get("expiresAt"),
                "started": c.get("started"),
                "exits": c.get("exits", 0),
            }
            for url, c in _children.items()
        }
    payload = {
        "pid": os.getpid(),
        "updated": now_iso(),
        "off": os.path.exists(OFF_SENTINEL),
        "watching": sorted(reg.get("prs", {})),
        "children": children,
    }
    tmp = STATUS + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        os.replace(tmp, STATUS)
    except OSError as exc:
        log("status write failed: %r" % (exc,))


def reconcile(reg: dict, force_subs: bool = False) -> None:
    """Match the live children to the registry: start, stop, re-subscribe."""
    prs = reg.get("prs", {})
    subs = subscriptions(force=force_subs)

    # Stop anything no longer in the registry, or switched off individually.
    with _lock:
        stale = [u for u, c in _children.items() if u not in prs or prs[u].get("enabled") is False]
    for url in stale:
        entry = _children.pop(url, None)
        proc = (entry or {}).get("proc")
        if proc:
            proc.terminate()
        sub = subs.get(url)
        if sub:
            gh(["event", "subscription", "delete", sub["id"]])
        log("stopped watching %s" % url)

    for url, meta in prs.items():
        with _lock:
            live = url in _children and _children[url].get("proc") and _children[url]["proc"].poll() is None
            current_sub = _children.get(url, {}).get("subscription")
            current_exp = _children.get(url, {}).get("expiresAt")
        if live and current_sub and not expires_soon(current_exp):
            continue
        sub = ensure_subscription(url, subs)
        if not sub:
            continue
        with _lock:
            _children[url] = {
                "proc": None,
                "subscription": sub["id"],
                "expiresAt": sub.get("expiresAt"),
                "exits": _children.get(url, {}).get("exits", 0),
            }
        watch = {
            "repo": meta.get("repo", ""),
            "number": meta.get("number"),
            "branch": meta.get("branch", ""),
            "auto_fix": meta.get("auto_fix", True),
        }
        threading.Thread(target=run_child, args=(url, sub["id"], watch), daemon=True).start()


def main() -> int:
    os.makedirs(EVENTS_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)

    def _term(signum, frame):  # noqa: ARG001
        _stop.set()

    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)

    log("watchd starting pid=%s" % os.getpid())
    reg_mtime = 0.0
    while not _stop.is_set():
        if os.path.exists(OFF_SENTINEL):
            # Off means off: children down, and the daemon stops. The control
            # script booted the launchd job too, so nothing restarts it.
            with _lock:
                for entry in _children.values():
                    proc = entry.get("proc")
                    if proc:
                        proc.terminate()
                _children.clear()
            log("off sentinel present, stopping")
            write_status(load_registry())
            return 0

        try:
            mtime = os.path.getmtime(REGISTRY) if os.path.exists(REGISTRY) else 0.0
            changed = mtime != reg_mtime
            reg = load_registry()
            # A subscription is only re-queried when the registry changed or a
            # listener died, never on a schedule of its own.
            reconcile(reg, force_subs=changed)
            if changed:
                reg_mtime = mtime
                log("registry loaded: %d pull request(s)" % len(reg.get("prs", {})))
            write_status(reg)
        except Exception as exc:  # noqa: BLE001 - a daemon that dies on a hiccup is worse than one that logs
            log("tick failed: %r" % (exc,))

        _stop.wait(TICK)

    with _lock:
        for entry in _children.values():
            proc = entry.get("proc")
            if proc:
                proc.terminate()
    log("watchd stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
