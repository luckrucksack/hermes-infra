---
name: dnd-discord
description: Set up Discord servers for D&D and TTRPG campaigns — role hierarchies, channel templates, bot integration (Avrae, Dice Maiden, Apollo), and permission patterns drawn from community best practices.
---

# D&D Discord Server Setup & Adventure Content

Covers role/permission design, channel organization, and bot integration
for running D&D (or any TTRPG) campaigns on Discord. Also covers building
adventure content — one-shots, encounters, NPCs, treasure — that makes the
server come alive.

## Trigger

Load this skill when the user asks about:
- Setting up a new Discord server for D&D/TTRPG
- Designing role hierarchies and permissions for a campaign server
- Choosing and configuring bots (dice rollers, scheduling)
- Organizing channels for session play
- Adding spectator/lurker roles

## Quickstart (10-min setup)

1. Create server with a clear name
2. Add channels: `#general`, `#dice`, `#schedule`, `#reference`, `#in-character`, `#memes` (text); `General` and `Game Table` (voice)
3. Invite **Avrae** (for D&D 5e) or **Dice Maiden** (system-agnostic)
4. Invite **Apollo** for scheduling
5. That's it — add more channels as you play

## Role Templates

See `references/role-templates.md` for the four community-vetted templates (Minimalist, Standard, Multi-Group, Faction-Based) with exact permission tables.

### Recommended for most campaigns (Standard Template)

| Role | Permissions |
|------|-------------|
| **Server Owner** | Full admin (rarely used day-to-day) |
| **Dungeon Master** | Manage channels/messages/webhooks, kick members, mute/deafen, priority speaker. Access all channels including private DM-prep. |
| **Player** | Read/send in non-DM channels, connect/speak in voice, attach files, add reactions. No channel management. Cannot see DM-only channels. |
| **Spectator / Lurker** | Read-only in public channels, listen-only in voice. No send/speak in gameplay channels. |
| **Bot** (assigned to Avrae, etc.) | Read/send messages, embed links, attach files, manage messages (cleanup), add reactions. Deny access to DM-only channels. Below Player in hierarchy. |

### Key principles
- Strip `@everyone` of all moderation permissions
- DM-only channels: deny `@everyone` and `Player`; only `DM` and `Admin` can see
- Voice: `Spectator` denied Speak in game voice channels
- Bots sit below Player, never get Administrator
- Announcements channel: DM-only posting, @everyone read-only

## Common Bots

| Bot | Purpose | Notes |
|-----|---------|-------|
| **Avrae** | D&D 5e dice, character sheets, initiative | Official D&D Beyond bot. Needs: Read/Send Messages, Embed Links, Manage Messages, Attach Files, Add Reactions, Use External Emoji, Read Message History |
| **Dice Maiden** | System-agnostic dice roller | Simpler than Avrae, good for non-D&D systems |
| **Sidekick** | Minimal dice-only bot | Lightweight alternative |
| **Apollo** | Session scheduling | Lightweight, simple setup |
| **Kenku** | Music/ambiance (pay-what-you-want) | Integrates with Discord or shared web link |

## Channel Patterns

### Essential channels
- `#announcements` — DM-only posting, @everyone read-only
- `#general` — off-topic chatter
- `#dice-rolls` — bot roll output; often slowmode-enabled
- `#character-sheets` — players share sheets
- `#session-recap` — session summaries
- `#out-of-character` — OOC discussion
- `#dm-prep` or `#dm-secrets` — private, only DM/Admin can see

### Optional channels
- `#handouts` / `#lore` — story fragments, newspaper clippings, worldbuilding
- `#maps` — static map images or Owlbear Rodeo links
- `#in-character` — RP between sessions (use threads for 1-on-1 scenes)
- `#quotes` — memorable lines
- `#schedule` — Apollo-driven or HammerTime-formatted scheduling

### Category organization
- **Lobby** — #welcome, #rules, #announcements
- **Session-Live** — Game Table (voice), #dice-rolls, #maps
- **OOC** — #general, #out-of-character, #memes
- **Resources** — #reference, #character-sheets, #handouts, #lore
- **Archives** — #session-recap, old materials

## Permission Setup Checklist

1. Create roles in hierarchy order (highest to lowest): Admin → DM → Player → Spectator → Bot
2. Strip @everyone: no Create Invite, no Manage Channels, no Mention @everyone
3. DM role: add Manage Channels, Manage Messages, Manage Webhooks, Kick Members, Mute/Deafen Members, Priority Speaker
4. Player role: Read/Send messages in public channels, Connect/Speak in voice, Attach Files, Add Reactions, Use External Emoji
5. Spectator role: Read-only in public channels, Connect (listen-only) in voice — **deny Send Messages in gameplay channels, deny Speak in voice**
6. Bot role: Read/Send Messages, Embed Links, Attach Files, Manage Messages, Add Reactions, Use External Emoji. Deny access to DM-only channels.
7. Channel-specific overrides: deny @everyone and Player access to `#dm-prep`; deny Spectator Send Messages in gameplay text channels; deny Spectator Speak in game voice channels
8. Test permissions with an alt account or by temporarily assigning yourself the Player role

## One-Shot / Adventure Content

See `references/adventure-content.md` for a framework to build one-shot
and campaign adventure content — encounter design, NPC creation, treasure
curation, map ideas, and session-flow structure. Start with the one-shot
premise, then build out scene-by-scene using the template there.

## Troubleshooting

- **Avrae not responding**: Check that the Bot role has Read Messages, Send Messages, and Read Message History in the dice channel
- **Players seeing DM secrets**: Verify `#dm-prep` has @everyone and Player denied; double-check role hierarchy (higher roles can override lower denials — DM must be above Player)
- **Spectators can speak**: Deny Speak permission for Spectator role in voice channels (not just at the server level)
- **Bot detection blocks web research**: When researching Discord/D&D topics and browser tools are blocked by CAPTCHAs, use `terminal` + `curl` with: DuckDuckGo HTML endpoint (`duckduckgo.com/html/?q=...`), PullPush Reddit API (`api.pullpush.io`), or direct blog URLs. Strip HTML with Python `re.sub` and extract text. See `references/web-research-fallbacks.md`.
