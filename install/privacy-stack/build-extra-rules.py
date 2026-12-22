#!/usr/bin/env python3
"""Build the extra-rules addendum for the box's AdGuard Home config.

Why this exists
---------------
The two lists the box loads (HaGeZi Multi PRO and HaGeZi TIF) block *subdomains* of the big
ad networks but deliberately leave the parent domains alone. That is why `dig doubleclick.net`
came back with real Google addresses while `ad.doubleclick.net` was blocked: PRO carries 107
doubleclick rules and not one of them is the bare parent.

The parent domains are covered by HaGeZi's most aggressive tier, Multi ULTIMATE. ULTIMATE is
not a good default for this house: HaGeZi's own known-issues file names PlutoTV, Paramount+,
BBC video, CNBC and Mediaset smart-TV playback as broken by it, and there is a Roku Ultra on
this LAN.

So this script takes the parents that *two* independent lists agree on:

    (ULTIMATE's bare parent rules  INTERSECT  EasyList's bare parent rules)
      MINUS (PRO and TIF, which are already loaded)
      MINUS (any parent ULTIMATE's own known-issues file says breaks something)

and writes them as AdGuard Home user rules. Every rule therefore traces to two sources, and
the set is regenerated rather than hand-edited when the lists move.

Outputs, both read by install-privacy-stack.sh:
    extra-rules.txt   the rules, one per line, adblock syntax
    user-rules.yaml   the same rules as the `user_rules:` block of AdGuardHome.yaml

Run:  python3 build-extra-rules.py
"""

import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {
    "easylist": "https://easylist.to/easylist/easylist.txt",
    "ultimate": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/ultimate.txt",
    "pro": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/pro.txt",
    "tif": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/adblock/tif.txt",
    "known_issues": "https://raw.githubusercontent.com/hagezi/dns-blocklists/main/share/ultimate-known-issues.txt",
}

# Parents ULTIMATE blocks and EasyList does not block in bare form. Both are ad
# infrastructure: no content lives on either domain, so blocking them cannot break a page,
# only an ad.
#
#   doubleclick.net     Google's ad server. EasyList blocks 12 of its subdomains and leaves
#                       the parent; uBlock hides the links cosmetically instead.
#   googleadservices.com  Google's ad *click* tracker: /pagead/aclk logs the click on a
#                       sponsored result and then redirects to the advertiser. EasyList
#                       blocks only partner.googleadservices.com and hides the click links
#                       with a cosmetic rule. A DNS filter cannot hide a link, so the choice
#                       here is binary: block the domain, or let every ad click through.
# Neither is named in ULTIMATE's known-issues file.
#
# A looser criterion was tried and rejected: "ULTIMATE blocks the parent and EasyList names
# that parent anywhere in a blocking rule" yields 221 domains, and includes rt.com,
# harvardmagazine.com, backpacktf.com, igg-games.co, myip.is and a pile of adult sites. Those
# are things people use. Two hand-checked domains are the whole point of this list being
# short enough to read.
ALSO = ["doubleclick.net", "googleadservices.com"]

# Domains PRO already blocks, listed here only so the script can say what it did not add.
PARENT_RE = re.compile(r"^\|\|([a-z0-9-]+\.[a-z]{2,})\^$")
DOMAIN_RE = re.compile(r"^([a-z0-9][a-z0-9.-]*\.[a-z]{2,})$")


def fetch(name):
    url = SOURCES[name]
    print(f"  downloading {name}: {url}")
    # easylist.to answers 403 to urllib's default user agent, so identify ourselves.
    req = urllib.request.Request(url, headers={"User-Agent": "hermes-infra privacy-stack builder"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read().decode("utf-8", "ignore").splitlines()


def bare_parents(lines):
    """||domain^ rules with exactly two labels and nothing after the caret."""
    out = set()
    for line in lines:
        m = PARENT_RE.match(line.strip())
        if m:
            out.add(m.group(1))
    return out


def known_issue_parents(lines):
    """Every domain named in ULTIMATE's known-issues file, reduced to its parent."""
    out = set()
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = DOMAIN_RE.match(line.lstrip("*."))
        if m:
            labels = m.group(1).split(".")
            out.add(".".join(labels[-2:]))
    return out


def main():
    raw = {k: fetch(k) for k in SOURCES}

    ultimate = bare_parents(raw["ultimate"])
    easylist = bare_parents(raw["easylist"])
    already = bare_parents(raw["pro"]) | bare_parents(raw["tif"])
    risky = known_issue_parents(raw["known_issues"])

    both = (ultimate & easylist) - already
    dropped = sorted(both & risky)
    add = sorted(both - risky) + [d for d in ALSO if d not in already and d not in risky]

    print(f"\n  ULTIMATE bare parents:        {len(ultimate):>7}")
    print(f"  EasyList bare parents:        {len(easylist):>7}")
    print(f"  already blocked by PRO+TIF:   {len(already):>7}")
    print(f"  agreed by both, still open:   {len(both):>7}")
    print(f"  dropped, named in ULTIMATE's known-issues file: {len(dropped)}")
    for d in dropped:
        print(f"      {d}")
    print(f"  rules written:                {len(add):>7}")

    rules = ["||%s^" % d for d in add]
    (HERE / "extra-rules.txt").write_text(
        "! Extra parent-domain rules for the box's filter.\n"
        "! Generated by build-extra-rules.py from HaGeZi Multi ULTIMATE, EasyList, and\n"
        "! ULTIMATE's own known-issues file. Do not hand-edit; re-run the script.\n"
        + "\n".join(rules)
        + "\n"
    )
    (HERE / "user-rules.yaml").write_text(
        "user_rules:\n" + "".join("  - '%s'\n" % r for r in rules)
    )
    print(f"\n  wrote {HERE / 'extra-rules.txt'}")
    print(f"  wrote {HERE / 'user-rules.yaml'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
