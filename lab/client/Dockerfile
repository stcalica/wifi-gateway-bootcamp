FROM alpine:3.22
RUN apk add --no-cache curl bind-tools iproute2 iputils
COPY start.sh /start.sh
RUN chmod 755 /start.sh
ENTRYPOINT ["/start.sh"]
