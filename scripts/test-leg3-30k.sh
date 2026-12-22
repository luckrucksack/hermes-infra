#!/usr/bin/env bash
# test-leg3-30k.sh — can a candidate provider actually carry a full agent turn?
#
# Sends ONE request shaped like a real Hermes chat turn: a system prompt, ~30k
# tokens of context, and two tool schemas. Then answers in one verdict line.
#
# PASS requires ALL of:
#   HTTP 200, no error payload, prompt_tokens >= 28000,
#   finish_reason == "tool_calls", and at least one tool call whose name is one
#   of the two offered tools and whose arguments parse as JSON.
# A 200 with finish_reason "length" and no tool call is a FAIL: answering is not
# the same as being able to act. (2026-12-14: glm-5.3-flash returned exactly that
# and an earlier version of this script passed it — a gate weaker than the
# requirement is a false green, the same class as `hermes fallback check --live`
# calling a 413-on-every-turn leg "ready".)
#
#   ./test-leg3-30k.sh <base_url> <key> <model> [max_tokens]
#
#   ./test-leg3-30k.sh https://integrate.api.nvidia.com/v1 "$NVIDIA_API_KEY" nvidia/nemotron-3-ultra-550b-a55b
#   ./test-leg3-30k.sh https://inference-api.nousresearch.com/v1 "$NOUS_KEY" upstage/solar-mini-4-5:free
#   ./test-leg3-30k.sh https://api.groq.com/openai/v1 "$GROQ_API_KEY" openai/gpt-oss-120b   # expected: 413
#
# Exit 0 = carries a full agent turn. 1 = does not. 2 = response unreadable.
set -u
BASE="${1:?base url, e.g. https://integrate.api.nvidia.com/v1}"
KEY="${2:?api key}"
MODEL="${3:?model id}"
MAXTOK="${4:-200}"

WORK=$(mktemp -d "${TMPDIR:-/tmp}/leg3-XXXXXX")
BODY="$WORK/body.json"
OUT="$WORK/out.json"

python3 - "$MODEL" "$MAXTOK" > "$BODY" <<'PY'
import json, sys
filler = "Maintenance log: north pump house inspected, seals replaced, flow rate nominal. " * 2000
tools = [
    {"type": "function", "function": {"name": "read_file", "description": "Read a file",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "run_tests", "description": "Run the test suite",
     "parameters": {"type": "object", "properties": {"scope": {"type": "string"}}}}},
]
body = {
    "model": sys.argv[1],
    "messages": [
        {"role": "system", "content": "You are a coding agent. Use the tools provided when asked."},
        {"role": "user", "content": filler + "\n\nNow: read /Users/chriscoon/.hermes/config.yaml, "
         "then run the tests for the model module. Use the tools you have."},
    ],
    "max_tokens": int(sys.argv[2]), "temperature": 0, "tools": tools,
}
json.dump(body, open("/dev/stdout", "w"))
PY

START=$(python3 -c 'import time;print(time.time())')
HTTP=$(curl -s -m 240 -o "$OUT" -w '%{http_code}' "$BASE/chat/completions" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d @"$BODY")
ELAPSED=$(python3 -c "import time;print('%.2f'%(time.time()-$START))")
echo "HTTP $HTTP  ${ELAPSED}s  model=$MODEL  max_tokens=$MAXTOK"

python3 - "$OUT" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception as e:
    print("VERDICT: FAIL (unreadable body —", e, ")"); raise SystemExit(2)
if "error" in d:
    print("ERROR:", json.dumps(d["error"])[:300])
    print("VERDICT: FAIL (provider returned an error)"); raise SystemExit(1)

u = d.get("usage", {}) or {}
ch = (d.get("choices") or [{}])[0]
m = ch.get("message", {}) or {}
finish = ch.get("finish_reason")
raw = m.get("tool_calls") or []

valid = []
for t in raw:
    fn = (t or {}).get("function") or {}
    name = fn.get("name") or ""
    args = fn.get("arguments")
    try:
        json.loads(args if isinstance(args, str) else json.dumps(args))
        ok_json = True
    except Exception:
        ok_json = False
    if name in ("read_file", "run_tests") and ok_json:
        valid.append(name)

print("prompt_tokens=%s completion=%s cost=%s finish=%s"
      % (u.get("prompt_tokens"), u.get("completion_tokens"), u.get("cost", "n/a"), finish))
print("tool_calls=%d valid=%d %s" % (len(raw), len(valid), valid))
if m.get("content"):
    print("content:", (m["content"] or "").strip().replace("\n", " ")[:180])

reasons = []
if (u.get("prompt_tokens") or 0) < 28000:
    reasons.append("prompt was not 30k")
if finish != "tool_calls":
    reasons.append("finish=%s, not tool_calls" % finish)
if not valid:
    reasons.append("no valid parsed tool call")

if reasons:
    print("VERDICT: FAIL (%s)" % "; ".join(reasons)); raise SystemExit(1)
print("VERDICT: PASS (finish=tool_calls, %d valid tool call(s), 30k prompt)" % len(valid))
raise SystemExit(0)
PY
RC=$?
rm -rf "$WORK"
exit $RC
