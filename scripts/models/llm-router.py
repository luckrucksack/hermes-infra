#!/usr/bin/env python3
"""llm-router — OpenAI-compatible fallback router for the TDAI memory gateway.

The TDAI gateway supports exactly one LLM endpoint (no native fallback).
This router fronts it: /v1/chat/completions is tried against each provider in
the chain, in order, until one returns 2xx. A provider with no API key in the
environment is skipped, so adding a key = adding capacity; nothing else moves.

Chain config (env):
  LLM_ROUTER_CHAIN="openrouter:openrouter/free,groq:openai/gpt-oss-120b,deepseek:deepseek-flash"
  LLM_ROUTER_PORT=8430
Each provider's key is read from <NAME>_API_KEY (GROQ_API_KEY, MISTRAL_API_KEY,
OPENROUTER_API_KEY, DEEPSEEK_API_KEY, ...). Inbound Authorization is ignored —
the router uses its own chain keys, so the gateway never needs to know who
actually answered.
Requests are shaped per provider (DeepSeek's thinking mode needs
`reasoning_content` echoed on assistant tool-call turns, which a non-thinking
primary never produces), so a fallback can serve a conversation the primary
started.
Transient provider failures (network errors or wall-clock stalls only -
never HTTP 4xx/5xx, which are conclusive) get ONE automatic retry per
request; the retry consumes only the remaining chain deadline, so the
total never exceeds it. Each attempt is wall-clock-capped at
min(remaining, LLM_ROUTER_TIMEOUT).


Stdlib only (ThreadingHTTPServer + urllib). Non-streaming completions only,
which matches the gateway's usage. Logs one line per attempt.
"""
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# macOS system Python trusts few roots; mistral.ai's chain fails to verify
# without a real CA bundle. Prefer certifi when importable (venv/tools
# pythons ship it; the router now runs on the venv python).
try:
    import certifi
    CERT_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CERT_CTX = None

PORT = int(os.environ.get("LLM_ROUTER_PORT", "8430"))
# 2026-12-28 (W21): nimble timeouts. llm-router.log shows real legs answer in
# 0.4-12s (one 28s outlier on a 41KB prompt); 15s per attempt and 45s for the
# whole chain keep the worst case under a minute. Was 115s/225s: a stalling free
# leg burned ~4 minutes before the chain gave up.
TIMEOUT = float(os.environ.get("LLM_ROUTER_TIMEOUT", "15"))    # per attempt
DEADLINE = float(os.environ.get("LLM_ROUTER_DEADLINE", "45"))  # whole chain,
                                                               # under the gateway's timeoutMs
RESERVE = float(os.environ.get("LLM_ROUTER_RESERVE", "5"))     # seconds held back
                                                               # per LATER provider, so a
                                                               # stalling primary cannot
                                                               # starve the fallbacks
EVENT_DIR = os.environ.get("EVENT_DIR", os.path.expanduser("~/.hermes/events"))

BASES = {
    "groq": "https://api.groq.com/openai/v1",
    "mistral": "https://api.mistral.ai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "nous": "https://inference-api.nousresearch.com/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
}

# Gemini deny-list (2026-11-02): gemini-3.8-flash was ~30s for a 10-token
# request on the free AQ key — banned; other Gemini models remain allowed.
# Dormant while gemini has no chain entry (removed 2026-11-03).
BANNED_GEMINI_MODELS = {"gemini-3.8-flash"}


