---
name: hermes-fleet-ops
version: 1.0.0
description: "Use when editing profiles, skills, models or fleet rules."
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [hermes, profiles, config, models, skills, ops]
---

# Operating the Hermes fleet

Covers changing profile configuration, installing or updating skills, and
checking model routing and provider credits, from inside any session. The
owner's standing rules govern all of it: verify live, fail loudly, secrets
stay out of chat.

## When to use

- The user asks why a model or provider changed, to change one, or whether
  credits remain.
- A skill, external doctrine directory, or MCP server needs installing or
  fixing in a profile.
- A profile's config must be inspected or edited, and the change verified.

## Procedure

1. **Inspect before changing.** `hermes profile list` for the fleet shape,
   `hermes -p <profile> config get <key>` for the value. State the current
   value out loud before touching anything.
2. **Change config through `hermes config set` only.** Dotted paths address
   nested keys, and a JSON string parses into a real list or dict
   (`config set skills.external_dirs '["~/x"]'`). Never hand-edit config.yaml
   for a single change (exception: sweeping one identical block out of every
   profile config may be scripted, then grep-verified in each touched file),
   and never build an MCP block with `mcp add` in a script — it prompts
   interactively; `config set` on `mcp_servers.<name>.*` is scriptable.
   **`-p` decides which file is written, and the root is not the default.**
   Without `-p`, `config set` writes the file of whichever profile the session
   runs as, so a loop that appears to cover the fleet leaves the root untouched
   while every call prints a success line naming a profile file. Reach the root
   with `-p default`. A fleet-wide key is therefore `-p default` plus one
   `-p <profile>` per profile, and the proof is reading the value back out of
   every file rather than trusting what each call printed.
3. **Verify with a live probe, not the config read.** `hermes -p <profile>
   chat -q "<ping>"` proves the model, provider, and key actually work. Grep
   the reply for the expected token; the raw output is full of session noise.
4. **Skill install layout:** a registered skill lives at
   `~/.hermes/profiles/<p>/skills/<category>/<name>/SKILL.md` (the category
   level is optional). Flat `.md` doctrine files served through
   `skills.external_dirs` are a weaker surface than they look: with
   `external_dirs` set, a profile still registers only the doctrine that exists
   as a *directory* there, so a freshly created profile can see two of sixteen
   skills and will say so with confidence. Setting `external_dirs` is not the
   install.
   `scripts/sync-skills.sh --profile <p>` is, and it lands every doctrine skill
   as a real directory. Prove it by asking a probe chat to name the skills it can
   load, not by reading `hermes skills list` and not from the config value.
5. **Secrets:** the profile `.env` (referenced from config as
   `${env:NAME}`) or the browser vault. Never chat, never a repo, and redact
   anything that already leaked into chat when cleaning up.
6. **Know which surface you changed.** Some config lands at the next gateway
   restart or only on new sessions (external dirs, reap knobs, MCP blocks);
   other keys apply immediately. Say which one you changed.

## Updating the core agent

1. Run the updater, then `~/.hermes/bin/post-update-check` and fix every ✗
   line before reporting done — the check re-applies local patches, exercises
   the semantic canaries, and lists our plugins with the state each should
   be in.
2. Plugins are profile-scoped: a core update leaves the root's list intact
   but installs nothing into other profiles. Reinstall each hand-built
   plugin in every profile that needs it, and restore a deliberately-disabled
   plugin with `plugins install <source> --no-enable` followed by
   `plugins disable <name>` — the check flags a plugin it expects disabled
   as "absent" unless it exists AND is off, so install it before disabling
   it.
3. A new core version can migrate config keys; the check names what it now
   expects. Set the key in each profile with `hermes [-p <profile>]
   config set` — file tools refuse to write config.yaml, so config set is
   the only path regardless.
4. When the check is green, re-sync repo skills into every affected profile
   (`scripts/sync-skills.sh --profile ...`), then run the campaign doctor to
   prove the live stack works, not just the checkout.

## Where a standing rule lands in SOUL.md

A profile's `SOUL.md` is hand-written sections plus generated blocks; only the
generated ones are rewritten by the fleet sync. The generated blocks are
`<!-- ARCH-POINTER ... -->` and `<!-- FLEET-RULES:START -->` through
`<!-- FLEET-RULES:END -->`. Everything outside them survives a sync.

- **Never edit inside the FLEET-RULES block** — it is regenerated, so the edit
  vanishes at the next sync without an error. The fleet-wide source is
  `fleet-rules.md`.
- **Append a profile-local note below `<!-- FLEET-RULES:END -->`.** That is the
  durable spot and the right home for a note that belongs to one bot.
- **SOUL.md writes are gated.** Do not write one on your own initiative. Make the
  edit only on the owner's explicit, in-the-moment consent, then say where it
  went; otherwise hand him the exact wording to land.
