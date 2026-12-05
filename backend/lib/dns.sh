# shellcheck shell=bash
# dns.sh: point the system at the tunnel's DNS while connected, restore after.

# dns_set SERVER...: back up resolv.conf once, then use the given servers.
dns_set() {
  local server content=""
  [ "$#" -gt 0 ] || return 0
  [ -f "$DNS_BACKUP" ] || cp "$RESOLV_CONF" "$DNS_BACKUP" 2>/dev/null || true
  for server in "$@"; do
    content+="nameserver $server"$'\n'
  done
  printf '%s' "$content" >"$RESOLV_CONF"
  log_line "dns set to $*"
}

# dns_restore: put back what was there before we connected.
dns_restore() {
  if [ -f "$DNS_BACKUP" ]; then
    cat "$DNS_BACKUP" >"$RESOLV_CONF"
    rm -f "$DNS_BACKUP"
    log_line "dns restored"
  fi
}

# dns_current: first nameserver in resolv.conf.
dns_current() {
  awk '$1 == "nameserver" {print $2; exit}' "$RESOLV_CONF" 2>/dev/null
}

# dns_pushed: DNS servers the VPN server pushed (inside an OpenVPN hook).
dns_pushed() {
  local i=1 var opt
  while :; do
    var="foreign_option_$i"
    opt=${!var-}
    [ -n "$opt" ] || break
    case $opt in
      "dhcp-option DNS "*) echo "${opt#dhcp-option DNS }" ;;
    esac
    i=$((i + 1))
  done
}
