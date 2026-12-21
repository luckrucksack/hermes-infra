# Live-session ops — GM seat (pause, verification, iPad, character picker)

Depth behind the "Live-session ops" section of SKILL.md. Verified against
Foundry v14.365 source and a live Delta Green table.

## Pause / unpause — "MISSION PAUSED" (Delta Green) / "GAME PAUSED" (core)

The pause toggle (`register("core", "pause")`) is **GM-only**
(`restricted: true`), bound to **Space**, DEFERRED precedence — and there is
**no clickable control** in the v14 UI (the overlay is drawn from
`client/applications/ui/game-pause.mjs`; no template). Clear it by focusing
the GM client's game window and pressing **Space**. Player seats cannot
toggle it, so a paused table is never the player's fault; a sleeping client
shows a stale banner until it refreshes/reconnects, and a world can come up
ALREADY paused at launch — check at session start.

## Clearing the pause from automation (CUA driver)

`press_key` against the game window can report `unverifiable` and still (not)
land — never trust the report. Verify TWO ways:

1. `~/.hermes/logs/foundry.log` gains `Toggling game pause status to false`.
2. A fresh `get_window_state` AX scan shows no element containing `PAUSED`
   (the banner is a labeled element while up).

Non-fronting/background delivery was the variant that actually landed here;
blind foreground presses silently no-oped. `get_window_state` takes an
optional `screenshot_out_file` arg and reports it back as
`screenshot_file_path`.

## Audit semantics (verified v14.365 source, 2026-09-29)

Server side, the ONLY pause mutation is in `dist/components/activity.mjs`
(`Activity.pause()`): it acts only when `e.user.isGM` and logs
`Toggling game pause status to <bool>` for every GM toggle; non-GM attempts
are silently ignored (no log, no change). Client side,
`keyboard-manager.mjs#testContext` skips any binding where
`restricted && !game.user.isGM`. So:

- players CANNOT pause (never attribute a pause to a player's taps/keys);
- the log is a COMPLETE audit of pause changes (exactly one `to false` line =
  exactly one clear);
- a visible banner with NO `to true` line means the world came up
  already-paused (pause state is carried in world data — a stale flag can
  survive into a new session).

## iPad "Undo Typing" popup is iPadOS, not the game

The recurring "Undo Typing" dialog on iPad is the system shake-to-undo (device
motion — shaking, setting down, picking up — or the 3-finger double-tap
gesture). It is unrelated to Foundry/Hermes and cannot pause anything.
Permanent fix: Settings → Accessibility → Touch → Shake to Undo → OFF;
interim: dismiss with Cancel. Do not chase it as a game bug.

## User Configuration → "Player Character" picker (v14 `user-config.mjs`)

Lists only WORLD actors the target user can `OBSERVER` (actors already
assigned to other users show but are disabled); it is a picker, not a type-in
box, and it builds its options on OPEN — after creating an actor, reopen the
sheet. An empty picker = zero eligible actors exist (new worlds have none).
Before telling a player to self-serve an actor, confirm `core.permissions`
`ACTOR_CREATE` includes their role (this world: `[1,3,4]` = players allowed).

## Session-start checklist

- `/api/status` → `active:true`, `world:deltagreen`, `users` matches who is
  actually connected.
- No `PAUSED` banner (or explain the stale flag).
- The adventure module's compendium is present if the session depends on it
  (module delivery check: `references/setup-api.md`).
