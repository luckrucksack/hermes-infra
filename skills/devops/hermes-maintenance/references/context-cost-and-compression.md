# Context cost & compression on this install

Measured 2026-11-10 against the live session DB and the running dashboard; the ledger with
sources and the research pass behind these numbers is `~/.hermes/research/context-compression-2026.md`.
Use this before proposing any compression change — every number here came from a query, not a guess.

## Cost forensics: the ledger is an ESTIMATE, not an invoice

`session_model_usage.estimated_cost_usd` is computed at LIST PRICE from the token columns.
`actual_cost_usd` is `0.0` in every row — nothing in the DB reconciles against a provider bill.

- **A session's whole cumulative cost is booked on the day of its LAST call.** The usage row is
  per-session and overwritten as the session grows, so `date(last_seen,'unixepoch','localtime')` is
  the only honest day key — and a multi-day session dumps all its spend on its final day. Per-day
  totals therefore do NOT match a provider invoice, and long sessions shift spend forward.
- Query it with the day key computed, never with a raw epoch:

```sql
SELECT date(last_seen,'unixepoch','localtime') AS day,
       SUM(estimated_cost_usd) AS usd, SUM(total_tokens) AS tok
FROM session_model_usage GROUP BY day ORDER BY day DESC;
```

Report these as estimates and say which day a big session landed on before anyone compares
weeks; a "cheaper" week can be an artifact of a session that ended late.

## Cache accounting: nothing to tune, so stop tuning it

- `cache_write_tokens` is **0 in every row**: DeepSeek's prefix cache is automatic through
  OpenRouter, with no explicit cache-creation call and no write charge. There is no knob here and
  no cache-write spend to reduce.
- Cache hit rate runs **94.7–96.3%**, and fresh input is only **~5.9k tokens per call**. The
  cached prefix being re-read is the majority of the bill.

Rule: do not chase cache-miss fixes on this stack. The only lever that matters is **less context**
— shrink what is sent, not how well it is cached.

## The two compression knobs that actually move the bill

- **`compression.proactive_prune_tokens`** — was `0` (disabled), now `48000`. Above that token
  count the compressor prunes stale tool results **deterministically, with no LLM pass**, so it
  costs nothing to run. Tool results were **85.5% of stored context**, which makes this the bigger
  of the two levers.
- **`compression.threshold`** — was `0.3`, now `0.15`. It is a FRACTION of the model window:
  0.3 × 1,048,576 = a 314,573-token ceiling, 0.15 = 157,286. Lowering it compacts far earlier,
  while the transcript is still small enough that the summary is cheap.

Evidence: arXiv 2508.21433 — observation masking halves cost versus the raw agent and matches LLM
summarization quality; the ledger above records the local measurements.

**Verify both are live, not just written.** The config file proves intent; a restart is what makes
it runtime. The compression telemetry line in `~/.hermes/logs/agent.log` carries
`"effective_threshold": <tokens>` — 157286 after the change versus 314572 before — and the
preflight line prints `~N tokens >= 157,286 threshold`. A process whose start time PREDATES the
config mtime still holds the old values: say so plainly instead of reporting success.

```bash
ps -axo pid,lstart,command | grep -i dashboard | grep -v grep   # start time vs config mtime
stat -f "%Sm %N" ~/.hermes/config.yaml
grep -hiE "Preflight compression|effective_threshold" ~/.hermes/logs/agent.log | tail -3
```

## Compression passes are cheap — do not add a summarizer model

Compression runs cost roughly **$0.035 over 30 days** on this stack. A separate/cheaper summarizer
model would save cents at the price of a second provider path, a second failure mode, and a
quality regression in the summary that every later turn pays for. Leave auxiliary compression on
the main model; spend the effort on context volume instead.

## A failing summarizer degrades silently to deterministic_fallback

Compression can be enabled, configured and firing while producing NO summary at all. When the
summarizer call fails, Hermes falls back to `deterministic_fallback`: it drops the old turns and
keeps a tail. The transcript shrinks, so every check that counts tokens looks healthy, but the
model lost the context the summary was supposed to hand back. The session then re-derives that
context turn after turn, which reads as the bot acting stupid and getting more expensive at the
same time.

Symptom in `~/.hermes/logs/agent.log`, one line per attempt:

    {"failure_class":"summary_generation_failed","fallback_used":true,
     "method":"deterministic_fallback","messages_before":60,"messages_after":15,
     "tokens_before":60156,"tokens_after":24356,"aux_provider":"nous"}

`method` is the field that matters. `deterministic_fallback` or `aux_fallback_main` means the
summary never happened; a healthy pass names a real summarizer model and carries no
`failure_class`. Diagnose in two steps: `grep summary_generation_failed ~/.hermes/logs/agent.log`,
then read `aux_provider` on that line and probe that provider directly.

