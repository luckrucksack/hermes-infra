#!/usr/bin/env python3
"""Probe a stdio MCP server and print its REAL tool surface.

Why: config validity, an installed package, and a tidy README can all be true
while the server registers zero tools (bad credential, missing backend, or the
process exiting outright). This probe exercises the actual JSON-RPC handshake
so you get a fact instead of an assumption.

Usage:
    python3 mcp-stdio-probe.py <command> [args...]
    python3 mcp-stdio-probe.py --env KEY=VAL --env OTHER=VAL --timeout 30 -- npx -y pkg@1.5.2

Exit: 0 = handshake OK (tools listed, possibly zero), 1 = handshake failed,
      2 = usage error / timeout.
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time

PROTOCOL_VERSION = "2024-11-05"


def _reader(stream, q):
    try:
        for line in iter(stream.readline, ""):
            q.put(line)
    except Exception as exc:  # pragma: no cover
        q.put(f"__READER_ERROR__ {exc}")
    finally:
        q.put(None)


def _send(proc, payload):
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()


def _await_id(q, want_id, deadline):
    """Return the JSON-RPC response with matching id, skipping banners/notifications."""
    while time.time() < deadline:
        remaining = max(0.1, deadline - time.time())
        try:
            line = q.get(timeout=remaining)
        except queue.Empty:
            return None
        if line is None:
            return None
        line = line.strip()
        if not line:
            continue
        if line.startswith("__READER_ERROR__"):
            print(f"[probe] reader: {line}", file=sys.stderr)
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(f"[probe] non-JSON line ignored: {line[:200]}", file=sys.stderr)
            continue
        if isinstance(msg, dict) and msg.get("id") == want_id:
            return msg
    return None


def _dump_stderr(lines):
    if lines:
        print("[probe] server stderr (last 20 lines):", file=sys.stderr)
        for line in lines[-20:]:
            print(f"    {line}", file=sys.stderr)


def main(argv):
    env_extra = {}
    timeout = 30.0
    args = argv[1:]
    while args and args[0].startswith("--"):
        if args[0] == "--env":
            k, _, v = args[1].partition("=")
            env_extra[k] = v
            args = args[2:]
        elif args[0] == "--timeout":
            timeout = float(args[1])
            args = args[2:]
        elif args[0] == "--":
            args = args[1:]
            break
        else:
            print(f"[probe] unknown flag {args[0]}", file=sys.stderr)
            return 2
    if not args:
        print(__doc__)
        return 2

    env = dict(os.environ)
    env.update(env_extra)

    print(f"[probe] launching: {' '.join(args)}", file=sys.stderr)
    proc = subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=env,
    )
    q = queue.Queue()
    threading.Thread(target=_reader, args=(proc.stdout, q), daemon=True).start()
    err_lines = []

    def _err_reader():
        for line in iter(proc.stderr.readline, ""):
            err_lines.append(line.rstrip())

    threading.Thread(target=_err_reader, daemon=True).start()

    deadline = time.time() + timeout
    try:
        _send(proc, {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "hermes-mcp-probe", "version": "1.0"},
            },
        })
        init = _await_id(q, 1, deadline)
        if init is None:
            print("[probe] FAIL: no initialize response before timeout", file=sys.stderr)
            _dump_stderr(err_lines)
            return 1
        if "error" in init:
            print(f"[probe] FAIL: initialize error: {json.dumps(init['error'])}", file=sys.stderr)
            _dump_stderr(err_lines)
            return 1
        info = init.get("result", {}).get("serverInfo", {})
        print(f"[probe] server: {info.get('name')} {info.get('version')}")

        _send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        _send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        listed = _await_id(q, 2, deadline)
        if listed is None or "result" not in listed:
            print("[probe] FAIL: no tools/list result", file=sys.stderr)
            _dump_stderr(err_lines)
            return 1

        tools = listed["result"].get("tools", [])
        print(f"[probe] OK: {len(tools)} tools\n")
        for tool in sorted(tools, key=lambda t: t.get("name", "")):
            schema = tool.get("inputSchema") or {}
            print(f"- {tool.get('name')}")
            print(f"    required: {schema.get('required') or []}")
            print(f"    params:   {list((schema.get('properties') or {}).keys())}")
            desc = (tool.get("description") or "").strip().replace("\n", " ")
            if desc:
                print(f"    desc:     {desc[:200]}")
        print("\n[probe] JSON dump follows — diff this against the docs:")
        print(json.dumps(tools, indent=2))
        return 0
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        if proc.returncode not in (0, None):
            print(f"[probe] server exit code: {proc.returncode}", file=sys.stderr)
            _dump_stderr(err_lines)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
