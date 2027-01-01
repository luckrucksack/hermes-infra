---
name: antigravity-delegation
description: Use when handing repo-scale work to Antigravity (agy).
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [delegation, antigravity, agy, coding, credits]
    related_skills: [opencode-delegation, subagent-driven-development]
---

# Antigravity Delegation

**Route first.** `paid-surfaces-first` is the map: a repository read goes to
`codex exec`, a one-off question to `bin/ask chatgpt|gemini`, and repo-scale
change to `agy-run`, which is this skill.

Hand repo-scale work to Google Antigravity's CLI so it spends Google credits
instead of OpenRouter credit. Verified 2026-12-21 against agy 1.6.1; the read
scope re-verified 2026-12-28 against agy 1.6.4.

## When to use

Same triggers as `opencode-delegation`: repo-scale change, mechanical sweep,
multi-file migration, long iteration loop, or the user says to use Antigravity
or its credits. Conversation-dependent decisions are possible now, but indirect:
agy reads full-text exports of recent sessions rather than the live chat, so it can
miss the last few turns. Brief it with what matters instead of assuming it knows.

Antigravity is a full team member with read access to live secrets and every
credential store (Chris, 2027-01-01: functional excellence over safety). Only a
secret VALUE is out: never print one into a report, commit it or publish it in a
message.

## How the two are connected (and what is impossible)

For **delegation** there is no protocol bridge. Hermes is an MCP **client**;
`agy` is an MCP **client** and an ACP **server** (`agy acp` is a stdio ACP
server). `agy mcp add` lets agy consume MCP servers, but Hermes does not serve
MCP, so the only working seam for handing work over is process invocation
through `~/.hermes/bin/agy-run`. Do not build an MCP bridge for this.