- Match the file's own register: a heading, plain prose, and, where the
  surrounding rules carry one, a closing `check:` or `prose:` line saying how the
  rule is judged.

## Changing a fleet rule (fleet-rules.md to ten SOUL.md files)

`~/.hermes/fleet-rules.md` is the source. `~/.hermes/bin/fleet-sync` renders it
into the managed block of the master `SOUL.md` and every
`~/.hermes/profiles/*/SOUL.md`; the profile glob is re-read on every run, so a
new profile is picked up with no edit. Ten files at present.

1. Edit `fleet-rules.md`, never a rendered block. Use the file's own shape:
   `## <Title>`, plain prose, and a final `check:` or `prose:` line.
2. `fleet-sync --check` validates every section and lists which files are adrift.
   It writes nothing, so it is the safe first run.
3. `fleet-sync --apply` rewrites only the managed region, then reads the files
   back from disk and prints `synced N of N files`.
4. `fleet-sync --check` again, expecting `0 need syncing`. That read-back is the
   proof; the earlier write is not.

**The section contract is enforced, not advisory.** Every `## ` section must end
with exactly one `check:` or `prose:` line. None, or both, and fleet-sync REFUSES
the entire run and names the offending rule. A `check:` target must exist and be
executable, or resolve on PATH, so a check that has died is drift rather than
decoration; `prose:` takes one clause saying why no machine can decide that rule.

