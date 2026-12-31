#!/bin/bash
# check-model-retired — is a model id fragment really gone from this machine?
#
# Usage:  check-model-retired.sh <fragment>      e.g. check-model-retired.sh <model-id-piece>
#         check-model-retired.sh --json <fragment>
#
# A model can be named in more places than a config file: profile configs, scripts,
# the session rows in state.db (the desktop API hands sessions.model to every resumed
# run as session_model), the profile state.db files, the webui model caches, and the
# LLM router's live chain. A check that reads only the configs reports a retired model
# as gone while it is still being billed, so this walks every one of those layers.
#
# Three kinds of hit, kept apart in the output because they call for opposite actions:
#   LIVE      a place that decides what runs next — a config primary (model.default,
#             an alias, an auxiliary slot's model, a provider block), a script code line,
#             a session pin (state.db sessions.model / model_config), router leg 0.
#             Any hit fails this check (exit 1).
#   DECLARED  a hit that sits ONLY in a fallback position (fallback_providers,
#             auxiliary.<slot>.fallback_chain, the router's chain beyond leg 0, a
#             comment line in a script) AND whose provider
#             is listed in ~/.hermes/aux-rail-policy.json `fallback_legs`. The declared
#             rail allows those legs as fallbacks, so these are reported, never fail.
#             An unreadable/missing policy file allows nothing (every hit is LIVE).
#   HISTORY   the record of what already ran: state.db session_model_usage (the billing
#             ledger, summarised, never dumped) and backups (*.pre-*, *.bak*, *.orig,
#             *~). These are never rewritten and never fail the check.
#
# Exit: 0 clean, 1 a LIVE hit, 2 a layer could not be read (never reported as clean).
set -uo pipefail

frag=""; json=0
for arg in "$@"; do
  case "$arg" in
    --json) json=1 ;;
    -h|--help) sed -n '2,26p' "$0"; exit 0 ;;
    *) [ -z "$frag" ] && frag="$arg" ;;
  esac
done
if [ -z "$frag" ]; then echo "usage: $(basename "$0") <model-id-fragment>" >&2; exit 64; fi

H="$HOME/.hermes"
F="$frag" HOMEDIR="$H" JSONMODE="$json" python3 - <<'PY'
import glob, json, os, re, sqlite3, sys, time, urllib.request

H = os.environ["HOMEDIR"]
frag = os.environ["F"]
jsonmode = os.environ.get("JSONMODE") == "1"
live, declared, hist, unchecked = [], [], [], []
add = lambda bucket, item: bucket.append(item)
home = lambda p: p.replace(os.path.expanduser("~"), "~", 1) if p.startswith(os.path.expanduser("~")) else p

# --- the declared rail's allowed fallback providers ---------------------------------
policy_path = os.path.join(H, "aux-rail-policy.json")
legs = set()
try:
    pol = json.load(open(policy_path, encoding="utf-8"))
    legs = {str(x) for x in (pol.get("fallback_legs") or []) if isinstance(x, str)}
except Exception as e:
    add(unchecked, "policy   %s unreadable (%s) — fallback legs unknown, every hit treated LIVE"
        % (home(policy_path), type(e).__name__))

MODEL_KEY = re.compile(r"(^|\.)(model|models|model_ids|default|fallback)$", re.I)
PROVIDER_MODEL = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9][A-Za-z0-9._:/@+-]*$")
HEX = re.compile(r"^[0-9a-f]{16,}$", re.I)
MODEL_TOKEN = re.compile(r"([A-Za-z0-9_.-]+)/[A-Za-z0-9][A-Za-z0-9._:/@+-]*")

def looks_like_model(path, value):
    """A model name lives under a model-ish key or carries a provider/model shape.
    A 64-char hash that happens to contain the fragment (usage fingerprints do) is
    not a model, and a check that cries wolf on one is worse than no check."""
    if HEX.match(value):
        return False
    return bool(MODEL_KEY.search(path)) or bool(PROVIDER_MODEL.match(value))

