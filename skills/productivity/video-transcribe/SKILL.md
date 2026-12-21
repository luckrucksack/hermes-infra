---
name: video-transcribe
description: "Use when a video link arrives: full transcript, or watch it."
version: 3.1.0
author: Hermes Agent
license: MIT
tags: [video, transcription, youtube, tiktok, instagram, podcasts, whisper, mlx, yt-dlp, gemini]
metadata:
  hermes:
    tags: [video, transcription, youtube, tiktok, instagram, podcasts, whisper, mlx, yt-dlp, gemini]
    related_skills: [ocr-and-documents, markitdown-automation]
---

# A link in, the whole spoken text out

## When to Use

A video, short or podcast link is pasted and the words are wanted. Give the entire transcript,
in order, from the first word to the last. Never a summary, never highlights, never "the key
points" — the words themselves are the deliverable, and a summary is the one answer that makes
the work useless. Only pull video (rather than audio) when the ask is about what is on screen.

Work in `~/.hermes/cache/scratch/<slug>/`. yt-dlp is not installed system-wide; run it through
`uvx` so nothing persists. Log a `df` pair around any download and delete the media when done —
this machine runs with a few GB free.

## The ladder: cheapest source of words first

Try these in order and stop at the first one that yields text. When captions and audio both come
back empty, the words are on the screen: sample frames and read them (the on-screen route below). A
clip whose text is burned into the video answers that way and no other, and an empty return there
reads as "nothing was said", which is the one wrong answer.

### 1. A caption or transcript file — free, instant, no media downloaded

**YouTube**

```bash
uvx --quiet yt-dlp --skip-download --write-auto-subs --write-subs \
  --sub-langs "en-orig,en" --convert-subs vtt "<url>"
```

Two files come back and both carry the same words: `.en.vtt` is the clean sentence-per-cue
track, `.en-orig.vtt` is the rolling-word original (inline `<00:00:04.760><c>word</c>` tags, each
cue repeating the line so far). Prefer `.en` when it exists; when only `.en-orig` lands, strip the
tags and drop the duplicated tails. Do not ask for `--sub-langs all` or `en.*` on YouTube: `all`
pulls every translated track and `en.*` pulls every English variant, and the run dies partway with
HTTP 429. `"en-orig,en"` fetches both in about six seconds with no error.

**TikTok**

```bash
uvx --quiet yt-dlp --skip-download --write-auto-subs --write-subs \
  --sub-langs all --convert-subs vtt "<url>"
```

`all` is deliberate here. TikTok lists `eng-US` in `--list-subs` and then answers "There are no
subtitles for the requested languages" if you ask for `eng-US` by name; `all` writes it.

**Apple Podcasts** — no yt-dlp at all, and the best of the lot.

An Apple link carries the show id (`.../id1200361736`). The id resolves to the public RSS feed,
and the feed may carry the publisher's own transcript:

```bash
curl -s "https://itunes.apple.com/lookup?id=<showid>" \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['results'][0]['feedUrl'])"
curl -sL "<feedUrl>" -o feed.xml
```

Then find the episode's `<item>` and read its `podcast:transcript` tag. When it is there the
transcript is exact and free — no ASR, no audio, no misheard names. Hosts that publish it, all
verified: Transistor shows (Build Your SaaS: `text/vtt`, `.srt`, `.json`, `.txt`, `text/html`),
Podnews (`text/vtt`), Buzzsprout shows (`text/html`, `application/json`), Changelog news items
(`text/html`, 777 of 1024 items). Prefer `text/plain`, then `text/vtt` or `application/json`,
then the HTML page. Simplecast-hosted shows such as The Daily carry no transcript tag at all —
that one falls through to audio.

Apple's own in-app transcript cannot be exported (about 200 words with attribution) and is not a
route.

### 2. Audio only, then an engine

When there is no caption or transcript file. Audio is 10-50x fewer bytes than video for the same
words, so never pull video for a words-only ask.

