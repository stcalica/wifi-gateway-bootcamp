# 04 — Provision customers through openNDS (90–120 min)
**Goal:** configure a captive portal using OpenWrt UCI, discover a device, authorize and revoke it, and see how openNDS changes the kernel rules.

## Step 1: configure the daemon
Complete module 3 cleanup first. Open an OpenWrt shell:
```sh
docker compose exec gateway sh
uci show opennds
ndsctl -h
uci set opennds.@opennds[0].enabled='1'
uci set opennds.@opennds[0].auto_run='1'
uci set opennds.@opennds[0].gatewayinterface='br-lan'
uci set opennds.@opennds[0].gatewayname='Bootcamp'
uci set opennds.@opennds[0].sessiontimeout='5'
uci set opennds.@opennds[0].checkinterval='5'
uci set opennds.@opennds[0].allow_preemptive_authentication='0'
uci changes opennds
uci commit opennds
/etc/init.d/opennds start
ndsctl status
logread | tail -60
exit
```
UCI section notation @opennds[0] means first anonymous section of type opennds; check `uci show opennds` first. If package ships named/different sections, use that section instead. UCI changes config and commit persists it; service start applies it. auto_run is used by newer versions and harmless as an unknown UCI option on older versions. The daemon must monitor the customer-facing interface, never WAN. ndsctl talks to the daemon via a local Unix socket; it isn't an HTTP API, and no device needs SSH access.

## Step 2: capture preauthentication
```sh
docker compose exec gateway nft list ruleset > before-auth.nft
docker compose exec alice curl -si --max-time 5 http://lab.example/
docker compose exec bob curl -si --max-time 5 http://lab.example/
docker compose exec gateway ndsctl json
docker compose exec gateway ndsctl json 172.30.81.11
```
Expect HTTP redirect to the portal (or portal HTML), not LAB_UPSTREAM_OK. Do not follow/accept the default splash page yet. An OS captive portal detection client makes a known HTTP probe, detects a redirect, opens its portal browser. HTTPS cannot be silently redirected without certificate errors. DNS and selected portal services may still work; not all traffic is forwarded. The client should appear in the preauthenticated state. If not, examine logread, ndsctl status, nft rules and the route; use the HTTP IP directly to separate DNS failures.

## Step 3: grant and observe
```sh
docker compose exec gateway ndsctl auth 172.30.81.11
docker compose exec gateway ndsctl json 172.30.81.11
docker compose exec gateway nft list ruleset > after-auth.nft
diff -u before-auth.nft after-auth.nft | head -160
docker compose exec alice curl -fsS --max-time 5 http://lab.example/
docker compose exec bob curl -si --max-time 5 http://lab.example/
```
The first must return LAB_UPSTREAM_OK, the second must not. Compare client state and marks/sets/chains (actual names vary). openNDS owns its firewall state and client tracking; Linux forwards authorized packets. The portal is the control plane; packets flow through the kernel data plane, not through your application.

## Step 4: revoke and repeat by MAC
```sh
docker compose exec gateway ndsctl deauth 172.30.81.11
docker compose exec alice curl -si --max-time 5 http://lab.example/
docker compose exec bob ip link show eth0
```
Copy Bob's actual MAC address, not an example value. After his HTTP probe, run `docker compose exec gateway ndsctl auth <BOB_MAC>` (replace angle-bracket placeholder). Check both clients again; now Bob only should reach upstream. Revoke Bob using his IP: `docker compose exec gateway ndsctl deauth 172.30.81.12`.

## Done means
- [ ] ndsctl status shows a running gateway on br-lan
- [ ] redirect and preauthenticated client observed
- [ ] Alice-only access proven and Bob remains blocked
- [ ] diff of nft rules before and after saved
- [ ] revoke restores denial, then MAC authorization works
- [ ] explain why a real person must be mapped to a network device/session, not just an IP