**Root cause measured 2026-12-21: `extra_body.provider.order` on a `nous`-primary aux slot.**
`provider.order` (DeepInfra/CoreWeave/InferenceNet) is an OpenRouter routing idiom; the Nous
inference API rejects it with HTTP 400, so every summarizer call died. Proven by POSTing the same
body to the aux endpoint with and without the parameter: 400 with it, 200 without.

The rule: `extra_body.provider.order` belongs only on a slot whose primary provider is
`openrouter`. Everywhere else it is at best ignored and at worst a hard 400. Check every
`auxiliary.*` slot and every profile's `config.yaml`, because a cloned profile carries the same
bad block. `fleet-check --only rail` does NOT catch this — it validates provider/model, not
`extra_body`.

## Trimming the always-on payload (skills & tools)

The always-on overhead — system prompt + tool schemas + skills index — is charged on EVERY turn, and it grows silently when a profile is cloned or a bot is given a job narrower than its toolbelt. Measure, trim, re-measure. Never estimate this from the skill count; the bytes are the truth.

**Measure (both read-only):**
```bash
hermes prompt-size              # system-prompt blocks + prompt tiers + per-toolset schema bytes
hermes prompt-size --json       # per-toolset / per-skill bytes, for scripting decisions
hermes insights --days 30       # what was ACTUALLY used: top tools, top skills, "Distinct skills: N"
```

**Trim skills — prefer `skills.disabled` in config.yaml.** Per-skill, durable across `hermes update`, reverses with one edit:
```bash
hermes config set skills.disabled '["some-skill","another-skill"]'
```
- `hermes config set` answers `'skills.disabled' is not a recognized config key — it was saved anyway` — cosmetic: the key IS read. Confirm by re-running `prompt-size` and checking the names left the index. Trust the measurement over the warning.
- **Read the state back — a trim reported as done can be missing from the config entirely.** Quick ground truth: `hermes -p <name> skills list` prints `N enabled, M disabled`; `prompt-size --json` names the skills left in the index. The disable list is the only thing that counts; verify it before believing any trim claim, including one you inherit.
- **`hermes skills opt-out` is the durable lever, and it has two halves.** Bare `opt-out` writes a `.no-bundled-skills` marker that stops the installer and `hermes update` from seeding bundled skills AT ALL — correct for a frozen specialist, wrong for a profile that tracks upstream (it then never receives newly shipped skills). Add `--remove` to ALSO delete the copies already sitting on disk: `hermes -p <profile> skills opt-out --remove --yes`. It deletes only manifest-tracked skills still byte-identical to the shipped version, so user-edited, hub, and local skills are never touched, and it prints every name it will delete — read that list before accepting it. Reverse with `hermes -p <profile> skills opt-in --sync`; inspect with `skills list-modified` (what updates will preserve), `skills diff <name>`, `skills reset <name> --restore`. Deleting skill directories by hand remains the last resort and fights the next update.
- **Seeded copies are why one skill exists 2-3× on disk.** Each profile gets its own physical copy of every builtin skill — the `N builtin` figure in `hermes -p <p> skills list` — and a profile's skills dir is that profile's only skill root, so the global tree is not a substitute for the copies. Prune before concluding a profile is bloated: measure `du -sh ~/.hermes/skills ~/.hermes/profiles/*/skills` before and after.
- **Reclaim the non-skill payload inside each profile's skills dir independently of opting out.** `.hub/index-cache/` (tens of MB) and `.curator_backups/` are duplicated per profile from the global set and regenerate on demand — delete the profile copies, keep the global ones. Leave `.archive/` alone: it is the deliberate rollback surface.
- Choose the disable list from `hermes insights` distinct-skill usage plus a plausible-near-term keep-list; gutting a daily-driver profile by vibe costs capability, not just bytes.

**Trim tools per profile:**
```bash
hermes tools list                                 # enabled/disabled per toolset, for that profile
hermes [--profile <p>] tools disable <toolset> ...
```

**Cost side of the same coin.** What a session's context actually costs, why the usage ledger never
matches an invoice, and the two compression knobs that move the bill (plus how to prove they are
live in the RUNNING process rather than merely written to config):
`references/context-cost-and-compression.md`

**Pitfalls**
- **A cloned profile inherits the source's ENTIRE skill library** (hundreds of entries, ~10+ KB of index every turn). Trimming is part of creating a specialist bot, not an optional cleanup later.
- **Re-measure after every trim.** The command's success line only proves the config write; only `prompt-size` proves the index actually shrank.
- A newly shipped bundled skill arrives ENABLED, so a disabled list needs occasional gardening.
- Check the per-toolset breakdown before disabling tools: one heavy toolset (browser schemas run ~11 KB) can outweigh a dozen skills, and tool schemas are usually the largest single block of the prompt.
