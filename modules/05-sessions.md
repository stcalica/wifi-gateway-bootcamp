# 05 — Sessions, quotas and debugging (90 min)
**Goal:** make a short-lived access grant, watch it expire, and troubleshoot without randomly changing firewall rules.

## Step 1: time-limited authorization
Run `docker compose exec gateway ndsctl -h` and inspect the syntax on your installed release. The extended auth arguments follow IP/MAC, duration in minutes, upload kb/s, download kb/s, upload quota kB, download quota kB. If your release does not support the extended form, use UCI sessiontimeout=1 and restart instead.
```sh
docker compose exec alice curl -si --max-time 5 http://lab.example/
docker compose exec gateway ndsctl auth 172.30.81.11 1 512 1024
docker compose exec gateway ndsctl json 172.30.81.11
docker compose exec alice curl -fsS http://lab.example/
```
Expect access and a session end around one minute after authorization. Wait 75 seconds, then:
```sh
docker compose exec gateway ndsctl json 172.30.81.11
docker compose exec alice curl -si --max-time 5 http://lab.example/
```
Expected redirect or denial again. Actual expiry is affected by the daemon check interval. A new HTTP connection is a better test than an existing socket. Rate quotas are distinct from data-volume quotas; 1024 kb/s is roughly 128 kB/s, not 1024 kB/s. Small responses cannot prove throughput. Do not claim a rate was enforced simply because a config field appears.

## Step 2: optional volume test
Create a 2 MB response on the upstream service:
```sh
docker compose exec upstream sh -c 'dd if=/dev/zero of=/usr/share/nginx/html/blob.bin bs=1024 count=2048'
docker compose exec alice curl -si --max-time 5 http://lab.example/
docker compose exec gateway ndsctl auth 172.30.81.11 5 0 0 0 500
docker compose exec alice curl --max-time 30 -o /dev/null http://lab.example/blob.bin
docker compose exec gateway ndsctl json 172.30.81.11
```
Repeat downloads until the quota/check interval triggers; check state and a fresh HTTP probe. Quota enforcement is sampled, not exact per byte; check fair-use settings. Use `ndsctl deauth` if still authorized.

## Step 3: troubleshoot by layer
| Symptom | Check | Interpretation |
|---|---|---|
| Can't reach gateway | ip addr, ip route, ip neigh, ping | Link/address/next-hop failures |
| IP works, name fails | dig @172.30.81.2 lab.example | DNS |
| No redirect | ndsctl status, logread, curl -si, nft list ruleset | Interface or portal misconfiguration |
| Auth says success but no upstream | ndsctl json IP, tcpdump each NIC, fw4 print | Client state, forwarding, NAT or upstream |
| Both clients reach before auth | ip route on each client, IPv6 status, nft rules | Bypass, wrong gateway or firewall |
| Access unexpectedly vanishes | ndsctl json, logread, session end, idle/quota | Expiration or reboot |

Use `docker compose exec gateway ndsctl debuglevel 2` temporarily, then return to 1. Don't publish full json dumps: they may contain tokens and device information.

## Step 4: failure/restart
Authorize Alice again, then restart openNDS:
```sh
docker compose exec gateway /etc/init.d/opennds restart
docker compose exec gateway ndsctl status
docker compose exec alice curl -si --max-time 5 http://lab.example/
```
Record observed behavior. Some versions/configs can restore sessions; ndsctl changes alone are not a durable entitlement ledger. In a real system persist expiry and reconcile with current gateway state, never silently reset a purchased duration. Check that the gateway doesn't fail open during the restart; the baseline fw4 forwarding in this lab intentionally allows it while openNDS is absent. Production needs independent fail-closed policy/health gating.

## Done means
- [ ] observed temporary access and expiry
- [ ] can distinguish time, data, rate and idle limits
- [ ] debugged at least one intentionally broken client route (restore via ip route replace default via 172.30.81.2 dev eth0)
- [ ] recorded restart behavior and explained why a separate entitlement ledger matters
