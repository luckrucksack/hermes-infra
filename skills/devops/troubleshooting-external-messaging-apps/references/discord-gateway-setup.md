# Discord Gateway Setup for Hermes

## Quick Setup

### 1. Get a Bot Token
- Go to https://discord.com/developers/applications
- Create an app or use an existing one
- Go to **Bot** tab → **Reset Token** to get a fresh token
- Enable **Message Content Intent** under Privileged Gateway Intents (REQUIRED)

### 2. Configure Hermes

Two files need updating:

**`~/.hermes/.env`:**
```
DISCORD_BOT_TOKEN=<your-token-here>
DISCORD_ALLOWED_USERS=<discord-user-id>
```

**`~/.hermes/config.yaml`** (under `discord:` section):
```yaml
discord:
  require_mention: true
  auto_thread: true
  reactions: true
```

### 3. Restart Gateway
```bash
hermes gateway restart
```

### 4. Verify
```bash
hermes gateway status
# Look for Discord in the platform list
```

## Reusing an Existing Bot

The same Discord bot token works across multiple agent frameworks (OpenClaw, Hermes, etc.). No need to create a new bot — just use the same token. Key caveats:
- Only one framework should be active at a time, or they'll fight over messages
- If you get constant 401 errors, the token is expired — reset it in the Developer Portal
- Hermes comments out invalid tokens in `.env` with an explanation — don't just uncomment, replace with a valid token

## Common Issues

| Symptom | Cause | Fix |
|---|---|---|
| Bot appears offline | Token invalid or gateway not restarted | Reset token, restart gateway |
| Bot online but silent | Message Content Intent not enabled | Enable in Bot → Privileged Gateway Intents |
| 401 errors in logs | Token expired/revoked | Reset token in Developer Portal |
| Bot only works in DMs | Missing `message.channels` event or `require_mention` blocking | Check config.yaml → discord section |
| "hermes gateway restart" blocked | Running from inside gateway process | Run from a separate terminal outside the gateway |
| Token reset asks for password | Discord requires account password to confirm | Use iPhone saved passwords, or reset Discord account password at discord.com |

## Pitfalls

- **App ID / Public Key ≠ Bot Token.** The Developer Portal shows the Application ID and Public Key prominently on the General Information page. Neither is the bot token. The token is only visible on the Bot tab under "Reset Token" and looks like `MT...` (three dot-separated base64 segments).
- **Gateway restart from inside.** `hermes gateway restart` is blocked when issued from inside the gateway process (e.g., via the terminal tool). Run it from a standalone terminal.
- **Old comments in .env.** Hermes comments out invalid tokens with an explanation like `# DISCORD_BOT_TOKEN=`. Don't just uncomment — replace with the new token. Also uncomment `DISCORD_ALLOWED_USERS`.

## Hermes Config Reference

```yaml
discord:
  require_mention: true          # Bot only responds when @mentioned
  free_response_channels: ''     # Channels where @mention not required
  allowed_channels: ''           # Limit bot to specific channels
  auto_thread: true              # Auto-create threads for conversations
  thread_require_mention: false  # Don't require @mention in threads
  history_backfill: true         # Backfill recent messages for context
  history_backfill_limit: 50     # How many messages to backfill
  reactions: true                # Show reaction emojis for status
  allow_any_attachment: false    # Restrict attachment types
  max_attachment_bytes: 33554432 # 32MB default
```

## Was This a PAL Replacement?

If switching to Discord because PAL (or another API-server-based app) can't connect:
1. The API server tunnel approach (Cloudflare/ngrok) is still valid for PAL
2. Discord bypasses the API server entirely — it's a first-class gateway platform
3. Trade-off: Discord = more reliable, PAL/API = more private (your own server)
