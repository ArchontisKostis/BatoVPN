# shellcheck shell=bash
# servers.sh: list a provider's server files, pick one, prepare it.
#
# A server's id is its file name without ".ovpn".

servers_dir() {
  echo "$SERVERS_DIR/${1:-$ACTIVE_PROVIDER}"
}

server_ids() {
  local f
  for f in "$(servers_dir)"/*.ovpn; do
    [ -f "$f" ] && basename "$f" .ovpn
  done
}

server_file() {
  echo "$(servers_dir)/$1.ovpn"
}

server_exists() {
  [ -n "$1" ] && [ -f "$(server_file "$1")" ]
}

# server_current: the saved server for the active provider, else the first one.
server_current() {
  local id
  id=$(setting_get "server.$ACTIVE_PROVIDER" "")
  if server_exists "$id"; then
    echo "$id"
  else
    server_ids | head -n1
  fi
}

server_remember() {
  setting_set "server.$ACTIVE_PROVIDER" "$1"
}

# server_prepare ID: write the runnable copy to $ACTIVE_CONFIG.
server_prepare() {
  provider_prepare "$(server_file "$1")" "$ACTIVE_CONFIG"
}

# server_meta ID: provider metadata plus the id.
server_meta() {
  local meta
  meta=$(provider_server_meta "$(server_file "$1")")
  printf '{"id":%s,%s\n' "$(json_str "$1")" "${meta#\{}"
}

# server_ping ID: round trip in ms to the server's address, empty if no reply.
server_ping() {
  local host
  host=$(awk '$1 == "remote" {print $2; exit}' "$(server_file "$1")" | tr -d '\r')
  [ -n "$host" ] || return 0
  ping -c1 -W2 "$host" 2>/dev/null | sed -n 's/.*time=\([0-9.]*\).*/\1/p' | cut -d. -f1
}

# servers_json [--ping]: [{"id","cc","label","host","ping_ms","current"}, …]
servers_json() {
  local with_ping=${1:-} current id first=1 meta ping=""
  current=$(server_current)
  printf '['
  for id in $(server_ids); do
    meta=$(server_meta "$id")
    [ "$with_ping" = "--ping" ] && ping=$(server_ping "$id")
    [ $first -eq 1 ] || printf ','
    first=0
    printf '%s,"ping_ms":%s,"current":%s}' "${meta%\}}" "$(json_num_or_null "$ping")" \
      "$( [ "$id" = "$current" ] && echo true || echo false)"
  done
  printf ']\n'
}
