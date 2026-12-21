#!/bin/bash
# Hermes 24h token spend audit — OpenRouter + DeepSeek balance + agent.log aggregation.
# Usage: ./token-audit.sh [hours]   (default 24)
# Reads keys from ~/.hermes/.env at runtime — never hardcode credentials.
# Rate defaults are OpenRouter-listed proxies for deepseek-v4-flash ($/M tokens);
# override via env: MISS_RATE HIT_RATE OUT_RATE. Exact billing: platform.deepseek.com.
HOURS=${1:-24}
ENV_FILE=~/.hermes/.env
LOG=~/.hermes/logs/agent.log
MISS_RATE=${MISS_RATE:-0.14}
HIT_RATE=${HIT_RATE:-0.028}
OUT_RATE=${OUT_RATE:-0.28}

echo "=== 1. OpenRouter usage (authoritative) ==="
K=$(grep -E '^OPENROUTER_API_KEY=' "$ENV_FILE" | head -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
if [ -n "$K" ]; then
  curl -s https://openrouter.ai/api/v1/auth/key -H "Authorization: Bearer $K" | python3 -c '
import sys, json
d = json.load(sys.stdin)["data"]
print("usage_weekly=%.4f usage_monthly=%.4f limit=%s limit_remaining=%.4f" % (d["usage_weekly"], d["usage_monthly"], d["limit"], d["limit_remaining"]))'
else
  echo "no OPENROUTER_API_KEY in $ENV_FILE"
fi

echo
echo "=== 2. DeepSeek balance ==="
DK=$(grep -E '^DEEPSEEK_API_KEY=' "$ENV_FILE" | head -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
if [ -n "$DK" ]; then
  curl -s https://api.deepseek.com/user/balance -H "Authorization: Bearer $DK" | python3 -c '
import sys, json
for b in json.load(sys.stdin)["balance_infos"]:
    print("%s: total=%s topped_up=%s granted=%s" % (b["currency"], b["total_balance"], b["topped_up_balance"], b["granted_balance"]))'
else
  echo "no DEEPSEEK_API_KEY in $ENV_FILE"
fi

echo
echo "=== 3. agent.log last ${HOURS}h ==="
if [ ! -f "$LOG" ]; then
  echo "missing $LOG"
  exit 0
fi
if [ "$(uname)" = "Darwin" ]; then CUT=$(date -v-"${HOURS}"H '+%Y-%m-%d %H:%M:%S'); else CUT=$(date -d "-${HOURS} hours" '+%Y-%m-%d %H:%M:%S'); fi
echo "cutoff: $CUT"
echo
echo "--- per model/provider ---"
awk -v c="$CUT" '$0 >= c' "$LOG" | grep -oE "model=[^ ]+ provider=[^ ]+ in=[0-9]+ out=[0-9]+" | awk '{
  split($1,a,"="); split($2,b,"="); split($3,c,"="); split($4,d,"=");
  k=a[2]"@"b[2]; n[k]++; tin[k]+=c[2]; tout[k]+=d[2]}
  END{for(k in n) printf "%-45s calls=%-5d in=%-12d out=%-8d\n", k, n[k], tin[k], tout[k]}' | sort
echo
echo "--- cache + cost estimate ---"
# NOTE: cache= sits AFTER total= and latency= — a pattern expecting out=...cache= contiguous matches nothing.
awk -v c="$CUT" '$0 >= c' "$LOG" | grep -oE "in=[0-9]+ out=[0-9]+ total=[0-9]+ latency=[^ ]+ cache=[0-9]+/[0-9]+" | awk -F'[=/ ]+' -v miss="$MISS_RATE" -v hit="$HIT_RATE" -v outr="$OUT_RATE" '{
  tin+=$2; tout+=$4; tcached+=$10; ttotal+=$11; n++}
  END{
    new=tin-tcached;
    cost=new*miss/1e6 + tcached*hit/1e6 + tout*outr/1e6;
    printf "calls=%d in_total=%d cached=%d (%.1f%%) new_in=%d out=%d\n", n, tin, tcached, (ttotal>0?100*tcached/ttotal:0), new, tout;
    printf "est_cost=$%.2f (miss $%.3f/M, cached $%.3f/M, out $%.3f/M)\n", cost, miss, hit, outr}'
