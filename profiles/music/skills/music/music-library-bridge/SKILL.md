---
name: music-library-bridge
description: "Use when reading or curating music: YouTube Music."
version: 2.0.0
author: Music
license: MIT
metadata:
  hermes:
    tags: [Music, YouTubeMusic, CLI]
---

# Music library bridge

`music` is a single-file CLI at `~/.local/bin/music` (code in
`~/.config/music/music.py`, venv at `~/.config/music/venv`). It exposes one
backend to any agent that can run a shell command:

- `music yt ...` — YouTube Music, via `ytmusicapi` + browser-cookie auth

Full docs: `~/.config/music/README.md`.

## When to Use

Use when the task involves the owner's music: reading his YouTube Music library or
playlists, searching the catalogue, or building a new playlist from a mood or
prompt. Not for audio generation, not for ripping or downloading files.

Full docs: `~/.config/music/README.md`. Read that before debugging.

## Scope: YouTube Music only

The owner hates Apple Music and will never use it. The Music.app / AppleScript
backend was deliberately removed from this CLI (2026-12-01) — no `music local`,
no `osascript`, no Automation/TCC setup. Do not add it back, and do not suggest
Music.app as an alternative. `music local` now fails with
`invalid choice: 'local' (choose from yt)`.

## Always use `--json`

Every command takes `--json`. Parse it; never scrape the human output.

```sh
music --json yt playlists
```

## The workflow that matters

Reading the library, then writing *new* playlists:

```sh
music yt library                      # ~/.config/music/library/ytmusic_library.{json,md}
music --json yt search "moody ambient" --type songs --limit 20
music yt create "Rainy Sunday" --tracks ID1,ID2,ID3
music --json yt playlist "AI · Rainy Sunday"
```

## Hard rule — never break it

Never modify, reorder or delete an existing playlist. `add`/`remove` refuse
anything not starting with `AI · `; `create` adds the prefix itself. If a
command refuses, do not look for a flag to force it — create a new playlist.
The prefix is what lets the owner spot AI-made playlists in the YouTube Music UI.

## Pitfalls

- **Auth is cookie-based, not OAuth.** `music yt auth --headers FILE` takes
  headers copied from a `browse` request in DevTools. Nothing is stored except
  `~/.config/music/ytmusic_headers.json` (mode 600). Expired cookies show as an
  error in `music yt status`; fix is re-running `music yt auth`.
- **`yt search` and `yt playlist <public id>` work without auth**; anything
  touching the owner's own library needs the cookie file.
- **Names match case-insensitively by substring**; the playlist id form always
  works, so prefer it in scripts.

## Adding a command

`music.py` is one file, stdlib + `ytmusicapi` only. Add a `cmd_yt_*` function,
wire it in `main()` under the `yt` subparser, and use
`out(obj, args.json, lambda o: ...)` so JSON and human output stay in sync.
