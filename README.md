# Wi-Fi Gateway Engineering Bootcamp

A self-paced, terminal-first course for Kyle: build a simulated ISP, an OpenWrt router and two customers; understand how Linux grants network access; then use openNDS and a small tested Python management CLI. No payments, real user traffic or external account required.

**Estimated effort: 12–18 hours over 6–8 sessions.** Read one module, run it, record predictions and evidence, then move on. Do not jump straight to the automation.

## Lab topology

```mermaid
flowchart LR
  A["Alice .11"] --> G["OpenWrt br-lan .2"]
  B["Bob .12"] --> G
  G --> W["wan0 .2"]
  W --> U["Upstream HTTP .10"]
```

| Network | CIDR | Purpose |
|---|---|---|
| lan | 172.30.81.0/24 | Two simulated Wi-Fi clients |
| wan | 172.30.80.0/24 | Fake ISP and optional real Internet egress |

The upstream is a controlled HTTP service, not the public Internet. Its response is the reliable proof of forwarding. Internet connectivity is an optional later check. Docker replaces the Wi-Fi radio and DHCP for the core exercises; physical radio association is not simulated.

## Modules
1. [Lab and topology](modules/01-lab.md)
2. [Packets, ARP, DNS, routing and NAT](modules/02-packet-walk.md)
3. [Grant access with raw nftables](modules/03-manual-firewall.md)
4. [OpenWrt UCI and openNDS](modules/04-opennds.md)
5. [Timed sessions and debugging](modules/05-sessions.md)
6. [Clean automation and tests](modules/06-automation.md)
7. [Capstone and production migration](modules/07-capstone.md)

## Safety and compatibility
Run only on a disposable Linux VM (Ubuntu 24.04 or similar, preferably x86_64) with Docker Engine and Compose >= 2.36. The OpenWrt container is privileged in order to start its router services and manipulate networking; do not run this on a production host, use host networking, or attach your household LAN. No ports are published. On Apple Silicon use an x86_64 Linux VM with emulation if available, or use a separate x86_64 Linux host/VM. Docker Desktop is not equivalent to a real router kernel. OpenWrt labels its container rootfs experimental; if netifd/procd or required nftables kernel features fail, a full OpenWrt x86_64 VM is the supported-fidelity fallback. Never disable a real host firewall to make this work.

## Validation status
The provided implementation is a reference lab, not an end-to-end certified appliance. Docker is unavailable in the authoring environment; run the module 1 health checks and the module 7 acceptance tests before relying on it. Automation unit tests can run without Docker. All expected outputs are illustrative, not captured from a live lab.

## References
- [OpenWrt Docker rootfs](https://github.com/openwrt/docker)
- [OpenWrt UCI](https://openwrt.org/docs/guide-user/base-system/uci)
- [OpenWrt firewall](https://openwrt.org/docs/guide-user/firewall/firewall_configuration)
- [openNDS documentation](https://opennds.readthedocs.io/en/stable/)
- [ndsctl (10.3)](https://opennds.readthedocs.io/en/v10.3.0/ndsctl.html)
- [nftables wiki](https://wiki.nftables.org/wiki-nftables/index.php/Main_Page)

Reset: `docker compose down` then `docker compose up -d`. This removes ephemeral lab state; it does not delete your source.
