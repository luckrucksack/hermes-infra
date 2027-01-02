#!/usr/bin/env python3
"""chatgpt-door - read the user's ChatGPT conversations from the command line.

Read-only door onto the ChatGPT account the Codex app is signed into on this Mac.
The account's own plan token is read from ~/.codex/auth.json and used as a bearer
against chatgpt.com/backend-api, the same host and credential ~/.hermes/bin/ask
already uses for one-shot questions.  Nothing is written, nothing is sent, and no
credential is ever printed: the token stays in this process's memory.

    chatgpt-door list                     # conversations, newest first
    chatgpt-door list --json
    chatgpt-door list --search prose      # filter on title
    chatgpt-door read 0                   # newest conversation, full transcript
    chatgpt-door read 6b26f635-a938-...   # by id
    chatgpt-door read "Generic Prose"     # title substring (must be unambiguous)
    chatgpt-door read 0 --json            # {requested, id, title, create_time, blocks}

Exit codes: 0 ok, 2 cannot check (no/unreadable auth.json, no plan sign-in, the
account endpoint refused or was unreachable), 3 the conversation was not found or
the title matched more than one, 4 the conversation could not be opened.
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime

try:  # piping into head/tail should end quietly, not with a BrokenPipeError
    import signal
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
except (ImportError, AttributeError, ValueError):
    pass

AUTH_PATH = os.path.expanduser("~/.codex/auth.json")
BASE = "https://chatgpt.com/backend-api"
PAGE = 100
TIMEOUT = int(os.environ.get("CHATGPT_DOOR_TIMEOUT", "60"))
USER_AGENT = "codex-cli/0.0.0"
ORIGINATOR = "codex_cli_rs"


def die(code, msg):
    print(f"chatgpt-door: {msg}", file=sys.stderr)
    sys.exit(code)


def credentials():
    try:
        with open(AUTH_PATH) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        die(2, f"{AUTH_PATH} is missing: no ChatGPT plan sign-in on this machine")
    except (OSError, json.JSONDecodeError) as err:
        die(2, f"{AUTH_PATH} is unreadable: {err}")
    tokens = data.get("tokens") or {}
    if not tokens.get("access_token"):
        die(2, f"{AUTH_PATH} carries no access token: sign in to the ChatGPT/Codex app")
    if data.get("auth_mode") != "chatgpt":
        die(2, f"auth_mode is {data.get('auth_mode')!r}, which is not the plan path")
    return tokens["access_token"], tokens.get("account_id") or ""


def get(path, access, account):
    """One GET against chatgpt.com/backend-api. Returns (status, body-text)."""
    req = urllib.request.Request(
        BASE + path,
        headers={
            "Authorization": "Bearer " + access,
            "chatgpt-account-id": account,
            "User-Agent": USER_AGENT,
            "originator": ORIGINATOR,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT,
                                    context=ssl.create_default_context()) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", "replace")
        if err.code == 401:
            die(2, "the account token was refused (HTTP 401): open the ChatGPT/Codex app "
                   "or run ~/.hermes/bin/ask chatgpt once to refresh it")
        if err.code == 404:
            return 404, body
        die(2, f"the account endpoint answered HTTP {err.code}: {body[:200]}")
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        die(2, f"chatgpt.com unreachable: {err}")


def fetch_all(access, account):
    items, offset = [], 0
    while True:
        status, body = get(f"/conversations?offset={offset}&limit={PAGE}&order=updated",
                           access, account)
        if status != 200:
            die(2, f"conversation list refused (HTTP {status}): {body[:200]}")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            die(2, f"conversation list was not JSON: {body[:200]}")
        batch = payload.get("items") or []
        items.extend(batch)
        if not batch or len(items) >= payload.get("total", 0):
            break
        offset += PAGE
    return items


def fetch_conversation(cid, access, account):
    status, body = get(f"/conversation/{cid}", access, account)
    if status == 404:
        die(4, f"the account has no conversation {cid}")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        die(2, f"conversation {cid} was not JSON: {body[:200]}")


def blocks_of(conv):
    """Walk the conversation's node map into ordered {who, text} blocks."""
    mapping = conv.get("mapping") or {}
    children = {}
    roots = []
    for nid, node in mapping.items():
        parent = node.get("parent")
        if parent:
            children.setdefault(parent, []).append(nid)
        else:
            roots.append(nid)
    order, seen = [], set()

    def walk(start):
        # Iterative on purpose: a long conversation is a parent chain as deep
        # as its message count, and recursion blew Python's limit at ~1000
        # nodes (RecursionError, a traceback instead of the documented exit 4).
        stack = [start]
        while stack:
            nid = stack.pop()
            if nid in seen:
                continue
            seen.add(nid)
            order.append(nid)
            kids = children.get(nid)
            if kids:
                stack.extend(reversed(kids))

    for nid in sorted(roots):
        walk(nid)
    for nid in mapping:
        walk(nid)

    blocks = []
    for nid in order:
        message = (mapping.get(nid) or {}).get("message")
        if not message:
            continue
        role = ((message.get("author") or {}).get("role")) or ""
        if role not in ("user", "assistant", "tool"):
            continue
        parts = ((message.get("content") or {}).get("parts")) or []
        text = "\n".join(p for p in parts if isinstance(p, str)).strip()
        if not text:
            continue
        who = {"user": "Chris", "assistant": "ChatGPT", "tool": "tool"}[role]
        blocks.append({"who": who, "role": role, "create_time": message.get("create_time"),
                       "text": text})
    return blocks


