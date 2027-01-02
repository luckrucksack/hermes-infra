#!/usr/bin/env python3
"""gemini-door - read the user's Gemini app conversations from the command line.

Read-only door onto /Applications/Gemini.app (com.google.GeminiMacOS) through the
macOS accessibility tree via cua-driver.  It never touches the app's data
directories, never writes anything, and never moves the cursor or raises the
window: every action is an AX press on a backgrounded window, so the app can sit
on another Space and the user's front window keeps focus.

    gemini-door list                 # recent threads: index, id, title
    gemini-door list --json
    gemini-door read 0               # newest thread, full transcript
    gemini-door read c_0a7b9e04883187a5
    gemini-door read "Oven"          # title substring
    gemini-door read 1 --json

Exit codes: 0 ok, 2 cannot check (app not running / no window / driver down),
3 the conversation was not found, 4 the app did not open it (read back failed).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

DRIVER = os.environ.get("CUA_DRIVER", "cua-driver")
APP = os.environ.get("GEMINI_APP_NAME", "Gemini")
SESSION = "gemini-door"
CALL_TIMEOUT = int(os.environ.get("GEMINI_DOOR_TIMEOUT", "180"))
# scroll point, WINDOW-LOCAL pixels (element frames are screen-global; the window
# origin comes from list_windows), inside the sidebar's visible row band
SIDEBAR_X = 100
SIDEBAR_MID_Y = 700

ROW_RE = re.compile(
    r"\[(\d+)\] AXButton \((?P<title>.+?)\) \[id=sidebar\.conversation\.(?P<cid>c_[0-9a-f]+)"
)
TITLE_RE = re.compile(r'AXWindow "(?P<title>[^"]*)"')
SKIP_ROLES = {
    "AXButton", "AXRow", "AXOutline", "AXWindow", "AXMenuBar", "AXMenuBarItem",
    "AXToolbar", "AXMenuButton", "AXScrollArea", "AXScrollBar", "AXSplitGroup",
    "AXImage", "AXProgressIndicator", "AXPopUpButton", "AXCheckBox",
}
TEXT_ROLES = {"AXHeading", "AXTextArea", "AXStaticText", "AXGroup", "AXLink"}
CHROME_LABELS = {"Ask Gemini", "Account and settings", "Search", "New chat",
                 "Toggle Sidebar", "Gemini", "Agent, New"}


def driver(tool, args):
    """One cua-driver call. Returns the parsed result dict."""
    try:
        p = subprocess.run([DRIVER, "call", tool, json.dumps(args)],
                           capture_output=True, text=True, timeout=CALL_TIMEOUT)
    except FileNotFoundError:
        die(2, f"cua-driver not found on PATH (looked for {DRIVER!r})")
    except subprocess.TimeoutExpired:
        die(2, f"cua-driver {tool} timed out after {CALL_TIMEOUT}s")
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


def die(code, msg):
    print(f"gemini-door: {msg}", file=sys.stderr)
    sys.exit(code)


def target_window():
    """The Gemini app's main window. Exit 2 when the app or the driver is unavailable.

    The app keeps phantom CGWindows that no AXWindow resolves (the minichat panel,
    a closed chat window), and a read of one returns an empty tree on purpose, so
    take the largest window that actually reads.
    """
    d = driver("list_windows", {})
    wins = [w for w in d.get("windows", []) if w.get("app_name") == APP]
    if not wins:
        die(2, f"{APP} has no window - the app is not running, or the driver cannot see it")
    wins.sort(key=lambda w: -w["bounds"]["width"] * w["bounds"]["height"])
    for w in wins:
        st = read_window(w["pid"], w["window_id"], max_elements=60, timeout_ms=8000)
        if st.get("tree_markdown"):
            return w
    die(2, f"none of {APP}'s {len(wins)} windows could be read through the "
           f"accessibility tree (ax_window_unresolved); try 'gui-ready --restart'")


def read_window(pid, wid, **over):
    args = {"pid": pid, "window_id": wid, "include_screenshot": False,
            "max_elements": 500, "timeout_ms": 25000, "session": SESSION}
    args.update(over)
    d = driver("get_window_state", args)
    return d.get("structuredContent") or d


def rows_from(tree_markdown):
    out = []
    for m in ROW_RE.finditer(tree_markdown or ""):
        title = m.group("title")
        state = None
        if title.endswith(", Ready"):
            title, state = title[:-7], "Ready"
        out.append({"index": int(m.group(1)), "id": m.group("cid"),
                    "title": title, "state": state})
    return out


def cmd_list(args):
    win = target_window()
    pid, wid = win["pid"], win["window_id"]
    st = read_window(pid, wid)
    rows = rows_from(st.get("tree_markdown"))
    title = window_title(st)
    if args.limit:
        rows = rows[: args.limit]
    if args.json:
        print(json.dumps({"app": APP, "pid": pid, "window_id": wid,
                          "window_title": title, "count": len(rows),
                          "conversations": rows}, indent=2))
        return
    if not rows:
        print("no conversations visible in the sidebar "
              "(the sidebar may be collapsed, or the list did not render)")
        return
    print(f"{APP} - {len(rows)} conversations visible (window {wid}, pid {pid})")
    print(f"open now: {title}")
    for i, r in enumerate(rows):
        mark = ">" if f" {r['title']}" in (title or "") else " "
        state = f"  [{r['state']}]" if r["state"] else ""
        print(f"{mark} {i:>3}  {r['id']}  {r['title']}{state}")


def pick(rows, want):
    if want is None:
        want = "0"
    if re.fullmatch(r"#?\d+", want):
        i = int(want.lstrip("#"))
        if 0 <= i < len(rows):
            return rows[i]
        die(3, f"index {i} out of range (0-{len(rows) - 1})")
    for r in rows:
        if r["id"] == want:
            return r
    hits = [r for r in rows if want.lower() in r["title"].lower()]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        die(3, f"no conversation matches {want!r}")
    die(3, "ambiguous title %r matches: %s" % (want, ", ".join(h["title"] for h in hits)))


def transcript(elements):
    """Text blocks in the conversation pane, in document order, chrome removed."""
    blocks, seen = [], set()
    for e in elements or []:
        role = e.get("role")
        if role in SKIP_ROLES or role not in TEXT_ROLES:
            continue
        text = e.get("label") or e.get("value") or ""
        if not isinstance(text, str):
            text = str(text)
        text = text.strip()
        if not text or text in CHROME_LABELS or text in seen:
            continue
        seen.add(text)
        if role == "AXHeading":
            blocks.append(("USER", text))
        elif role == "AXLink":
            blocks.append(("LINK", text))
        else:
            blocks.append(("GEMINI", text))
    # collapse the doubled render (a group's text repeated in its child textarea)
    out = []
    for kind, text in blocks:
        if out:
            pk, pt = out[-1]
            if kind == pk and (text.startswith(pt) or pt.startswith(text)):
                out[-1] = (kind, text if len(text) >= len(pt) else pt)
                continue
        out.append((kind, text))
    return out


def window_title(state):
    tm = state.get("tree_markdown") or ""
    m = TITLE_RE.search(tm)
    if m:
        return m.group("title")
    for e in state.get("elements") or []:
        if e.get("role") == "AXWindow":
            lab = e.get("label") or e.get("value") or ""
            return lab if isinstance(lab, str) else ""
    return ""


def title_matches(opened, shown):
    a = re.sub(r"\s+", " ", opened or "").strip().lower()
    b = re.sub(r"\s+", " ", shown or "").strip().lower()
    return bool(a) and a[:40] in b


def open_conversation(pid, wid, token, row):
    """Open a conversation by AX press; returns the post-action window state.

    A failed press still returns the observation, because the press can report
    kAXErrorCannotComplete (-25200) after the pane has already switched.
    """
    if token:
        step = {"click": {"pid": pid, "window_id": wid, "element_token": token}}
    else:
        step = {"click": {"app": APP, "role": "button", "name": row["title"]}}
    res = driver("run_steps", {
        "session": SESSION, "pid": pid, "window_id": wid,
        "steps": [step],
        "observe": {"since": None, "tree_format": "both", "max_elements": 800,
                    "timeout_ms": 30000, "include_screenshot": False},
    })
    state = (res.get("observation") or {}).get("state") or {}
    if not state:
        why = ((res.get("steps") or [{}])[0]).get("message") or res.get("failed_step")
        die(2, f"could not open {row['id']}: {why}")
    return state


def scroll_sidebar(win, direction, amount=3):
    """Wheel the sidebar. The wheel is grounded in a capture, so take one first;
    a capture raises nothing and costs the user nothing."""
    driver("get_window_state", {"pid": win["pid"], "window_id": win["window_id"],
                                "include_screenshot": True, "max_elements": 60,
                                "timeout_ms": 15000, "session": SESSION})
    driver("scroll", {"pid": win["pid"], "window_id": win["window_id"],
                      "x": SIDEBAR_X, "y": SIDEBAR_MID_Y,
                      "direction": direction, "amount": amount, "by": "line",
                      "delivery_mode": "background", "session": SESSION})


def visible_ids(state):
    return [r["id"] for r in rows_from(state.get("tree_markdown"))]


def cmd_read(args):
    win = target_window()
    pid, wid = win["pid"], win["window_id"]
    state, row, want_id, at_top = None, None, None, False
    for _ in range(24):
        st = read_window(pid, wid, tree_format="both", max_elements=800,
                         timeout_ms=30000, since=None)
        rows = rows_from(st.get("tree_markdown"))
        if not rows:
            die(2, "no conversations visible in the sidebar; open the sidebar and retry")
        row = pick(rows, want_id) if want_id else pick(rows, args.what)
        want_id = row["id"]
        opened = row["title"].split(" (")[0]
        if title_matches(opened, window_title(st)):
            # the row of the conversation already open refuses the press (-25200)
            state = st
            break
        # name-targeting makes the driver re-read the window, which survives the
        # sidebar's virtualized rows shifting between the read and the press
        for token in (None, f"{st.get('snapshot_id')}:{row['index']}"):
            got = open_conversation(pid, wid, token, row)
            if title_matches(opened, window_title(got)):
                state = got
                break
        if state:
            break
        # the row is in the AX tree but outside the sidebar's rendered band, so the
        # press cannot land: walk the sidebar from the top until the row appears
        if not at_top:
            at_top = True
            scroll_sidebar(win, "up", 30)
            continue
        before = visible_ids(st)
        scroll_sidebar(win, "down")
        time.sleep(0.8)
        if visible_ids(read_window(pid, wid)) == before:
            die(4, f"{row['id']} {row['title']!r} is not reachable by scrolling "
                   f"the sidebar; open it in the app and rerun")
    if state is None:
        die(4, f"gave up opening {row['id']} {row['title']!r} (sidebar walked to the end)")
    shown = window_title(state)
    if not title_matches(row["title"].split(" (")[0], shown):
        die(4, f"the app did not open {row['id']} (window title is {shown!r})")
    opened = row["title"].split(" (")[0]
    blocks = transcript(state.get("elements"))

    if args.json:
        print(json.dumps({"requested": row, "window_title": shown,
                          "opened": opened in (shown or ""),
                          "blocks": [{"who": k, "text": t} for k, t in blocks]},
                         indent=2))
    else:
        print(f"# {row['title']}")
        print(f"# id={row['id']}  window={shown!r}")
        print()
        for kind, text in blocks:
            label = {"USER": "USER", "GEMINI": "GEMINI", "LINK": "link"}[kind]
            body = text if kind != "LINK" else f"[{text}]"
            print(f"--- {label} ---")
            print(body)
            print()
    if args.raw:
        sys.stderr.write(state.get("tree_markdown") or "")


def main():
    ap = argparse.ArgumentParser(prog="gemini-door",
                                 description="read the Gemini app's conversations, read-only")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("list", help="recent conversations from the app sidebar")
    pl.add_argument("--json", action="store_true")
    pl.add_argument("--limit", type=int, default=0)
    pl.set_defaults(func=cmd_list)
    pr = sub.add_parser("read", help="open one conversation and print its transcript")
    pr.add_argument("what", nargs="?", default="0",
                    help="index (0 = newest), conversation id, or a title substring")
    pr.add_argument("--json", action="store_true")
    pr.add_argument("--raw", action="store_true", help="also dump the raw AX tree to stderr")
    pr.set_defaults(func=cmd_read)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
