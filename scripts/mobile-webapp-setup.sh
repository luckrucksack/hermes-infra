#!/bin/bash
# mobile-webapp-setup.sh
# Run detached. Brings up the gateway Webapp on 127.0.0.1:9120 and fronts it with
# Tailscale Serve so the Hermes Mobile app can reach it. Order matters: the Serve
# root is only repointed after :9120 is proven to answer, so the route never
# points at a dead listener. Logs to ~/.hermes/logs/mobile-setup.log
set -u
LOG="$HOME/.hermes/logs/mobile-setup.log"
mkdir -p "$HOME/.hermes/logs"
exec >>"$LOG" 2>&1
echo "=== $(date '+%F %T %Z') mobile-setup start ==="
export PATH="$HOME/.hermes/bin:$PATH"

TSURL="https://chriss-macbook-air.tailfe4749.ts.net"

# let the agent's reply land before touching the gateway
sleep 25

echo "--- 1. register the Webapp with Nous Portal OAuth ---"
timeout 120 hermes webapp register --public-url "$TSURL"
echo "register rc=$?"

echo "--- config after register ---"
timeout 60 hermes config get webapp.enabled
timeout 60 hermes config get webapp.public_url

echo "--- 2. kick the gateway so the Webapp listener comes up (via launchd, outside this process) ---"
bash "$HOME/.hermes/scripts/gateway-restart-deferred.sh"
echo "kick rc=$?"

echo "--- 3. wait for :9120 to answer ---"
CODE=000
for i in $(seq 1 60); do
  CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 http://127.0.0.1:9120/ 2>/dev/null || true)
  echo "  t+$((i*2))s :9120 http=$CODE"
  if [ "$CODE" != "000" ] && [ -n "$CODE" ]; then break; fi
  sleep 2
done

if [ "$CODE" = "000" ] || [ -z "$CODE" ]; then
  echo "ABORT: :9120 never answered; leaving the Tailscale Serve root on :8790 untouched"
  echo "=== $(date '+%F %T %Z') mobile-setup done (webapp down) ==="
  exit 1
fi

echo "--- 4. point the Tailscale Serve root at the Webapp (was :8790) ---"
tailscale serve status
timeout 60 tailscale serve --bg 9120
echo "serve rc=$?"
timeout 60 tailscale serve status

echo "--- 5. verify ---"
curl -s -o /dev/null -w "tailnet root http=%{http_code}\n" --max-time 10 "$TSURL/" || true
curl -s -o /dev/null -w "local 9120   http=%{http_code}\n" --max-time 10 http://127.0.0.1:9120/ || true
curl -s -o /dev/null -w "book 8790    http=%{http_code}\n" --max-time 10 http://127.0.0.1:8790/ || true
echo "--- plugin readiness ---"
timeout 60 hermes plugins list 2>&1 | grep -i mobile || true
echo "=== $(date '+%F %T %Z') mobile-setup done ==="
