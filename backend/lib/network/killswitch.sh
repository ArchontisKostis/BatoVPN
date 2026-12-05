# shellcheck shell=bash
# killswitch.sh: firewall rules that block all traffic outside the tunnel.
#
# The rules live in their own chain, inserted first in OUTPUT, so turning the
# kill switch on or off never touches other firewall rules. Applying twice is
# harmless. Only `batovpn killswitch off` removes the rules; disconnects,
# drops and failed connects leave them in place.

KS_CHAIN="BATOVPN_KS"
# The local network stays reachable: private ranges, link-local, and multicast
# (mDNS on 224.0.0.251, so phones can still find Batocera while it's blocked;
# routers don't forward it to the internet).
KS_LAN_RANGES=("192.168.0.0/16" "172.16.0.0/12" "10.0.0.0/8" "169.254.0.0/16" "224.0.0.0/4")
KS_LAN_RANGES6=("fe80::/10" "fc00::/7" "ff02::/16")

# ks_remote_hosts: VPN server addresses the tunnel must be allowed to reach.
# Hostnames are resolved now, while DNS still works.
ks_remote_hosts() {
  local files=() f host
  if [ -f "$ACTIVE_CONFIG" ]; then
    files=("$ACTIVE_CONFIG")
  else
    files=("$(servers_dir)"/*.ovpn)
  fi
  for f in "${files[@]}"; do
    [ -f "$f" ] || continue
    awk '$1 == "remote" {print $2}' "$f" | tr -d '\r'
  done | sort -u | while read -r host; do
    [ -n "$host" ] || continue
    if [[ $host =~ ^[0-9.]+$ ]]; then
      echo "$host"
    else
      getent ahostsv4 "$host" 2>/dev/null | awk '{print $1}' | sort -u
    fi
  done
}

ks_active() {
  iptables -C OUTPUT -j "$KS_CHAIN" >/dev/null 2>&1
}

ks_on() {
  local range host
  iptables -N "$KS_CHAIN" >/dev/null 2>&1 || true
  iptables -F "$KS_CHAIN"
  iptables -A "$KS_CHAIN" -o lo -j ACCEPT
  iptables -A "$KS_CHAIN" -o tun+ -j ACCEPT
  for range in "${KS_LAN_RANGES[@]}"; do
    iptables -A "$KS_CHAIN" -d "$range" -j ACCEPT
  done
  iptables -A "$KS_CHAIN" -p udp --dport 67:68 -j ACCEPT
  while read -r host; do
    [ -n "$host" ] && iptables -A "$KS_CHAIN" -d "$host" -j ACCEPT
  done < <(ks_remote_hosts)
  iptables -A "$KS_CHAIN" -j DROP
  ks_active || iptables -I OUTPUT 1 -j "$KS_CHAIN"

  if command -v ip6tables >/dev/null 2>&1; then
    ip6tables -N "$KS_CHAIN" >/dev/null 2>&1 || true
    ip6tables -F "$KS_CHAIN"
    ip6tables -A "$KS_CHAIN" -o lo -j ACCEPT
    ip6tables -A "$KS_CHAIN" -o tun+ -j ACCEPT
    for range in "${KS_LAN_RANGES6[@]}"; do
      ip6tables -A "$KS_CHAIN" -d "$range" -j ACCEPT
    done
    ip6tables -A "$KS_CHAIN" -j DROP
    ip6tables -C OUTPUT -j "$KS_CHAIN" >/dev/null 2>&1 || ip6tables -I OUTPUT 1 -j "$KS_CHAIN"
  fi
  log_line "kill switch on"
}

ks_off() {
  iptables -D OUTPUT -j "$KS_CHAIN" >/dev/null 2>&1 || true
  iptables -F "$KS_CHAIN" >/dev/null 2>&1 || true
  iptables -X "$KS_CHAIN" >/dev/null 2>&1 || true
  if command -v ip6tables >/dev/null 2>&1; then
    ip6tables -D OUTPUT -j "$KS_CHAIN" >/dev/null 2>&1 || true
    ip6tables -F "$KS_CHAIN" >/dev/null 2>&1 || true
    ip6tables -X "$KS_CHAIN" >/dev/null 2>&1 || true
  fi
  log_line "kill switch off"
}

# ks_refresh: re-apply with the current server list, only if enabled.
ks_refresh() {
  if setting_on killswitch; then ks_on; fi
}
