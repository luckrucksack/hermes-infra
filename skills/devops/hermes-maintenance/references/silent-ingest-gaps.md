# Messages the agent never saw (silent gateway ingest gaps)

While a platform adapter is disconnected or flapping, nothing sent on that platform reaches the
bot: no state.db row, no reply, no error anywhere.

While a platform adapter is disconnected or flapping (Discord WebSocket
unhealthy → forced reconnect), nothing sent on that platform reaches the bot:
no state.db row, no reply, no error anywhere — and the message looks like the
agent ignored it. Diagnose in this order:

1. Find the message on the platform (`discord fetch_messages(channel_id)` or
equivalent) — capture id + timestamp.
2. Prove ingestion with a time-window query on state.db — an empty result in
that window means an intake gap, not an ignored message:
```bash
sqlite3 ~/.hermes/state.db "SELECT session_id, role, datetime(timestamp,'unixepoch','localtime'), substr(COALESCE(content,''),1,80) FROM messages WHERE timestamp BETWEEN <t-900> AND <t+900> ORDER BY timestamp;"
```
3. Locate the blind span in `~/.hermes/logs/gateway.log` — `[Discord] Discord
Gateway WebSocket unhealthy (socket_closed, N/2)` → `forcing reconnect` →
`Disconnected`, then later `Connected as <bot>`; the gap between them is when
messages were dropped (flapping shows as repeated `Connected` lines).
4. Backfill is weekly and narrow: the Discord orphan scan state
(`~/.hermes/cron/discord_orphan_state.json` = already-reported message ids)
reconciles losses only on its own schedule — a fresh loss may not surface
until the next scan.

Rule: when the user references an instruction or authorization with no trace
in state.db, check the ingest window BEFORE concluding they never sent it. A
dropped "go ahead" is a real recurring failure mode — say what was lost and
re-confirm it; never infer intent from silence.
