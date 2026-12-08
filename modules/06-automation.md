# 06 — Automate the control plane cleanly (2–3 hours)
**Goal:** write a small testable adapter instead of a shell string or manually maintaining nft rules.

## Step 1: translate the CLI you already understand
An action becomes a typed request: client IP, minutes, upload/download rate. The adapter translates to a list of arguments; subprocess runs it without a shell. Keep policy (who is entitled) separate from execution (how the gateway permits packets).

Read automation/gateway.py. `Grant` validates the policy, `docker_runner` is the transport, `parse_client` interprets daemon state, `Gateway` controls state transitions, and `main` handles arguments. Dependency injection lets us substitute a fake for the real gateway. An IP allowlist is fixed to the two lab clients: never accept arbitrary host/user input in privileged commands.

## Step 2: unit tests before networking
From repo root with Python 3.10+:
```sh
python3 -m unittest discover -s tests -v
```
Expect eight tests passing, including rejecting command injection, invalid duration, failed postcondition, unknown state and repeat grant. These verify the Python logic, not actual packet forwarding. The JSON parser is deliberately fail-closed; if your release emits another state/schema, capture a redacted sample and update the parser and tests (never simply treat any nonempty response as authorized).

## Step 3: run against the actual daemon
Restart/correct config if needed, probe both clients to discover them:
```sh
docker compose exec alice curl -si --max-time 5 http://lab.example/
docker compose exec bob curl -si --max-time 5 http://lab.example/
python3 -m automation.gateway status 172.30.81.11
python3 -m automation.gateway grant 172.30.81.11 --minutes 3
python3 -m automation.gateway grant 172.30.81.11 --minutes 3
docker compose exec alice curl -fsS http://lab.example/
docker compose exec bob curl -si --max-time 5 http://lab.example/
python3 -m automation.gateway revoke 172.30.81.11
docker compose exec alice curl -si --max-time 5 http://lab.example/
```
Expected: second grant does not extend expiration; Alice-only forwarding; revoked request may fail closed if daemon removes the client record rather than setting it preauthenticated. In that case HTTP-probe again and inspect the state; don't retry the mutation blindly. Compare actual state and packet probe. Use logs and timestamps, never log portal tokens.

## Step 4: professional production boundary
This CLI is deliberately single-operator and lab-only. Docker access is effectively privileged. Do not expose it as a public HTTP endpoint. Real architecture: an authenticated admin/entitlement service issues a short-lived, signed grant; a restricted local agent or openNDS HTTPS FAS/Authmon bridge checks it and authorizes through a supported interface; a durable ledger records client identity, gateway, grant ID, absolute expiry, desired state and outcome. Serialize mutations per device; use idempotency keys, timeout, bounded retries with state reconciliation, audit logs and least privilege; fail closed when uncertain. Never extend access on duplicate requests.

Exercise: implement a fake durable entitlement store using SQLite with a unique grant_id, desired and observed state, and absolute expiry in UTC. Write tests for repeated requests, unknown result after timeout, daemon restart and expiration. Keep observed state separate from payment/user identity; don't add a public API yet.

## Done means
- [ ] all tests pass and you can explain dependency injection and no-shell subprocess
- [ ] repeat grant doesn't extend session
- [ ] grant/revoke proven using actual independent network requests
- [ ] explain why ndsctl is a better abstraction than direct daemon-owned nftables edits
- [ ] design the ledger and reconciliation behavior on paper