def parse_chain(raw: str):
    """'groq:a,b:y' -> [('groq','a'), ('b','y')]; entries without keys are skipped."""
    chain = []
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        prov, _, model = entry.partition(":")
        prov = prov.strip().lower()
        model = (model or "").strip()
        key = os.environ.get(f"{prov.upper()}_API_KEY", "").strip()
        if not key and prov == "nous":
            # Nous token lives in auth.json's credential pool, not the environment.
            try:
                import json as _json
                _auth = _json.load(open(os.path.expanduser("~/.hermes/auth.json")))
                key = _auth.get("providers", {}).get("nous", {}).get("access_token", "")
            except Exception:
                key = ""
        if not key:
            continue  # no key -> provider not available
        if prov == "gemini" and model in BANNED_GEMINI_MODELS:
            print(f"[router] gemini model '{model}' is banned "
                  f"(slow on this key: ~30s/request) — skipping", flush=True)
            continue
        base = BASES.get(prov)
        if not base:
            print(f"[router] unknown provider '{prov}' in chain — skipping", flush=True)
            continue
        chain.append((prov, model or "", base, key))
    return chain


CHAIN = parse_chain(os.environ.get(
    "LLM_ROUTER_CHAIN",
    "openrouter:openrouter/free",
))


if len(CHAIN) < 2:
    print("[router] WARNING single-provider chain — any stall on it is a total "
          "outage; add a fallback to LLM_ROUTER_CHAIN", flush=True)


def chain_for(payload):
    """Per-request leg order. A request that names a model present in the chain
    gets that leg FIRST with the rest behind it: the memory gateway pins
    deepseek/deepseek-v4.1-flash-1214, the one cheap paid leg, so extraction never
    waits on a free leg. Every other caller gets the free-first chain order."""
    want = str(payload.get("model") or "").strip()
    pinned = [e for e in CHAIN if e[1] == want] if want else []
    if not pinned:
        return CHAIN
    return pinned + [e for e in CHAIN if e[1] != want]


def _shape_for_provider(prov, body):
    """Provider-specific request shaping, applied per attempt on a copy.

    DeepSeek's thinking mode REQUIRES a `reasoning_content` key on every
    assistant message that carries tool_calls; without it the API 400s with
    "The `reasoning_content` in the thinking mode must be passed back to the
    API" (verified 2026-11-10, both deepseek-flash and the pro-tier DeepSeek model). A
    conversation whose tool-call turns were produced by the primary
    (openrouter) never carries that key, so the deepseek fallback could not
    serve ANY tool-using request - i.e. it was dead exactly when the chain
    needed it. The API accepts an empty string (verified).
    """
    if prov != "deepseek":
        return body
    msgs = body.get("messages")
    if isinstance(msgs, list):
        shaped = []
        for m in msgs:
            if (isinstance(m, dict) and m.get("role") == "assistant"
                    and "tool_calls" in m and not m.get("reasoning_content")):
                m = dict(m, reasoning_content="")
            shaped.append(m)
        body["messages"] = shaped
    return body


def attempt(prov, model, base, key, payload, timeout=TIMEOUT):
    """One upstream call. Returns (status, data, ms, detail). data is None on
    failure; detail is a short suffix (HTTP body snippet or exception name).
    No logging here — the caller logs exactly one line per outcome."""
    body = dict(payload)
    if model:
        body["model"] = model
    body = _shape_for_provider(prov, body)
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            # Groq sits behind a Cloudflare WAF that 403s (1010) Python's
            # default UA — a curl UA passes.
            "User-Agent": "curl/8.4.0",
        },
        method="POST",
    )
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CERT_CTX) as r:
            data = r.read()
            return r.status, data, int((time.monotonic() - t0) * 1000), ""
    except urllib.error.HTTPError as e:
        snippet = e.read(200).decode(errors="replace").replace("\n", " ")
        return e.code, None, int((time.monotonic() - t0) * 1000), snippet[:120]
    except Exception as e:  # connection errors, idle timeouts
        return 0, None, int((time.monotonic() - t0) * 1000), type(e).__name__


