# dev/Dockerfile: a small Linux box for running the real backend on a PC.
#
# The repo is mounted, not copied, so edits on Windows apply at once.
# Kill switch rules and DNS changes stay inside the container: your PC's own
# network is never touched. See CONTRIBUTING.md, "Testing the real backend".

FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      bash ca-certificates curl iproute2 iptables iputils-ping openvpn procps psmisc \
 && rm -rf /var/lib/apt/lists/*

ENV BATOVPN_NO_NOTIFY=1
WORKDIR /opt/batovpn
CMD ["sleep", "infinity"]
