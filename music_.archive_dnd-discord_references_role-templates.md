# D&D Discord Role Templates

Four community-vetted templates drawn from r/DMAcademy, r/DnD, D&D Beyond forums, Necropticon, GM Craft Tavern, and the Medium D&D community.

---

## Template 1: Minimalist (3 Roles)

Best for small, trusted groups (3-6 players, single DM).

| Role | Key Permissions |
|------|----------------|
| **Admin / Server Owner** | Full administrator (all permissions). Usually just the DM. |
| **DM / Game Master** | Manage channels, manage messages, mute/deafen members in voice, create invites. Can see all channels including DM-only. |
| **Player** | Read/send messages in public channels, connect/speak in voice, use external emoji, attach files. No channel management. Cannot see DM-only channels. |

**@everyone defaults:** Stripped of all moderation perms. Read-only on announcement channels. No invite creation.

---

## Template 2: Standard (4-5 Roles)

Most common for typical campaigns. This is the recommended starting point.

| Role | Key Permissions |
|------|----------------|
| **Server Owner** | Full admin (transferable). Rarely used day-to-day. |
| **Dungeon Master** | Manage channels/messages/webhooks, kick members, manage nicknames, mute/deafen in voice, priority speaker. Access to all channels including private DM-prep channels. |
| **Player** | Read/send messages in all non-DM channels, connect/speak in voice, attach files, add reactions, use external emoji. Cannot manage channels or delete others' messages. |
| **Spectator / Lurker** | Read-only in public channels. Can listen in voice (no speak). Cannot send messages in gameplay channels. Useful for friends who want to watch sessions. |
| **Bot Role** (assigned to Avrae, Dice Maiden, etc.) | Read/send messages, embed links, attach files, manage messages (for cleanup), use external emoji. **Explicitly denied** access to DM-only channels. Hoisted above @everyone but below Player in hierarchy. |

---

## Template 3: Multi-Group / West Marches (6+ Roles)

For servers running multiple campaigns or large player pools.

| Role | Key Permissions |
|------|----------------|
| **Admin** | Full permissions. Handles server-level config. |
| **Head DM** | Manage channels, manage messages, manage roles (limited to assigning Player/Spectator), kick members, manage webhooks. |
| **Co-DM / Assistant DM** | Manage messages in assigned channels, mute members in voice, manage nicknames. Cannot create/delete channels. |
| **Player** | Same as Template 2, but often split by group: |
| → **Group A / Group B** | Channel-specific access: each group sees only their own private channels (e.g., #group-a-ic, #group-a-dice). Shared access to #general, #ooc. |
| **Spectator** | Read-only on public channels, listen-only in voice. |
| **Bot** | Same constrained permissions as Template 2. |

**Key pattern:** Private category per group, with role-restricted access. `@everyone` has no access to any group-specific channels.

---

## Template 4: Immersive / Faction-Based (Cosmetic + Functional)

Same functional roles as Template 2, plus **cosmetic faction roles** (e.g., `@House Cannith`, `@Dragonmarked`, `@Silver Flame`) that carry **no extra permissions** — purely for RP flavor, Discord name colors, and bot-driven faction-specific info. Often combined with a bot that auto-assigns faction roles via reaction roles.

**Functional roles remain identical to Template 2.** Cosmetic roles sit at the bottom of the hierarchy (below Bot) and carry zero permissions.

---

## Bot Permission Reference

### Avrae (D&D 5e)
Required permissions: Read Messages, Send Messages, Embed Links, Manage Messages, Attach Files, Add Reactions, Use External Emoji, Read Message History.

Assign via a dedicated `@Bots` role. Never grant Administrator.

### Dice Maiden (system-agnostic)
Minimal: Read Messages, Send Messages, Embed Links.

### Apollo (scheduling)
Read Messages, Send Messages, Embed Links, Add Reactions.

---

## Permission Hierarchy Principle

Role order (highest to lowest) matters in Discord. A higher role's permissions override a lower role's denials. Always keep:

```
Admin > DM > Co-DM > Player > Spectator > Bot > @everyone > (cosmetic roles)
```

DM must be below Admin so Admin can override if needed. DM must be above Player so DM-only channel denials on @everyone/Player stick.

---

## Sources

- Necropticon.com — "How Do I Set Up a TTRPG/D&D Gaming Server on Discord?" (June 2025)
- GM Craft Tavern — "How to Run DnD on Discord" (role design, channel setup)
- Selena Houle (Medium) — "How to Set Up a Discord Server for DnD" (March 2020, widely referenced)
- Reddit r/DnD — Discord server template threads
- Reddit r/DMAcademy — role hierarchy discussions
- D&D Beyond Forums — community Discord setup Q&A
- Avrae.io — official documentation
