# shellcheck shell=bash disable=SC2034
# config.sh: paths and settings. The only file that knows where things live.
#
# Every path can be overridden through the environment, which is how the
# tests run the backend inside a temporary folder.

BATOVPN_HOME="${BATOVPN_HOME:-/userdata/system/batovpn}"
BATOVPN_RUN="${BATOVPN_RUN:-/tmp/batovpn}"

CONFIG_DIR="$BATOVPN_HOME/config"
SETTINGS_FILE="$CONFIG_DIR/settings.conf"
SERVERS_DIR="$BATOVPN_HOME/servers"
LOG_DIR="$BATOVPN_HOME/logs"
LOG_FILE="$LOG_DIR/vpn.log"
PROVIDERS_DIR="$BATOVPN_LIB/providers"
HOOKS_DIR="$BATOVPN_LIB/hooks"

ACTIVE_CONFIG="$BATOVPN_RUN/active.ovpn"
PID_FILE="$BATOVPN_RUN/openvpn.pid"
CONNECTED_AT_FILE="$BATOVPN_RUN/connected_at"
DISCONNECT_MARKER="$BATOVPN_RUN/disconnect.requested"
DNS_BACKUP="$BATOVPN_RUN/resolv.conf.bak"
PROVIDER_ERROR_FILE="$BATOVPN_RUN/provider.error"

RESOLV_CONF="${BATOVPN_RESOLV_CONF:-/etc/resolv.conf}"

# Defaults for settings that are missing from settings.conf.
declare -A SETTING_DEFAULTS=(
  [provider]=generic
  [killswitch]=off
  [autoconnect]=off
)

config_init() {
  mkdir -p "$CONFIG_DIR" "$SERVERS_DIR" "$LOG_DIR" "$BATOVPN_RUN"
  chmod 700 "$BATOVPN_RUN" 2>/dev/null || true
  [ -f "$SETTINGS_FILE" ] || : >"$SETTINGS_FILE"
}

# setting_get KEY [DEFAULT]: last value of KEY, tolerating Windows line endings.
setting_get() {
  local key=$1 default=${2-${SETTING_DEFAULTS[$1]-}} value
  if [ -f "$SETTINGS_FILE" ]; then
    value=$(tr -d '\r' <"$SETTINGS_FILE" | grep -E "^${key//./\\.}=" | tail -n1 | cut -d= -f2-)
  fi
  printf '%s\n' "${value:-$default}"
}

# setting_set KEY VALUE: replace or append, written atomically.
setting_set() {
  local key=$1 value=$2 tmp
  config_init
  tmp=$(mktemp "$CONFIG_DIR/.settings.XXXXXX")
  tr -d '\r' <"$SETTINGS_FILE" | grep -vE "^${key//./\\.}=" >"$tmp" || true
  printf '%s=%s\n' "$key" "$value" >>"$tmp"
  mv "$tmp" "$SETTINGS_FILE"
}

# setting_on KEY: true when the setting is "on".
setting_on() {
  [ "$(setting_get "$1")" = "on" ]
}

# has_route: true when the system has a default route (network is up).
has_route() {
  ip route 2>/dev/null | grep -q '^default'
}

# wait_for_route SECONDS (0 = forever)
wait_for_route() {
  local max=$1 waited=0
  until has_route; do
    sleep 1
    waited=$((waited + 1))
    if [ "$max" -gt 0 ] && [ "$waited" -ge "$max" ]; then
      return 1
    fi
  done
}

log_line() {
  printf '%s batovpn: %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >>"$LOG_DIR/batovpn.log" 2>/dev/null || true
}
