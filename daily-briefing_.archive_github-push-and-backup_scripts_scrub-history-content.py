#!/usr/bin/env python3
"""Strip content from every file in a checked-out revision.

Intended to run under `git filter-branch --tree-filter`, once per commit:

    cat > /tmp/patterns.txt <<'PATTERNS'
    kill:    ^\\s*echo "2\\. Play 'The Demo Title'"$
    heredoc: cat\\s*>\\s*\\S*sample_adventure\\S*\\s*<<
    sub:     \\bmorwen\\b => <pc>
    PATTERNS

    export FILTER_BRANCH_SQUELCH_WARNING=1
    git filter-branch --force \\
      --tree-filter 'python3 /path/to/scrub-history-content.py /tmp/patterns.txt' \\
      --prune-empty --tag-name-filter cat -- --all

Pattern file: one rule per line; blank lines and `#` comments ignored.
  kill:    <regex>           drop every whole line matching it (case-insensitive)
  heredoc: <regex>           drop a heredoc BLOCK starting at a matching line,
                             through its terminator line (EOF / "EOF" / indented)
  sub:     <regex> => <repl> replace matches in place (keeps the line usable)

Use `heredoc:` for scripts that GENERATE the thing being removed
(`cat > .../sample_x.json << 'EOF'`) — dropping only the filename line leaves the
generated content in the revision.

Keep every pattern PRECISE (the filename form, the quoted title). A bare phrase
can also match a rules file that prohibits the thing you are removing, and
stripping that removes the guard rail.

Always exits 0: a non-zero exit aborts the entire rewrite.
"""
import os
import re
import sys

TERMINATOR = re.compile(r'^\s*"?EOF"?\s*$')


def load(path):
    kill, heredoc, subs = [], [], []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("kill:"):
                kill.append(re.compile(line[5:].strip(), re.I))
            elif line.startswith("heredoc:"):
                heredoc.append(re.compile(line[8:].strip(), re.I))
            elif line.startswith("sub:"):
                body = line[4:].strip()
                if "=>" not in body:
                    print(f"bad sub rule (needs '=>'): {line}", file=sys.stderr)
                    continue
                pat, rep = body.split("=>", 1)
                subs.append((re.compile(pat.strip(), re.I), rep.strip()))
            else:
                print(f"unrecognized rule ignored: {line}", file=sys.stderr)
    return kill, heredoc, subs


def scrub(kill, heredoc, subs):
    changed = 0
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(root, name)
            try:
                with open(path, encoding="utf-8") as fh:
                    lines = fh.read().split("\n")
            except (UnicodeDecodeError, OSError):
                continue  # binary or unreadable: not ours to rewrite
            out, i, dirty = [], 0, False
            while i < len(lines):
                line = lines[i]
                if any(p.search(line) for p in heredoc):
                    i += 1
                    while i < len(lines) and not TERMINATOR.match(lines[i]):
                        i += 1
                    i += 1  # consume the terminator
                    dirty = True
                    continue
                if any(p.search(line) for p in kill):
                    i += 1
                    dirty = True
                    continue
                new = line
                for pat, rep in subs:
                    if pat.search(new):
                        new = pat.sub(rep, new)
                        dirty = True
                out.append(new)
                i += 1
            if dirty:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(out))
                changed += 1
    if changed:
        print(f"scrubbed {changed} file(s)")


def main():
    if len(sys.argv) != 2:
        print("usage: scrub-history-content.py <patterns-file>", file=sys.stderr)
        return 0
    scrub(*load(sys.argv[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
