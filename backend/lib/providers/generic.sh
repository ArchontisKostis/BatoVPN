# shellcheck shell=bash
# generic.sh: works with any OpenVPN .ovpn file.
#
# Defines the five contract functions with sensible defaults. Other providers
# load this file first and override only what differs. The generic_* names
# stay available so an override can fall back to the default behaviour.

generic_info() {
  echo '{"id":"generic","label":"Generic OpenVPN","description":"Any .ovpn file, DNS from the server","needs_login":false}'
}

# generic_prepare SRC DST [FORCE_LOGIN]: a cleaned, runnable copy of SRC.
#  - Windows line endings removed
#  - scripts the file expects (up/down, update-resolv-conf) removed: BatoVPN
#    runs its own hooks and Batocera doesn't have those scripts
#  - auth-user-pass pointed at this provider's login file
generic_prepare() {
  local src=$1 dst=$2 force_login=${3:-0} wants_login=0 auth
  grep -qE '^[[:space:]]*auth-user-pass' "$src" && wants_login=1
  [ "$force_login" = "1" ] && wants_login=1
  tr -d '\r' <"$src" |
    grep -vE '^[[:space:]]*(up|down|route-up|down-pre|script-security|auth-user-pass|daemon|log|log-append|writepid)([[:space:]]|$)' \
      >"$dst"
  if [ $wants_login -eq 1 ]; then
    auth=$(provider_auth_file)
    printf 'auth-user-pass %s\n' "$auth" >>"$dst"
  fi
  chmod 600 "$dst" 2>/dev/null || true
}

generic_dns() {
  echo "pushed"
}

# generic_server_meta FILE: {"cc":…,"city":…,"label":…}
generic_server_meta() {
  local file=$1 id host
  id=$(basename "$file" .ovpn)
  host=$(awk '$1 == "remote" {print $2; exit}' "$file" | tr -d '\r')
  printf '{"cc":"--","city":"","label":%s,"host":%s}\n' "$(json_str "$id")" "$(json_str "$host")"
}

# generic_explain LOG_LINE: a plain sentence for known OpenVPN errors.
generic_explain() {
  case $1 in
    *AUTH_FAILED*) echo "The server rejected the username or password." ;;
    *"Cannot resolve host address"* | *"RESOLVE: Cannot resolve"*) echo "The server name could not be found. Check the network." ;;
    *"TLS Error"* | *"TLS key negotiation failed"*) echo "Could not reach the server. Try another server." ;;
    *"Options error"*) echo "The server file has an option this system cannot use." ;;
    *"Network is unreachable"*) echo "No network. Connect Wi-Fi or Ethernet first." ;;
    *"Exiting due to fatal error"*) echo "OpenVPN stopped because of an error. See the log." ;;
  esac
}

provider_info() { generic_info; }
provider_prepare() { generic_prepare "$@"; }
provider_dns() { generic_dns; }
provider_server_meta() { generic_server_meta "$@"; }
provider_explain() { generic_explain "$@"; }
