# shellcheck shell=bash
# tunnel.sh: start and stop OpenVPN, and tell whether the tunnel is up.

TUN_DEVICE="${BATOVPN_TUN_DEVICE:-tun0}"

# tunnel_ensure_tun: the ARM (Raspberry Pi) build lacks /dev/net/tun.
tunnel_ensure_tun() {
  [ -c /dev/net/tun ] && return 0
  mkdir -p /dev/net 2>/dev/null && mknod /dev/net/tun c 10 200 2>/dev/null || true
}

tunnel_pid() {
  [ -f "$PID_FILE" ] && tr -d '[:space:]' <"$PID_FILE"
}

tunnel_running() {
  local pid
  pid=$(tunnel_pid)
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    return 0
  fi
  pgrep -x openvpn >/dev/null 2>&1
}

tunnel_up() {
  ip link show "$TUN_DEVICE" >/dev/null 2>&1
}

# tunnel_start CONFIG: OpenVPN in the background, with our hooks.
# Hooks are called through bash because the data partition (exFAT) does not
# keep the executable bit.
tunnel_start() {
  local config=$1
  tunnel_ensure_tun
  : >"$LOG_FILE"
  openvpn \
    --config "$config" \
    --dev "$TUN_DEVICE" \
    --daemon batovpn-openvpn \
    --writepid "$PID_FILE" \
    --log "$LOG_FILE" \
    --script-security 2 \
    --setenv BATOVPN_HOME "$BATOVPN_HOME" \
    --setenv BATOVPN_RUN "$BATOVPN_RUN" \
    --route-up "/bin/bash $HOOKS_DIR/up.sh" \
    --down "/bin/bash $HOOKS_DIR/down.sh"
}

# tunnel_wait SECONDS: 0 when the tunnel is up, 4 on rejected login, 5 on
# timeout, 1 when OpenVPN stopped (a disconnect, or it exited on its own).
tunnel_wait() {
  local max=$1 waited=0
  while [ "$waited" -lt "$max" ]; do
    tunnel_up && return 0
    if grep -q 'AUTH_FAILED' "$LOG_FILE" 2>/dev/null; then
      return 4
    fi
    if ! tunnel_running; then
      grep -q 'AUTH_FAILED' "$LOG_FILE" 2>/dev/null && return 4
      return 1
    fi
    sleep 1
    waited=$((waited + 1))
  done
  return 5
}

# tunnel_stop: stop OpenVPN and wait (up to 10 s) until it has really exited,
# including its down hook, so a status read right after is accurate.
tunnel_stop() {
  local pid waited=0
  pid=$(tunnel_pid)
  if [ -n "$pid" ]; then
    kill "$pid" 2>/dev/null || true
  fi
  killall openvpn >/dev/null 2>&1 || true
  while [ "$waited" -lt 50 ]; do
    if { [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; } || pgrep -x openvpn >/dev/null 2>&1 || tunnel_up; then
      sleep 0.2
      waited=$((waited + 1))
    else
      break
    fi
  done
  rm -f "$PID_FILE" "$CONNECTED_AT_FILE"
}

# tunnel_uptime: seconds since the tunnel came up, empty if unknown.
tunnel_uptime() {
  local since
  [ -f "$CONNECTED_AT_FILE" ] || return 0
  since=$(cat "$CONNECTED_AT_FILE")
  [[ $since =~ ^[0-9]+$ ]] && echo $(($(date +%s) - since))
}
