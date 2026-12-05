# shellcheck shell=bash
# status.sh: the whole state as JSON (the contract the app reads), plus the
# troubleshooting checks and the explained log.

IP_LOOKUP_URL="${BATOVPN_IP_URL:-https://ipinfo.io/ip}"

# vpn_state: on | connecting | off
vpn_state() {
  if tunnel_running; then
    if tunnel_up; then echo on; else echo connecting; fi
  else
    echo off
  fi
}

public_ip() {
  curl -s -m 4 "$IP_LOOKUP_URL" 2>/dev/null | tr -d '[:space:]' | grep -E '^[0-9a-fA-F:.]+$'
}

# last_error_json: {"code","message"} for the newest known error in the log, or null.
last_error_json() {
  local line message code
  line=$(grep -E 'AUTH_FAILED|Cannot resolve|TLS Error|TLS key negotiation failed|Options error|Network is unreachable|Exiting due to fatal error' "$LOG_FILE" 2>/dev/null | tail -n1)
  if [ -z "$line" ]; then
    printf 'null'
    return
  fi
  message=$(provider_explain "$line")
  case $line in
    *AUTH_FAILED*) code=AUTH_FAILED ;;
    *"Cannot resolve"*) code=RESOLVE ;;
    *TLS*) code=TLS ;;
    *"Options error"*) code=OPTIONS ;;
    *"Network is unreachable"*) code=NETWORK ;;
    *) code=FATAL ;;
  esac
  printf '{"code":%s,"message":%s}' "$(json_str "$code")" "$(json_str "${message:-$line}")"
}

# status_json [--fast]: --fast skips the public IP lookup and ping.
status_json() {
  local fast=${1:-} state server meta ip="" ping="" error="null"
  state=$(vpn_state)
  server=$(server_current)
  meta='null'
  [ -n "$server" ] && meta=$(server_meta "$server")
  if [ "$state" = on ] && [ "$fast" != "--fast" ]; then
    ip=$(public_ip)
    ping=$(server_ping "$server")
  fi
  [ "$state" = on ] || error=$(last_error_json)
  printf '{'
  printf '"vpn":%s,' "$(json_str "$state")"
  printf '"network":%s,' "$(has_route && echo true || echo false)"
  printf '"provider":%s,' "$(json_str "$ACTIVE_PROVIDER")"
  printf '"provider_label":%s,' "$(provider_info | sed -n 's/.*"label":"\([^"]*\)".*/"\1"/p')"
  printf '"server":%s,' "$(json_str_or_null "$server")"
  printf '"server_meta":%s,' "$meta"
  printf '"public_ip":%s,' "$(json_str_or_null "$ip")"
  printf '"uptime_s":%s,' "$(json_num_or_null "$(tunnel_uptime)")"
  printf '"ping_ms":%s,' "$(json_num_or_null "$ping")"
  printf '"dns":%s,' "$(json_str_or_null "$(dns_current)")"
  printf '"killswitch":{"enabled":%s,"active":%s},' \
    "$(setting_on killswitch && echo true || echo false)" "$(ks_active && echo true || echo false)"
  printf '"autoconnect":%s,' "$(setting_on autoconnect && echo true || echo false)"
  printf '"last_error":%s,' "$error"
  printf '"name":%s,' "$(json_str "$(device_name)")"
  printf '"popups":%s,' "$(setting_on popups && echo true || echo false)"
  printf '"remote":{"enabled":%s,"phones":%s}' \
    "$(setting_on remote && echo true || echo false)" "$(phone_count)"
  printf '}\n'
}

# device_name: what phones call this Batocera; the hostname unless renamed.
device_name() {
  setting_get name "$(uname -n)"
}

# phone_count: paired phones (phones.json is written by the Remote API).
phone_count() {
  local n
  n=$(grep -o '"token_sha256"' "$PHONES_FILE" 2>/dev/null | wc -l | tr -d ' ')
  echo "${n:-0}"
}

status_text() {
  local state server
  state=$(vpn_state)
  server=$(server_current)
  echo "VPN:         $state"
  echo "Provider:    $ACTIVE_PROVIDER"
  echo "Server:      ${server:-none}"
  echo "DNS:         $(dns_current)"
  echo "Kill switch: $(setting_get killswitch) ($(ks_active && echo active || echo inactive))"
  echo "Autoconnect: $(setting_get autoconnect)"
}

# check_json NAME OK DETAIL: OK is true | false | null (not applicable)
check_json() {
  printf '{"name":%s,"ok":%s,"detail":%s}' "$(json_str "$1")" "$2" "$(json_str "$3")"
}

# checks_json: the troubleshooting checks, in order.
checks_json() {
  local server host state auth_ok="null" auth_detail="Not tried yet" dns expected
  server=$(server_current)
  state=$(vpn_state)
  host=""
  [ -n "$server" ] && host=$(awk '$1 == "remote" {print $2; exit}' "$(server_file "$server")" | tr -d '\r')

  printf '['
  if has_route; then check_json "Network" true "Online"; else check_json "Network" false "No default route"; fi
  printf ','
  if [ -z "$host" ]; then
    check_json "Provider server" false "No server file"
  elif ping -c1 -W2 "$host" >/dev/null 2>&1; then
    check_json "Provider server" true "$server reachable"
  else
    check_json "Provider server" null "No ping reply (may be blocked)"
  fi
  printf ','
  if grep -q 'AUTH_FAILED' "$LOG_FILE" 2>/dev/null; then
    auth_ok=false; auth_detail="Rejected"
  elif grep -q 'Initialization Sequence Completed\|Peer Connection Initiated' "$LOG_FILE" 2>/dev/null; then
    auth_ok=true; auth_detail="Accepted"
  elif provider_needs_login && [ ! -f "$(provider_auth_file)" ]; then
    auth_ok=false; auth_detail="auth.txt missing"
  fi
  check_json "Login" "$auth_ok" "$auth_detail"
  printf ','
  if [ "$state" = on ]; then check_json "Tunnel" true "$TUN_DEVICE up"; else check_json "Tunnel" false "Not connected"; fi
  printf ','
  dns=$(dns_current)
  expected=$(provider_dns)
  if [ "$state" != on ]; then
    check_json "DNS" null "${dns:-none}"
  elif [ "$expected" = pushed ] || [ "$dns" = "$expected" ]; then
    check_json "DNS" true "${dns:-none}"
  else
    check_json "DNS" false "Using $dns, expected $expected"
  fi
  printf ','
  if setting_on killswitch; then
    if ks_active; then check_json "Kill switch" true "Active"; else check_json "Kill switch" false "Enabled but not applied"; fi
  else
    check_json "Kill switch" null "Off"
  fi
  printf ']\n'
}

# log_explained [N]: last N lines; known errors get a "→ explanation" line.
log_explained() {
  local n=${1:-12} line explanation
  tail -n "$n" "$LOG_FILE" 2>/dev/null | while IFS= read -r line; do
    printf '%s\n' "$line"
    explanation=$(provider_explain "$line")
    if [ -n "$explanation" ]; then printf '  → %s\n' "$explanation"; fi
  done
  return 0
}