```bash
# YouTube, TikTok, Instagram, X
uvx --quiet --with curl-cffi yt-dlp --impersonate chrome --no-warnings \
  -f "bestaudio/140/best" -o "u.%(ext)s" "<url>"
ffmpeg -hide_banner -loglevel error -i u.* -ac 1 -ar 16000 u.wav -y
```

For Apple Podcasts the enclosure URL is a chain of tracking redirects
(`dts.podtrac.com/redirect.mp3/...` → `pdst.fm` → `pscrb.fm` → the real CDN). yt-dlp's generic
extractor loops on it and dies with `HTTP Error 302: Found (redirect loop detected)`. Read the
`<enclosure url=...>` out of the feed XML, unescape `&amp;` to `&`, and let curl or ffmpeg follow
the chain — both do it in seconds:

```bash
curl -sL -o u.mp3 "<enclosure-url>"        # or: ffmpeg -i "<url>" u.wav
```

### 3. The engine ladder — pick by speed, they agree on accuracy

**Fastest by a wide margin: `gemini-transcribe-1` through the Files API.** A 30:03 podcast episode
uploaded and transcribed in **10.0 seconds** — 180x realtime, against 654 s for the quickest local
engine. Free of charge on the free tier this key gets; **9.7 cents** for that half-hour if it ever
bills (45,078 audio tokens in, 5,460 text tokens out, at $1.25/$7.50 per 1M, about $0.19/hour).
`gemini-3.5-transcribe` did the same job in 18.2 s at roughly $0.27 per half-hour and is not worth
preferring. Output is punctuated and clean. Use this whenever the audio is allowed to leave the
machine; fall back to the local engines when it is not, or when the free tier answers 503.

```bash
# 1. start a resumable upload — the ?key= is required, without it the call is a bare 403
#    POST https://generativelanguage.googleapis.com/upload/v1beta/files?key=$GEMINI_API_KEY
#    headers: X-Goog-Upload-Protocol: resumable, X-Goog-Upload-Command: start,
#             X-Goog-Upload-Header-Content-Length, X-Goog-Upload-Header-Content-Type
#    read the X-Goog-Upload-URL response header
# 2. PUT the bytes to that URL with X-Goog-Upload-Command: upload, finalize
#    and X-Goog-Upload-Offset: 0; poll the returned file until state is ACTIVE
# 3. generateContent with {"file_data": {"mime_type": "...", "file_uri": "files/..."}}
```

Anything over about 20 MB has to go through that upload — inline `inline_data` is capped there,
which is a few minutes of audio. The upload is once per file; the file URI can be reused.

**Local, no upload: the Metal engines.**

Measured on this machine (Apple M1, 8 cores, 8 GB, macOS 27), The Daily 30:03 episode, one engine
at a time, no other load:

- **mlx-whisper large-v3-turbo, MLX/Metal** — 683 s for 30.05 min of audio. **22.7 s per
  audio-minute**, 2.6x realtime. ~1.6 GB of weights in the shared HuggingFace cache, and clean
  punctuated sentence-per-line output. **This is the default**: the transcript is meant to be read,
  and this is the engine whose text comes back ready to read.
- **whisper.cpp large-v3-turbo q5_0, Metal** — 654 s for the same audio. **21.8 s per
  audio-minute**, 2.8x realtime. 574 MB model in a directory you control, so it is there next
  time. Effectively the same speed as mlx (4% apart), but see the punctuation note below.
- **faster-whisper medium, int8, `cpu_threads=8`, beam 5, VAD** — 800 s for a 5-minute slice.
  **160 s per audio-minute**, 0.38x realtime. The proven fallback, and the one to avoid for long
  audio: a 90-minute podcast is about four hours of this Mac on medium, against roughly 33 minutes
  on either Metal path.

Accuracy: large-v3-turbo against medium on identical audio (120 s of Build Your SaaS) came back
**3.0% word error between them** — the two engines write the same words, and turbo costs a sixth
of the time. Use turbo. Keep faster-whisper medium as the documented fallback for when no Metal
path is available.