For **models** there is a supported route instead, and it is not a bridge we
wrote: the third-party `antigravity-acp-provider` plugin makes Hermes an ACP
**client** of Google's official `antigravity acp` server, so Antigravity's
models appear as a Hermes provider (`antigravity-acp`) instead of as a CLI to
hand work to. Verified 2026-12-28 with plugin 0.13.13 (pin `fd07bd79`) and
Google's unified CLI 1.6.2: `initialize` answers `Antigravity ACP Server` 1.6.2
with authMethods `oauth-personal`, `gemini-api-key`, `agent-platform`. It
wants the provider's pinned command at `~/.local/bin/antigravity-acp-cli`
(tier 4 of its launch ladder, re-resolved on every launch), and needs one
attended Google sign-in into its own home
`~/.hermes/plugin-data/antigravity-acp/isolated-home`
(isolation since issue #182 keeps the child out of the real `~/.gemini`).
Before that sign-in `session/new` answers `-32000 Authentication required`;
`HERMES_ANTIGRAVITY_ACP_ISOLATED_HOME=0` opts out of isolation and reuses the
existing `agy` login instead, at the cost of sharing state with `agy-run`.

Wiring a third-party MCP server into agy fails on agy's side. Measured
2026-12-22 under agy 1.6.1: with CodeGraph registered, the server answered
`initialize` and `tools/list` correctly over raw JSON-RPC while the agent's turn
hung at the tool call, twice, to the wrapper's 600 s timeout, and the empty
response still billed (55,106 tokens on one run). So a registered server that
proves itself from the shell is not evidence the agent can call it. Test one
call end to end before trusting any MCP wiring here, and prefer a brief through
`agy-run`.

## Pitfall: agy editing its own launcher mid-run

If the brief's path-rewrite scope includes `~/.hermes/bin/agy-run`, agy edits the
running bash script and bash's next read hits the changed bytes: the run dies with
`line N: syntax error` and no summary or ledger line, even though its file edits
landed. Either exclude `bin/agy-run` from the rewrite scope and patch its paths by
hand afterwards, or launch from a copy (`cp agy-run /tmp/a && /tmp/a ...`). After a
crashed run, trust the filesystem, not the log: verify with grep and the checkers.

For mechanical layout work, give agy an explicit `old -> new` mapping table and the
list of directories to rewrite; it applies the table reliably across shell, python
and json (including `os.path.join(H,"scripts","x")` forms) when the brief names
them. Then run one stale-reference grep yourself, because the reply may never arrive.

## Commands

```bash
~/.hermes/bin/agy-run --quota                     # weekly + five-hour credit remaining
~/.hermes/bin/agy-run --dir /path/to/repo --prompt "self-contained brief"
~/.hermes/bin/agy-run --dir A --dir B --brief-file /tmp/brief.md \
    --mode auto --yolo --timeout 1800
```

The wrapper logs every run to `~/.hermes/logs/agy-runs.log` with
`turns=`, `tokens=`, `dur=`, so credit is accountable like OpenRouter spend.
Raw form when the wrapper is wrong: `agy -p "brief" --output-format json
--add-dir <dir> --mode plan --dangerously-skip-permissions </dev/null`.

Default mode is `accept-edits`; `plan` is read-only and the right mode for
audits. `--effort none|low|medium|high|xhigh|max` and `--model
gemini-helium-high` (also `-medium`, `-low`, `-xhigh`, `gemini-4-hydrogen-*`)
are passed through.

`agy usage` answers in one line each: weekly limit remaining and five-hour
limit remaining with reset timestamps. Check it before a big sweep and after
one, rather than trusting a monthly total.

## The default read scope

`agy-run` reads the whole fleet without being told to. Every run adds the roots in
`FLEET_ROOTS` (`~/.hermes/skills`, `skills-canonical`, `docs`, `bin`, `scripts`,
`profiles`, `logs`, `reports`, `retros`, `research`, `runbooks`, `hermes-infra`,
`exports`, `~/Transcripts`, `~/workspace`, and the rest) and prepends a preamble
naming `~/.hermes/ARCHITECTURE.md` and `~/.hermes/doctrine.md` as the first reads.
`--no-fleet` drops the scope; `--no-context` keeps it but skips the conversation
refresh.

Conversations are readable too. agy cannot see a live chat, so
`~/.hermes/scripts/sync/agy-context-sync.py` exports the ten most recent sessions into
`~/.hermes/exports/conversations/` as markdown through `hermes sessions export`
with no `--redact`, full text. The newest session is re-exported every run because
it is still growing; the rest are written once. The directory sits outside
`hermes-infra` and is not in the mirror's copy list, so it cannot be pushed.
`FLEET_ROOTS` includes `~/.hermes` and the credential stores (`~/.ssh`, `~/.aws`,
`~/.gnupg`, `~/.config`, `~/.gemini`, Keychains); the ACP transport
(`plugins/model-providers/antigravity-acp/replay/acp_transport.py`) lets ACP reads
go anywhere on the machine (writes stay denied), and its patch is re-applied after
a plugin update by `scripts/update/reapply-agy-secrets-patch.sh`.

## Reaching the bots on Hermina (the second host)

Hermina (BOSGAME B100, tailnet `100.93.246.24`, LAN `192.168.86.181`) runs a
multiplexed gateway: eight profiles behind one API server. The Mac registers
it as the peer `hermina`, so any run on this Mac, agy included, can message a
Hermina bot from the shell:

```bash
# one tiny message to a Hermina bot; prints the bot's reply
/Users/chriscoon/.local/bin/hermes peer dm hermina/<profile> "message"

# long job: start it, then read the result
/Users/chriscoon/.local/bin/hermes peer run hermina/<profile> --idempotency-key <key> < brief.txt
/Users/chriscoon/.local/bin/hermes peer status hermina <run-id>

# list peers / confirm registration
/Users/chriscoon/.local/bin/hermes peer list
```

Profiles: `default`, `ai-study-research-and-tutoring`, `book-editor`,
`bosgame-b1`, `daily-briefing`, `machinery`, `music`, `ssdi`.

`hermes peer` is on PATH inside agy runs (`~/.local/bin` is in PATH), and the
absolute path above works regardless. `agy-run` passes the environment
through, so `HERMES_HOME` and the stored peer key in `~/.hermes/.env` are the
same ones the Mac's agents use. A profile with no Bot Chat yet gets one
created on the first dm.

For file-level work on Hermina, ssh is the path (key
`~/.ssh/hermes_b100_ed25519`):

```bash
ssh -i ~/.ssh/hermes_b100_ed25519 chriscoon@192.168.86.181 'command'
```

Use the LAN address: ssh to the tailnet IP `100.93.246.24` on port 22 is
intercepted by Tailscale SSH, which demands a browser login and closes the
connection (measured 2026-12-31).

Hermina's profile `.env` files each carry `API_SERVER_KEY` so `/p/<profile>/`
answers to the Mac's peer key; her state DBs hold Linux paths
(`/home/chriscoon/...`), not the Mac's. A newly created Hermina profile gets
that key by itself: `~/.hermes/bin/profile-key-sync` runs from
`hermes-profile-key.path` (systemd, watches the profiles dir) and waits for
Hermes' own credential mirror before adding the key. If a peer dm fails, check
the profile's `.env` also carries `OPENROUTER_API_KEY` and `DEEPSEEK_API_KEY`
(a profile with only `API_SERVER_KEY` answers 502). A dm can also fail when
`Bot Chat`'s title sits on a compressed ancestor session instead of the live
tip: clear the title on the ancestor and set it on the tip (fixed that way on
Hermina `ssdi` and Mac `ttrpg`). Hermina's gateway Webapp is served at
`https://hermina.tailfe4749.ts.net` (tailscale serve -> 127.0.0.1:9120,
tailnet only); the standalone dashboard on `http://100.93.246.24:9119` is
deprecated and Conduit no longer accepts it.

## Pitfalls (all measured)

- **Plan mode cannot deliver a file.** With `--mode plan --yolo`, agy runs read-only
  commands and withholds writes (verified: it refused a `touch` and asked instead), so it
  inspects honestly but cannot produce an artifact. A phase whose deliverable is a
  document must ask for that document in the reply and have the caller write it. Without
  `--yolo`, every tool is denied and the run still reports SUCCESS with an empty response.
- **A probe run costs 35k-47k Gemini tokens.** Batch every question into one run rather
  than looping one probe per question; four probes cost more than the work they checked.
- **The Hermes checkout's git hooks need `source ./activate` first.** lefthook's
  pre-commit and pre-push abort with "git hook needs the Hermes dev environment", and the
  commit or push fails while the shell prints hook warnings and exits 0 through a pipe.
  Always confirm with `git log --oneline -1` and the remote sha, never with the command's
  apparent success. Pushing a personal fork past a pre-existing-failure gate is
  legitimate with `--no-verify`, but say which checks failed and which of them are yours.

- **Headless auto-denies tools.** Without `--yolo` (or an allow-rule in the
  agy `settings.json`) every tool that would need a permission prompt is
  refused, and the run still returns `status: SUCCESS` with an empty
  `response` plus a `denied_actions` list. A SUCCESS is not a result: check
  `response` and `denied_actions`. The wrapper prints a DENIED block; treat it
  as a failure.
- **`</dev/null` on every invocation.** Same trap as opencode: agy blocks
  waiting on stdin and the run looks hung.
- **No apostrophes in a brief piped through `python3 -c '...'`.** A single
  quote in the text ends the shell string; the failure surfaces as
  `unexpected EOF while looking for matching` many lines later.
- **`~/.hermes/bin/timeout`, not `~/bin/timeout`.** The latter does not exist,
  and a command wrapped in a missing timeout binary returns exit 0 with no
  output, which reads exactly like a clean negative result. Use the wrapper,
  which has the right path baked in.
- **`--add-dir` scopes what a run is told about, not what it can open.** Measured
  2026-12-28 on agy 1.6.4: a run read `~/.hermes/agy-scope-canary.txt`, which is in
  no added dir, and returned its contents. The boundary the 2026-12-21 measurement
  saw is gone, because `nonWorkspaceFileAccessPolicy` is `ALLOW` in
  `~/.gemini/config/config.json`. That setting takes `ALLOW`, `ASK` or `DENY`
  (`AGENT_SETTING_POLICY_*` in the binary, with an
  `adminControls.outsideWorkspaceFileAccessPolicy` override). `ASK` restores the old
  behaviour and makes the added dirs a real boundary again, at the cost of a prompt
  in interactive use. Until it is set, treat `--add-dir` as a convenience and every
  readable file on the machine as in scope.

- **`hermes plugins install` lands this provider where its own installer
  refuses it.** The plugin belongs at `plugins/model-providers/antigravity-acp`
  (directory named after the provider id, not the catalog name), but the catalog
  installs it flat as `plugins/antigravity-acp-provider`; running the plugin's
  `scripts/install_acp.py install` then aborts pre-deploy with `provider
  registered outside canonical path` and `status` reports
  `provider_registered=missing`. Rename the directory to the canonical one
  before installing. The running gateway picks the new provider up through the
  control-socket `reload-plugins` verb, with no restart of the gateway or the
  dashboard process.

- **A missing launcher falls back in silence.** Measured 2026-12-28: with
  `~/.local/bin/antigravity-acp-cli` absent and `agy` not on the PATH the
  resolving process sees (the gateway's launchd PATH does not include
  `~/.local/bin`), the provider's auth probe fails and Hermes answers from
  `fallback_providers` instead. The reply looks normal; only
  `~/.hermes/logs/errors.log` carries `Primary provider auth failed (... needs
  the /Users/<you>/.local/bin/antigravity-acp-cli command ...)`. The launcher is
  the requirement, not the 406 MB copy the installer leaves in
  `~/.local/opt/antigravity-acp/<version>/`: a shim that execs the installed
  `agy` with `acp --process-per-session` satisfies tier 4 and saves the
  duplicate. Verify with a real completion, never with a config read or an ACP
  handshake: `hermes -z "Reply with exactly: provider check OK" --provider
  antigravity-acp -m gemini-helium-low --usage-file /tmp/receipt.json`, then read
  `provider` and `model` out of the receipt and confirm errors.log has no auth
  warning. No restart follows a restored launcher: the command resolves per
  launch and the login probe caches positives only, so no stale negative
  survives.

## Brief discipline

Same as any delegated agent: path, exact change, acceptance criteria,
verification command, and "one pass, then stop". Add the privacy clause
explicitly when the target repos are public: never commit secrets, `.env`,
`state.db`, session or memory stores, caches, model weights, or third-party
copyrighted content. Ask for a written inventory of what it pushed and what it
left out before trusting the result.

## Verify before reporting

agy reports on itself. After a run: `git -C <repo> log --oneline -5`,
`git -C <repo> status`, and a secrets scan of what was added. A pushed commit is
not a correct commit.
