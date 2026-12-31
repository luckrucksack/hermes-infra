# Google Drive on this machine

One route: **rclone**, remote `gdrive:`. Everything else that used to upload to
Drive has been retired (list at the bottom).

## rclone (the working route)

Config: `~/.config/rclone/rclone.conf`, binary `/opt/homebrew/bin/rclone`.
Authenticated as the Google account holding the Drive quota.

```bash
rclone about gdrive:                                   # quota
rclone lsjson gdrive: --max-depth 1                    # list root
rclone copy  local-dir/   gdrive:SomeFolder            # upload a tree
rclone copyto file.pdf    gdrive:SomeFolder/file.pdf   # upload one file
rclone copy  gdrive:SomeFolder local-dir/              # download
rclone deletefile gdrive:SomeFolder/file.pdf           # trash (reversible)
```

`delete` and `deletefile` move to Drive's trash by default (`--drive-use-trash`
defaults to on), so a mistake is recoverable from the Drive web UI.

Two things to know:

- The remote uses rclone's **shared** Google Drive client_id. Google starts rate
  limiting shared client_ids on 1 April 2027; until then, expect occasional slow
  calls and `403 rateLimitExceeded` retries on big transfers. Making our own
  client_id in the Google Cloud console and putting it in the remote's config
  removes the limit. Notes: `recovery-baseline` skill, "Drive uploads through
  rclone's shared client_id".
- `rclone about gdrive:` prints a NOTICE line to stderr about that client_id.
  It is not an error.

Policy (Chris, 2026-08-07): **reads need no approval; deletes, trash and
empty-trash always ask.** Full text: `hermes-maintenance` skill,
`references/drive-approval-policy.md`.

## Retired

- `upload_to_drive.py`, `upload_drivethru_to_drive.py`: Google OAuth uploaders
  from August 2026. They imported `googleapiclient` / `google-auth`, which the
  2026-08-07 system-python prune removed, so they had been broken since. Retired
  to Trash 2026-12-20 (see `~/.hermes/RETIRED.md`).
- `composio_drive.py`: a stdlib-only bridge that called Composio's Google Drive
  MCP tools over raw HTTP. Retired to Trash 2026-12-31: it returned
  `HTTP 401 Invalid API key` with the only `COMPOSIO_API_KEY` on the machine
  (unchanged since at least 2026-12-09, so the key was revoked upstream), the
  `composio` MCP server was no longer in `~/.hermes/config.yaml`, and nothing on
  the machine called it. Its own claim to "work" came from an August 2026 inbox
  note, written before the key died.

To bring the Composio route back (only if rclone is not enough, e.g. you need
the Drive-specific MCP tools such as shared-drive listing or permission
changes): create a Full-access API key at dashboard.composio.dev, put it in
`~/.hermes/.env` as `COMPOSIO_API_KEY`, add the `composio` server back to
`mcp_servers` in `config.yaml`: steps and pitfalls in the `native-mcp` skill,
`references/composio-google-drive.md`. The old script is in Trash as
`composio_drive.py.retired-20261231`.

## Verified

2026-12-31: `rclone about gdrive:` returned the 5 TiB quota (4.5 GiB used);
`rclone copyto` uploaded a 39-byte probe to `gdrive:Hermes-drive-route-check.txt`,
`rclone lsjson` listed it back with the right size, and `rclone deletefile`
removed it. `composio_drive.py GOOGLEDRIVE_GET_ABOUT` returned
`HTTP 401: Unauthorized` / `Invalid API key` in the same session.
