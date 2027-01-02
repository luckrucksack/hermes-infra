# Installing and cloning an AI-GM Hermes profile

The GM stack is not one profile; it is a repo plus a generated profile. The
test of an install is a fresh profile that passes the doctor and loads the
doctrine on a live turn.

## One-command install

`scripts/install.sh --profile <p>` does, in order:

1. creates the profile if missing;
2. registers every doctrine and runtime skill by copying it into
   `profiles/<p>/skills/ttrpg/<name>/SKILL.md`;
3. sets `model.provider` and `model.default`;
4. writes `MCP_FOUNDRY_PASSWORD` to the profile `.env`, and removes any
   inherited `FOUNDRY_JOURNAL_TEXT_LIMIT`;
5. writes the `mcp_servers.foundry.*` block;
6. runs `scripts/doctor.sh`.

It is idempotent. Re-run it after doctrine edits: the repo is canonical and the
profile skill copies are generated, so re-copying is the update path.

`--non-interactive` reads `MCP_FOUNDRY_PASSWORD` and `OPENROUTER_API_KEY` from
the environment. Never pass a secret as a CLI argument to `hermes`; arguments
land in the process table and sometimes in config. Secrets belong in the
profile `.env`, referenced from config as `${env:VAR}`.

`hermes profile create` copies the active profile's `.env`, so stale variables
(caps, dead keys) ride into the new profile. Strip known-bad keys explicitly;
the installer must produce a known state, not an inherited one.

## No baked-in limits, no seeded content

Two rules the owner enforces on installers, because both defects harden into
permanent constraints:

- **No arbitrary caps.** The journal page limit is opt-in. The vendored bridge
defaults to uncapped; absent, zero, or invalid `FOUNDRY_JOURNAL_TEXT_LIMIT`
means no truncation. Do not write a cap into `.env` or the MCP env "for
safety"; a number like 20000 becomes the ceiling for every future read, and
authoring then contorts to fit it.
- **No seeded campaigns.** The installer never creates `campaigns/<name>/`. A
scaffold with no adventure behind it invites invented prep. Campaigns are
created on demand with `scripts/new-campaign.sh NAME`, which refuses to
overwrite, and only that point names a campaign in the doctor run.

## `hermes config set` semantics (verified)

- Dotted paths work, including inside known sections:
  `mcp_servers.foundry.env.FOUNDRY_URL`.
- A value that parses as JSON becomes typed. `config set
  mcp_servers.foundry.args '["/path/index.js"]'` writes a real list, which is
  how you configure an MCP server without the interactive `hermes mcp add`
  (that command prompts on a failed connect and blocks a script).
- `${env:VAR}` is stored literally and expanded at load; that keeps the bridge
  password out of `config.yaml`.
- Resolve the profile's files instead of assuming a path:
  `hermes -p <p> config path` and `hermes -p <p> config env-path`.
- Remove a key with `hermes -p <p> config unset <dotted.key>`; check the result
  in both `config.yaml` and `.env`, because either can carry the value.

## Skills must be registered, not merely present

`skills.external_dirs` entries load by name through `skill_view`, but the CLI
`hermes skills list` does not enumerate them, and a fresh profile inherits
nothing. Copy each skill into
`profiles/<p>/skills/<category>/<name>/SKILL.md` — the frontmatter `name` wins
over the folder name — and verify with `hermes -p <p> skills list` or a live
turn that asks for the list.

## Cloning a campaign bot profile

`hermes profile create <new> --clone-from <src>` copies config, `.env`, SOUL,
skills, and plugins; channels are excluded. Two missing pieces make Hermex
report that the bot cannot load:

1. the `ui_meta.hermes-bots` roster block in `profile.yaml`;
2. a canonical session titled exactly `Bot Chat` — the bot resolves its
   forever-chat by that exact title, so a near-title will not be adopted.

Verify with `hermes -p <new> sessions list` and by opening the bot.

## Test ritual for any install change

1. Create a throwaway profile (no campaign argument).
2. Run the installer non-interactively.
3. Run the doctor; every line should pass, bridge tools included.
4. Run one live turn and confirm the doctrine skills load.
5. Scaffold a campaign with `new-campaign.sh`, run the doctor with `--campaign`,
   then delete both the campaign folder and the profile
   (`hermes profile delete -y <p>`).

Never test an installer change in the owner's live profile or campaign.

## Proving the journal cap is gone

The doctor and `bridge/check.sh` report "journal pages uncapped" when no cap is
set. Prove the behavior end to end, not just the config:

1. `foundry-call.py create_journal_entry '{"name":"__captest","pages":[{"name":"long","content":"<p>...6k chars...</p>"}]}'`
2. `foundry-call.py get_journal '{"journalId":"<id>"}'` — the reply must be
   longer than 6,000 characters, carry every repeated marker, and not end in
   an ellipsis.
3. `foundry-call.py delete_journal_entry '{"journalId":"<id>"}'` and confirm
   the read now fails.

Point the helper at the test profile with `HERMES_PROFILE_ENV` and leave
`FOUNDRY_JOURNAL_TEXT_LIMIT` unset; otherwise the helper's own environment
masks the default.

## Docs-site trap

An unquoted colon in a MkDocs nav label (`Quick Start: what to run: first`)
breaks the YAML and fails the strict docs build. Quote the label or rename it,
and parse the file before committing:
`python3 -c "import yaml; yaml.safe_load(open('mkdocs.yml'))"`.
