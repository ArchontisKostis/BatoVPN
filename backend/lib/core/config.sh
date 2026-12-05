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
CONNECT_CANCEL="$BATOVPN_RUN/connect.cancel"
DNS_BACKUP="$BATOVPN_RUN/resolv.conf.bak"
PROVIDER_ERROR_FILE="$BATOVPN_RUN/provider.error"
PHONES_FILE="$CONFIG_DIR/remote/phones.json"

RESOLV_CONF="${BATOVPN_RESOLV_CONF:-/etc/resolv.conf}"

# Defaults for settings that are missing from settings.conf.
declare -A SETTING_DEFAULTS=(
  [provider]=generic
  [killswitch]=off
  [autoconnect]=off
  [popups]=on
  [remote]=off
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

# setting_set KEY VALUE: replace or append, written atomically. The lock keeps
# two remotes (TV and phone) that change different keys at once from losing
# one of the changes.
setting_set() {
  local key=$1 value=$2 tmp locked=0
  config_init
  # ponytail: after 5 s the write goes ahead unlocked rather than failing a toggle.
  if lock_acquire settings 50; then locked=1; else log_line "settings lock busy, writing anyway"; fi
  tmp=$(mktemp "$CONFIG_DIR/.settings.XXXXXX")
  tr -d '\r' <"$SETTINGS_FILE" | grep -vE "^${key//./\\.}=" >"$tmp" || true
  printf '%s=%s\n' "$key" "$value" >>"$tmp"
  mv "$tmp" "$SETTINGS_FILE"
  [ $locked -eq 0 ] || lock_release settings
}

# lock_acquire NAME [TRIES]: take $BATOVPN_RUN/NAME.lock for this process.
# Tries every 0.1 s (default 50, i.e. 5 s; 1 = don't wait). A lock whose owner
# has died is taken over, so a crash never leaves it stuck. Plain files instead
# of flock(1), which Batocera may not have.
lock_acquire() {
  local file="$BATOVPN_RUN/$1.lock" tries=${2:-50} owner me=${BASHPID:-$$}
  while :; do
    if (set -o noclobber; echo "$me" >"$file") 2>/dev/null; then
      return 0
    fi
    owner=$(cat "$file" 2>/dev/null)
    if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then
      rm -f "$file"
      continue
    fi
    tries=$((tries - 1))
    [ "$tries" -gt 0 ] || return 1
    sleep 0.1
  done
}

lock_release() {
  rm -f "$BATOVPN_RUN/$1.lock"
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
