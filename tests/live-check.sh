#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gw(){ docker compose exec -T gateway ndsctl "$@"; }
probe(){ docker compose exec -T "$1" curl -sS --max-time 5 http://lab.example/ 2>/dev/null || true; }
blocked(){ if probe "$1" | grep -q LAB_UPSTREAM_OK; then echo "FAIL: $1 has access"; return 1; fi; }
allowed(){ probe "$1" | grep -q LAB_UPSTREAM_OK || { echo "FAIL: $1 cannot reach upstream"; return 1; }; }
cleanup(){ gw deauth 172.30.81.11 >/dev/null 2>&1 || true; gw deauth 172.30.81.12 >/dev/null 2>&1 || true; }
gw status
# Ensure the upstream is healthy independently, so a broken server is not a false denial.
docker compose exec -T gateway wget -qO- http://172.30.80.10/ | grep -q LAB_UPSTREAM_OK
for c in alice bob; do docker compose exec -T "$c" ip route get 172.30.80.10 | grep -q "via 172.30.81.2"; done
trap cleanup EXIT
cleanup
blocked alice; blocked bob
gw auth 172.30.81.11 2
allowed alice; blocked bob
gw deauth 172.30.81.11
blocked alice
probe bob >/dev/null
gw auth 172.30.81.12 2
allowed bob; blocked alice
gw deauth 172.30.81.12
blocked bob
echo "PASS: isolated authorization and revocation"
