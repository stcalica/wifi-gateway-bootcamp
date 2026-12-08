# 07 — Capstone: operate a mini-ISP (2 hours)
**Goal:** demonstrate end-to-end control without looking at the command guide.

1. Start fresh: docker compose down; docker compose up -d.
2. Verify both clients reach the simulated Internet.
3. Set up the manual nftables deny-by-default experiment; permit only Bob; reverse it; clean up.
4. Configure openNDS as in module 4. Observe both redirects.
5. Grant Alice a one-minute session; Bob stays blocked; Alice expires.
6. Grant Bob with the automation CLI; revoke him; prove denial.
7. Save redacted evidence: routes, before/after nftables excerpts, client state, packet captures, test output. Explain each packet decision.

## Acceptance checklist
| Check | Expected |
|---|---|
| OpenWrt routes | Two connected subnets, one upstream default route |
| Client routes | Default via OpenWrt, no bypass |
| NAT | WAN capture source gateway WAN IP |
| Raw firewall | Only allowed client gets upstream marker |
| openNDS preauth | Both get redirect or denial, no marker |
| openNDS grant | Alice gets marker, Bob doesn't |
| Expiry/revocation | No marker on a new connection |
| Automation | 8 unit tests; live grant/revoke observed independently |
| Restart | Record whether auth persists and any fail-open interval |

Use `bash tests/live-check.sh` **after module 4 is configured and running** for a repeatable smoke test. It changes both lab clients' session state and revokes them at exit.

## Transfer to Raspberry Pi
- Flash official supported OpenWrt firmware and attach two wired NICs (WAN to ISP, LAN to switch/AP).
- Configure a separate management network/VLAN; guest network cannot reach management or other customers. AP client isolation is essential: traffic between guests on one L2 bridge does not pass through the routed firewall.
- DHCP real leases, DNS, IPv6 policy, NAT, firewall, portal. Confirm modern phone captive detection; HTTP probes are not HTTPS interception.
- Use openNDS FAS with HTTPS and supported Authmon for a remote backend; no direct public ndsctl, shell or router management.
- Design watchdog/fail-closed policy for daemon outage, durable entitlement recovery, backups, resource monitoring, patching, secure time and logging. Use a test network before connecting real customers. Verify ISP service terms and any licensing requirements separately. No payment integration in this course.

## Final oral exam
Explain the difference between link association, DHCP, DNS, NAT, firewall and authentication. Draw an HTTP packet flow with and without an authorized client. Explain how a local Unix socket request translates into a kernel authorization change; how expiration works; how you would prove a session is revoked; and which failure path you would troubleshoot first. If you can answer using your own captures and operate the lab from memory, you're ready to prototype hardware.
