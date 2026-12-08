# 01 — Build a private mini-ISP (60–90 min)

**Goal:** understand the router versus the access point, and prove the lab topology before enforcing access.

OpenWrt is a Linux distribution. netifd configures interfaces; UCI is its config database; firewall4 (fw4) translates policy to nftables; dnsmasq provides DNS/DHCP; procd manages services. openNDS is a separate service. The Docker client acts like a phone already associated to an AP. An AP bridges Layer 2 Ethernet frames; a gateway routes Layer 3 packets between networks. A backhaul is the upstream link from an AP to the gateway/network.

## Step 1: prerequisites and build
On the disposable Linux VM, install Docker using its official instructions: https://docs.docker.com/engine/install/ubuntu/. Verify:
```sh
docker version
docker compose version
uname -m
docker compose config
docker compose build
docker compose up -d
docker compose ps
# Wait for gateway health and clients to be running.
```
Docker creates two virtual switches (bridges) on the host and attaches veth interfaces to namespaces. Every container has its own interfaces and routing table. The LAN is internal and its clients explicitly set their default route to OpenWrt, not Docker's bridge gateway. There are no published management ports. No real customers are attached.

## Step 2: enter OpenWrt
```sh
docker compose exec gateway sh
cat /etc/openwrt_release
opkg list-installed | grep -E 'opennds|firewall4|dnsmasq|tcpdump'
ip -br addr
ip route
ubus call network.interface.lan status
ubus call network.interface.wan status
uci show network
sysctl net.ipv4.ip_forward
nft list table inet fw4
exit
```
Observe br-lan 172.30.81.2/24, wan0 172.30.80.2/24 and default via 172.30.80.1; forwarding should be 1. UCI describes intended config, ip shows actual kernel state, ubus reports OpenWrt runtime state.

## Step 3: verify clients
```sh
docker compose exec alice ip -br addr
docker compose exec alice ip route
docker compose exec bob ip route
docker compose exec alice ping -c 1 172.30.81.2
docker compose exec alice curl -fsS --max-time 5 http://172.30.80.10/
docker compose exec bob curl -fsS --max-time 5 http://172.30.80.10/
```
Both should have default via 172.30.81.2 and see LAB_UPSTREAM_OK. This intentionally open baseline isolates the later captive-portal effects.

## Done means
- [ ] gateway is healthy; both clients have the correct default gateway
- [ ] both reach the upstream HTTP endpoint
- [ ] you can describe why clients and upstream are in separate subnets
- [ ] openNDS is not running yet (check `docker compose exec gateway ndsctl status`; failure expected)

If not healthy: `docker compose logs gateway`, `docker compose exec gateway ip addr`, `docker compose exec gateway logread | tail -80`. If /sbin/init fails, netifd doesn't create br-lan, or nftables operations fail, check kernel support on the disposable VM; do not run privileged containers on a sensitive machine. The rootfs is experimental; a full OpenWrt x86 VM with a WAN NIC and isolated internal LAN NIC is the fallback. Configure identical addresses; attach two test clients to the LAN virtual switch and change commands from docker exec to VM consoles. Do not proceed until the baseline is green.