def pick(items, what):
    """Resolve an index, an id or a title substring to one conversation."""
    if re.fullmatch(r"\d+", what):
        idx = int(what)
        if idx >= len(items):
            die(3, f"index {idx} is past the end of the list ({len(items)} conversations)")
        return items[idx]
    for item in items:
        if item.get("id") == what:
            return item
    needle = what.lower()
    hits = [i for i in items if needle in (i.get("title") or "").lower()]
    if not hits:
        die(3, f"no conversation matches {what!r}")
    exact = [i for i in hits if (i.get("title") or "").lower().strip() == needle.strip()]
    if len(exact) == 1:
        return exact[0]
    if len(hits) > 1:
        lines = "\n".join(f"  {i.get('id')}  {fmt_title(i.get('title'))}" for i in hits[:10])
        die(3, f"{what!r} matches {len(hits)} conversations:\n{lines}")
    return hits[0]


def fmt_title(value):
    return re.sub(r"\s+", " ", value or "").strip()


def fmt_time(value):
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M %Z")
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return when.astimezone().strftime("%Y-%m-%d %H:%M %Z")
    except ValueError:
        return value[:16].replace("T", " ")


def cmd_list(args):
    access, account = credentials()
    items = fetch_all(access, account)
    if args.search:
        needle = args.search.lower()
        items = [i for i in items if needle in (i.get("title") or "").lower()]
    if args.limit:
        items = items[:args.limit]
    if args.json:
        print(json.dumps([{"index": n, "id": i.get("id"), "title": i.get("title"),
                           "create_time": i.get("create_time"),
                           "update_time": i.get("update_time")}
                          for n, i in enumerate(items)], indent=1))
        return 0
    for n, item in enumerate(items):
        print(f"[{n}] {fmt_time(item.get('create_time'))}  {item.get('id')}  "
              f"{fmt_title(item.get('title'))}")
    return 0


def cmd_read(args):
    access, account = credentials()
    items = fetch_all(access, account)
    item = pick(items, args.what)
    conv = fetch_conversation(item["id"], access, account)
    blocks = blocks_of(conv)
    if not blocks:
        die(4, f"conversation {item['id']} opened but carried no readable messages")
    if args.json:
        print(json.dumps({"requested": args.what, "id": item["id"],
                          "title": conv.get("title"), "create_time": conv.get("create_time"),
                          "update_time": conv.get("update_time"), "blocks": blocks}, indent=1))
        return 0
    print(f"# {fmt_title(conv.get('title'))}")
    print(f"# id {item['id']}  created {fmt_time(conv.get('create_time'))}  "
          f"updated {fmt_time(conv.get('update_time'))}  {len(blocks)} messages")
    for block in blocks:
        print()
        print(f"## {block['who']}")
        print(block["text"])
    return 0


def main():
    ap = argparse.ArgumentParser(prog="chatgpt-door", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("list", help="conversations, newest first")
    pl.add_argument("--json", action="store_true")
    pl.add_argument("--limit", type=int, default=0)
    pl.add_argument("--search", default=None, help="filter on the title")
    pl.set_defaults(func=cmd_list)
    pr = sub.add_parser("read", help="one conversation, full transcript")
    pr.add_argument("what", nargs="?", default="0",
                    help="index, conversation id, or an unambiguous title substring")
    pr.add_argument("--json", action="store_true")
    pr.set_defaults(func=cmd_read)
    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