# --- YAML-ish config classification (line based: no yaml dependency) ----------------
def indent_of(line):
    return len(line) - len(line.lstrip(" "))

def key_of(line):
    s = line.strip()
    if s.startswith("- "):
        s = s[2:].strip()
    m = re.match(r"^([A-Za-z0-9_.-]+)\s*:", s)
    return m.group(1) if m else None

def ancestors(lines, idx):
    """Enclosing key names of line idx, innermost first, by indentation."""
    chain, cur, i = [], indent_of(lines[idx]), idx - 1
    while i >= 0 and cur > 0:
        l = lines[i]
        if l.strip():
            ind = indent_of(l)
            if ind < cur:
                k = key_of(l)
                if k:
                    chain.append(k)
                cur = ind
        i -= 1
    return chain

def config_hits(path):
    """Split a config file's fragment hits into live and declared-fallback."""
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    live_hits, ok = [], []
    for i, l in enumerate(lines):
        if frag not in l:
            continue
        anc = [a.lower() for a in ancestors(lines, i)]
        prov = ""
        if i > 0:
            pm = re.match(r"^\s*-?\s*provider:\s*['\"]?([A-Za-z0-9_.:-]+)", lines[i - 1])
            if pm:
                prov = pm.group(1)
        if not prov:
            m = MODEL_TOKEN.search(l)
            prov = m.group(1) if m else ""
        fallback_ctx = any(a in ("fallback_providers", "fallback_chain") for a in anc) or (
            "chain" in anc and "model" in anc and "profiles" in anc)
        if fallback_ctx and prov in legs:
            ok.append(prov)
        else:
            live_hits.append((i + 1, l.strip()[:110]))
    return live_hits, sorted(set(ok))

# 1) the nine configs (fleet.yaml is scanned too, but it no longer carries a
#    model chain: that moved to each profile's config.yaml)
configs = [os.path.join(H, "config.yaml")] + sorted(glob.glob(os.path.join(H, "profiles/*/config.yaml")))
if os.path.isfile(os.path.join(H, "fleet.yaml")):
    configs.append(os.path.join(H, "fleet.yaml"))
for f in configs:
    if not os.path.isfile(f):
        continue
    lh, ok = config_hits(f)
    if lh:
        add(live, "config   %s  (%d live hit) line %d: %s" % (home(f), len(lh), lh[0][0], lh[0][1]))
    if ok:
        add(declared, "config   %s  (%d hit) fallback position(s), provider %s — declared fallback leg"
            % (home(f), sum(1 for l in open(f, encoding='utf-8', errors='replace') if frag in l), ",".join(ok)))

# 2) config backups in ~/.hermes root (history)
for f in sorted(set(glob.glob(os.path.join(H, "config.yaml.bak*")) + glob.glob(os.path.join(H, "config.yaml.pre-*"))
                    + glob.glob(os.path.join(H, "*.pre-update.*")))):
    if os.path.isfile(f):
        n = sum(1 for l in open(f, encoding="utf-8", errors="replace") if frag in l)
        if n:
            add(hist, "backup   %s  (%d hit)" % (home(f), n))

# 3) scripts under ~/.hermes/scripts  (backups and runbooks are history; comments and
#    router fallback legs beyond leg 0 are the declared rail; other code is LIVE)
def script_lines_hit(path):
    live_lines, ok = [], 0
    for i, l in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        if frag not in l:
            continue
        s = l.strip()
        if s.startswith("#") or s.startswith("//") or s.startswith("*") or s.startswith("/*"):
            ok += 1
            continue
        parsed = False
        if "CHAIN" in s and "," in s and ":" in s:
            val = s.split("=", 1)[1].strip().strip("\"'") if "=" in s else ""
            leg_ok = True
            for idx, leg in enumerate([x for x in val.split(",") if x.strip()]):
                if frag in leg:
                    prov = leg.split(":", 1)[0].strip()
                    if idx == 0 or prov not in legs:
                        leg_ok = False
                    parsed = True
            if parsed and leg_ok:
                ok += 1
                continue
        if not parsed:
            live_lines.append((i, s[:110]))
    return live_lines, ok

