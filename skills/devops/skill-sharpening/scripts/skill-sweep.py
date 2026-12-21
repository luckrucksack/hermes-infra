#!/usr/bin/env python3
"""Fleet skill sweep — OUR bespoke skills only (update-managed skills are skipped by name).

Stages: A frontmatter hygiene, B author-caps, C shell-utility prose, D missing-section,
E dangling-reference (report), F name-dir-mismatch (rename dir with --rename-dirs).
Usage: skill-sweep.py [--apply] [--rename-dirs]
"""
import os, re, sys, pathlib, collections

APPLY = "--apply" in sys.argv
RENAME = "--rename-dirs" in sys.argv
H = pathlib.Path.home() / ".hermes"

MANIFEST = set()
for l in (H / "skills/.bundled_manifest").read_text().splitlines():
    if ":" in l:
        MANIFEST.add(l.split(":", 1)[0].strip())

roots = [("canonical", H / "skills-canonical"), ("plugin", H / "plugins")]
for d in sorted((H / "profiles").glob("*/skills")):
    roots.append(("profile:" + d.parent.name, d))

SKIP = {".archive", ".curator_backups", ".git", ".hub", ".locks", "node_modules", ".venv"}
SHELL = {"grep": "search_files", "rg": "search_files", "cat": "read_file", "head": "read_file",
         "tail": "read_file", "sed": "patch", "awk": "patch",
         "find": "search_files (target='files')", "ls": "search_files (target='files')"}
FM = re.compile(r"^---\n(.*?\n)---\n", re.S)
stats, log = collections.Counter(), []


def insert_after(fm, line):
    lines = fm.splitlines(keepends=True)
    idx = 0
    for i, l in enumerate(lines):
        if l.split(":")[0].strip() in ("name", "description"):
            idx = i + 1
    lines.insert(idx, line if line.endswith("\n") else line + "\n")
    return "".join(lines)


def do_frontmatter(p, text):
    m = FM.match(text)
    if not m:
        stats["no-frontmatter"] += 1
        return text, []
    fm = m.group(1)
    have = {l.split(":")[0].strip() for l in fm.splitlines() if ":" in l}
    ch, add = [], ""
    if "version" not in have: add += "version: 0.1.0\n"
    if "author" not in have: add += "author: Hermes Agent\n"
    if "license" not in have: add += "license: MIT\n"
    if "metadata" not in have:
        cat = p.parent.parent.name
        if cat == "skills-canonical" or cat in ("skills", "plugins"): cat = "hermes"
        words = [w for w in re.split(r"[-_]", p.parent.name) if len(w) > 3][:3]
        add += f"metadata:\n  hermes:\n    tags: [{', '.join([cat] + words)}]\n"
    if add:
        text = text[:m.start(1)] + insert_after(fm, add.rstrip("\n")) + text[m.end(1):]
        ch.append("+" + " ".join(add.split())[:70])
    elif not re.search(r"^\s+tags:", fm, re.M) and re.search(r"^\s*hermes:", fm, re.M):
        text = text.replace("  hermes:\n", "  hermes:\n    tags: [hermes]\n", 1); ch.append("+tags")
    if re.search(r"^author:\s*Hermes\s*$", text, re.M):
        text = re.sub(r"^author:\s*Hermes\s*$", "author: Hermes Agent", text, flags=re.M); ch.append("author-caps")
    return text, ch


def do_shell(text):
    m = FM.match(text)
    head, body = (text[:m.end()], text[m.end():]) if m else ("", text)
    parts, hits = re.split(r"(```.*?```)", body, flags=re.S), []
    for i, seg in enumerate(parts):
        if seg.startswith("```"): continue
        for u, t in SHELL.items():
            if f"`{u}`" in seg:
                seg = seg.replace(f"`{u}`", f"`{t}`"); hits.append(u)
        parts[i] = seg
    return head + "".join(parts), sorted(set(hits))


def do_section(text):
    m = FM.match(text)
    if not m: return text, []
    head, body = text[:m.end()], text[m.end():]
    if re.search(r"^##+\s*When to [Uu]se\b", body, re.M): return text, []
    var = re.search(r"^##+\s*(When to use this skill|When to use it|When To Use|Triggers?|"
                    r"Use this when|When you use|When to use)\s*$", body, re.M | re.I)
    if var:
        return head + body[:var.start()] + "## When to Use" + body[var.end():], ["renamed-heading"]
    d = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
    desc = (d.group(1).strip().strip("\"'") if d else "").rstrip(".")
    # if the opening paragraph already states the trigger, just label it
    h1 = re.search(r"^#\s+.+$", body, re.M)
    after = body[h1.end():] if h1 else body
    para = re.search(r"\n\s*\n\s*(.{20,400}?)(\n\s*\n|$)", after, re.S)
    first = para.group(1).strip().replace("\n", " ") if para else ""
    pos = h1.end() if h1 else 0
    if re.match(r"^(Use|Load|Reach for|Trigger|When the (user|agent))", first, re.I):
        base = h1.end() if h1 else 0
        off = base + para.start(1)
        return head + body[:off] + "## When to Use\n\n" + body[off:], ["labelled-existing"]
    if not desc: return text, []
    return head + body[:pos] + f"\n\n## When to Use\n\n{desc}.\n" + body[pos:], ["inserted-section"]


for org, root in roots:
    if not root.exists(): continue
    for p in sorted(root.rglob("SKILL.md")):
        if SKIP & set(p.parts) or p.parent.name in MANIFEST: continue
        orig = text = p.read_text(encoding="utf-8", errors="ignore")
        ch = []
        text, c = do_frontmatter(p, text); ch += c
        text, c = do_shell(text); ch += ["shell:" + x for x in c]
        text, c = do_section(text); ch += c
        if text != orig:
            stats["edited"] += 1
            for c in ch: stats[c.split(":")[0]] += 1
            log.append(f"{org:22s} {p.parent.name:40s} {', '.join(ch)[:80]}")
            if APPLY: p.write_text(text, encoding="utf-8")
        m = FM.match(text)
        body = text[m.end():] if m else text
        for ref in set(re.findall(r"\((?:\./)?((?:references|scripts|assets|templates)/[A-Za-z0-9._/-]+\.(?:md|py|sh|json|yaml|yml|txt))\)", body)):
            if not (p.parent / ref).exists() and "..." not in ref:
                stats["dangling"] += 1; log.append(f"  DANGLING {p.parent.name}: {ref}")
        if m:
            n = re.search(r"^name:\s*(.+)$", m.group(1), re.M)
            nm = n.group(1).strip().strip("\"'") if n else ""
            if nm and nm != p.parent.name:
                stats["name-dir"] += 1; log.append(f"  NAME-DIR {p.parent.name} -> {nm}")
                if APPLY and RENAME and not p.parent.with_name(nm).exists():
                    p.parent.rename(p.parent.with_name(nm)); log.append("    renamed")

print(f"{'APPLIED' if APPLY else 'DRY'} — {stats['edited']} skills edited")
for k, v in stats.most_common(): print(f"  {v:4d}  {k}")
print("\n".join(log[:200]))
