#!/usr/bin/env bash
# Post-update verification for the memory-dream additions (one command).
#
#   ~/.hermes/skills/memory-dream/scripts/verify-contract.sh
#   ... --strict     # treat a degraded embedding path as a failure too
#
# Checks every dependency this skill relies on against the live install, so an
# update that moves a column, a key, a port or a table name is caught here
# instead of silently doing nothing. Read-only: nothing is written.
#
# Exit 0 all good (or only the known embedding warning), 1 a hard dependency
# broke, 3 the store is unreachable.

set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
DB="${MEMORY_STORE_DB:-$HOME/.memory-tencentdb/memory-tdai/vectors.db}"
[ -d "$DB" ] && DB="$DB/vectors.db"
URL="${TDAI_GATEWAY_URL:-http://127.0.0.1:8420}"
STRICT=0
[ "${1:-}" = "--strict" ] && STRICT=1

fails=0
warns=0
ok()   { printf 'PASS  %s\n' "$1"; }
bad()  { printf 'FAIL  %s\n' "$1"; fails=$((fails+1)); }
warn() { printf 'WARN  %s\n' "$1"; warns=$((warns+1)); }

echo "== memory-dream contract verification =="
echo "store: $DB"
echo "sidecar: $URL"
echo

# 1. store present and readable
if [ ! -f "$DB" ]; then
  bad "store not found at $DB"
  echo; echo "verdict: FAILED (store missing)"; exit 3
fi
ok "store file present ($(du -h "$DB" | cut -f1))"

# 2. schema + metadata_json integrity (columns, JSON shape, key names)
schema_out=$("$PY" - "$DB" <<'PY'
import json, sqlite3, sys
db = sys.argv[1]
need = {"l1_records": {"record_id","content","type","priority","scene_name","metadata_json"},
        "l0_conversations": {"record_id","session_key","role","message_text"},
        "l1_fts": None}
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
problems = []
tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
for t in need:
    if t not in tables:
        problems.append(f"table {t} missing")
if "l1_records" in tables:
    cols = {r[1] for r in con.execute("pragma table_info(l1_records)")}
    missing = need["l1_records"] - cols
    if missing: problems.append(f"l1_records missing columns {sorted(missing)}")
if "l1_fts" in tables:
    try:
        con.execute("select record_id from l1_fts limit 1").fetchall()
    except sqlite3.Error as e:
        problems.append(f"l1_fts unusable: {e}")
badjson = 0
for (m,) in con.execute("select metadata_json from l1_records"):
    if m in (None, ""): continue
    try:
        v = json.loads(m)
    except json.JSONDecodeError:
        badjson += 1; continue
    if not isinstance(v, dict): badjson += 1
if badjson: problems.append(f"{badjson} metadata_json value(s) not a JSON object")
print("; ".join(problems) if problems else "ok")
PY
)
if [ "$schema_out" = "ok" ]; then ok "schema + metadata_json parse (l1_records, l0_conversations, l1_fts)"; else bad "schema: $schema_out"; fi

# 3. live-row helper and drift
if stats=$("$PY" "$HERE/live_rows.py" --db "$DB" --stats --json 2>&1); then
  drift=$(printf '%s' "$stats" | "$PY" -c 'import json,sys; d=json.load(sys.stdin); print(d["fts_metadata_drift"])')
  if [ "$drift" = "0" ]; then ok "live_rows: metadata in step with l1_fts (drift 0)"; else warn "live_rows: $drift row(s) where l1_fts metadata is stale — run supersede.py --sync-fts <id>"; fi
else
  bad "live_rows.py failed: $stats"
fi

# 4. supersede write path, end to end, on a throwaway copy
if out=$("$PY" "$HERE/selftest.py" --db "$DB" 2>&1); then
  ok "supersede/live_rows selftest ($(printf '%s' "$out" | tail -1))"
else
  bad "selftest failed: $(printf '%s' "$out" | grep -c FAIL) check(s) — run selftest.py for detail"
fi

# 5. corpus still grounded in the store
if out=$("$PY" "$HERE/memory_eval.py" --db "$DB" --verify-grounding 2>&1); then
  ok "eval corpus grounded ($(printf '%s' "$out" | head -1))"
else
  bad "eval corpus drifted from the store: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"
fi

# 6. sidecar health + auth'd search (the retrieval path)
if health=$(curl -fsS -m 5 "$URL/health" 2>/dev/null); then
  ok "sidecar /health ok"
  if grep -q '"embeddingService":true' <<<"$health"; then
    ok "sidecar reports an embedding service"
  else
    warn "sidecar reports embeddingService:false"
  fi
else
  bad "sidecar /health unreachable at $URL"
fi

# 7. embeddings actually working (numbers, not the config flag)
out=$("$PY" "$HERE/embedding_probe.py" --db "$DB" --url "$URL" 2>&1); probe_rc=$?
msg=$(printf '%s' "$out" | grep -E 'coverage|strategies|verdict|errors in gateway' | tr '\n' ' ')
case "$probe_rc" in
  0) ok "embeddings live and fresh ($(printf '%s' "$out" | grep 'strategies seen' | cut -c1-70))" ;;
  2) warn "embeddings throttled by provider quota (429), recall is keyword-only until it resets: $msg" ;;
  *) if [ "$STRICT" = "1" ]; then bad "embeddings DEAD: $msg"; else warn "embeddings DEAD (keyword-only recall): $msg"; fi ;;
esac

# 8. eval score is measurable (not the baseline claim — just that it runs)
if out=$("$PY" "$HERE/memory_eval.py" --db "$DB" --limit 5 2>&1 | head -1); then
  ok "eval runs: $out"
else
  bad "eval run failed"
fi

echo
if [ "$fails" -gt 0 ]; then
  echo "verdict: FAILED — $fails hard dependency(ies) broken, $warns warning(s)."
  echo "Read references/update-safety.md, then fix the dependency before running a dream pass."
  exit 1
fi
echo "verdict: OK — $warns warning(s)."
exit 0
