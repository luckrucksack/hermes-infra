#!/usr/bin/env python3
"""Probe any stdio MCP server: initialize + tools/list, with the server's own
stderr surfaced on failure.

Why this exists
---------------
When a stdio MCP server dies before the handshake, the *client* only reports
"Connection closed". This runs the SAME command with a working directory and an
environment you control, and prints the server's own error text -- which is what
actually names the cause (a bad .env picked up from cwd, wrong credentials, an
unreachable backend).

A/B the launch environment
--------------------------
Run it twice with different --cwd; if the outcome flips, the launch environment
is the variable, not the code:

    python3 mcp-stdio-probe.py --cwd /path/to/suspect -- npx -y pkg@1.0.0
    python3 mcp-stdio-probe.py --cwd /tmp            -- npx -y pkg@1.0.0

The subprocess env is filtered to the same baseline Hermes passes to stdio
servers (plus anything added with --env), so the reproduction is faithful.

Exit codes: 0 handshake + tools/list OK, 1 failure, 2 usage.
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time

SAFE_ENV_KEYS = ("PATH", "HOME", "USER", "LANG", "LC_ALL", "TERM", "SHELL", "TMPDIR")


def build_env(extra):
    env = {k: os.environ[k] for k in SAFE_ENV_KEYS if k in os.environ}
    env.update({k: v for k, v in (kv.split("=", 1) for kv in extra if "=" in kv)})
    return env


def main():
    argv = sys.argv[1:]
    if "--" in argv:
        i = argv.index("--")
        head, cmd = argv[:i], argv[i + 1:]
    else:
        head, cmd = argv, []

    ap = argparse.ArgumentParser(prog="mcp-stdio-probe.py")
    ap.add_argument("--cwd", help="working directory for the server (default: fresh temp dir)")
    ap.add_argument("--timeout", type=float, default=60.0, help="seconds to wait for each response")
    ap.add_argument("--env", action="append", default=[], metavar="K=V", help="extra env var (repeatable)")
    args = ap.parse_args(head)

    if not cmd:
        ap.error("no server command; usage: mcp-stdio-probe.py [--cwd DIR] -- npx -y pkg@1.0.0")

    cwd = args.cwd or tempfile.mkdtemp(prefix="mcp-probe-")
    env = build_env(args.env)

    errf = tempfile.NamedTemporaryFile("w+", prefix="mcp-probe-stderr-", suffix=".log", delete=False)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=errf, cwd=cwd, env=env, text=True, bufsize=1)
    lines = queue.Queue()

    def _read():
        for line in proc.stdout:
            lines.put(line)

    threading.Thread(target=_read, daemon=True).start()

    def send(payload):
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()

    def wait_for(msg_id, deadline):
        while time.time() < deadline:
            try:
                raw = lines.get(timeout=0.1)
            except queue.Empty:
                if proc.poll() is not None:
                    return None
                continue
            raw = raw.strip()
            if not raw:
                continue
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                print(f"mcp-stdio-probe: non-JSON line on stdout: {raw[:120]}", file=sys.stderr)
                continue
            if msg.get("id") == msg_id:
                return msg
        return None

    def stderr_tail(n=15):
        try:
            errf.flush()
            with open(errf.name) as fh:
                return [l.rstrip() for l in fh if l.strip()][-n:]
        except OSError:
            return []

    def fail(reason):
        print("FAIL  " + reason)
        print("      cwd: " + cwd)
        print("      cmd: " + " ".join(cmd))
        tail = stderr_tail()
        if tail:
            print("      --- server stderr (last lines) ---")
            for line in tail:
                print("      " + line)
        else:
            print("      (server produced no stderr -- it may have hung or been killed)")
        return 1

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                         "clientInfo": {"name": "mcp-stdio-probe", "version": "1.0"}}})
        init = wait_for(1, time.time() + args.timeout)
        if not init:
            return fail("no initialize response (server died or never spoke)")

        result = init.get("result") or {}
        send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        listing = wait_for(2, time.time() + args.timeout)
        if not listing:
            return fail("initialize OK but no tools/list response")

        tools = (listing.get("result") or {}).get("tools") or []
        info = result.get("serverInfo") or {}
        print(("OK    %s %s" % (info.get("name", "<unnamed>"), info.get("version", ""))).rstrip())
        print("      protocol: " + str(result.get("protocolVersion", "?")))
        print("      tools: %d" % len(tools))
        for tool in tools:
            print("        - " + str(tool.get("name", "?")))
        return 0
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        errf.close()


if __name__ == "__main__":
    sys.exit(main())
