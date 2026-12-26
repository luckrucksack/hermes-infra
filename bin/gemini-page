#!/usr/bin/env python3
"""gemini-page - read the current Gemini web conversation from Safari.

Read-only door onto Safari's accessibility tree through cua-driver.  It never
reads cookies, never handles credentials, never sends Apple events, and never
clicks, types, submits, or changes browser settings.  If Safari is already
showing a Gemini window it reads that window (so an open conversation is not
navigated away); otherwise it opens https://gemini.google.com in Safari.

    gemini-page

Exit 0: transcript written, path printed.
Exit 2: cannot check (no window, not signed in, unreadable or truncated tree).
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time

DRIVER = os.environ.get("CUA_DRIVER") or "/Users/chriscoon/.local/bin/cua-driver"
if not os.path.exists(DRIVER):
    DRIVER = shutil.which("cua-driver") or "cua-driver"
URL = "https://gemini.google.com"
SESSION = "gemini-page"
TRANSCRIPT_DIR = os.path.expanduser("~/.hermes/transcripts/2026-12-22")
CALL_TIMEOUT = 30
POLL_SECONDS = 60
MAIN_MIN_X = 300

# Text that is page furniture, not message content.  Kept deliberately narrow:
# anything a user might plausibly say is left in.
CHROME_TEXT = {
    "Ask Gemini",
    "Where should we start?",
    "Meet Gemini, your personal AI assistant",
    "Gems are now in Settings",
    "You can view your Gems here while they transition to skills.",
    "Google Terms",
    "Google Privacy Policy",
    "Opens in a new window",
    "and the",
    "apply. Gemini is AI and can make mistakes.",
}

SIDEBAR_MARKERS = (
    "search chats", "recent chats", "new chat", "library", "images", "scheduled",
    "daily brief", "settings", "google account:",
)


def die(code, msg):
    print(f"gemini-page: {msg}", file=sys.stderr)
    sys.exit(code)


def driver(tool, args, timeout=CALL_TIMEOUT):
    try:
        p = subprocess.run([DRIVER, "call", tool, json.dumps(args)],
                           capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        die(2, f"cua-driver not found (looked for {DRIVER!r})")
    except subprocess.TimeoutExpired:
        die(2, f"cua-driver {tool} timed out after {timeout}s")
    out = (p.stdout or "").strip()
    if not out:
        die(2, f"cua-driver {tool} returned nothing (stderr: {(p.stderr or '').strip()[:200]})")
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        die(2, f"cua-driver {tool} returned non-JSON: {out[:200]}")
    if isinstance(d, dict) and d.get("status") == "refused":
        die(2, f"cua-driver refused {tool}: {json.dumps(d.get('refusal'))}")
    return d


def list_windows():
    return driver("list_windows", {}).get("windows", [])


def read_window(win, max_elements=2500, timeout_ms=30000):
    args = {
        "pid": win["pid"],
        "window_id": win["window_id"],
        "include_screenshot": False,
        "max_elements": max_elements,
        "timeout_ms": timeout_ms,
        "session": SESSION,
        "tree_format": "both",
    }
    d = driver("get_window_state", args)
    return d.get("structuredContent") or d


def is_gemini_url(value):
    v = (value or "").strip().lower()
    return v.startswith("https://gemini.google.com") or v.startswith("gemini.google.com")


def window_is_gemini(state):
    for e in state.get("elements") or []:
        if e.get("role") in ("AXTextField", "AXSearchField"):
            if is_gemini_url(e.get("value")):
                return True
    for e in state.get("elements") or []:
        if e.get("role") == "AXWebArea" and "gemini" in (e.get("label") or "").lower():
            return True
    return False


def find_safari_gemini():
    wins = [w for w in list_windows() if w.get("app_name") == "Safari"]
    wins.sort(key=lambda w: -(w["bounds"]["width"] * w["bounds"]["height"]))
    for w in wins:
        st = read_window(w, max_elements=800, timeout_ms=15000)
        if window_is_gemini(st):
            return w, st
    return None, None


def ensure_safari_gemini():
    win, st = find_safari_gemini()
    if win is not None:
        return win, st
    subprocess.run(["open", "-a", "Safari", URL], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + POLL_SECONDS
    while time.time() < deadline:
        time.sleep(2)
        win, st = find_safari_gemini()
        if win is not None:
            return win, st
    die(2, "no Safari window on gemini.google.com appeared within 60s")


def full_read(win):
    st = read_window(win, max_elements=2500, timeout_ms=30000)
    if not st.get("truncated"):
        return st
    return read_window(win, max_elements=6000, timeout_ms=30000)


def descendants(elements, root_idx):
    kids = {}
    for e in elements:
        p = e.get("parent_index")
        if p is not None:
            kids.setdefault(p, []).append(e)
    out = []

    def walk(i):
        for c in sorted(kids.get(i, []), key=lambda e: e["element_index"]):
            out.append(c)
            walk(c["element_index"])

    walk(root_idx)
    return out


def web_area(state):
    areas = [e for e in state.get("elements") or [] if e.get("role") == "AXWebArea"]
    if not areas:
        return None
    areas.sort(key=lambda e: -((e.get("frame") or {}).get("w", 0) *
                              (e.get("frame") or {}).get("h", 0)))
    return areas[0]


def has_sidebar(elements, web_idx):
    for e in elements:
        if e["element_index"] == web_idx:
            continue
        f = e.get("frame") or {}
        if (f.get("x") or 0) >= MAIN_MIN_X:
            continue
        lab = " ".join((e.get("label") or e.get("title") or e.get("value") or "").lower().split())
        if any(m in lab for m in SIDEBAR_MARKERS):
            return True
    return False


def main_elements(state, area):
    els = descendants(state.get("elements") or [], area["element_index"])
    if has_sidebar(state.get("elements") or [], area["element_index"]):
        els = [e for e in els if (e.get("frame") or {}).get("x", 0) >= MAIN_MIN_X]
    return els


def text_of(e):
    if e.get("role") == "AXTextArea":
        v = e.get("value")
        return v if isinstance(v, str) else ""
    return e.get("label") or e.get("title") or ""


def clean(text):
    return " ".join((text or "").split())


def extract_blocks(state, area):
    blocks = []
    for e in main_elements(state, area):
        role = e.get("role")
        if role not in ("AXStaticText", "AXHeading", "AXTextArea"):
            continue
        text = clean(text_of(e))
        if not text or text in CHROME_TEXT:
            continue
        if role == "AXHeading":
            kind = "USER"
        elif role == "AXTextArea":
            kind = "USER"
        else:
            kind = "MESSAGE"
        # The web tree repeats a heading in its own AXStaticText child; keep one.
        if blocks and blocks[-1][1] == text:
            continue
        blocks.append((kind, text))
    return blocks


def page_url(state):
    for e in state.get("elements") or []:
        if e.get("role") in ("AXTextField", "AXSearchField"):
            v = e.get("value")
            if isinstance(v, str) and v.startswith(("http://", "https://", "gemini.google.com")):
                return v
    return URL


def has_signin_button(state, area):
    for e in descendants(state.get("elements") or [], area["element_index"]):
        if e.get("role") in ("AXButton", "AXPopUpButton"):
            lab = (e.get("label") or "").strip().lower()
            if lab == "sign in":
                return True
    return False


def write_transcript(state, win, blocks, area_idx):
    os.makedirs(TRANSCRIPT_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(TRANSCRIPT_DIR, f"gemini-page-{ts}.md")
    url = page_url(state)
    title = win.get("title") or state.get("window_title") or "Google Gemini"
    stamp = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# Gemini web page: current conversation",
        "",
        f"Source: {url}",
        f"Method: read-only accessibility tree of Safari via cua-driver "
        f"(AXWebArea, then AXStaticText/AXHeading/AXTextArea in page order). "
        f"No cookies, no credentials, no Apple events, no clicks, no typing, "
        f"no submissions. The page's own signed-in session was used; the tool "
        f"did not sign in.",
        f"Captured: {stamp}",
        f"Window: Safari {title!r} (pid {win['pid']}, window {win['window_id']})",
        f"Blocks: {len(blocks)} in page order. The web accessibility tree does "
        f"not expose which speaker wrote each block, so blocks are not labelled "
        f"USER/GEMINI.",
        "",
        "---",
        "",
    ]
    for i, (kind, text) in enumerate(blocks, 1):
        lines.append(f"## MESSAGE {i}")
        lines.append("")
        lines.append(text)
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    return path


def main():
    win, st = ensure_safari_gemini()
    st = full_read(win)
    if not st.get("elements") or not (st.get("tree_markdown") or "").strip():
        die(2, "the Safari window's accessibility tree is empty or unreadable")
    area = web_area(st)
    if area is None:
        die(2, "the Safari window has no web area; the Gemini page did not render")
    blocks = extract_blocks(st, area)
    if not blocks:
        if has_signin_button(st, area):
            die(2, "Safari is not signed in to Google (the page shows a Sign in button); no thread to read")
        die(2, "no conversation visible in the current Safari tab")
    path = write_transcript(st, win, blocks, area["element_index"])
    print(path)


if __name__ == "__main__":
    main()