def attempt_budgeted(prov, model, base, key, payload, remaining):
    """attempt() with a TRUE wall-clock cap. urlopen's timeout is per socket op
    (idle), not total elapsed, so a slow-but-alive upstream can overrun the
    chain deadline and deliver to a client that already hung up — the deadline
    loop alone cannot interrupt an in-flight call. Run the call in a daemon
    thread and join with the remaining budget; an overrun is a hard failure
    (the thread is abandoned and dies with its socket)."""
    result = {}

    def run():
        result["out"] = attempt(prov, model, base, key, payload,
                                timeout=min(TIMEOUT, remaining))

    t = threading.Thread(target=run, daemon=True)
    t0 = time.monotonic()
    t.start()
    t.join(min(remaining, TIMEOUT))
    if t.is_alive():
        ms = int((time.monotonic() - t0) * 1000)
        print(f"[router] FAIL    {prov} wallclock-timeout {ms}ms", flush=True)
        return 0, None, "wallclock-timeout"
    status, data, ms, detail = result["out"]
    if data is not None:
        print(f"[router] OK      {prov} {status} {ms}ms", flush=True)
    else:
        print(f"[router] FAIL    {prov} {status or 'ERR'} {ms}ms {detail}".rstrip(), flush=True)
    return status, data, detail


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence default per-request noise
        pass

    def _reply(self, status, body):
        """Send a response. A client that hung up mid-chain (the TDAI gateway
        has its own timeout) must not produce a traceback — one line instead."""
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            print("[router] client-disconnected", file=sys.stderr, flush=True)

    def _health(self):
        body = json.dumps({"chain": [(p, m) for p, m, _, _ in CHAIN]}).encode()
        self._reply(200, body)

    def do_GET(self):
        if self.path == "/health":
            self._health()
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path not in ("/v1/chat/completions", "/chat/completions"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            print(f"[router] REQ {length} bytes", flush=True)
            payload = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self.send_error(400, "bad json")
            return
        deadline = time.monotonic() + DEADLINE
        chain = chain_for(payload)
        failures = []
        for idx, (prov, model, base, key) in enumerate(chain):
            # Hold RESERVE seconds back for every provider after this one, so
            # a primary that stalls both attempts cannot consume the whole
            # chain deadline and leave the fallbacks unreachable.
            reserve = RESERVE * (len(chain) - idx - 1)
            remaining = deadline - time.monotonic() - reserve
            if remaining < 1:
                failures.append((prov, "deadline-exceeded", ""))
                break
            status, data, detail = attempt_budgeted(prov, model, base, key,
                                                    payload,
                                                    min(remaining, TIMEOUT))
            if data is not None:
                self._reply(status, data)
                return
            failures.append((prov, status, detail))
            # Transient failure (network error or stall): one retry with
            # the remaining budget MINUS the reserve for later providers.
            # HTTP 4xx/5xx return fast and are conclusive (413/429
            # rate/context limits) - not retried.
            if status == 0:
                remaining = deadline - time.monotonic() - reserve
                if remaining >= 5:
                    print(f"[router] RETRY   {prov} after {status}", flush=True)
                    status, data, detail = attempt_budgeted(
                        prov, model, base, key, payload,
                        min(remaining, TIMEOUT))
                    if data is not None:
                        self._reply(status, data)
                        return
                    failures.append((prov, status, detail))
        # every provider failed — drop a durable event so the watchdog agent
        # (and any live session) picks it up instead of letting it pass silent
        try:
            os.makedirs(EVENT_DIR, exist_ok=True)
            ev = {"ts": int(time.time()), "job": "llm-router",
                  "type": "all-providers-failed", "failures": failures}
            with open(f"{EVENT_DIR}/{ev['ts']}-llm-router.json", "w") as f:
                json.dump(ev, f)
            print(f"[router] EVENT all-providers-failed -> {EVENT_DIR}", flush=True)
        except OSError as e:
            print(f"[router] event write failed: {e}", flush=True)
        err = json.dumps({"error": {"message": "all LLM providers failed", "type": "router"}}).encode()
        self._reply(502, err)


if __name__ == "__main__":
    print(f"[router] chain: {[(p, m) for p, m, _, _ in CHAIN]} port={PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
