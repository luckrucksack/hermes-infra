# Config drift, secret refs & the MEMORY.md round-trip guard

Files that describe state drift away from the state. Verify values, not descriptions.

## MEMORY.md round-trip guard (memory tool refuses writes)

**Symptom:** `memory(action=add/replace)` fails with *"Refusing to write
MEMORY.md: file on disk has content that wouldn't round-trip through the
memory tool (likely added by the patch tool, a shell append, a manual edit,
or a concurrent session)"* — even when the file LOOKS fine when read. A
snapshot is saved to `MEMORY.md.bak.<ts>`.

**Root cause:** the file's entry structure drifted from what the tool can
parse — the classic case is a **dangling `§` separator at end-of-file**
(an empty trailing entry). The read shows all entries intact; the parser
still chokes on the trailing separator.

**Fix:** rewrite `~/.hermes/memories/MEMORY.md` as a clean `§`-delimited
list via write_file — every entry separated by a line containing exactly
`§`, **no trailing `§` after the last entry** — then retry the memory op.
Keep the rewrite to the same entries (optionally folding in the intended
change) and stay under the ~2200-char budget. This is also the place to
recover content if a concurrent session clobbered the file: integrate the
`.bak` entries into the clean list.

## Config drift: verify values, not descriptions

Two drift classes each cost a session, and neither announces itself as a failure:

- **Doc-vs-reality drift** — a status doc, README, or skill asserts a config
  detail that was true when written ("config.yaml references the password as
  `${NAME}`"). Later someone pasted the literal in. The service keeps working,
  so the doc silently becomes a description of a system that no longer exists.
- **Label drift** — a comment header and the variable names beneath it describe
  different things (`# content activation keys` over `FOUNDRY_LICENSE_KEY`). The
  next reader — human or agent — confidently misreads it and acts on the wrong
  value.

Rule: when you report or rely on a config detail, open the file and check the
VALUE. A dated, reproducible probe is the only thing that makes "verified" mean
anything; a doc claim with no live check is a claim, not a fact. Worked example
of the ledger style: `references/ttrpg-isolation-and-profile-separation.md`.

### Hardcoded secret → `${env:NAME}` ref

Hermes expands `${VAR}` / `${env:VAR}` recursively through config.yaml —
including `mcp_servers.<name>.env` values. Inside a profile secret scope the
lookup goes through `agent.secret_scope.get_secret`, so a ref resolves against
THAT profile's `.env` (a miss is a miss, never another profile's `os.environ`);
outside a scope it reads `os.environ`. Implementation:
`hermes_cli/config.py::_env_ref_lookup` / `_expand_env_vars`.

Repair procedure when a config carries a literal secret:

1. Confirm the literal equals the `.env` value WITHOUT printing either — compare
   the `sha256` of both. Dumping the line to compare leaks the secret into the
   transcript and every log that indexes it.
2. Back the config up with a timestamped suffix before editing.
3. Swap the literal for `${env:NAME}` with a line-based edit — never a
   `yaml.dump` round-trip, which reformats the whole file.
4. Grep for other references to the variable name before renaming anything.
5. Verify with the subsystem's own probe, not a config read-back — for MCP:
   `hermes mcp test <server> --profile <p>` must report ✓ Connected plus the
   expected tool count.
6. Write the fix and the backup path into the project's status doc, so the
   documented state and the file agree again.

**An unresolved `${env:NAME}` ref is not automatically a breakage — prove it before repairing.**
Outside a profile secret scope (a plain `hermes -p <profile> -z ...` run, some boot probes) the
lookup falls back to `os.environ`, so a credential that lives only in the profile `.env` logs
`Config ref '${env:NAME}': … is not set (check …/.env); keeping the literal placeholder` on every
run. That line names the ref, not the outcome: the consumer can still authenticate through its own
path (verified — that MCP server's health tool returned live server data on the same run the
warning printed). Verify with the subsystem's own probe, and when it passes report the warning as
cosmetic and leave the ref alone; running the repair steps above on this signal puts the literal
secret back into the config the ref exists to keep it out of.
