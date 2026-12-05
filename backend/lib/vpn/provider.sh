# shellcheck shell=bash
# provider.sh: loads the active provider plugin and checks its contract.
#
# The only file that knows providers are files. Core scripts call the five
# contract functions and never ask which provider is active.

PROVIDER_CONTRACT=(provider_info provider_prepare provider_dns provider_server_meta provider_explain)
ACTIVE_PROVIDER=""

# provider_ids: every provider plugin found on disk.
provider_ids() {
  local f
  for f in "$PROVIDERS_DIR"/*.sh; do
    [ -f "$f" ] && basename "$f" .sh
  done
}

provider_exists() {
  [ -f "$PROVIDERS_DIR/$1.sh" ]
}

# provider_missing_functions: contract functions not defined after loading.
provider_missing_functions() {
  local fn
  for fn in "${PROVIDER_CONTRACT[@]}"; do
    declare -F "$fn" >/dev/null || echo "$fn"
  done
}

# provider_load [ID]: load ID (default: the setting); fall back to generic.
provider_load() {
  local id=${1:-$(setting_get provider)} missing
  rm -f "$PROVIDER_ERROR_FILE" 2>/dev/null || true
  if ! provider_exists "$id"; then
    echo "provider '$id' not found, using generic" >"$PROVIDER_ERROR_FILE" 2>/dev/null || true
    id=generic
  fi
  # shellcheck source=/dev/null
  . "$PROVIDERS_DIR/$id.sh"
  missing=$(provider_missing_functions | tr '\n' ' ')
  if [ -n "${missing// /}" ] && [ "$id" != generic ]; then
    echo "provider '$id' is missing: $missing; using generic" >"$PROVIDER_ERROR_FILE" 2>/dev/null || true
    # shellcheck source=/dev/null
    . "$PROVIDERS_DIR/generic.sh"
    id=generic
  fi
  ACTIVE_PROVIDER=$id
}

# provider_auth_file [ID]: where that provider's login lives.
provider_auth_file() {
  echo "$CONFIG_DIR/providers/${1:-$ACTIVE_PROVIDER}/auth.txt"
}

# provider_needs_login: from provider_info's needs_login flag.
provider_needs_login() {
  provider_info | grep -q '"needs_login":[[:space:]]*true'
}

# providers_json: [{"id":…,"label":…,"needs_login":…,"servers":N,"active":bool,"has_login":bool}, …]
providers_json() {
  local active id first=1 info count
  active=$(setting_get provider)
  provider_exists "$active" || active=generic
  printf '['
  for id in $(provider_ids); do
    info=$(
      # shellcheck source=/dev/null
      . "$PROVIDERS_DIR/$id.sh" && provider_info
    ) || continue
    count=$(find "$SERVERS_DIR/$id" -maxdepth 1 -name '*.ovpn' 2>/dev/null | wc -l | tr -d ' ')
    [ $first -eq 1 ] || printf ','
    first=0
    printf '%s' "${info%\}}"
    printf ',"servers":%s,"active":%s,"has_login":%s}' "$count" \
      "$( [ "$id" = "$active" ] && echo true || echo false)" \
      "$( [ -s "$(provider_auth_file "$id")" ] && echo true || echo false)"
  done
  printf ']\n'
}