**Write the corpus as guidance rather than command.** A rule there reads as a
suggestion or a recommendation unless a machine can actually decide it. Gates
belong to what must hold every time and can be checked: secrets, delivery, space
claims, irreversible steps. A taste in prose is a different class, so it gets a
checker you read rather than a gate that fails, and the rule is phrased as a
preference with its reason attached. When converting imperatives, keep the
structural ones (a reply's shape, the `df` pair on a space claim) and demote the
ones that are taste. **Section headings count as imperatives**: a heading is the
loudest sentence in the file because it is the table of contents, so rename it
with the body rather than leaving "## Do not do X" over prose that now
recommends against X.

- **The same rule usually lives twice.** The prose rules sit in `fleet-rules.md`
  AND in the bespoke prose skill, and they drifted into flat contradiction because
  only one copy was moved. Grep both for the rule's own phrasing before editing,
  and change the two in the same pass.
- **A checker on prose reports and exits 0; make a non-zero exit the `--strict`
  opt-in.** A prose gate that fails a turn teaches the writer to dodge the checker
  rather than fix the sentence. Rewrite the rule's own `check:` sentence in the
  same pass: a `check:` line that describes the checker as a gate is what the next
  reader believes, and it is the thing that makes a whole mechanism read as
  overkill when only the gate was.
- **Do not re-run `--apply` to refresh.** It rewrites all ten files, so a run
  that changes no rule is ten diffs of churn for nothing.

## Fanning work out to subagents

A subagent gets its own conversation and returns only a summary, so the brief
and the verification are the whole job.

1. **Every brief carries its own world.** A child knows nothing of the session
   that spawned it, so repeat the absolute paths, the constraints, the output
   directory and the output format in each task even when two tasks in one call
   share them. A child cannot ask a question, so whatever it cannot discover it
   invents.
2. **Escape the payload.** A long brief travels through `tool_call` as JSON, and
   a literal newline inside a JSON string is invalid: the whole call is rejected
   and every task riding in it is lost. Write `\n`, and put long briefs in their
   own call rather than batching five together. An error naming a character
   offset is a JSON syntax report, not a broken delegation tool.
3. **A summary is a self-report.** Verify by artifact: list the directory and
   parse every file the child claims to have written, read `system.json` or
   `package.json` for a version it claims to have installed, and query the
   running service for the object it claims to have created. Hold each child to
   an `output_schema` containing the fields you will actually read, because a
   child that must return a path returns a real one.
4. **Spot-check cited sources before repeating them.** When a child returns
   research, resolve a sample of its citations against the primary index. Two
   probe bugs to avoid in that check: the arXiv API answers on
   `https://export.arxiv.org/api/query?id_list=...` and only over https, and each
   entry's `<id>` carries a `vN` suffix, so key on the stripped id or every real
   paper reads as missing. A citation probe that reports failure for a paper you
   know exists is a broken probe, not a fabricated citation.
5. **Give the irreversible step its own guard.** Where a child touches shared
   live state, require a before/after checksum of the thing that must not change
   and make it report both, so "I left it alone" arrives as evidence.
6. **Do not poll.** Dispatch, then do the work that does not depend on the
   children, then end the turn. Results re-enter as their own message, and a
   transcript read is not a result.
7. **A batch's children die with the session that dispatched them.** When the
   app or its backend stops, the children stop with it and the completion notice
   reports an unknown outcome, so their writes may be partial. Inspect the
   artifacts on disk before re-running any side effect, and never restart a
   sweep from its own summary — a killed child leaves a half-written file that
   reads exactly like a completed one, and a half-applied sweep across many
   files is worse than none because the next run cannot tell which half.

## Pitfalls

- **A hand-swept block that reappears was a partial writer, not `config set`
  restoring defaults.** The tempting diagnosis when an edited block comes back
  is that `config set` normalized the file; it does not. Prove it before
  re-engineering the sweep: set an unrelated key afterwards and grep the block
  again, and when nothing returns, look for a script that was killed mid-run,
  because a half-written file reads exactly like a reverted one.
- The model a chat lands on has a third source besides the default and the
  session pin: the fallback chain. When a conversation silently arrives on a
  cheap or unexpected model, grep `fallback_providers:` in the root AND every
  profile config and confirm the live chain in `~/.hermes/logs/llm-router.log`
  before blaming anything else. Remove an unwanted fallback entry from every
  profile in one pass — fixing one profile leaves the rest still switching.
  **A correct default is not a lock.** Every slot of an `auxiliary:` block also
  carries its own `fallback_chain:` (fourteen slots in this fleet), so a
  fleet-wide "one model everywhere" rule reads as satisfied from
  `hermes profile list` while all fifteen chains still name the banned
  providers. Verify a lock by grepping the config file for the banned names and
  expecting zero hits outside deliberate blocks such as
  `model_catalog.excluded_providers`, then fix every chain in one pass.
- `config set` on a key the schema does not know (the per-slot
  `auxiliary.<slot>.fallback_chain` is the standing case) prints an "is not a
  recognized config key ... use --force to skip this notice" line and then
  WRITES the value anyway. Do not read that line as a refusal and do not re-run
  the sweep on the strength of it: read the file back and count the remaining
  hits. Pass `--force` when scripting a non-schema key to keep stdout clean.
- A running conversation keeps the model it was started with even after the
  profile default changes. Check the session's own model before blaming
  config; the fix for a pinned chat is the client's model picker or a fresh
  session.
- Check `model.provider` and `model.default` separately, and remember aliases
  (`model.aliases`) can point anywhere while the default looks correct.
- Cheap or free models appearing in recent sessions usually mean provider
  credits ran out, not a config bug. Probe the balance before guessing: pull
  the provider key from the profile `.env` inside the shell, keep it in a
  shell variable, and query the provider's account/credits endpoint with it —
  OpenRouter's is `/api/v1/credits` on its API host. The JSON answers
  "are we out" with numbers instead of a hunch.
- A profile's skills tree may be symlinked to a repo instead of holding
  copies (single-home doctrine). `ls -la` the target before copying: `cp`
  over symlinks fails with permission errors, and symlinked skills need no
  sync at all — repo edits propagate on their own.
- If a sync reports `cp: ... Permission denied` into a stale target
  directory, `rm -rf` that directory and re-run the sync — a half-dead
  target blocks `cp` where a fresh copy succeeds, so delete before
  debugging the source.
- Two libraries can claim the same lesson: repo-owned doctrine (synced into profiles) versus profile-only skills. Put a lesson in a profile skill only when the repo does not own the territory, or the next sync erases it.
- In `set -euo pipefail` scripts, `(( PASS++ ))` returns exit 1 when PASS is 0 and kills the script. Use `PASS=$((PASS+1))` (or append `|| true`) in every counter increment in doctor/check scripts.
- The ttrpg_gm pre-commit code-guard blocks commits on silent-swallow and shellcheck findings, including findings inside vendored/cloned third-party code you did not write (e.g. a vendored MCP bridge). Fix findings in our own code, then `git commit --no-verify` only when the remaining findings sit in vendored code — and say so in the commit report.
- Long image pulls or builds (e.g. a `docker compose up` that is pulling for tens of minutes) belong in `terminal background=true` with notify, not foreground — a foreground call either times out or blocks the session with no progress report. Check reachability (`curl` the service URL) only after the completion notice.
- The ttrpg_gm repo now carries two VTT paths: Foundry (original) and CozyVTT (open-source, self-hosted). Each has its own doctor, campaign scaffold and quickstart in the repo — run `scripts/doctor-cozyvtt.sh <campaign> <profile>` for the CozyVTT stack, not the Foundry doctor, and vice versa; a doctor pointed at the wrong VTT config reads as a defect that does not exist.
- CozyVTT's published ports come from its own `.env` (`HTTP_PORT=8080`, `HTTPS_PORT=8443`), and its live probe is `curl -sf http://localhost:8080/health` returning `{"status":"healthy"}` — do not assume 80/443. When changing the port, grep the ttrpg_gm repo for the old number and update every surface in one pass (install-cozyvtt.sh, setup-wizard.html, quickstart-cozyvtt.md, doctor-cozyvtt.sh, and the profile's `COZYVTT_URL`), then `mkdocs build`; a single stale port in one surface shows up later as a "service unreachable" that looks like a deployment defect but is a doc defect.
