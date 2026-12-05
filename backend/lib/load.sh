# shellcheck shell=bash
# load.sh: loads every core library in dependency order.
# Expects BATOVPN_LIB to point at this folder.
#
#   core/     config, json, notify: what everything else uses
#   network/  killswitch, dns, tunnel: what touches the system's networking
#   vpn/      provider, servers, status, migrate: built on the two above

for _lib in core/config core/json core/notify \
  network/killswitch network/dns network/tunnel \
  vpn/provider vpn/servers vpn/status vpn/migrate; do
  # shellcheck source=/dev/null
  . "$BATOVPN_LIB/$_lib.sh"
done
unset _lib
