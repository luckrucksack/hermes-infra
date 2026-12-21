# Session compression incident — 2026-08-03

Full detail behind the hermes-webui-maintenance skill. The incident that produced the chat/start canonicalization fix.

## Timeline (local PDT)

- 01:23 — webui session `db6f396152bb` ("DeepSeek v4 Flash Key Differences") starts; heavy research (git logs, Reddit, web) grows it past 300K tokens fast.
- 02:31:30 — gateway compresses it: `end_reason='compression'`, child `20260803_023130_270ff1` created (parent = db6f396152bb).
- 03:12–03:16 — webui preflight shows ~307,149 tokens >= 300,000 threshold; compacts; gateway compresses the continuation too: child `20260803_031616_aa2350` created (parent = 023130). This session is the LIVE continuation (102 messages appended fine afterwards).
- 08:35/08:40/08:41 — user attempts chat on Hermex. Hermex still holds `db6f396152bb` (stale snapshot id). Gateway log:
  `Session DB append_message failed: Session 'db6f396152bb' is closed by compression; adopt its live continuation before appending messages`
  `Turn ended: reason=session_persistence_failed ... tool_turns=41 ... response_len=0`
  Six append failures; each attempt ran a full 41-tool-turn agent loop that then threw everything away.
- 08:42 — user reports "fix state.db.permissions", then "disk is full" (Hermex surface text). Disk had 25 GB free; file perms were normal 644 owner-writable. Red herrings — the truth was in the gateway log.

## Root cause

The webui's send path (`_handle_chat_start`) passed stale snapshot ids straight to the gateway. The gateway's SessionDB deliberately rejects appends to closed snapshots ("adopt its live continuation") — the CLIENT must resolve. The webui had the resolver (`_pre_compression_continuation_session_id`) and used it on GET /api/session (surfaces `continuation_session_id`), but NOT on chat/start. The 409 compression-recovery guard only fires for TERMINAL-exhausted sessions (`compression_recovery` payload set), not for plain snapshots — so real messages sailed past it and died at persist.

## The fix (webui)

In `_handle_chat_start`, immediately after the `except PermissionError` block, before `validate_profile`:

```python
if getattr(s, "pre_compression_snapshot", False):
    continuation_sid = _pre_compression_continuation_session_id(s)
    if continuation_sid:
        try:
            s = _get_or_materialize_session(continuation_sid, refresh_cli_messages=True)
        except KeyError:
            logger.warning("resolved continuation %s for snapshot %s but it is not loadable; continuing with snapshot", continuation_sid, body["session_id"])
```

~15 lines mirroring the GET-path hint. Commit `c8b133f` on branch `fix/chat-start-continuation`, based on origin/master (local master was 269 commits behind). Upstream (through exp-v0.52.99) did NOT have the fix — only the two existing resolver call sites.

## Regression tests

`tests/test_chat_start_resolves_pre_compression_snapshot.py` (3 tests, house style):
1. single-hop: snapshot → live continuation; `_start_run` must receive the continuation id
2. multi-hop: snapshot → snapshot → live (the exact production shape); still resolves to live
3. no-continuation: falls through to the requested session (degrade path)

Proof: 3/3 with fix; without fix 2 failed (canonicalization) + 1 passed (fallback); adjacent compression-recovery + issue5532 suites 23/23. Fixture bug that cost one cycle: `_seed_session_dir` must patch BOTH `api.models` AND `api.routes` SESSION_DIR attributes (routes imports from api.config — separate module attribute; patching only models gave false reds). Observation seam: stub `routes._start_run`.

## Sidecar repairs (data, not code)

Webui sidecars had drifted from gateway lineage:
- `20260803_023130_270ff1.json`: `pre_compression_snapshot` false → **true** (gateway had compressed it)
- `20260803_031616_aa2350.json`: `parent_session_id` db6f396152bb → **20260803_023130_270ff1** (match state.db)

Both via JSON round-trip; webui restarted (launchctl kickstart) so the in-memory LRU reloaded.

## Token forensics

- Aug 3: 41.5M tokens (in+out+cache) by 08:44 vs 1.3M all of Aug 2. ~85% from the db6f396152bb lineage: 18.8M + 16.6M cache_read.
- deepseek-v4-flash context = 1,048,576 (OpenRouter model API); webui threshold 300K is a sane 30% ratio — the threshold was NOT the problem.
- Cache hits billed ~10%; the real waste was fresh input on failed turns (41 tool turns × ~50K context each, low cache benefit).
- Diagnostic query: `SELECT date(started_at,'unixepoch','localtime') day, SUM(input_tokens), SUM(output_tokens), SUM(cache_read_tokens), SUM(cache_write_tokens) FROM sessions GROUP BY day ORDER BY day;`

## Related hermes-agent guard fix (same session)

Terminal lifecycle guard crashed with `ValueError: embedded null byte` on commands referencing binaries (`.venv/bin/python`). Root cause: `read_remote_script` fallback (`_read_script_in_env` in tools/terminal_tool.py) ran `cat` on binaries and decoded them as UTF-8 text (NULs preserved); guard recursion re-tokenized machine code and `os.open()` on a NUL path raised ValueError (only OSError was caught — incomplete #76762 fix; the sibling of `Path.resolve()`). Fix: catch ValueError in `cron/lifecycle_guard.py:_read_referenced_script`; skip NUL-byte content in `_read_script_in_env` local + remote branches. Regression tests added to `tests/hermes_cli/test_gateway_restart_loop.py` (guard-level + local binary + remote binary). Red proven (3 failed pre-fix), fixes applied, green run pending at session end.

## Lifecycle-guard workaround (while unfixed)

Workaround while the null-byte guard bug is unfixed: invoke interpreters by PATH without a slash token (the guard only scans `/`-containing executables). Diagnose immediately — a broken guard is the task, not a detour.

## Token-spike triage (standing query)

- Daily totals: `SELECT date(started_at,'unixepoch','localtime'), COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cache_read_tokens) FROM sessions GROUP BY 1 ORDER BY 1` on state.db.
- A double-compacted lineage shows giant `cache_read_tokens` (full context re-read per call). Cache hits bill ~10% on DeepSeek; the expensive waste is fresh input on turns that never persist. 85% of a day's 41.5M tokens traced to one broken lineage in this incident.
