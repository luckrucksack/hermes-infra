# hermes-infra

Public home for this Hermes personal infrastructure: the config, scripts, and docs that keep the stack running. Part of the ongoing "state of the art, ahead of the curve" maintenance project (see the kanban board for the live backlog).

**Secrets never live here.** `.env`, `auth.json`, OAuth artifacts, and runtime state are gitignored and gitleaks-guarded. Copy `config/.env.template` → `~/.hermes/.env` on a fresh machine and fill in values.

## System map (verified 2026-11-02)

- **Hermes gateway** — launchd `ai.hermes.gateway`, port 8642 (Discord/Telegram/WebUI connectivity)
- **Hermes WebUI (Hermex)** — launchd `ai.hermes.webui`, port 8787; accessed from iPhone via Tailscale (<tailscale-ip>)
- **TencentDB memory gateway** — launchd `com.hermes.tencentdb-gateway`, port 8420 (Bearer auth, official OSS plugin, no MCP endpoint)
- **Camofox browser** — launchd `com.hermes.camofox`, port 9377 (stealth Firefox engine)
- **Foundry VTT** — launchd `com.hermes.foundryvtt`, port 30000 (ttrpg profile; creds in ttrpg env file)
- **SearXNG** — launchd `com.hermes.searxng`, port 8080 (self-hosted web search; ddgs fallback; trafilatura extraction)
- **LLM router** — launchd `com.hermes.llm-router`, port 8430 (TDAI extraction failover: groq → mistral-small-latest → gemini-3.5-flash → openrouter/free; any all-providers-failed drops a JSON event to `~/.hermes/events` for the watchdog)

Model stack: chat = deepseek-v4-flash-0731 via OpenRouter, fallbacks groq `gpt-oss-120b` → mistral `mistral-small-latest`. TDAI memory extraction rides the LLM router so large-message extraction never silently fails. Embeddings = OpenRouter nemotron (deliberately single-provider: a different model changes vector dims and corrupts the store; guarded by a health probe instead of a fallback chain). OCR = `mistral-ocr-latest` (curl) with local pymupdf fallback.

## Cron roster (default profile, verified 2026-11-01)

- **memory-dream weekly fallback** — every Sun 6am. Primary triggers are event-driven (reboot launchd + session-start check via `memory-dream` skill); this cron is a wide-spaced fallback only.
- **failure watchdog** — every 15m, monitor `event-watch.sh`. Gated: the tick is a free shell probe; an agent run (and Discord report) happens only when a failure event drops or the TDAI embedding health probe degrades.

Retired (removed from scheduler): inbox miner (2026-10-01), searxng updater, discord orphan scan, log truncate watchdog, Qwen re-check.

Note: the **WebUI stale watchdog** is *not* a cron — it runs as launchd `com.hermes.webui-watchpaths` (WatchPaths).

## Key paths

- `~/.hermes/config.yaml` — settings (mirrored sanitized in `config/config.yaml`); secrets only in `~/.hermes/.env`
- `~/.hermes/scripts/` — the operational scripts. **`scripts/` here holds SYMLINKS to that directory, not copies** (one real file, two paths — a copy-based mirror drifted repeatedly: `memory-store-tool.ts` and `memory-hygiene.py` had each been edited on opposite sides). Sync the live file, commit the symlink; never re-create a real copy.
- Never hardcode a credential in a script: `memory-hygiene.py` reads `DISCORD_BOT_TOKEN` from env or `~/.hermes/.env` at runtime, so the mirrored file stays gitleaks-clean.
- `~/.hermes/ARCHITECTURE.md` — canonical architecture doc (mirrored in `docs/`)
- `~/workspace/` — research/analysis artifacts
- Update procedure: backup config/.env first, then `hermes update --backup --yes`

## Reusable toolkits

- **Disability claims advocacy (US SSDI/SSI)** — [`skills/disability-claims/`](skills/disability-claims/), [`skills/disability-case-strategy/`](skills/disability-case-strategy/), plus supporting macOS skills (`scheduled-notifications`, `macos-calendar-automation`, `macos-activity-forensics`). Contains only public US law, SSA policy, and generalized procedures — no personal case data. See [`skills/disability-claims/INSTALL.md`](skills/disability-claims/INSTALL.md) to copy or symlink into your Hermes skills directory.

## Secrets policy

- `.env` → `config/.env.template` (placeholders only)
- Pre-commit hook runs `gitleaks protect --staged` — a secret can't land here
- ttrpg-profile material stays out of this repo (isolation policy)

## Publishing (the mirror)

The mirror is generated, never dumped by hand. From the repo root:

```bash
python3 mirror-to-infra.py --prune --dry-run   # review what would change
python3 mirror-to-infra.py --prune             # apply
git add -A && git commit && git push
```

No scheduler and no cron: the mirror is refreshed at the moment it is published,
because publishing is the only moment its staleness matters. A hand dump is what
produced the flattened `<profile>_<path>` files and the `<profile>_memories/`,
`<profile>_cron/`, `.pyc`, log and plugin-backup trees pruned on 2026-12-28; the
mirror never produces those, and `--prune` is the thing that removes them.

Hand-written surfaces the mirror does not generate are listed in `KEEP` and
`KEEP_PREFIX` inside `mirror-to-infra.py`. Add one there rather than to the tree,
or the next `--prune` deletes it.

## Maintenance log

- 2026-12-28 — the flattened dump from the hand-copy era is gone: 3,088 tracked
  paths pruned (888 stale index / 3,690 tree → 602). `mirror-to-infra.py` is now
  the only path into the repo, and `KEEP`/`KEEP_PREFIX` gained the hand-written
  surfaces a bare `--prune` would otherwise have deleted (`THIRD-PARTY-SKILLS.md`,
  `config/skills-register.json`, `config/recovery-excludes.txt`, and the `cron/`,
  `conduit/`, `tv/`, `patches/`, `plugins/`, `profiles/` directories). The repo
  has a remote again (`luckrucksack/hermes-infra`), so the 2026-12-20 note below
  saying it has none no longer holds.

- 2026-12-20 — mirror gap closed: `scripts/update-watch.sh`, `scripts/post-update-land.sh` and
  `bin/canary` were carrying the post-update landing fixes and were in no mirror. Added as
  symlinks, by the rule above. This repo has **no remote**, so it is the readable record, not the
  off-machine copy: content leaves the machine through the restic recovery baseline, whose
  excludes drop only the downloaded binaries in `~/.hermes/bin` (uv, uvx, bws, tirith) and leave
  `~/.hermes/scripts/` and the bespoke `~/.hermes/bin/` scripts in. `scripts/leak-scan` is a real
  file rather than a symlink: small, bespoke, and worth carrying whole.

- 2026-10-01 — inbox system retired (both crons removed, `inbox-collect.py` + state + mirror symlink deleted); log-truncate watchdog moved to weekly; cron roster corrected (WebUI stale watchdog is launchd, not cron)
- 2026-08-09 — repo created; pruning completed (backups, screenshot.py, system-Python bloat 1.6G→357M); inbox system + kanban board + weekly review live; zombie cron retired
