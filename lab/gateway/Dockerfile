FROM openwrt/rootfs:x86-64-24.10.8
RUN mkdir -p /var/lock /etc/config && opkg update && opkg install opennds tcpdump ip-full && /etc/init.d/opennds disable
COPY network /etc/config/network
COPY firewall /etc/config/firewall
COPY dhcp /etc/config/dhcp
COPY lab-start.sh /lab-start.sh
RUN chmod 755 /lab-start.sh