if os.path.isdir(os.path.join(H, "scripts")):
    for root, _dirs, files in os.walk(os.path.join(H, "scripts")):
        for name in files:
            f = os.path.join(root, name)
            if name.endswith(".log") or name.endswith(".pyc"):
                continue
            try:
                text = open(f, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            if frag not in text:
                continue
            base = os.path.basename(f)
            if base.endswith((".bak", "~", ".orig")) or ".bak-" in base or ".pre-" in base:
                add(hist, "backup   %s  (%d hit)" % (home(f), text.count(frag)))
            elif "/runbooks/" in f:
                add(hist, "doc      %s  (%d hit) describes it, does not set it" % (home(f), text.count(frag)))
            else:
                lh, ok = script_lines_hit(f)
                if lh:
                    add(live, "script   %s  (%d live hit) line %d: %s" % (home(f), len(lh), lh[0][0], lh[0][1]))
                if ok:
                    add(declared, "script   %s  (%d hit) comment or router fallback leg — declared rail" % (home(f), ok))

# 4) state.db (and every profile state.db): sessions is live configuration,
#    session_model_usage is the ledger
dbs = [os.path.join(H, "state.db")] + sorted(glob.glob(os.path.join(H, "profiles/*/state.db")))
def q(con, sql, args=()):
    return con.execute(sql, args).fetchall()

for db in dbs:
    if not os.path.isfile(db):
        continue
    label = home(db) if db == os.path.join(H, "state.db") else "profile " + home(db)
    if not os.access(db, os.R_OK):
        add(unchecked, "state.db %s unreadable — layer not inspected" % label)
        continue
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=10)
    except Exception as e:
        add(unchecked, "state.db %s open failed: %s" % (label, e))
        continue
    try:
        for sid, model in q(con, "select id, model from sessions where instr(coalesce(model,''), ?) > 0", (frag,)):
            add(live, "sessions.model %s [%s] = %s" % (sid, label, model))
        for sid, raw in q(con, "select id, model_config from sessions where instr(coalesce(model_config,''), ?) > 0", (frag,)):
            keys = []
            try:
                def walk(o, path=""):
                    if isinstance(o, dict):
                        for k, v in o.items():
                            walk(v, path + "." + k)
                    elif isinstance(o, list):
                        for i, v in enumerate(o):
                            walk(v, path + "[%d]" % i)
                    elif isinstance(o, str) and frag in o and looks_like_model(path, o):
                        keys.append(path.lstrip(".") + "=" + o)
                walk(json.loads(raw))
            except Exception:
                keys = ["<unparsed model_config>"]
            if keys:
                add(live, "sessions.model_config %s [%s]  %s" % (sid, label, "; ".join(keys)[:160]))
        try:
            rows = q(con, "select session_id, model, sum(api_call_count), min(first_seen), max(last_seen) from session_model_usage "
                         "where instr(model, ?) > 0 group by session_id, model order by max(last_seen) desc", (frag,))
        except Exception:
            rows = []
        if rows:
            calls = sum((r[2] or 0) for r in rows)
            models = sorted({r[1] for r in rows})
            first = min((r[3] or 0) for r in rows); last = max((r[4] or 0) for r in rows)
            f = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "?"
            add(hist, "ledger   session_model_usage [%s]  %d row(s), %d session(s), %d call(s), model(s)=%s, %s .. %s"
                % (label, len(rows), len({r[0] for r in rows}), calls, ",".join(models), f(first), f(last)))
            for sid, model, c, _, ls in rows[:3]:
                add(hist, "ledger     most recent: %s  %s  calls=%d  %s" % (sid, model, c or 0, f(ls)))
    except Exception as e:
        add(unchecked, "state.db %s read failed: %s" % (label, e))
    finally:
        con.close()

