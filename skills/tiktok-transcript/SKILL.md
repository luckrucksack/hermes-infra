---
name: tiktok-transcript
description: "Use when a TikTok video link arrives and the words are wanted: a complete timestamped transcript, saved to disk."
version: 1.0.0
author: Chris Coon
license: MIT
tags: [tiktok, transcript, yt-dlp, whisper-cpp, local]
metadata:
  hermes:
    tags: [tiktok, transcript, yt-dlp, whisper-cpp, local]
---

# A TikTok link in, the full transcript out

## When to Use

A TikTok URL is pasted and the ask is for what is said. Deliver every word in order,
timestamped, to a file. No summary, no highlights, no key points: a summary of a
transcript is the one answer that makes the job useless.

This skill is the transcript path only. It does not watch the video, describe the
screen, read on-screen text, or summarize. If the ask is visual, this is the wrong tool.

One URL or several in a single message. All downloads and transcription stay on the
MacBook. No API keys, no paid service, nothing uploaded.

## What it does

`scripts/transcribe.py` runs the whole job per URL:

1. Ask yt-dlp for the platform's captions, without downloading media.
2. If captions exist, parse them into timestamped lines.
3. If not, download audio only, convert to 16 kHz mono, and transcribe with the local
   whisper.cpp model on Metal.
4. Write a Markdown transcript and clean up the media.

Captions win because they are the speaker's own text and cost no compute. Whisper is
the fallback, not the default.

## Invocation

Natural language is enough: *"Transcript this TikTok: <url>"* or *"Get the transcript
for these three: <url1> <url2> <url3>"*.

Direct:

```bash
python3 ~/.hermes/skills/tiktok-transcript/scripts/transcribe.py URL [URL ...]
python3 ~/.hermes/skills/tiktok-transcript/scripts/transcribe.py URL --out ~/Desktop
```

Options: `--out DIR` (default `~/Transcripts`), `--language auto|en|...` (default
auto), `--model PATH`, `--keep` (leave the downloaded media for debugging).

Output is one Markdown file per URL, named from the video title with a timestamp, in
the output directory. The script prints one line per video and a final count.

## Dependencies, already on this machine

- `ffmpeg`, `whisper-cli` (`brew install whisper.cpp`), and the model
  `~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin` (574 MB, already present).
- yt-dlp with curl_cffi, fetched on demand through `uvx` so nothing installs system-wide.
- Nothing else. The script is Python standard library.

The script checks for the model and for `whisper-cli` and stops with the exact install
command if either is missing, rather than failing halfway.

## Measured on this machine

A 39-second TikTok: captions arrived in about a second. The same video through audio
plus whisper.cpp large-v3-turbo on Metal took 13.6 seconds end to end and produced the
same words. A 49-second video transcribed from captions in under a second. Rough rule:
captions near-instant, whisper roughly 3x realtime on this M1.

Both paths were run for real, not assumed. The caption output and the whisper output
for the same video were compared and agree on content.

## Pitfalls

- TikTok titles arrive truncated with a trailing `...`. That is the platform's title,
  not a bug in the script.
- Auto-captions sometimes omit punctuation or mishear a name. The script does not fix
  either. When you read the transcript, say plainly if a name looks wrong instead of
  quietly correcting it.
- yt-dlp 2026.12.x refuses curl_cffi 0.18+ and reports every impersonate target as unavailable (`Impersonate target "chrome" is not available`). The script pins `curl-cffi<0.18` in its uvx call; a hand-run `yt-dlp --impersonate chrome` needs the same pin.
- A profile URL or a photo carousel is not a video. Use the direct
  `/video/<id>` link. The script says so when yt-dlp reports no formats.
- TikTok can ask for a login. The script tells you that and points at the direct link
  or `--cookies-from-browser chrome`; it does not try to bypass anything.
- If a caption file comes back empty, the script treats it as a failure and falls back
  to audio rather than writing an empty transcript.
- The model is 574 MB. It is already downloaded here; on a fresh machine, download it
  once before relying on the fallback. Disk is tight on this Mac, so the script deletes
  all media after each video and keeps only the transcript. Use `--keep` only when
  debugging.
- Run this from the `terminal` tool, never from `execute_code`: the kernel's `PATH`
  lacks `~/.local/bin`, so `yt-dlp` looks missing and the run dies with "yt-dlp is
  missing" even though it is installed.
- Check `~/Transcripts/` for the source URL first. The same link asked twice writes a
  second file, so remove the duplicate you just made instead of leaving two copies.

## Errors you will see

- `That video is private, deleted, or unavailable in your region.` The link is wrong
  for the account, or the video is gone.
- `TikTok is asking for a login...` The post needs a session. Try the direct link.
- `yt-dlp saw no video on that page.` It was a profile or a carousel, not a video.
- A missing model or `whisper-cli` stops the run before any download, with the install
  command in the message.

## Output shape

```
# Transcript

**Source:** <url>
**Title:** <title>
**Method:** platform captions | whisper.cpp (local)
**Length:** 01:23
**Words:** 412

[00:00] First line, merged from the short caption cues.
[00:07] Next line.
```

Cues are merged into readable lines at sentence boundaries, each carrying the time its
first word was spoken. The raw cue count is still printed in the run summary.
