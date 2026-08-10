# Hermes Property Survey — 2026-08-07 (high-level walk)

> **SUPERSEDED SNAPSHOT — verified 2026-08-09/10.** This doc is a point-in-time walk, not current state. Live truth: `~/.hermes/scripts/system-probe.sh` (or `~/.hermes/state-probe-latest.txt`). Status corrections since writing: item 1 zombie cron → replaced by inbox daily/weekly jobs; items 2+4 (backups, system Python) → already pruned; item 3 screenshot.py → deleted; item 6 drive scripts → upload_to_drive.py + upload_drivethru_to_drive.py were broken by the prune and retired to Trash 2026-08-09 (composio_drive.py is the keeper); item 5 stale-guard → Layer 1 (WatchPaths) now present in launchd as `com.hermes.webui-watchpaths`; item 9 git pack → gc run 2026-08-09.

Scope: high-level only. No deep dives. Findings + low-hanging fruit, ready to work on Hermex.

**EXECUTION STATUS (2026-08-07, WebUI session):**
- [x] 1. Zombie cron pinned to deepseek-v4-flash (job 3bd00e1c893a) — no longer skipped; verified executing
- [x] 2. Backups pruned — kept newest (pre-update-2026-08-06-054918.zip, 308M), removed 4 older zips → ~1.04G freed
- [x] 3. screenshot.py deleted — confirmed dead (segfaulted on first test Jul 22, zero references since)
- [x] 4. Stale-guard Layer 1 built — launchd WatchPaths job `com.hermes.webui-watchpaths` watching .git/HEAD + refs; fires watchdog within ~3s of ref change, verified silent-when-healthy
- [x] 5. git gc run — pack 519M → 425M
- [x] 6. System Python 3.14 pruned (2026-08-07) — removed all site-packages except pip/setuptools/wheel: 1.6G → 28M. Snapshot of all 179 packages saved to ~/.hermes/backups/system-python3.14-freeze-20260807.txt. Interpreter (3.14.0) + pip 25.2 verified working; all 6 services healthy
- [ ] 7. Drive-upload scripts consolidation (3 scripts, same Drive surface) — offered, not done
- [ ] 8. launchd label rename (com.hermes.* vs ai.hermes.*) — skipped (cosmetic, risks breaking wiring)
- [ ] 9. state.db / state-snapshots retention policy — noted (147M snapshot is single rollback point, fine for now)

## What's healthy (no action)
- All 6 services up: gateway (8642), webui (8787, label ai.hermes.webui), tencentdb (8420), camofox (9377), foundry (30000), searxng (8080)
- All 6 cron jobs registered; watchdogs (webui-stale, log-truncate, searxng-update, orphan-scan) healthy
- Names-only tool listing configured today (tools.tool_search.listing_max_tokens=1200, applies next session)
- Compression already at 0.3 / target 0.1 / protect 20 — the Aug 1 orphan note was already applied

## Janky / dead (2-5 min fixes)
1. **"Unfinished Projects Check-in" cron is erroring** — job 3bd00e1c893a has failed every run since Aug 2: model drift (deepseek-chat → v4-pro) and the job is unpinned; the runtime refuses to spend. It's a zombie — fires every 5 days, errors, repeats. Fix: pin model (or delete; the new orphan-scan cron overlaps its purpose).
2. **~1.3G of pre-update backups** — three zips (Jul 27, Aug 3, Aug 4) in ~/.hermes/backups. The Aug 4 one is a back-to-back update duplicate. Keep newest, prune older → frees ~1G.
3. **launchd label naming is split** — com.hermes.* (tencentdb, camofox, searxng, foundry) vs ai.hermes.* (gateway, webui). Cosmetic; confusing when scripting. Optionally rename webui/gateway labels for consistency.

## Needs a decision (bigger, still cheap)
4. **System Python 3.14 site-packages = 1.6G** — the Jul 26 audit deferred this ("experimental pip packages, needs careful review"). Still untouched. Hermes uses its own venv (561M), so this is likely mostly dead weight. Verify nothing else uses system python (uwsgi/markitdown?), then prune. Frees 1.4-1.6G.
5. **Stale-guard Layers 1+2 never built** — the Aug 6 analysis (workspace/webui-stale-guard-analysis-2026-08-06.md) recommended a launchd WatchPaths watchdog (Layer 1, seconds-wide stale window vs the current 10-min polling cron) + update-path restart hook (Layer 2). Analysis done, implementation pending. Low effort, closes a real footgun.

## Tidiness (whenever)
6. **Three Drive-upload scripts** — upload_to_drive.py, upload_drivethru_to_drive.py, composio_drive.py all touch the same Google Drive surface. Candidates for consolidation or at least a README.
7. **screenshot.py (Jul 22)** — predates the cua-driver/computer-use pipeline; deleted (confirmed dead — segfaulted on first test).
8. **state.db 162M + state-snapshots 147M** — session store growth; ~300M. Fine now, but a retention policy is the modern answer before it compounds.
9. **git pack 519M** in hermes-agent checkout (3.1G total incl. venv 561M) — gc --aggressive occasionally.

## Disk math
16Gi free of 108Gi. Pruning items 2+4 alone recovers ~2.5G (~15% headroom). Backups+bloat are the two biggest wins.

## Suggested order
1. Fix/kill the zombie cron (2 min, stops recurring errors)
2. Prune old backups (2 min, -1G)
3. Decide on system python bloat (verify → prune, -1.5G)
4. Build stale-guard Layer 1 (WatchPaths) — analysis exists
5. Tidy pass: drive scripts (consolidated 2026-08-09), screenshot.py (deleted), label names
