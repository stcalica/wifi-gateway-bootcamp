#!/bin/sh
set -eu
# Docker must never be the simulated customer's default router.
ip route replace default via 172.30.81.2 dev eth0
printf 'nameserver 172.30.81.2\n' > /etc/resolv.conf
exec sleep infinity
