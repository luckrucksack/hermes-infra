"""memory-dream-guard — memory health at session start, real in-band trigger.

memory-dream's triggers were documented as three layers, but only the weekly
cron was actually wired. The boot launchd job writes
``~/.hermes/memory-dream/due.flag`` and nothing read it, so the "any later
session picks it up" path never fired. On 2026-11-10 the guard reported
``due:interval,memory-full`` with the last pass 9 days old and MEMORY.md at
99% of budget — a silent stall.

This plugin closes that gap. On the FIRST turn of each session it computes the
same signals the guard script uses and injects one line into the user message:

  * due   -> an explicit instruction to run the memory-dream skill;
  * ok    -> a compact status line, so staleness is visible every session
             instead of being discovered by accident.

Cost: one bounded file read plus one indexed state.db lookup per session, no
LLM, no subprocess. Fail-open: any error returns None and the turn proceeds
untouched. Skipped for cron and subagent sessions, which should not be told to
run a consolidation pass.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path

__version__ = "1.0.0"

logger = logging.getLogger(__name__)

BUDGET_CHARS = int(os.environ.get("MEMORY_DREAM_BUDGET_CHARS", "3000"))
TRIGGER_CHARS = int(os.environ.get("MEMORY_DREAM_TRIGGER_CHARS", "2700"))
# Mirrors should-dream.sh's weekly floor (168h): memory-full is the real
# trigger, and a daily cadence produced no-op passes on a healthy store.
INTERVAL_HOURS = int(os.environ.get("MEMORY_DREAM_INTERVAL_HOURS", "168"))

_DREAM_DIR = Path(
    os.environ.get("MEMORY_DREAM_STATE_DIR", str(Path.home() / ".hermes" / "memory-dream"))
)
_STATE = _DREAM_DIR / "state.json"
_FLAG = _DREAM_DIR / "due.flag"
_STATE_DB = Path.home() / ".hermes" / "state.db"

_MAX_SESSIONS = 512
_seen: dict[str, float] = {}
_lock = threading.Lock()


def _first_turn_for(session_id: str) -> bool:
    """True exactly once per session id; bounded so a long-lived gateway
    process cannot grow the set without limit."""
    with _lock:
        if session_id in _seen:
            return False
        _seen[session_id] = time.time()
        while len(_seen) > _MAX_SESSIONS:
            _seen.pop(next(iter(_seen)))
        return True


def _profile_for(session_id: str) -> str:
    try:
        con = sqlite3.connect(f"file:{_STATE_DB}?mode=ro", uri=True, timeout=1.0)
        try:
            row = con.execute(
                "SELECT profile_name FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
        finally:
            con.close()
        return (row[0] or "default") if row else "default"
    except Exception:
        return "default"


def _memory_path(profile: str) -> Path:
    if profile and profile != "default":
        return Path.home() / ".hermes" / "profiles" / profile / "memories" / "MEMORY.md"
    return Path.home() / ".hermes" / "memories" / "MEMORY.md"


def _last_pass_age_days(profile: str) -> int | None:
    """Age of the last consolidation pass. The state file is global (the boot
    job and the weekly cron both write it), so it only describes the default
    store; profile stores report no record rather than a wrong number."""
    if profile != "default" or not _STATE.exists():
        return None
    try:
        last = int(json.loads(_STATE.read_text(encoding="utf-8")).get("last_consolidated_at") or 0)
    except Exception:
        return None
    if last <= 0:
        return None
    return max(0, int((time.time() - last) // 86400))


def _health_line(profile: str) -> str | None:
    path = _memory_path(profile)
    try:
        size = len(path.read_text(encoding="utf-8"))
    except OSError:
        return None

    age = _last_pass_age_days(profile)
    flagged = profile == "default" and _FLAG.exists()
    over_budget = size > TRIGGER_CHARS
    # age is in DAYS, INTERVAL_HOURS in hours — convert before comparing.
    stale = age is not None and age * 24 >= INTERVAL_HOURS

    pct = round(size * 100 / BUDGET_CHARS)
    bits = [f"{size}/{BUDGET_CHARS} chars ({pct}%)"]
    bits.append(f"last consolidation {age}d ago" if age is not None else "no consolidation record")

    reasons = []
    if over_budget:
        reasons.append("over 90% budget")
    if flagged:
        reasons.append("due flag set")
    if stale:
        reasons.append(f"{age}d since last pass")

    if reasons:
        return (
            f"MEMORY HEALTH: {' · '.join(bits)} · DUE ({', '.join(reasons)}). "
            "Run the memory-dream skill before substantive work: one batch, "
            "diff reported after."
        )
    return f"MEMORY HEALTH: {' · '.join(bits)} · ok."


def _pre_llm_call(session_id: str | None = None, is_first_turn: bool = False,
                  platform: str = "", parent_session_id: str = "", **_: object):
    try:
        if not session_id:
            return None
        if platform == "cron" or parent_session_id:
            return None  # cron runs and subagents are not the audience
        if not _first_turn_for(session_id):
            return None
        line = _health_line(_profile_for(session_id))
        return {"context": line} if line else None
    except Exception:  # fail-open: a guard must never break a turn
        logger.debug("memory-dream-guard: health line failed", exc_info=True)
        return None


def register(ctx) -> None:
    ctx.register_hook("pre_llm_call", _pre_llm_call)
    logger.info("memory-dream-guard v%s armed (pre_llm_call)", __version__)


__all__ = ["register", "__version__"]
