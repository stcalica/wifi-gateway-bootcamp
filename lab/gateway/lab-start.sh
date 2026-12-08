#!/bin/sh
set -eu
# Docker initially assigns the LAN address to lan0; netifd owns it on br-lan.
ip -4 addr flush dev lan0
# IPv4-only exercise: do not permit IPv6 to bypass the IPv4 policies.
sysctl -w net.ipv6.conf.all.disable_ipv6=1
sysctl -w net.ipv6.conf.default.disable_ipv6=1
sysctl -w net.ipv4.ip_forward=1
exec /sbin/init