```bash
# mlx-whisper — the default
uvx --from mlx-whisper mlx_whisper u.wav --model mlx-community/whisper-large-v3-turbo \
  --language en --output-dir . --output-format txt --output-name out --verbose False

# whisper.cpp — same speed, smaller model, check the punctuation
whisper-cli -m ~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin \
  -f u.wav -l en -t 8 -mc 192 -otxt -of out -np
# fetch the model once if it is missing:
#   mkdir -p ~/.hermes/models/whisper && curl -L -o \
#     ~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin \
#     https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin
# containers: flac, mp3, ogg and wav only. webm/opus and m4a exit 3 with
# "read_audio_data: failed to read audio data" — transcode first:
#   ffmpeg -nostdin -y -loglevel error -i in.webm -ar 16000 -ac 1 u.wav
# an exit 3 with a usage dump means the model file is missing, not a bad flag. Check -m first.
```

**Pass `-mc 192` whenever you pass `--prompt`.** With the default unlimited context this model looped
on a 120-second file — "Leong. Leong." twelve times, replacing a sentence it then dropped from the
transcript. At 192 tokens the loop is gone, the prompt's proper nouns survive, and the dropped
sentence comes back; 128 and 160 are identical to each other and both lose that sentence. At 0 the
loop is also gone but the prompt is evicted after the first window and every proper noun regresses to
the unprompted spelling. At 224 the loop returns and the run is slower (44.5 s against 35.7 s on the
same file). `-et` is already 2.40 by default, so `-et 2.4` changes nothing.

**Check whisper.cpp's output on long files before handing it over.** On the full 30-minute file its
text came back lowercase, unpunctuated, one to three words per line — in both `-otxt` and `-osrt`
from the same run — while the identical command on 60-second and 5-minute slices of the same audio
produced punctuated sentences. It reproduced across two runs and I have no explanation for it, so
treat it as a real property of this setup rather than a fluke: mlx-whisper on the same 30-minute
file was punctuated throughout. If whisper.cpp's text looks like a word list, either re-run under
mlx-whisper or say plainly that the punctuation is missing rather than passing it off as the
transcript.

### 4. Hermes' own voice notes — the config contract

The bot's inbound voice notes are a second consumer of these engines, selected by config rather than
by a script. Measured through the live path (calling `speech/transcription/transcriber.transcribe_audio`
the way the gateway does) on 2026-12-17, both on the same 120-second file: faster-whisper medium
int8 on CPU ran 83.5 s per audio-minute warm, which is 167 s before the reply starts on a two-minute
note; whisper.cpp large-v3-turbo on Metal runs 18.3 s warm, which is 36.5 s for the same note.

Four things about that path are not guessable from the docs.

- No config key selects a managed whisper.cpp command. The bundled `whisper_cpp.py` provider is
  hard-wired to the base model and raises on anything else. The route is a named command provider:
  `stt.provider: <name>` plus `stt.providers.<name>.{type: command, command, timeout, language}`,
  where the command template takes `{input_path}`, `{output_path}` and `{language}`.
- Hermes drops `initial_prompt` for command providers — it logs "prompt unsupported" and proceeds —
  so the prompt has to be carried inside the command itself as `--prompt`.
- The command's subprocess PATH carries no `/opt/homebrew/bin`, so binaries need absolute paths.
- `unload_after_idle_seconds` is inert under a command provider. Each note spawns a fresh process,
  so nothing stays warm and every note pays the model load; budget the first call separately.

`hermes config set` writes to whichever profile the CLI has active, not to the gateway's. Pass
`-p <profile>` explicitly or the edit lands in a different bot's config.

Also drop `language="en"` for non-English audio — forcing it turns Hindi into gibberish. Give the
words back as clean prose in paragraphs, not a timestamp list, unless timestamps were asked for.
Name likely ASR errors instead of silently "fixing" them ("trunks" heard as "fronts", OSINT as
"OSN", Qwen as "Quinn"). If the audio stops mid-sentence, say the video ends there. ASR also
transcribes the pre-roll ad that a publisher's own transcript omits — that is a difference in the
source, not an error, and it is the more complete of the two.

## What is on screen — watching the video

