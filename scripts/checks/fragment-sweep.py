#!/usr/bin/env python3
"""Fragment sweep — reference-integrity check after deletions/refactors.

Finds the debris a bulk deletion leaves behind:
  A. Scripts importing packages that no longer exist (broken by a prune).
  B. Docs referencing files that no longer exist (scripts, backups, docs).
  C. Cron jobs pointing at missing scripts.
  D. Scripts using env vars that aren't in .env.

Usage: python3 fragment-sweep.py [--json]
Exit 0 always (it is a reporter). Run after any bulk delete; fix findings
by hand, then re-run until clean. Stdlib only.
"""

import ast
import json
import os
import re
import sys
from importlib.util import find_spec

HOME = os.path.expanduser("~")
SCRIPTS = os.path.join(HOME, ".hermes", "scripts")
WORKSPACE = os.path.join(HOME, "workspace")
BACKUPS = os.path.join(HOME, ".hermes", "backups")
ENV = os.path.join(HOME, ".hermes", ".env")
JOBS = os.path.join(HOME, ".hermes", "cron", "jobs.json")
ARCH = os.path.join(HOME, ".hermes", "ARCHITECTURE.md")

LOCAL_MODS = {f[:-3] for f in os.listdir(SCRIPTS) if f.endswith(".py")}

STDLIB = {
    "abc","argparse","array","ast","asyncio","base64","binascii","bisect","builtins","bz2",
    "calendar","cgi","cmath","cmd","codecs","collections","colorsys","compileall","concurrent",
    "configparser","contextlib","contextvars","copy","copyreg","csv","ctypes","curses","dataclasses",
    "datetime","decimal","difflib","dis","email","encodings","enum","errno","faulthandler","fcntl",
    "filecmp","fileinput","fnmatch","fractions","ftplib","functools","gc","getopt","getpass","gettext",
    "glob","graphlib","gzip","hashlib","heapq","hmac","html","http","imaplib","importlib","inspect",
    "io","ipaddress","itertools","json","keyword","linecache","locale","logging","lzma","mailbox",
    "mailcap","marshal","math","mimetypes","mmap","modulefinder","multiprocessing","netrc","nis",
    "nntplib","numbers","operator","optparse","os","pathlib","pdb","pickle","pickletools","pipes",
    "pkgutil","platform","plistlib","poplib","posix","posixpath","pprint","profile","pstats","pty",
    "pwd","py_compile","pyclbr","pydoc","queue","quopri","random","re","readline","reprlib","resource",
    "rlcompleter","runpy","sched","secrets","select","selectors","shelve","shlex","shutil","signal",
    "site","smtplib","socket","socketserver","sqlite3","ssl","stat","statistics","string","stringprep",
    "struct","subprocess","sys","sysconfig","syslog","tabnanny","tarfile","tempfile","termios","textwrap",
    "this","threading","time","timeit","tkinter","token","tokenize","tomllib","trace","traceback",
    "tracemalloc","tty","turtle","types","typing","unicodedata","unittest","urllib","uu","uuid","venv",
    "warnings","wave","weakref","webbrowser","wsgiref","xml","xmlrpc","zipapp","zipfile","zipimport",
    "zlib","zoneinfo",
}
# Known Hermes-internal / runtime-injected names (not installed as top-level pkgs)
KNOWN_EXTRA = {
    "hermes_tools", "memory_tencentdb", "kanban", "cua_driver", "dotenv",
}

def _missing_imports(fn, path):
    found = []
    try:
        tree = ast.parse(open(path, encoding="utf-8").read())
    except SyntaxError:
        return ["syntax error"]
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module.split(".")[0]]
        for n in names:
            if n in LOCAL_MODS or n in STDLIB or n in KNOWN_EXTRA:
                continue
            try:
                if find_spec(n) is None:
                    found.append("missing import: %s" % n)
            except (ValueError, ModuleNotFoundError):
                found.append("missing import: %s" % n)
    return found

def check_imports():
    probs = []
    for fn in sorted(os.listdir(SCRIPTS)):
        if not fn.endswith(".py"):
            continue
        path = os.path.join(SCRIPTS, fn)
        for p in _missing_imports(fn, path):
            probs.append((fn, p))
    return probs

