# shellcheck shell=bash
# migrate.sh: moves the earlier hand-made setup into BatoVPN's layout.
#
# Earlier setup (see docs/08-setup-history.md):
#   /userdata/system/openvpn/*.ovpn, *auth*.txt, killswitch.on, vpnctl
#   /userdata/system/services/protonvpn
#   /userdata/roms/ports/VPN - *.sh
# Safe to run more than once; does nothing when there is nothing to move.

BATOVPN_USERDATA="${BATOVPN_USERDATA:-$(dirname "$(dirname "$BATOVPN_HOME")")}"
OLD_VPN_DIR="$BATOVPN_USERDATA/system/openvpn"
OLD_SERVICE="$BATOVPN_USERDATA/system/services/protonvpn"
OLD_PORTS_GLOB="$BATOVPN_USERDATA/roms/ports/VPN - "

migrate_needed() {
  [ -d "$OLD_VPN_DIR" ] || [ -f "$OLD_SERVICE" ]
}

migrate_run() {
  local f moved=0 auth_dir
  migrate_needed || return 0
  config_init

  if [ -d "$OLD_VPN_DIR" ]; then
    mkdir -p "$SERVERS_DIR/proton"
    for f in "$OLD_VPN_DIR"/*.ovpn; do
      [ -f "$f" ] || continue
      cp "$f" "$SERVERS_DIR/proton/" && moved=$((moved + 1))
    done
    for f in "$OLD_VPN_DIR"/*auth*.txt; do
      [ -f "$f" ] || continue
      auth_dir="$CONFIG_DIR/providers/proton"
      mkdir -p "$auth_dir"
      tr -d '\r' <"$f" >"$auth_dir/auth.txt"
      chmod 600 "$auth_dir/auth.txt" 2>/dev/null || true
      break
    done
    [ -f "$OLD_VPN_DIR/killswitch.on" ] && setting_set killswitch on
    grep -q '^provider=' "$SETTINGS_FILE" 2>/dev/null || setting_set provider proton
    grep -q '^autoconnect=' "$SETTINGS_FILE" 2>/dev/null || setting_set autoconnect on
  fi

  # Bring up the new kill switch before the old one goes, so there's no gap.
  if setting_on killswitch; then
    provider_load
    ks_on
  fi
  iptables -D OUTPUT -j KILLSWITCH >/dev/null 2>&1 || true
  iptables -F KILLSWITCH >/dev/null 2>&1 || true
  iptables -X KILLSWITCH >/dev/null 2>&1 || true
  ip6tables -D OUTPUT -j KILLSWITCH >/dev/null 2>&1 || true
  ip6tables -F KILLSWITCH >/dev/null 2>&1 || true
  ip6tables -X KILLSWITCH >/dev/null 2>&1 || true

  if [ -f "$OLD_SERVICE" ]; then
    command -v batocera-services >/dev/null 2>&1 && batocera-services disable protonvpn >/dev/null 2>&1
    rm -f "$OLD_SERVICE"
  fi
  rm -f "$OLD_PORTS_GLOB"*.sh
  [ -d "$OLD_VPN_DIR" ] && mv "$OLD_VPN_DIR" "$OLD_VPN_DIR.migrated"
  command -v batocera-services >/dev/null 2>&1 && batocera-services enable batovpn >/dev/null 2>&1

  log_line "migrated earlier setup: $moved server file(s)"
  echo "Migrated earlier setup: $moved server file(s) moved to $SERVERS_DIR/proton"
}
