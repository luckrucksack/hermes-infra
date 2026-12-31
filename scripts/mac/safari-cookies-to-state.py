#!/usr/bin/env python3
import json, os, re, struct, sys

COOKIE_FILE = os.path.expanduser("~/Library/Containers/com.apple.Safari/Data/Library/Cookies/Cookies.binarycookies")
pattern = sys.argv[1] if len(sys.argv) > 1 else r"chatgpt\.com|openai\.com|oaistatic\.com"
out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/.hermes/camofox-profiles/safari-state.json")
rx = re.compile(pattern, re.I)

data = open(COOKIE_FILE, "rb").read()
if data[:4] != b"cook":
    sys.exit("not a binarycookies file")

pages = struct.unpack(">i", data[4:8])[0]
sizes = [struct.unpack(">i", data[8 + 4 * i:12 + 4 * i])[0] for i in range(pages)]
p = 8 + 4 * pages
found = []
all_domains = set()

for size in sizes:
    page = data[p:p + size]
    p += size
    count = struct.unpack("<i", page[4:8])[0]
    offsets = [struct.unpack("<i", page[8 + 4 * i:12 + 4 * i])[0] for i in range(count)]
    for off in offsets:
        rec = page[off:]

        def field(pos):
            o = struct.unpack("<i", rec[pos:pos + 4])[0]
            end = rec.index(b"\x00", o)
            return rec[o:end].decode("utf-8", "replace")

        flags = struct.unpack("<i", rec[8:12])[0]
        domain = field(16)
        name = field(20)
        path = field(24)
        value = field(28)
        raw = 0.0
        try:
            raw = struct.unpack(">d", rec[32:40])[0]
        except Exception:
            raw = 0.0
        if raw <= 0 or raw > 1.0e10:
            expires = -1
        else:
            expires = int(raw + 978307200)
        all_domains.add(domain)
        if rx.search(domain):
            found.append({
                "name": name,
                "value": value,
                "domain": domain,
                "path": path or "/",
                "expires": expires,
                "httpOnly": bool(flags & 4),
                "secure": bool(flags & 1),
                "sameSite": "Lax",
            })

state = {"cookies": found, "origins": []}
os.makedirs(os.path.dirname(out_path), exist_ok=True)
fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as fh:
    json.dump(state, fh)

print(f"safari cookie file: {COOKIE_FILE}")
print(f"total cookies in jar: {len(all_domains)} domains")
print(f"matched {pattern}: {len(found)} cookies")
for c in found:
    print(f"  {c['domain']}{c['path']} {c['name']} (expires {c['expires']})")
print(f"wrote {out_path} mode 0600")