def check_doc_refs():
    probs = []
    pat = re.compile(r"([\w.-]+\.(?:py|sh|zip|plist|json|md|ts))")
    skip = re.compile(r"(deleted|removed|pruned|superseded|gone|retired|trash)", re.I)
    # Top-level workspace artifacts only — nested dirs are separate projects
    # with their own file trees and produce false positives.
    docs = [os.path.join(WORKSPACE, f) for f in os.listdir(WORKSPACE) if f.endswith(".md")]
    if os.path.exists(ARCH):
        docs.append(ARCH)
    known = [SCRIPTS, BACKUPS, WORKSPACE,
             os.path.join(HOME, ".hermes"),
             os.path.join(HOME, ".hermes", "profiles")]  # incl. ttrpg profile
    PRUNE = {".git", "venv", "node_modules", "__pycache__", "dist", "build",
             ".venv", "site-packages", "backups", "logs", "checkpoints",
             "state-snapshots", "audio_cache", "camofox-browser", "embedding-server"}
    for extra in (os.path.join(HOME, ".hermes", "hermes-agent"),
                  os.path.join(HOME, ".hermes", "webui"),
                  os.path.join(HOME, "hermes-webui")):
        if os.path.isdir(extra):
            known.append(extra)
    known_files = set()
    for k in known:
        if os.path.isfile(k):
            known_files.add(os.path.basename(k))
            continue
        if not os.path.isdir(k):
            continue
        for root, dirs, files in os.walk(k):
            dirs[:] = [d for d in dirs if d not in PRUNE]
            known_files.update(files)
    for d in docs:
        try:
            lines = open(d, encoding="utf-8").read().splitlines()
        except Exception as exc:
            probs.append((os.path.basename(d), 0, "unreadable: %s" % exc))
            continue
        for ln, line in enumerate(lines, 1):
            if skip.search(line):
                continue
            for m in pat.findall(line):
                if m in known_files:
                    continue
                probs.append((os.path.basename(d), ln, "dangling ref: %s" % m))
    return probs

def check_cron_scripts():
    probs = []
    if not os.path.exists(JOBS):
        return probs
    try:
        data = json.load(open(JOBS, encoding="utf-8"))
    except Exception as e:
        return [("jobs.json", "unreadable: %s" % e)]
    jobs = data.get("jobs", data if isinstance(data, list) else [])
    for j in jobs:
        if not isinstance(j, dict):
            continue
        s = j.get("script")
        if s and not os.path.exists(os.path.join(SCRIPTS, s)):
            probs.append((j.get("name", "?"), "cron script missing: %s" % s))
    return probs

def check_env_vars():
    probs = []
    if not os.path.exists(ENV):
        return probs
    env_keys = set()
    for line in open(ENV, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            env_keys.add(line.split("=", 1)[0])
    pat = re.compile(r"(?:os\.environ(?:\.get)?\(|getenv\(|environ\[)\s*[\"']([A-Z_]+)[\"']")
    injected = {"HERMES_TENANT", "HERMES_KANBAN_WORKSPACE", "HERMES_KANBAN_TASK"}
    skip_scripts = {"dm-consolidate.py"}  # ttrpg-profile owned; its env lives in the ttrpg profile
    for dp, ds, fs in os.walk(SCRIPTS):
        ds[:] = sorted(d for d in ds if d not in ("__pycache__", "tests", "runbooks"))
        for fn in sorted(fs):
            if not fn.endswith((".py", ".sh")) or fn in skip_scripts:
                continue
            fpath = os.path.join(dp, fn)
            rel = os.path.relpath(fpath, SCRIPTS)
            try:
                txt = open(fpath, encoding="utf-8").read()
            except Exception as exc:
                probs.append((rel, "unreadable: %s" % exc))
                continue
            for v in pat.findall(txt):
                if v not in env_keys and v not in injected:
                    probs.append((rel, "env var not in .env: %s" % v))
    return probs

def main():
    results = {
        "imports": check_imports(),
        "doc_refs": check_doc_refs(),
        "cron_scripts": check_cron_scripts(),
        "env_vars": check_env_vars(),
    }
    total = sum(len(v) for v in results.values())
    if "--json" in sys.argv:
        print(json.dumps(results, indent=1))
        return
    print("=== fragment sweep ===  %d finding(s)\n" % total)
    for k, v in results.items():
        print("[%s] %d" % (k, len(v)))
        for row in v:
            print("   ", " | ".join(str(x) for x in row))
    print()

if __name__ == "__main__":
    main()
