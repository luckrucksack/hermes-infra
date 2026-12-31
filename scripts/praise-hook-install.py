#!/usr/bin/env python3
"""praise-hook-install — register the praise-inject pre_llm_call hook in every profile
that opts into shell hooks (hooks_auto_accept: true), plus its consent entry.

Idempotent: safe to re-run on either machine. Profiles with hooks_auto_accept false
(ttrpg on the Mac, machinery on hermina) are left alone and listed as skipped.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
ROOT = HOME / ".hermes"
HOOK_CMD = str(ROOT / "agent-hooks" / "praise-inject.sh")
EVENT = "pre_llm_call"
TIMEOUT = 3


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _mtime_iso(path: str) -> str:
    return datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _targets():
    """(label, home_dir) for the main home and every profile home."""
    out = [("default", ROOT)]
    pdir = ROOT / "profiles"
    if pdir.is_dir():
        for p in sorted(pdir.iterdir()):
            if (p / "config.yaml").is_file():
                out.append((p.name, p))
    return out


def _auto_accept(cfg_text: str) -> bool:
    return re.search(r"^hooks_auto_accept:\s*true\s*$", cfg_text, re.M) is not None


def ensure_hook(cfg_path: Path) -> str:
    text = cfg_path.read_text(encoding="utf-8")
    if re.search(r"^\s+-\s+command:\s*" + re.escape(HOOK_CMD) + r"\s*$", text, re.M):
        return "present"
    block = f"  {EVENT}:\n    - command: {HOOK_CMD}\n      timeout: {TIMEOUT}\n"
    m = re.search(r"^hooks:\s*$", text, re.M)
    if m:
        idx = m.end()
        if idx < len(text) and text[idx] == "\n":
            idx += 1
        new = text[:idx] + block + text[idx:]
    else:
        if not text.endswith("\n"):
            text += "\n"
        new = text + "\nhooks:\n" + block
    cfg_path.write_text(new, encoding="utf-8")
    return "added"


def ensure_allowlist(allow_path: Path) -> str:
    data = {"approvals": []}
    if allow_path.is_file():
        try:
            data = json.loads(allow_path.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError):
            return "unreadable, left alone"
    approvals = data.get("approvals")
    if not isinstance(approvals, list):
        approvals = []
    for e in approvals:
        if isinstance(e, dict) and e.get("event") == EVENT and e.get("command") == HOOK_CMD:
            if e.get("script_mtime_at_approval") == _mtime_iso(HOOK_CMD):
                return "present"
            e["script_mtime_at_approval"] = _mtime_iso(HOOK_CMD)
            data["approvals"] = approvals
            allow_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            return "mtime refreshed"
    approvals.append({
        "approved_at": _utc_now_iso(),
        "command": HOOK_CMD,
        "event": EVENT,
        "script_mtime_at_approval": _mtime_iso(HOOK_CMD),
    })
    data["approvals"] = approvals
    allow_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return "added"


def main() -> int:
    if not Path(HOOK_CMD).is_file() or not os.access(HOOK_CMD, os.X_OK):
        print(f"install: hook script missing or not executable: {HOOK_CMD}", file=sys.stderr)
        return 2
    yaml = None
    try:
        import yaml  # type: ignore
    except ImportError:
        pass
    for label, home in _targets():
        cfg = home / "config.yaml"
        text = cfg.read_text(encoding="utf-8")
        if not _auto_accept(text):
            print(f"{label}: skipped (hooks_auto_accept is not true)")
            continue
        before = text
        state = ensure_hook(cfg)
        if state == "added" and yaml is not None:
            try:
                parsed = yaml.safe_load(cfg.read_text(encoding="utf-8"))
                hook_list = ((parsed or {}).get("hooks") or {}).get(EVENT) or []
                if not any(isinstance(h, dict) and h.get("command") == HOOK_CMD for h in hook_list):
                    cfg.write_text(before, encoding="utf-8")
                    print(f"{label}: YAML check failed to show the hook, reverted", file=sys.stderr)
                    return 2
            except Exception as exc:  # noqa: BLE001
                cfg.write_text(before, encoding="utf-8")
                print(f"{label}: YAML invalid after edit ({exc}), reverted", file=sys.stderr)
                return 2
        allow = ensure_allowlist(home / "shell-hooks-allowlist.json")
        print(f"{label}: hook {state}, consent {allow}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
