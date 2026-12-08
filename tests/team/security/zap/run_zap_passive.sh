#!/usr/bin/env bash
# OWASP ZAP in PASSIVE mode only: ZAP runs as an intercepting proxy, the Playwright suites
# drive both workflows through it, and ZAP's passive scanners inspect the traffic.
# No spider, no active scan, no attack payloads (defensive assessment on our local copy).
# Output: tests/team/reports/security/zap-passive.{json,html,md}
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=tests/team/reports/security
mkdir -p "$OUT"
ZAP_PORT="${ZAP_PORT:-8090}"
ZAP_IMAGE="${ZAP_IMAGE:-ghcr.io/zaproxy/zaproxy:stable}"

if docker ps -a --format '{{.Names}}' | grep -qx sqe-zap; then docker rm -f sqe-zap >/dev/null; fi
docker run -d --name sqe-zap --network host "$ZAP_IMAGE" zap.sh -daemon -host 127.0.0.1 -port "$ZAP_PORT" \
  -config api.disablekey=true -config api.addrs.addr.name=127.0.0.1 -config api.addrs.addr.regex=false
echo "[zap] waiting for ZAP ..."
for _ in $(seq 1 60); do
  curl -sf "http://127.0.0.1:${ZAP_PORT}/JSON/core/view/version/" >/dev/null && break
  sleep 3
done
curl -s "http://127.0.0.1:${ZAP_PORT}/JSON/core/view/version/"; echo
# make sure nothing active is enabled: passive scanners only
curl -s "http://127.0.0.1:${ZAP_PORT}/JSON/pscan/action/enableAllScanners/" >/dev/null

echo "[zap] running the workflow suites through the proxy"
# functional failures are reported by the Playwright suites themselves; here only the traffic matters
set +e
( cd tests/team/e2e && ZAP_PROXY="http://127.0.0.1:${ZAP_PORT}" npx playwright test specs usability security --reporter=line )
echo "[zap] playwright exit code $? (traffic recorded either way)"
set -e

echo "[zap] waiting for the passive scan queue to drain"
for _ in $(seq 1 60); do
  left=$(curl -s "http://127.0.0.1:${ZAP_PORT}/JSON/pscan/view/recordsToScan/" | python3 -c 'import json,sys;print(json.load(sys.stdin)["recordsToScan"])')
  [ "$left" = "0" ] && break
  sleep 2
done
curl -s "http://127.0.0.1:${ZAP_PORT}/OTHER/core/other/jsonreport/" > "$OUT/zap-passive.json"
curl -s "http://127.0.0.1:${ZAP_PORT}/OTHER/core/other/htmlreport/" > "$OUT/zap-passive.html"
python3 tests/team/security/zap/summarize_zap.py "$OUT/zap-passive.json" > "$OUT/zap-passive.md"
docker logs sqe-zap > "$OUT/zap-daemon.log" 2>&1
docker rm -f sqe-zap >/dev/null
cat "$OUT/zap-passive.md"
