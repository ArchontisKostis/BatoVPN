# shellcheck shell=bash
# notify.sh: Batocera popups through EmulationStation's local web API.
#
# EmulationStation listens on 127.0.0.1:1234. POST /notify shows a popup,
# the same kind it shows for controllers. While a game runs, ES holds the
# popup until the game ends.

BATOVPN_ES_URL="${BATOVPN_ES_URL:-http://127.0.0.1:1234}"

# notify MESSAGE
notify() {
  local message=$1
  log_line "notify: $message"
  [ "${BATOVPN_NO_NOTIFY:-0}" = "1" ] && return 0
  setting_on popups || return 0
  curl -s -m 2 --data-binary "$message" "$BATOVPN_ES_URL/notify" >/dev/null 2>&1 || return 1
}

# notify_later MESSAGE: keep trying in the background until ES is up
# (used at boot, before the menu has started). Gives up after ~2 minutes.
notify_later() {
  local message=$1
  (
    for _ in $(seq 1 24); do
      notify "$message" && exit 0
      sleep 5
    done
  ) >/dev/null 2>&1 &
}
