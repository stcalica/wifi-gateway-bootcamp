# 03 — Become the captive portal, manually (90 min)
**Goal:** authorize one client by changing kernel firewall state; distinguish rules from application state.

Do this only inside the isolated gateway, with openNDS stopped. Start with module 1's working baseline. We'll create a separate nftables table called bootcamp, not overwrite fw4.

```sh
docker compose exec gateway sh
nft add table inet bootcamp
nft 'add set inet bootcamp allowed { type ipv4_addr; }'
nft 'add chain inet bootcamp forward { type filter hook forward priority -5; policy accept; }'
nft 'add rule inet bootcamp forward iifname "br-lan" oifname "wan0" ip saddr @allowed counter accept'
nft 'add rule inet bootcamp forward iifname "br-lan" oifname "wan0" counter drop'
nft list table inet bootcamp
exit
```
The set holds authorized IPv4 addresses. Our hook runs before the normal fw4 filter at priority 0; accept in this chain still requires later chains to allow traffic, but drop is final. The policy accept leaves unrelated directions to fw4. This simplistic lab filters new outbound and subsequent outbound packets. It is not a secure identity solution or a production firewall.

Test both from host:
```sh
docker compose exec alice curl -fsS --max-time 3 http://172.30.80.10/
docker compose exec bob curl -fsS --max-time 3 http://172.30.80.10/
```
Both should time out. DNS/ping to router still works because that's INPUT, not FORWARD.

Grant Alice:
```sh
docker compose exec gateway nft 'add element inet bootcamp allowed { 172.30.81.11 }'
docker compose exec alice curl -fsS --max-time 3 http://172.30.80.10/
docker compose exec bob curl -fsS --max-time 3 http://172.30.80.10/
docker compose exec gateway nft list table inet bootcamp
```
Alice sees LAB_UPSTREAM_OK; Bob times out. Observe counters. Now grant Bob and revoke Alice:
```sh
docker compose exec gateway nft 'add element inet bootcamp allowed { 172.30.81.12 }'
docker compose exec gateway nft 'delete element inet bootcamp allowed { 172.30.81.11 }'
```
Repeat both probes. The results should reverse. A timed set is an optional exercise: use a new set with flags timeout and add an element with timeout 1m; inspect after expiry. Existing flows and inbound traffic require explicit production policy too.

Cleanup before module 4:
```sh
docker compose exec gateway nft delete table inet bootcamp
docker compose exec alice curl -fsS http://172.30.80.10/
```
This is a lab-specific table, not a flush of the router firewall.

## Done means
- [ ] both blocked, then Alice only, then Bob only, then baseline restored
- [ ] explain why an authorization set is different from a NAT rule
- [ ] explain why MAC/IP alone are weak proof of identity (spoofing, reassignment, private MAC)
- [ ] explain why a production app should use a supported API rather than directly modifying daemon-owned firewall tables