# 5) webui model caches (not the session transcripts living beside them)
for f in sorted(glob.glob(os.path.join(H, "webui/models_cache*.json"))):
    n = sum(1 for l in open(f, encoding="utf-8", errors="replace") if frag in l)
    if n:
        add(live, "cache    %s  (%d hit)" % (home(f), n))

# 6) the router's live chain: a leg naming the fragment is the declared rail only
#    when it is NOT leg 0 and its provider is in fallback_legs
try:
    with urllib.request.urlopen("http://127.0.0.1:8430/health", timeout=5) as r:
        health = r.read().decode("utf-8", "replace")
    if frag in health:
        chain = []
        try:
            chain = json.loads(health).get("chain") or []
        except Exception:
            chain = []
        if chain:
            bad = []
            for idx, leg in enumerate(chain):
                prov, model = (str(leg[0]), str(leg[1])) if isinstance(leg, (list, tuple)) and len(leg) >= 2 else ("", "")
                if frag in prov or frag in model:
                    if idx == 0 or prov not in legs:
                        bad.append("%s:%s" % (prov, model))
            if bad:
                add(live, "router   /health chain leg serves it as primary or undeclared: %s" % ", ".join(bad))
            else:
                add(declared, "router   /health chain names it as a fallback leg only — declared rail (%s)" % health.strip()[:160])
        else:
            add(unchecked, "router   /health mentions it but the chain could not be parsed: %s" % health.strip()[:120])
except Exception:
    add(unchecked, "router   /health unreachable on :8430 — layer not inspected")

# --- output -------------------------------------------------------------------------
if jsonmode:
    print(json.dumps({"fragment": frag, "fallback_legs": sorted(legs), "live": live, "declared": declared,
                      "history": hist, "unchecked": unchecked, "live_count": len(live),
                      "declared_count": len(declared), "history_count": len(hist), "unchecked_count": len(unchecked)}))
    sys.exit(1 if live else (2 if unchecked else 0))

print("check-model-retired: fragment='%s'   (%s)" % (frag, time.strftime("%Y-%m-%d %H:%M")))
print()
print("LIVE — decides what runs next; any hit fails this check (%d)" % len(live))
print("  (none)" if not live else "\n".join("  " + x for x in live[:40]))
if len(live) > 40:
    print("  ... and %d more (run with --json for the full list)" % (len(live) - 40))
print()
print("DECLARED RAIL — fallback-only positions the policy allows (fallback_legs: %s); reported, never fails (%d)"
      % (",".join(sorted(legs)) or "none readable", len(declared)))
print("  (none)" if not declared else "\n".join("  " + x for x in declared[:40]))
if len(declared) > 40:
    print("  ... and %d more (run with --json for the full list)" % (len(declared) - 40))
print()
print("HISTORY — the record of what already ran; never fails (%d)" % len(hist))
print("  (none)" if not hist else "\n".join("  " + x for x in hist[:40]))
if len(hist) > 40:
    print("  ... and %d more (run with --json for the full list)" % (len(hist) - 40))
if unchecked:
    print()
    print("COULD NOT CHECK — not inspected, so not reported clean (%d)" % len(unchecked))
    print("\n".join("  " + x for x in unchecked))
print()
if live:
    print("VERDICT: FAIL — %d live reference(s) to '%s'" % (len(live), frag)); sys.exit(1)
if unchecked:
    print("VERDICT: INCOMPLETE — no live hit, but %d layer(s) unread" % len(unchecked)); sys.exit(2)
print("VERDICT: PASS — nothing live names '%s'; %d declared-rail and %d history record(s) kept" % (frag, len(declared), len(hist)))
sys.exit(0)
PY