Only when the ask is visual, or the user explicitly wants the video watched. Three routes, in
order of how often they should be reached for.

**Everyday watch: `gemini-3.8-flash` through the existing Gemini key.** It takes the video file
directly and reads frames and audio together. Verified on a real 27.9 s / 2.05 MB Instagram reel:
the answer transcribed every spoken word *and* described the on-screen UI at second-by-second
resolution, including button labels and the watermark. Observed usage: 2545 video tokens plus 42
text tokens in, 1162 answer tokens plus 1084 thinking tokens out; 27.1 s wall. Video is billed as
frames, so a 28-second clip is about a penny at the paid rate ($0.75/$3.75 per 1M through
2026-12-31, $1.50/$7.50 after) and free on the free tier. Send the file inline below ~20 MB.

**Deep look on explicit ask: `gemini-4-hydrogen`.** Free of charge on the free tier, $1.50/$7.50
paid. `gemini-4-argon` is retired and answers `404 ... no longer available to new users`. The
stronger `gemini-4-carbon` ($4.00/$20.00) and `gemini-4-neon` ($3.00/$15.00) are paid-tier only,
and this key's requests for them come back `429 ... exceeded your current quota` on the free tier
for both keys — so they are not usable until real billing is enabled on the key. Verify the model
id before promising a tier, rather than assuming from the catalog.

**Free and local, no upload: frame sampling plus `vision_analyze`.** Verified on the same reel:
sample frames and read them directly.

```bash
ffmpeg -hide_banner -loglevel error -i u.mp4 -vf "fps=1/4,scale=540:-1" frames/f%02d.jpg -y
```

Seven frames covered the whole 28 seconds and reproduced the on-screen text Gemini described. Use
this when the audio should not leave the machine, or when the video is short enough that a handful
of frames answers the question.

## Per-site notes

- **YouTube** — works anonymously. Formats come from the visionOS player API, so `-f audio/best`
  errors "Requested format is not available"; `-f "bestaudio/140/best"` works (picks opus 251).
- **TikTok** — captions come down with `--sub-langs all`; audio needs `--impersonate chrome` (with `--with curl-cffi`), since plain yt-dlp returns "No video formats found". For a transcript saved to disk with no video, frames, or summary, load the `tiktok-transcript` skill instead; it is that path and nothing else.
- **Instagram** — profile and tag pages are login-walled (`[instagram:user] Unable to extract
  data`). A single `/reel/<id>/` or `/p/<code>/` URL works anonymously: with `--impersonate
  chrome`, yt-dlp listed a 65 kbps m4a and two DASH video formats and downloaded the audio in
  under four seconds, no cookies, no login. Instagram publishes no caption file, so a reel is
  always audio plus ASR. Reach for `--cookies-from-browser chrome` only if a single post URL
  actually fails: it triggers a Keychain prompt and needs Chrome logged into Instagram, so check
  before promising it.
- **Apple Podcasts** — resolve the id to the feed first; check for `podcast:transcript` before
  touching audio.
- **X / Facebook** — same yt-dlp command and flags; Facebook video is often login-walled too.

## Pitfalls

- A profile URL's first item may be a photo carousel, which also reports "No video formats found".
  Resolve a `/video/<id>` URL, or `-F` a single post before concluding the account is blocked.
- `-f` prints the metadata even when the download fails; check for the file.
- Background anything over a couple of minutes with notify and read the log with
  `process_manage(action='log')` (the tail truncates the middle of a transcript).
- Running the faster-whisper venv from inside an agent code kernel (execute_code) dies with
  `ModuleNotFoundError: numpy._core._multiarray_umath`. The venv is fine — the kernel leaks a
  `PYTHONPATH` pointing at a Python 3.14 site-packages, so the 3.11 interpreter loads a 3.14-built
  numpy. Prefix the call with `env -u PYTHONPATH` (a plain shell has no `PYTHONPATH` and needs no
  change). Do not "repair" the venv on this evidence; a probe run in the wrong context is a false
  verdict.
- Never wrap a permission-holding command in `timeout` — the wrapper becomes the process the grant
  attaches to. Run it bare.
