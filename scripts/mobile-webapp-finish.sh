#!/bin/bash
# mobile-webapp-finish.sh — one-shot: wait for the Webapp listener, then point the
# Tailscale Serve root at it and verify. Repoints only after :9120 is proven, so the
# route never points at a dead listener.
LOG="$HOME/.hermes/logs/mobile-setup.log"
mkdir -p "$(dirname "$LOG")"
exec > >(tee -a "$LOG") 2>&1
export PATH="$HOME/.hermes/bin:$PATH"
TSURL="https://chriss-macbook-air.tailfe4749.ts.net"
echo "=== $(date '+%F %T %Z') finish start ==="

code=000; i=0
while [ $i -lt 60 ]; do
  code=$(curl -s -o /dev/null -m 3 -w '%{http_code}' http://127.0.0.1:9120/ 2>/dev/null)
  [ -n "$code" ] && [ "$code" != "000" ] && break
  i=$((i + 1)); sleep 2
done
echo "local :9120 http=$code after $((i*2))s"

if [ -z "$code" ] || [ "$code" = "000" ]; then
  echo "Hermes Mobile: the Webapp never answered on 127.0.0.1:9120, so the Tailscale route was left alone. Log: ~/.hermes/logs/mobile-setup.log"
  sleep 1; exit 1
fi

echo "--- serve before ---"; tailscale serve status 2>&1 | head -6
tailscale serve --bg 9120; echo "serve rc=$?"
echo "--- serve after ---"; tailscale serve status 2>&1 | head -6

root=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$TSURL/" 2>/dev/null)
loc=$(curl -s -o /dev/null -m 10 -w '%{http_code}' http://127.0.0.1:9120/ 2>/dev/null)
book=$(curl -s -o /dev/null -m 10 -w '%{http_code}' http://127.0.0.1:8790/ 2>/dev/null)
echo "verify: tailnet=$root local=$loc book8790=$book"
echo "Hermes Mobile: Webapp is up. Address for the app: $TSURL (local $loc, tailnet $root). The Tailscale Serve root now points at the Webapp; the book viewer is still listening on port 8790 (http=$book)."
sleep 1
