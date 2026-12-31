#!/usr/bin/env python3
"""Extract a timestamped transcript from a TikTok video, entirely on this Mac.

Nothing is uploaded: captions come from the platform, and audio without captions
is transcribed locally by whisper.cpp. Stdlib only, plus yt-dlp, ffmpeg and
whisper-cli, which the script locates rather than assumes.

Usage:
    transcribe.py URL [URL ...] [--out DIR] [--keep] [--language LANG]
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

YT_DLP_FALLBACK = ["yt-dlp"]
WHISPER_CLI = shutil.which("whisper-cli") or "/opt/homebrew/bin/whisper-cli"
DEFAULT_MODEL = Path.home() / ".hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin"
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


def yt_dlp_cmd() -> list[str]:
    """yt-dlp needs curl_cffi for TikTok's impersonation; uvx carries it without a system install."""
    if shutil.which("yt-dlp") and importlib.util.find_spec("curl_cffi"):
        return ["yt-dlp"]
    if shutil.which("uvx"):
        # yt-dlp 2026.12.x rejects curl_cffi 0.18+ ("unsupported"), which kills every
        # impersonate target; pin below 0.18 until yt-dlp raises its ceiling.
        return ["uvx", "--quiet", "--with", "curl-cffi<0.18", "yt-dlp"]
    sys.exit("yt-dlp is missing. Install it with: uv tool install yt-dlp  (then add curl-cffi)")


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def clean_tags(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)  # <c>, <00:00:01.000>, {\an8...} ...
    return re.sub(r"\s+", " ", text).strip()


def parse_timing(line: str) -> float | None:
    m = re.search(r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->", line)
    if not m:
        return None
    h, mi, s, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / 1000


def parse_cues(text: str) -> list[tuple[float, str]]:
    """Turn a VTT or SRT file into (start_seconds, text), dropping headers and tags."""
    cues: list[tuple[float, str]] = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        start = None
        body: list[str] = []
        for ln in lines:
            if start is None:
                start = parse_timing(ln)
                continue
            if ln.strip().upper().startswith("WEBVTT") or ln.strip().upper().startswith("NOTE"):
                continue
            body.append(ln)
        if start is None or not body:
            continue
        spoken = " ".join(clean_tags(b) for b in body)
        spoken = re.sub(r"\s+", " ", spoken).strip()
        if spoken:
            cues.append((start, spoken))
    return cues


def merge_cues(cues: list[tuple[float, str]], max_chars: int = 150) -> list[tuple[float, str]]:
    """Group short caption cues into readable lines, keeping the time of the first cue."""
    merged: list[tuple[float, str]] = []
    start, text = None, []
    for cue_start, cue_text in cues:
        if start is None:
            start, text = cue_start, [cue_text]
            continue
        text.append(cue_text)
        joined = " ".join(text)
        ended = bool(re.search(r"[.!?][\"'\u201d]?\s*$", joined))
        if ended or len(joined) >= max_chars:
            merged.append((start, joined))
            start, text = None, []
    if start is not None:
        merged.append((start, " ".join(text)))
    return merged


def fmt_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def read_first_video(directory: Path) -> Path | None:
    files = sorted(directory.glob("*.vtt")) or sorted(directory.glob("*.srt"))
    return files[0] if files else None


def fetch_captions(url: str, work: Path) -> tuple[Path | None, str]:
    cmd = yt_dlp_cmd() + [
        "--impersonate", "chrome",
        "--skip-download",
        "--write-auto-subs", "--write-subs",
        "--sub-langs", "all",
        "--convert-subs", "vtt",
        "-o", str(work / "sub.%(ext)s"),
        url,
    ]
    proc = run(cmd)
    subs = read_first_video(work)
    if subs:
        return subs, "captions"
    return None, (proc.stderr or proc.stdout).strip()[-400:]


def transcribe_audio(url: str, work: Path, language: str, model: Path) -> tuple[Path | None, str]:
    audio = work / "audio.%(ext)s"
    cmd = yt_dlp_cmd() + [
        "--impersonate", "chrome",
        "-f", "bestaudio",
        "-o", str(audio),
        url,
    ]
    proc = run(cmd)
    if not list(work.glob("audio.*")):
        return None, (proc.stderr or proc.stdout).strip()[-400:]

    wav = work / "audio.wav"
    conv = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i",
                str(next(work.glob("audio.*"))), "-ac", "1", "-ar", "16000", str(wav)])
    if conv.returncode != 0:
        return None, "ffmpeg could not decode the audio: " + conv.stderr.strip()[-300:]

    out = work / "whisper"
    proc = run([WHISPER_CLI, "-m", str(model), "-f", str(wav), "-l", language,
                "-t", "8", "-mc", "192", "-osrt", "-of", str(out), "-np"])
    srt = work / "whisper.srt"
    if not srt.exists():
        return None, "whisper.cpp produced no transcript: " + (proc.stderr or "").strip()[-300:]
    return srt, "whisper.cpp"


