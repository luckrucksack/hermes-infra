# Orphaned inbound messages (sent while the gateway was down)

**Mechanism:** a gateway that is down does not lose platform messages — the client
keeps them — but Hermes never backfills them. They sit in the chat unprocessed
forever and nothing retries. They surface only when something looks for them.

**Detector:** a message is orphaned if its platform ID appears in the channel
history but not in the session store. Hermes stamps every ingested turn with
`Triggering message id: <id>`, so the ingested set is one query away:

```bash
# IDs Hermes actually ingested
sqlite3 ~/.hermes/state.db "SELECT content FROM messages WHERE role='user'" \
  | grep -o 'Triggering message id: `[0-9]*`' | grep -o '[0-9]*' | sort -u

# channel history (Discord), paginate with the OLDEST id of each batch
curl -s -H "Authorization: Bot $DISCORD_BOT_TOKEN" \
  "https://discord.com/api/v10/channels/<channel_id>/messages?limit=100&before=<snowflake>"
```

~15 pages ≈ 1500 messages back. Snowflake → time:
`((id >> 22) + 1420070400000)` ms.

## Assets that already exist (check before writing anything new)

- `~/.hermes/scripts/discord_orphan_scan.py` — does exactly this for the DM channel.
  Prints only NEW orphans; empty stdout = no delivery (it runs as a no-agent cron).
- cron job **"Discord orphan scan"**, weekly (`0 10 * * 0`), delivered to origin.
- `~/.hermes/cron/discord_orphan_state.json` — every ID ever reported. Reported IDs
  are skipped on the next run, so **answering a dump once closes it permanently**,
  and the file is also what prevents a re-report. Verify its contents before you
  promise the user "these will never come back".
- The scan is a net, not the fix. The real repair is ingestion catching up on
  reconnect; keep the scan while that gap exists.

## Triage notes

- An orphan window is usually ONE continuous work session that happened on another
  surface (WebUI/TUI/another profile), so most items are already handled — expect
  roughly 5–10% to still be live.
- Verify before you claim done: the same-day artifacts are cheap to check
  (`hermes cron list`, dock plist, `ls` of the path, kanban DB).
- When writing the reply, the count and the date range go first — the user triages
  your TLDR, not the pile.
