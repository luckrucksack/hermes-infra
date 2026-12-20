# Instruction corpus

`fleet-rules.md` is the source of the rules every bot in this fleet follows. It is the single place a rule is written; nothing else is authoritative.

`~/.hermes/bin/fleet-sync` reads this file and writes it, unchanged, into a marked block in every bot's `SOUL.md`: the root file at `~/.hermes/SOUL.md` plus one per profile under `~/.hermes/profiles/*/SOUL.md`. The block sits between `<!-- FLEET-RULES:START ... -->` and `<!-- FLEET-RULES:END -->`. Everything outside those markers in a `SOUL.md` belongs to that bot and is left alone. A new profile is picked up on the next run, because the profile list is re-read every time.

Every `## ` section must end with either `check: <path or command>` or `prose: <why no check is possible>`. A section carrying neither is refused and nothing is written.

The live copy on the machine is `~/.hermes/fleet-rules.md`; this directory holds the published copy. The launchd job `com.hermes.fleet-sync` runs `fleet-sync --apply` at load, every hour, and whenever the live file changes.

Published from `~/.hermes/fleet-rules.md`, 24,221 bytes, sha256 `eebb6b108a358a79ce76852367ccbd066b2611cfc47ab7b2725d6b9c212d705f`.