def fetch_title(url: str, work: Path) -> str:
    proc = run(yt_dlp_cmd() + ["--skip-download", "--impersonate", "chrome",
                              "--print", "%(title)s", "-o", "t.%(ext)s", url])
    title = (proc.stdout or "").strip().splitlines()
    return title[0] if title else url


def write_transcript(url: str, title: str, cues: list[tuple[float, str]], source: str,
                    out_dir: Path, keep: bool) -> Path:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.lower()).strip("-")[:60] or "transcript"
    stamp = __import__("datetime").datetime.now().strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"{slug}-{stamp}.md"
    words = sum(len(c[1].split()) for c in cues)
    lines = [
        "# Transcript",
        "",
        f"**Source:** {url}",
        f"**Title:** {title}",
        f"**Method:** {source}",
        f"**Length:** {fmt_time(cues[-1][0]) if cues else '0:00'}",
        f"**Words:** {words}",
        "",
    ]
    lines += [f"[{fmt_time(start)}] {text}" for start, text in merge_cues(cues)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def classify_error(stderr: str) -> str:
    low = stderr.lower()
    if any(k in low for k in ("sign in", "login", "not a bot", "confirm you're not")):
        return ("TikTok is asking for a login. Try the direct /video/<id> link, "
                "or re-run with --cookies-from-browser chrome (needs Chrome signed in).")
    if ("video unavailable" in low or "video not available" in low or "removed" in low
            or "100002" in low):
        return "That video is private, deleted, or unavailable in your region."
    if "no video formats" in low:
        return ("yt-dlp saw no video on that page. A profile URL or a photo carousel "
                "will not do; use the direct /video/<id> link.")
    lines = [ln for ln in stderr.strip().splitlines() if ln.strip()]
    return lines[-1][:300] if lines else "unknown error"


def main() -> int:
    ap = argparse.ArgumentParser(description="Local transcript extractor for TikTok videos.")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--out", default=str(Path.home() / "Transcripts"))
    ap.add_argument("--language", default="auto", help="whisper.cpp language, or auto (default)")
    ap.add_argument("--model", default=str(DEFAULT_MODEL))
    ap.add_argument("--keep", action="store_true", help="keep downloaded media for debugging")
    args = ap.parse_args()

    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    model = Path(args.model).expanduser()
    if not WHISPER_CLI:
        sys.exit("whisper-cli is missing. Install with: brew install whisper.cpp")
    if not model.exists():
        sys.exit(f"whisper model not found: {model}\n"
                 "Download once with:\n  curl -L -o " + str(model) + " "
                 "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin")

    ok, failed = 0, 0
    for url in args.urls:
        work = Path(tempfile.mkdtemp(prefix="tt-transcript-"))
        try:
            title = fetch_title(url, work)
            subs, note = fetch_captions(url, work)
            if subs:
                source, path = "platform captions", subs
            else:
                audio_srt, note2 = transcribe_audio(url, work, args.language, model)
                if not audio_srt:
                    failed += 1
                    print(f"FAIL  {url}\n      {classify_error(note2)}")
                    continue
                source, path = "whisper.cpp (local)", audio_srt
            cues = parse_cues(path.read_text(encoding="utf-8", errors="replace"))
            if not cues:
                failed += 1
                print(f"FAIL  {url}\n      the subtitle file was empty")
                continue
            saved = write_transcript(url, title, cues, source, out_dir, args.keep)
            ok += 1
            print(f"OK    {source:24} {len(cues):3} cues  {saved}")
        except Exception as exc:  # noqa: BLE001 - one bad URL must not stop the batch
            failed += 1
            print(f"FAIL  {url}\n      {exc}")
        finally:
            if not args.keep:
                shutil.rmtree(work, ignore_errors=True)

    print(f"\n{ok} saved, {failed} failed. Transcripts in {out_dir}")
    return 0 if ok and not failed else (1 if ok else 2)


if __name__ == "__main__":
    raise SystemExit(main())
